"""Make the three archived examples portable with the original reader UI."""
import json,base64,subprocess,sys
from pathlib import Path
base=Path(__file__).resolve().parent
site=base/'outputs/notice-reader'
subprocess.run([sys.executable,str(base/'work/notice-reader/build.py')],check=True)
def encode(f):return base64.b64encode(f.read_bytes()).decode('ascii')
def js(x):return json.dumps(x,separators=(',',':'),ensure_ascii=False).replace('<','\\u003c')
examples={}
for name in ('tax','jeonbuk'):
 f=site/'examples'/name
 record=json.loads(f.with_suffix('.json').read_bytes())
 examples[name]=dict(result=record,pdf=encode(f.with_suffix('.pdf')))
pics={f.stem:'data:image/png;base64,'+encode(f)for f in (site/'assets').glob('*.png')}
s=(site/'index.html').read_text()
assert s.count('const examplesData=null;')==1 and s.count('const pictureData={};')==1
s=s.replace('const examplesData=null;','const examplesData='+js(examples)+';').replace('const pictureData={};','const pictureData='+js(pics)+';')
s=s.replace('<head>','''<head><meta http-equiv="Content-Security-Policy" content="connect-src data: blob:; img-src data: blob:; form-action 'none'; base-uri 'none'">''',1)
s=s.replace('체험판 · 예시 문서 3개','체험판에서 예시 문서 3개')
(base/'Chageun.html').write_text(s)
