import json,server,threading,urllib.request,urllib.error,app
from tempfile import TemporaryDirectory
from pathlib import Path
with TemporaryDirectory() as tmp,server.HTTPServer(('127.0.0.1',0),server.Handler) as s:
 app.DB=Path(tmp)/'test.db'
 threading.Thread(target=s.serve_forever,daemon=True).start()
 url='http://127.0.0.1:'+str(s.server_port)
 def send(data):
  req=urllib.request.Request(url+'/api',data=json.dumps(data).encode(),headers={'Content-Type':'application/json'})
  return json.load(urllib.request.urlopen(req))
 assert b'@TITLE' not in urllib.request.urlopen(url+'/').read()
 assert json.load(urllib.request.urlopen(url+'/health'))['status']=='ok'
 assert b'fetch' in urllib.request.urlopen(url+'/ui.js').read()
 print(send({'question':'annual leave'})['stats'])
 try:urllib.request.urlopen(url+'/app.py')
 except urllib.error.HTTPError as e:assert e.code==404
 else:raise AssertionError()
 s.shutdown()
