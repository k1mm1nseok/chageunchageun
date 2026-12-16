"""Get or copy exactly the pinned, public multilingual-e5-small files; never run third party code."""
from pathlib import Path
import hashlib,json,urllib.request,shutil,tempfile,sys
base=Path(__file__).resolve().parent
model=base/'outputs/rag-retrieval/model'
def main():
 m=json.loads((model.parent/'model-revision.json').read_text())
 assert m['id']=='intfloat/multilingual-e5-small' and m['revision']=='614241f622f53c4eeff9890bdc4f31cfecc418b3'
 model.mkdir(parents=True,exist_ok=True)
 manifest=json.loads((base/'model-files.json').read_text())
 for filename,sha in manifest.items():
  assert filename in ('config.json','model.safetensors','special_tokens_map.json','tokenizer.json','tokenizer_config.json')
  out=model/filename
  if out.exists() and hashlib.file_digest(out.open('rb'),'sha256').hexdigest()==sha:continue
  url='https://huggingface.co/'+m['id']+'/resolve/'+m['revision']+'/'+filename
  print(filename,flush=True)
  with tempfile.TemporaryDirectory(dir=model) as tmp:
   new=Path(tmp)/filename
   with (open(Path(sys.argv[1])/filename,'rb') if len(sys.argv)>1 else urllib.request.urlopen(url,timeout=120)) as src,new.open('wb') as f:shutil.copyfileobj(src,f)
   with new.open('rb') as f:
    if hashlib.file_digest(f,'sha256').hexdigest()!=sha:raise RuntimeError('잘못된 파일입니다. '+filename)
   new.replace(out)
 print('검색 모델 파일의 SHA256 확인 완료')
if __name__=='__main__':main()
