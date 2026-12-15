"""Reproducible end-to-end test at the studio cell limit."""
from pathlib import Path
from time import perf_counter
import platform, tempfile, statistics, json
from playwright.sync_api import sync_playwright
import app
N=100000
raw=('ID,Name\n'+''.join(f'{i},  {"किरण" if i%2 else "ಕಿರಣ್"}  \n' for i in range(N))).encode()
durations=[]
for _ in range(3):
    start=perf_counter()
    d=app.dataset("large.csv",raw)
    stats=app.profile(d)
    assert stats["count"]==N
    durations.append(perf_counter()-start)
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    b=pw.chromium.launch(channel="chrome")
    page=b.new_page()
    page.set_default_timeout(60000)
    page.goto((app.STATIC/"index.html").as_uri())
    f=Path(tmp)/'large.csv'
    f.write_bytes(raw)
    start=perf_counter()
    page.set_input_files("#file",f)
    page.wait_for_function("data.rows.length===100000")
    imported=perf_counter()-start
    page.on('dialog',lambda d:d.accept())
    start=perf_counter()
    page.get_by_text("Preview repairs →").click()
    page.locator("#p0").uncheck()
    page.click("#moreEdits")
    page.locator("#p250").uncheck()
    page.click("#apply")
    page.wait_for_function("changes[0].length===99998")
    applied=perf_counter()-start
    assert page.evaluate("data.rows[0][1].startsWith(' ')&&data.rows[250][1].startsWith(' ')&&!data.rows[99999][1].startsWith(' ')")
    page.click("#undo")
    assert page.evaluate("data.rows.every(r=>r[1].startsWith(' '))")
    print(json.dumps(dict(platform=platform.system(),chrome=b.version,rows=N,cells=N*2,bytes=len(raw),
        python_profile_median_s=round(statistics.median(durations),3),offline_import_s=round(imported,3),
        preview_review_and_apply_s=round(applied,3),changed=99998,undo_verified=True),indent=2))
    b.close()
