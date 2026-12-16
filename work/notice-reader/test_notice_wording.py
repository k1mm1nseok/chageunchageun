import unittest,os,json
from unittest.mock import patch
import notice_wording as w
class WordingSupplement(unittest.TestCase):
 def terms(self,s):
  return {r['original_example'] for r in w.select_more({'a':dict(source='doc',text=s)},['a'])}
 def test_context(self):
  self.assertNotIn('사전에',self.terms('국어사전에 신청이라는 말이 있습니다.'))
  self.assertNotIn('서면',self.terms('부산 서면에서 신청서를 받습니다.'))
  self.assertNotIn('경감',self.terms('경찰 경감이 세금 관련 설명을 들었습니다.'))
  self.assertNotIn('보증금',self.terms('빈병을 반환하면 보증금을 받습니다.'))
  self.assertNotIn('기재',self.terms('기재부에서 등록 서류를 검토합니다.'))
  self.assertNotIn('면제',self.terms('병역 면제 기준이 있습니다. 수수료를 받습니다.'))
  self.assertNotIn('유효기간',self.terms('식품의 유효기간이 지났습니다.'))
  self.assertFalse(self.terms('안내문을 읽고 가드레일 앞에서 기다리세요.'))
 def test_positive(self):
  self.assertIn('체납액',self.terms('체납액을 납부해야 합니다.'))
  self.assertIn('신청자격',self.terms('신청 자격은 다음과 같습니다.'))
  self.assertIn('증빙서류',self.terms('증빙 서류를 첨부해 주세요.'))
  self.assertIn('무주택 기간',self.terms('청약 가점은 무주택 기간을 기준으로 합니다.'))
  self.assertIn('경우에 한하여',self.terms('서류를 제출한 경우에 한하여 지원합니다.'))
  self.assertIn('이내에',self.terms('등록 신청일로부터 60일 이내에 처리해야 합니다.'))
  self.assertIn('분납',self.terms('재산세 분납 신청을 받습니다.'))
 def test_only_style(self):
  u={'a':dict(source='p1',text='체납액을 납부하셔야 합니다.'),'b':dict(source='p2',text='오늘 날씨가 좋습니다.')}
  refs=w.select_more(u,list(u))
  self.assertTrue(refs)
  for item in refs:
   self.assertEqual(['p1'],item['eligible_source_ids'])
   self.assertFalse(item['automatic_substitution'])
   self.assertTrue(item['do_not_copy_dates_amounts_or_eligibility'])
   self.assertNotRegex(item['explanation'],r'\d|http|@')
  self.assertFalse(w.select_more(u,list(u),refs))
  with patch.dict(os.environ,NOTICE_V11_WORDING='0'):self.assertFalse(w.select_more(u,list(u)))
 def test_reader(self):
  from wording_context import select
  u={'a':dict(source='p1',text='체납액을 납부해야 합니다.')}
  refs=select({'references':[]},u,list(u))
  self.assertTrue(any(x['id'].startswith('notice-v11/') for x in refs))
 def test_analysis_and_review(self):
  import tempfile
  from pathlib import Path
  from service import analyze_pdf
  txt='재산세 분납 신청은 기한 내에 해야 합니다.'
  passes=[]
  def provider(payload,folder,timeout=90):
   data=json.loads(payload['input'])
   passes.append(folder.parent.name)
   extra=[x for x in data['wording_references'] if x['id'].startswith('notice-v11/')]
   self.assertIn('분납',[x['original_example'] for x in extra])
   self.assertIn(txt,str(data['source_units']))
   if passes[-1]=='meaning_extract':
    return {'title':'세금 안내','difficult_terms':[],'rules':[{'id':'r','heading':'납부 방법','subject':[],
         'uncertainty':'','tree':{'op':'atom','role':'action','modality':'statement','claim':txt,'refs':[data['assigned_units'][0]]}}]}
   return {'corrections':[],'reviews':[{'rule':data['meaning_rules'][0]['id'],'verdict':'supported','reason':''}],'source_findings':[]}
  with tempfile.TemporaryDirectory() as f,patch('service.extract_passages',return_value={'p1.1':{'page':1,'text':txt}}),patch('planned_reader.provider_call',side_effect=provider):
   analyze_pdf(b'%PDF-test',Path(f))
  self.assertEqual(passes,['meaning_extract','meaning_write'])
if __name__=='__main__':unittest.main()
