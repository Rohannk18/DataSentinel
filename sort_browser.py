from pathlib import Path
from playwright.sync_api import sync_playwright
import tempfile, json
with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    b=pw.chromium.launch(channel='chrome')
    p=b.new_page(viewport={'width':1400,'height':950})
    p.set_default_timeout(30000)
    p.on("pageerror",lambda e: print("ERROR",e))
    p.goto((Path.cwd()/'index.html').as_uri())
    f=Path(tmp)/'sales.csv'
    f.write_text('Name,Turnover Range\nAlpha,₹50 lakh to 1 Cr\nZed,10 - 50 Crores\nB,Above 100 Cr\nC,2–5 Cr\nD,\nE,"₹1,50,00,000"\nF,Under 10 Lakh\n',encoding='utf8')
    p.set_input_files('#file',f)
    p.wait_for_function("document.querySelector('#name').textContent==='sales.csv'")
    print(p.locator('#grid').bounding_box());p.locator('#records tr').first.locator('td').nth(1).click()
    p.select_option('#sortField',label='Turnover Range')
    assert p.evaluate("order")==[2,1,3,5,0,6,4],p.evaluate('order')
    assert p.locator('#records .pick').inner_text()=='Alpha'
    import openpyxl
    with p.expect_download() as excel:
        p.get_by_role('button',name='Export sorted Excel').click()
    with excel.value.path().open('rb') as stream:
        sheet=openpyxl.load_workbook(stream).active
        assert sheet.max_row==8 and sheet['A2'].value=='B' and sheet['A8'].value=='D'
    with p.expect_download() as dl:
        p.get_by_role("button",name="JSON",exact=True).click()
    assert json.loads(dl.value.path().read_text(encoding='utf8'))[0]['Name']=='B'
    p.locator('.sortBtn').nth(1).click()
    assert p.evaluate("order")==[6,0,5,3,1,2,4]
    p.locator('.sortBtn').first.click()
    assert p.evaluate("order[0]")==1
    p.click('#resetOrder')
    assert p.evaluate('order[0]')==0
    for n in [125,100000]:
        f.write_text("ID,Value\n"+''.join(f'{i},{i}\n' for i in range(n)))
        p.set_input_files('#file',f)
        p.wait_for_function(f"order.length==={n}", timeout=30000)
        p.select_option('#sortField',label='Value')
        p.evaluate("document.querySelector('#grid').scrollTop=1e8")
        p.wait_for_selector('#records tr[data-row="1"]')
        assert p.locator('#records tr[data-row="1"]').bounding_box()['y']<p.locator('#grid').bounding_box()['y']+p.locator('#grid').bounding_box()['height']
        print('Last row accessible',n)
    b.close()


