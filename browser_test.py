"""Run on a disposable workspace with Playwright and Chrome."""
import tempfile, threading, json, sqlite3
from pathlib import Path
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
import app

with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    app.ROOT=Path(tmp)
    app.INBOX=app.ROOT/"inbox"
    server=make_server("127.0.0.1",0,app.app,threaded=True)
    app.PORT=server.server_port
    threading.Thread(target=server.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(channel="chrome")
    p=browser.new_page(viewport={"width":1440,"height":1024})
    p.set_default_timeout(6000)
    errors=[]
    p.on("pageerror",lambda e: errors.append(str(e)))
    p.on("dialog",lambda d: d.accept())
    url=f"http://127.0.0.1:{app.PORT}/"
    try:
        p.goto(url,timeout=8000)
        print("Using live TCP",flush=True)
    except Exception:
        print("Using in-process Flask transport",flush=True)
        def handle(route):
            r=route.request
            with app.app.test_client() as client:
                result=client.open(r.url,method=r.method,headers=r.headers,data=r.post_data_buffer)
                route.fulfill(status=result.status,body=result.data,content_type=result.content_type)
        p.route(url+'**',handle)
        p.goto(url)
    p.wait_for_selector('#grid td')
    if 'SCREENSHOT' in __import__('os').environ:
        p.screenshot(path=__import__('os').environ['SCREENSHOT'],full_page=True)
    def click(t):
        p.get_by_role("button",name=t,exact=True).first.click()
    def apply():
        p.locator('#apply').click()
    p.check('#digits')
    p.select_option('#script',label="Kannada")
    click('Preview repairs →')
    apply()
    assert p.evaluate("data.rows[2][3]")=="45"
    click("Save checkpoint")
    p.wait_for_function("document.querySelector('#msg').textContent.includes('Saved checkpoint')")
    p.reload()
    click('Saved versions')
    click('Open')
    click('Undo')
    assert p.evaluate("data.rows[2][3]")=="೪೫"
    click("✦ Assistant")
    p.fill("#promptText","fill with median")
    click("Suggest steps")
    click("Review suggestion")
    click("Preview pipeline")
    apply()
    assert p.evaluate("data.rows[3][3]")=="15"
    click("Languages")
    p.select_option("#target",label="Hindi")
    click("Preview glossary")
    apply()
    assert p.evaluate("data.rows[2][2]")=="बेंगलुरु"
    click("Similar values")
    click("Close")
    click("Outliers")
    click("Close")
    file=app.ROOT/'demo.db'
    with sqlite3.connect(file) as db:
        db.execute('create table records (amount integer)')
        db.executemany('insert into records values (?)',[(1,),(2,),(3,),(4,),(999,)])
    import os
    os.environ['DS_DATABASE_URL']='sqlite:///'+file.as_posix()
    click("＋ Connect data")
    click("List tables")
    click("Import table")
    p.wait_for_function("document.querySelector('#name').textContent==='records'")
    p.set_input_files("#file",file)
    p.wait_for_function("document.querySelector('#name').textContent==='demo.db'")
    click("Outliers")
    click("Select flagged cells")
    assert p.evaluate("selected.has('4,0')")
    p.route('https://example.test/dataset',lambda r:r.fulfill(json=[{"Name":"Alice"}],headers={"Access-Control-Allow-Origin":"*"}))
    click("＋ Connect data")
    p.fill("#endpoint","https://example.test/dataset")
    click("Import JSON")
    p.wait_for_function("document.querySelector('#name').textContent==='example.test'")
    if os.environ.get('DS_LIVE_TEST')=='1':
        for language,pattern in [('Kannada','[ಕ-ಹ]'),('Hindi','[क-ह]')]:
            f=app.ROOT/'sample.csv'
            f.write_text('Text\nYour order is ready\n')
            p.set_input_files('#file',f)
            p.wait_for_function("document.querySelector('#name').textContent==='sample.csv' && data.rows[0][0]==='Your order is ready'")
            click('Languages')
            p.select_option('#target',label=language)
            click('Review online translation')
            click('Send these values to Google')
            p.locator('#apply').wait_for(timeout=25000)
            apply()
            import re
            assert re.search(pattern,p.evaluate('data.rows[0][0]'))
            print(language,'live translation verified')
    p.goto((app.STATIC/'index.html').as_uri())
    p.set_input_files("#file",app.STATIC/'examples'/'baseline.csv')
    p.wait_for_function("document.querySelector('#name').textContent==='baseline.csv'")
    assert not errors,errors
    print('Browser workflow passed')
    browser.close()
    server.shutdown()
