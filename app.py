from pathlib import Path
import csv, io, json, re, threading, time, webbrowser, hashlib, sys
import pandas as pd
from extensions import read_sqlite, translate, online_translation, database_source
import os
import sqlite3, zlib, unicodedata
from contextlib import closing
from flask import Flask, request, send_from_directory, Response
from werkzeug.exceptions import HTTPException

ROOT = Path(__file__).resolve().parent
STATIC = ROOT
if (STATIC/"drivers").is_dir():
    sys.path.append(str(STATIC/"drivers"))
ROOT = Path(os.environ.get("DS_STORE", ROOT))
INBOX = ROOT / "inbox"
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024**2
PORT = 7843

@app.before_request
def local_only():
    if request.host != f"127.0.0.1:{PORT}" or request.headers.get("Sec-Fetch-Site") == "cross-site":
        return "Local access only", 403
    if request.method == "POST" and request.headers.get("X-Local") != "1":
        return "Missing local header", 403

@app.errorhandler(Exception)
def error(e):
    return {"error": str(e)[:300]}, e.code if isinstance(e, HTTPException) else 400

@app.get("/")
def home():
    return send_from_directory(STATIC, "index.html")

def dataset(name, raw, sheet=0, encoding="utf-8-sig"):
    ext = Path(name).suffix.lower()
    sheets = []
    if ext in (".db",".sqlite",".sqlite3"):
        frame,sheets=read_sqlite(raw,sheet)
    elif ext == ".xlsx":
        book = pd.ExcelFile(io.BytesIO(raw))
        sheets = book.sheet_names
        frame = book.parse(sheet_name=sheet, dtype=str, keep_default_na=False, header=None)
        if frame.empty:
            raise ValueError("Empty sheet")
        frame.columns = frame.iloc[0].fillna("").tolist()
        frame = frame.iloc[1:]
    elif ext == ".parquet":
        frame = pd.read_parquet(io.BytesIO(raw), engine="pyarrow")
    else:
        s = raw.decode(encoding)
        if ext in (".csv", ".tsv"):
            reader = csv.reader(io.StringIO(s, newline=""), delimiter="\t" if ext == ".tsv" else ",", strict=True)
            cols = next(reader, [])
            rows = []
            for n, row in enumerate(reader, 2):
                if not row:
                    row = [""] * len(cols)
                if len(row) != len(cols):
                    raise ValueError(f"Record {n} has {len(row)} fields, expected {len(cols)}")
                rows.append(row)
            frame = pd.DataFrame(rows, columns=cols)
        elif ext in (".json", ".jsonl"):
            records = json.loads(s) if ext == ".json" else [json.loads(l) for l in s.splitlines() if l.strip()]
            if isinstance(records, dict):
                records = [records]
            if not isinstance(records, list) or not all(isinstance(x, dict) for x in records):
                raise ValueError("Expected JSON objects")
            frame = pd.json_normalize(records, sep=".", max_level=0)
        elif ext in (".txt", ".log"):
            frame = pd.DataFrame({"Text": s.splitlines()})
        else:
            raise ValueError("Choose CSV, TSV, XLSX, JSON, JSONL, Parquet, TXT or LOG")
    cols = list(map(str, frame.columns))
    if frame.empty or not all(c.strip() for c in cols) or len(set(cols)) != len(cols):
        raise ValueError("Use unique nonempty headers and at least one data row")
    if frame.size > 200000 or len(cols) > 200:
        raise ValueError("This version accepts up to 200,000 cells and 200 columns")
    def cell(x):
        if isinstance(x, (dict, list)):
            return json.dumps(x, ensure_ascii=False)
        return "" if pd.isna(x) else str(x)
    return dict(name=name, cols=cols, rows=frame.map(cell).values.tolist(), sheets=sheets)

@app.post("/online-translation")
def external_translation():
    return online_translation(request.get_json())

@app.post("/source")
def source():
    try:
        return database_source(request.get_json().get("table"))
    except ValueError:
        raise
    except Exception:
        raise ValueError("Check the database driver and configured connection.") from None

@app.post("/translate")
def translation():
    return translate(request.get_json())

@app.post("/import")
def upload():
    f = request.files["file"]
    return dataset(f.filename, f.read(), int(request.form["sheet"]), request.form["encoding"])

def profile(d):
    stats = {}
    for k, col in zip(d["cols"], zip(*d["rows"])):
        filled = [x for x in col if x.strip()]
        numeric = sum(bool(re.fullmatch(r"[+-]?\d+(\.\d+)?", x.strip())) for x in filled)
        stats[k] = [1-len(filled)/len(col), numeric/max(len(filled),1)]
    return {"count":len(d["rows"]), "fields":stats}

def compare(old, new):
    alerts = []
    if abs(new["count"]/old["count"]-1) > .25:
        alerts.append(f'Volume {old["count"]} → {new["count"]}')
    for k in old["fields"].keys() | new["fields"].keys():
        if k not in old["fields"]:
            alerts.append("Added column " + k)
        elif k not in new["fields"]:
            alerts.append("Missing column " + k)
        else:
            a,b = old["fields"][k], new["fields"][k]
            if b[0]-a[0] > .1:
                alerts.append(f"{k} blanks {a[0]:.0%} → {b[0]:.0%}")
            if abs(a[1]-b[1]) > .25:
                alerts.append(f"{k} numeric share {a[1]:.0%} → {b[1]:.0%}")
    return alerts

