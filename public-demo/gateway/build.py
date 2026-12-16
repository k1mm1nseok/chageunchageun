from pathlib import Path
import shutil,re,json,sys
base=Path(__file__).resolve().parent.parent
out=base/'publish/public'
out.mkdir(parents=True,exist_ok=True)
shutil.copyfile(base.parent/'work/notice-reader/guide-art/reader-mark.svg',out/'mark.svg')
src=Path(sys.argv[1])
s=(src/'index.html').read_text()
def swap(old,new):
 global s
 assert old in s,old
 s=s.replace(old,new)
swap('name="reader-token" content=""','name="reader-token" content="public"')
swap('12MB','4MB');swap('40쪽까지','12쪽까지')
s=re.sub(r'\b12\s*\*\s*1024\s*\*\s*1024\b','4194304',s)
swap('개인정보는 미리 가려 주세요.</p>','개인정보를 가린 공개 문서만 올려 주세요. <small style="display:block;font-size:16px;line-height:1.5;margin-top:6px">문서는 시연 서버로 전송되며, 글은 외부 AI가 분석해요. 처리 후 시연 서버의 작업 파일을 지워요.</small></p>')
swap('PDF, JPG, PNG · 최대 4MB','PDF, JPG, PNG · 최대 4MB') if 'PDF, JPG, PNG · 최대 4MB' in s else None
s=re.sub(r'(<p class="limits" id="limits">).*?</p>',r'\1PDF 12쪽 이내 또는 사진 1장, 최대 4MB<br>같은 인터넷 주소에서 하루 3건까지 이용할 수 있어요.</p>',s)
swap('http://127.0.0.1:8776/','/')
swap('<head>','<head><link rel="icon" href="/mark.svg"><meta name="robots" content="noindex,nofollow">')
swap('return response.json();',"""return response.json().catch(()=>{throw new Error('지금은 시연 서버에 연결할 수 없어요. 예시 문서는 열어 볼 수 있어요.')});""")
swap('PDF는 12쪽까지','하루에 전체 20건까지 분석해요. 사용량이 차거나 시연 서버가 꺼져 있을 때는 예시 문서를 이용해 주세요. PDF는 12쪽까지')
(out/'index.html').write_text(s)
for name in ['examples/jeonbuk.json','examples/jeonbuk.pdf','examples/tax.json','examples/tax.pdf']+['assets/'+n+'.png'for n in ['calendar','document','learning','people','card']]:
 (out/name).parent.mkdir(exist_ok=True);shutil.copyfile(src/name,out/name)
for f in out.rglob('*'):
 if f.is_file(): assert not any(k in f.read_bytes() for k in (b'/Users/',b'sk-proj-',b'OPENAI_API_KEY',b'127.0.0.1:8776'))
