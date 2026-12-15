import unittest,json,sqlite3,io
from unittest.mock import patch
import app,extensions

class ConnectorTests(unittest.TestCase):
    def test_translate(self):
        client=app.app.test_client()
        body=dict(target='Kannada',model='local',texts=['India'])
        def post():
            return client.post('/translate',base_url='http://127.0.0.1:7843',json=body,headers={'X-Local':'1'})
        with patch('extensions.urllib.request.build_opener') as mock:
            mock.return_value.open.return_value=io.BytesIO(json.dumps({"response":json.dumps({"texts":["ಭಾರತ"]})}).encode())
            self.assertEqual(post().json["texts"],["ಭಾರತ"])
            mock.return_value.open.return_value=io.BytesIO(b'{}')
            self.assertEqual(post().status_code,400)
            body['target']='unsupported'
            self.assertEqual(post().status_code,400)
    def test_sql(self):
        db=sqlite3.connect(':memory:')
        db.execute('create table a (x text)')
        db.execute("insert into a values ('ಹೆಸರು')")
        db.execute('create table b (y text)')
        db.execute("insert into b values ('नाम')")
        db.execute('create view v as select * from a')
        raw=db.serialize()
        db.close()
        d=app.dataset('test.sqlite',raw,1)
        self.assertEqual(d['sheets'],['a','b'])
        self.assertEqual(d['rows'],[['नाम']])