lock = threading.Lock()
def db():
    con = sqlite3.connect(ROOT / "workspace.sqlite")
    con.execute("""CREATE TABLE IF NOT EXISTS versions (
        id INTEGER PRIMARY KEY, created TEXT, name TEXT, kind TEXT, count INTEGER, payload BLOB)""")
    return con

def save_version(con, kind, payload):
    d = payload["data"]
    blob = zlib.compress(json.dumps(payload,ensure_ascii=False).encode())
    return con.execute("INSERT INTO versions VALUES(NULL,?,?,?,?,?)",
        (time.strftime("%Y-%m-%d %H:%M:%S"),d["name"],kind,len(d["rows"]),blob)).lastrowid

@app.route("/versions", methods=["GET","POST"])
def versions():
    with closing(db()) as con, con:
        if request.method=="GET":
            return {"items":con.execute("SELECT id,created,name,kind,count FROM versions ORDER BY id DESC").fetchall()}
        payload=request.get_json()
        return {"id":save_version(con,"Checkpoint",payload)}

@app.get("/versions/<int:version>")
def restore(version):
    with closing(db()) as con:
        record=con.execute("SELECT payload FROM versions WHERE id=?",(version,)).fetchone()
    if not record:
        return {"error":"Version unavailable"},404
    return Response(zlib.decompress(record[0]),mimetype="application/json")

@app.post("/policy")
def policy():
    with lock:
        state=scan()
        cfg=request.get_json()
        fields=state.get("base",{}).get("fields",{})
        if not fields or any(c not in fields for c in cfg["required"]+cfg["clean"]):
            return {"error":"Check the baseline columns"},400
        state["policy"]=cfg
        persist(state)
        return {"ok":True}

def persist(state):
    log=ROOT/"events.json"
    tmp=log.with_suffix(".tmp")
    tmp.write_text(json.dumps(state),encoding="utf8")
    tmp.replace(log)

def route_batch(d, state, alerts):
    cfg=state["policy"]
    clean=set(cfg["clean"])
    required=set(cfg["required"])
    good, bad, reasons, edits = [], [], [], []
    seen=set()
    for i,row in enumerate(d["rows"]):
        fixed=[unicodedata.normalize("NFC",x.strip()) if c in clean else x
               for c,x in zip(d["cols"],row)]
        missing=[c for c,x in zip(d["cols"],fixed) if c in required and not x.strip()]
        reason="; ".join(alerts)
        if not reason and missing:
            reason="Missing "+", ".join(missing)
        if not reason and cfg["duplicates"] and tuple(fixed) in seen:
            reason="Repeated row after normalization"
        if reason:
            bad.append(row)
            reasons.append([i+1,reason])
        else:
            seen.add(tuple(fixed))
            edits.extend([len(good),j,x,y] for j,(x,y) in enumerate(zip(row,fixed)) if x!=y)
            good.append(fixed)
    notes=[]
    with closing(db()) as con, con:
        for kind,rows in [("Ready",good),("Quarantine",bad)]:
            if not rows:
                continue
            payload={"data":dict(d,rows=rows,sheets=[]),"reasons":reasons if kind=="Quarantine" else [],
                     "changes":[edits] if kind=="Ready" and edits else []}
            vid=save_version(con,kind,payload)
            notes.append(f"{kind} #{vid} · {len(rows)} rows")
    return notes+[f"{len(edits)} cells repaired"]

def scan():
    INBOX.mkdir(exist_ok=True)
    log = ROOT / "events.json"
    state = json.loads(log.read_text(encoding="utf8")) if log.exists() else {"events":[], "seen":{}}
    for p in sorted(INBOX.iterdir(),key=lambda x:x.stat().st_mtime):
        if not p.is_file() or p.is_symlink() or p.name.startswith(("~",".")):
            continue
        st = p.stat()
        stamp = [st.st_mtime_ns,st.st_size]
        if state["seen"].get(p.name)==stamp or time.time()-st.st_mtime < 2:
            continue
        try:
            if st.st_size > 12*1024**2:
                raise ValueError("File exceeds 12 MB")
            d = dataset(p.name,p.read_bytes())
            prof = profile(d)
            if "base" not in state:
                state.update(base=prof, source=p.name)
                notes = ["Baseline established"]
            else:
                alerts = compare(state["base"],prof)
                notes = alerts.copy() or ["Checks passed"]
                if state.get("policy",{}).get("enabled"):
                    notes.extend(route_batch(d,state,alerts))
        except Exception as exc:
            notes = ["Import error: "+str(exc)[:160]]
        state["seen"][p.name]=stamp
        state["events"].insert(0,[time.strftime("%Y-%m-%d %H:%M"),p.name,notes])
        state["events"]=state["events"][:100]
        persist(state)
    return state

@app.get("/events")
def events():
    with lock:
        return scan()

def watch():
    while True:
        try:
            with lock:
                scan()
        except Exception as e:
            print("Monitor:", e)
        time.sleep(15)

if __name__=="__main__":
    threading.Thread(target=watch,daemon=True).start()
    if "--headless" not in sys.argv:
        threading.Timer(1.5,lambda:webbrowser.open(f"http://127.0.0.1:{PORT}")).start()
    app.run(host=os.environ.get("DS_BIND","127.0.0.1"),port=PORT)
