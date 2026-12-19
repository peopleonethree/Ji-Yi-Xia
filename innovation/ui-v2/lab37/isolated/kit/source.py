from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import json,sys,time,hashlib
from urllib.parse import urlsplit
root=Path(__file__).resolve().parent
folder=root/'fixtures'
if not folder.exists():folder=Path('G:/About/output/lab37-isolated/fixtures')
switch=root/'case.txt'
cases='same older channel newer offline timeout fallback bothfail interrupt10 interrupt50 interrupt90 digest signature'.split()
if len(sys.argv)==2:
    case=sys.argv[1]
    if case not in cases:raise SystemExit(str(cases))
    switch.write_text(case,'ascii')
    print(case);sys.exit()
if sys.argv[1:]!=['serve','update']:raise SystemExit('source.py serve update')
from avd import guard,call
guard()
if sys.argv[2]!='update':raise SystemExit('update only')
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
good=folder/'same-key.apk'
bad=folder/'other-key.apk'
digests={p:digest(p) for p in (good,bad)}
prefix='/peopleonethree/Ji-Yi-Xia/releases/'
class Source(BaseHTTPRequestHandler):
    def do_GET(self):self.reply(False)
    def do_HEAD(self):self.reply(True)
    def reply(self,head):
        case=switch.read_text('ascii').strip()
        route=urlsplit(self.path).path
        if case=='bothfail':self.send_error(403);return
        if case=='timeout':time.sleep(22);self.close_connection=True;return
        if case=='offline':self.close_connection=True;return
        target=bad if case=='signature' else good
        tag={'same':'v1.0.68-lab37','older':'v1.0.68-lab36','fallback':'v1.0.68-lab37','channel':'v1.0.99'}.get(case,'v1.0.68-lab38')
        file='Ji-Yi-Xia-'+tag+'.apk'
        link=prefix+'download/'+tag+'/'+file
        size=target.stat().st_size
        sha='sha256:'+('0'*64 if case=='digest' else digests[target])
        if route==link:
            self.send_response(200);self.send_header('Content-Length',str(size));self.send_header('Content-Type','application/vnd.android.package-archive');self.end_headers()
            if head:return
            remain=size*int(case[9:])//100 if case.startswith('interrupt') else size
            with target.open('rb') as stream:
                while remain:
                    chunk=stream.read(min(remain,1024*1024))
                    if not chunk:break
                    self.wfile.write(chunk);remain-=len(chunk)
            self.close_connection=True;return
        if route=='/repos/peopleonethree/Ji-Yi-Xia/releases':
            if case=='fallback':self.send_error(403);return
            body=json.dumps([dict(tag_name=tag,draft=False,prerelease=case!='channel',assets=[dict(name=file,size=size,digest=sha,state='uploaded',browser_download_url='https://github.com'+link)])])
        elif route==prefix[:-1]+'.atom':body=f'<feed><entry><id>tag:github.com,2008:Repository/1214/{tag}</id></entry></feed>'
        elif route==prefix+'expanded_assets/'+tag:body=f'<li><a href="{link}">{file}</a> {sha}</li>'
        else:self.send_error(404);return
        self.send_response(200);self.send_header('Content-Length',str(len(body.encode())));self.end_headers()
        if not head:self.wfile.write(body.encode())
server=ThreadingHTTPServer(('127.0.0.1',18737),Source)
call('reverse','--no-rebind','tcp:18737','tcp:18737')
try:server.serve_forever()
finally:
    server.server_close()
    call('reverse','--remove','tcp:18737')
