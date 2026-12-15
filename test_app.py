import unittest, io, tempfile, os
from pathlib import Path
import app
import pandas as pd

class Tests(unittest.TestCase):
    def test_pipeline(self):
        old=app.ROOT,app.INBOX
        try:
            with tempfile.TemporaryDirectory() as p:
                app.ROOT=Path(p)
                app.INBOX=Path(p)/'inbox'
                app.INBOX.mkdir()
                def put(i,text):
                    f=app.INBOX/f'{i}.csv'
                    f.write_text(text,encoding="utf8")
                    os.utime(f,(100+i,100+i))
                    return f
                src="Name,City\n  ಕಿರಣ್ ,Delhi\nಕಿರಣ್,Delhi\nसुमन,\n"
                put(1,src)
                client=app.app.test_client()
                def api(path,obj=None):
                    r=client.open(path,base_url='http://127.0.0.1:7843',
                        method="POST" if obj else "GET",json=obj,headers={"X-Local":"1"})
                    self.assertEqual(r.status_code,200,r.data)
                    return r.json
                api('/policy',dict(enabled=True,clean=['Name'],required=['City'],duplicates=True))
                file=put(2,src)
                api('/events')
                self.assertEqual(file.read_text(encoding='utf8'),src)
                a=api('/versions/1')
                self.assertEqual(a["data"]["rows"],[['ಕಿರಣ್','Delhi']])
                self.assertEqual(a["changes"][0][0][2],'  ಕಿರಣ್ ')
                self.assertEqual(len(api('/versions/2')['reasons']),2)
                a['locked']=[1]
                vid=api('/versions',a)['id']
                self.assertEqual(api('/versions/'+str(vid)),a)
                put(3,"Name\nRaj")
                api('/events')
                self.assertEqual(api('/versions')['items'][0][3],'Quarantine')
        finally:
            app.ROOT,app.INBOX=old

    def test_formats(self):
        d = app.dataset('a.csv','ID,Name\n001,किरण\n002,ರವಿ'.encode())
        self.assertEqual(d['rows'][1],['002','ರವಿ'])
        with self.assertRaises(ValueError):
            app.dataset('a.csv',b'a,a\n1,2')
        with self.assertRaises(ValueError):
            app.dataset('a.csv',b'a,b\n1')
        for ext,raw in [('json',b'[{"a":"01"}]'),('jsonl',b'{"a":"01"}'),('tsv',b'a\n01'),('txt',b'01')]:
            self.assertEqual(app.dataset('a.'+ext,raw)['rows'],[['01']])
        df=pd.DataFrame({'ID':['001','002']})
        for ext in ['xlsx','parquet']:
            stream=io.BytesIO()
            (df.to_excel if ext=='xlsx' else df.to_parquet)(stream,index=False)
            self.assertEqual(app.dataset('file.'+ext,stream.getvalue())['rows'][0],['001'])

    def test_monitor(self):
        old=app.ROOT,app.INBOX
        try:
            with tempfile.TemporaryDirectory() as p:
                app.ROOT=Path(p)
                app.INBOX=Path(p)/'inbox'
                app.INBOX.mkdir()
                for i,raw in enumerate(['id,x\n1,a\n2,b','id,y\n,z\nabc,z\nabc,d']):
                    file=app.INBOX/f'{i}.csv'
                    file.write_text(raw)
                    os.utime(file,(100+i,100+i))
                    app.scan()
                events=app.scan()['events']
                self.assertEqual(len(events),2)
                self.assertEqual(len(events[0][2]),5)
        finally:
            app.ROOT,app.INBOX=old

    def test_upload(self):
        with app.app.test_client() as client:
            r=client.post('/import',base_url='http://127.0.0.1:7843',headers={'X-Local':'1'},data={'file':(io.BytesIO(b'id\n01'),'t.csv'),'sheet':'0','encoding':'utf-8-sig'})
            self.assertEqual(r.json['rows'],[['01']])

if __name__=='__main__':
    unittest.main()
