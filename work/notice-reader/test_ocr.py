import json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from ocr import fill_pages

class OCRTests(unittest.TestCase):
 def test_failed_image_page_does_not_erase_native_text_or_later_pages(self):
  import subprocess
  texts=['원본 텍스트 본문입니다. 수업 신청 조건과 날짜를 확인할 수 있습니다.','']
  def run(args,**kwargs):
   if args[0]=='pdfimages':return SimpleNamespace(returncode=0,stdout=b'1 0 image 1000 1000 rgb 3 8 jpeg no 1 0 100 100\n2 0 image 1000 1000 rgb 3 8 jpeg no 1 0 100 100')
   raise subprocess.TimeoutExpired(args,1)
  with tempfile.TemporaryDirectory() as d,patch('ocr.subprocess.run',side_effect=run),patch('ocr.Path.is_file',return_value=True):r=fill_pages(Path('unused'),texts,2,d)
  self.assertEqual(set(r),{1,2});self.assertTrue(texts[0].startswith('원본 텍스트'))
  self.assertTrue(r[1]['partial_native_retained']);self.assertTrue(r[2]['unreadable'])
 def run_pages(self,texts,listing,recognized):
  calls=[]
  def run(args,**kw):
   calls.append(args)
   if args[0]=='pdfimages':return SimpleNamespace(returncode=0,stdout=listing.encode())
   if args[0]=='pdftoppm':return SimpleNamespace(returncode=0,stdout=b'')
   return SimpleNamespace(returncode=0,stdout=json.dumps({'engine':'mock','lines':[{'text':recognized,'confidence':.9,'box':[0,0,1,1]}]}).encode())
  with tempfile.TemporaryDirectory() as d,patch('ocr.subprocess.run',side_effect=run),patch('ocr.Path.is_file',return_value=True):
   result=fill_pages(Path('unused.pdf'),texts,len(texts),d)
  return result,calls
 def test_vector_poster_with_logo_only(self):
  texts=['CI','로고']
  result,_=self.run_pages(texts,'','포스터의 본문을 읽었어요.')
  self.assertEqual(set(result),{1,2})
  self.assertEqual(texts,['포스터의 본문을 읽었어요.']*2)
 def test_short_native_text_is_not_sent_to_ocr(self):
  texts=['휴관 안내'];r,c=self.run_pages(texts,'','다른 말')
  self.assertEqual(texts,['휴관 안내']);self.assertFalse(r);self.assertEqual(len(c),1)
 def test_image_page_keeps_its_page_number(self):
  texts=['여기에는 충분한 길이의 정상 본문 글자가 들어 있습니다.','']
  r,c=self.run_pages(texts,'2 0 image 1000 1000 rgb 3 8 jpeg no 1 0 100 100','사진 속 본문을 읽은 결과입니다.')
  self.assertEqual(set(r),{2});self.assertIn('사진 속',texts[1]);self.assertEqual(c[1][c[1].index('-f')+1],'2')
 def test_mixed_page_keeps_native_numbers_instead_of_overwriting(self):
  text='정확하게 추출한 본문의 금액은 30000원이며 이 내용은 유지해야 합니다.';texts=[text]
  r,_=self.run_pages(texts,'1 0 image 1000 1000 rgb 3 8 jpeg no 1 0 100 100','사진의 추가 안내를 확인하세요.')
  self.assertTrue(texts[0].startswith(text));self.assertIn('사진의 추가 안내',texts[0]);self.assertTrue(r[1]['mixed_native_ocr'])

if __name__=='__main__':unittest.main()

class MixedOverlapTests(unittest.TestCase):
 def test_corrupt_number_at_native_position_is_not_added(self):
  from ocr import overlaps_native
  native=[{'text':'문의전화','box':[.1,.2,.3,.23]},{'text':'031-909-9000','box':[.31,.2,.6,.23]}]
  self.assertTrue(overlaps_native({'text':'문의전화 0031-909-9000','box':[.1,.195,.5,.04]},native))
 def test_same_text_elsewhere_is_preserved(self):
  from ocr import overlaps_native
  self.assertFalse(overlaps_native({'text':'031-909-9000','box':[.1,.6,.5,.04]},[{'text':'031-909-9000','box':[.1,.2,.6,.23]}]))
 def test_new_raster_condition_is_not_removed_with_shared_heading(self):
  from ocr import overlaps_native
  self.assertFalse(overlaps_native({'text':'신청 대상 만 65세 이상 기초생활수급자','box':[.1,.2,.7,.04]},[{'text':'신청 대상','box':[.1,.2,.25,.23]}]))

class InkPositions(unittest.TestCase):
 def test_same_warning_elsewhere(self):
  from ocr import extra_ink
  words=[dict(box=[.24,.04,.88,.08],text='일요일은 이용 불가')]
  self.assertTrue(extra_ink(dict(box=[.25,.3,.3,.04],text='이용 불가'),words,'일요일은이용불가'))
  self.assertFalse(extra_ink(dict(box=[.5,.04,.32,.04],text='이용 불가'),words,'일요일은이용불가'))
 def test_rotation(self):
  from ocr import rendered_size
  info=b'Page    2 rot:   270\nPage    2 MediaBox:  0.00  0.00 595.00 842.00\n'
  with patch('ocr.subprocess.run',return_value=SimpleNamespace(stdout=info)):
   self.assertEqual(rendered_size(Path(__file__),2,595,842),(842,595))
   self.assertEqual(rendered_size(Path(__file__),2,842,595),(842,595))
   self.assertEqual(rendered_size(Path(__file__),3,595,842),(595,842))
 def test_overlap_selects_same_baseline(self):
  from ocr import overlaps_native
  words=[dict(box=[.095,y,.49,y+.048],text=t)for y,t in ((.12,'모든 신청자'),(.15,'수업시작 3일 전까지 신청 가능'),(.18,'결제는 사무실에서'))]
  self.assertTrue(overlaps_native(dict(box=[.1,.17,.4,.019],text='• 수업시작 3일 전까지 신청 가능'),words))
  self.assertFalse(overlaps_native(dict(box=[.1,.17,.4,.019],text='수업시작 4일 전까지 신청 가능'),words))
 def test_added_exclusion_even_with_same_heading(self):
  from ocr import overlaps_native
  line='수강료 면제 대상은 해당 지역의 거주자 중 학생'
  words=[dict(box=[.1,.1,.68,.14],text=line)]
  self.assertFalse(overlaps_native(dict(box=[.1,.1,.65,.04],text=line+' 제외'),words))
  self.assertFalse(overlaps_native(dict(box=[.1,.1,.65,.04],text=line+' 20명'),words))
 def test_embedded_value_does_not_own_native_sentence(self):
  from test_reader import pdf_fixture
  from service import extract_passages
  def add(pdf,texts,*args):
   texts[0]+='\n\n[사진에서 추가로 읽은 글자]\n2026\n간단한 일반 신청 안내'
   return {1:dict(mixed_native_ocr=True,lines=[dict(text='2026',box=[.2,.6,.35,.03],confidence=.92),dict(text='간단한 일반 신청 안내',box=[.2,.72,.7,.04],confidence=.95)])}
  with patch('ocr.fill_pages',side_effect=add):
   d=extract_passages(pdf_fixture())
   self.assertFalse(next(z for z in d.values()if 'Applications' in z['text']).get('ocr'))
   self.assertEqual(len(next(z for z in d.values()if '일반' in z['text'])['ocr_lines']),2)
