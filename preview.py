"""Build a local, synthetic one-page example without private data or API calls."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copytree, copyfile

root = Path(__file__).resolve().parent
with TemporaryDirectory() as temp:
    base = Path(temp)
    reader = base / 'work/notice-reader'
    copytree(root / 'work/notice-reader', reader)
    copyfile(root / 'example/notice.json', reader / 'guide-example.json')
    notice = json.loads((reader / 'guide-example.json').read_text())
    pdf = base / 'outputs/held34/pdf/D10.pdf'
    pdf.parent.mkdir(parents=True)
    copyfile(root / 'example/notice.pdf', pdf)
    archive = base / 'outputs/quality35/final/D10/notice.json'
    archive.parent.mkdir(parents=True)
    passages = {str(i): dict(page=1, text=row['key']+' '+row['source'],
                             article=notice['sourceTitle']) for i,row in enumerate(notice['fields'],1)}
    archive.write_text(json.dumps({'passages': passages}, ensure_ascii=False))
    output = base / 'outputs/notice-reader/index.html'
    subprocess.run([sys.executable, str(reader / 'build.py')], check=True)
    html = output.read_text()
    html = html.replace('<head>',"""<head><meta http-equiv="Content-Security-Policy" content="connect-src data: blob:; img-src data: blob:; form-action 'none'; base-uri 'none'">""",1)
    html = html.replace('지난 공고 예시','연습용 가상 공고')
    html = html.replace('사진이나 PDF를 올려 주세요.<br>AI가 어려운 말을 풀고, 할 일을 알려드려요.', '도서관 수업 안내를 쉬운 말로 읽어 보세요.<br>연습을 위해 만든 가상 공고입니다.')
    html = html.replace('</body>',"""<script>
    document.querySelectorAll('[data-example]:not([data-example="yeongju"])').forEach(b=>b.remove());
    document.getElementById('example').style.display='none';
    document.getElementById('snap').hidden=true;
    document.getElementById('pdf').disabled=true;
    document.getElementById('limits').textContent='새 문서 분석은 온라인 서비스에서 이용할 수 있어요.';
    document.getElementById('snap').style.display='none';
    document.getElementById('drop-zone').addEventListener('drop',e=>{e.preventDefault();e.stopImmediatePropagation()},true);
    const openPractice=document.getElementById('pick');
    openPractice.textContent='연습용 공고 읽기';
    openPractice.onclick=()=>document.querySelector('[data-example="yeongju"]').click();
    </script></body>""")
    (root / 'Chageun.html').write_text(html)
print('Open Chageun.html in Chrome.')
