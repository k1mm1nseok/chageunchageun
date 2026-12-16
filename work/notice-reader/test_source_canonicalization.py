import unittest,copy
from general_reader import units_from
from fact_checks import check_facts
from meaning_contract import graph,render_tree,flatten
from test_meaning import fixture
from planned_reader import model_units

class CanonicalSourceTests(unittest.TestCase):
 def test_exact_table_copy_has_one_source_per_row(self):
  p={'p1':{'page':1,'text':'구분 기간\n성인 2월 2일\n아동 3월 3일','table_context':[{'columns':['구분','기간'],'rows':[['성인','2월 2일'],['아동','3월 3일']]}]}}
  u=units_from(p);self.assertEqual(len(u),2);self.assertTrue(all(x['kind']=='table_row' for x in u.values()))
 def test_footnote_outside_table_is_retained(self):
  p={'p1':{'page':1,'text':'구분 기간\n성인 2월 2일\n아동 3월 3일\n※ 대리 신청은 안 됩니다.','table_context':[{'columns':['구분','기간'],'rows':[['성인','2월 2일'],['아동','3월 3일']]}]}}
  u=units_from(p);self.assertTrue(any('대리 신청' in x['text'] for x in u.values()))
 def test_physically_duplicate_table_fragment_is_canonicalized(self):
  table={'bbox':[10,10,200,100],'columns':['대상','기간'],'rows':[['성인','2월 2일']]}
  p={'p1.1':{'page':1,'text':'대상 기간','table_context':[table]},'p1.2':{'page':1,'text':'성인 2월 2일','layout_evidence':[{'text':'성인 2월 2일','bbox':[20,40,190,50]}]}}
  u=units_from(p);self.assertNotIn('p1.2:u1',u);self.assertIn('p1.1:t0r0',u)
  p['p1.2']['layout_evidence'][0]['bbox']=[20,140,190,150]
  self.assertIn('p1.2:u1',units_from(p))
 def test_shared_subject_node_is_shown_once(self):
  p,u,r,t=fixture();r['subject']='a';r['nodes'][0]['role']='actor';graph(r,u)
  self.assertEqual(flatten(render_tree(r,t)).count('성인이에요.'),1)
 def test_annual_amount_equivalence_does_not_authorize_other_years(self):
  source='연세액의 4.5% 할인'
  self.assertFalse(check_facts('1년 세금 금액의 4.5% 할인',source))
  self.assertTrue(check_facts('2년 세금 금액의 4.5% 할인',source))
 def test_layout_numbers_are_not_model_facts(self):
  u={'u':{'source':'p1','text':'안내','page':1,'layout_evidence':[{'bbox':[19,65,30,100]}],'kind':'text'}}
  self.assertNotIn('layout_evidence',model_units(u)['u']);self.assertIn('layout_evidence',u['u'])
 def test_restricted_heading_is_not_ignored(self):
  for text in ['관내 거주자에 한함','온라인 신청만 가능 안내','수급자 제외 안내']:
   self.assertNotEqual(next(iter(units_from({'p1':{'page':1,'text':text}}).values()))['kind'],'section_heading')

class DateNotationTests(unittest.TestCase):
 def test_abbreviated_year_is_not_misread_as_month(self):
  from fact_checks import normalize,restore_source_year_notation
  source='관련 기준(’23.08.25.)을 따른다.'
  normalized=normalize(source)
  self.assertNotIn('23월',normalized);self.assertIn('8월',normalized)
  text,changes=restore_source_year_notation('2023년 8월 25일 기준',source)
  self.assertTrue(changes);self.assertFalse(check_facts(text,source))
 def test_wrong_day_is_still_rejected(self):
  from fact_checks import restore_source_year_notation
  source='관련 기준(’23.08.25.)'
  text,_=restore_source_year_notation('2023년 8월 26일',source)
  self.assertTrue(check_facts(text,source))

class PlainActionTests(unittest.TestCase):
 def test_payment_actions_keep_negation_and_modality(self):
  from easy_language import procedural_phrases
  self.assertEqual(procedural_phrases('세금을 납부해야 해요.')[0],'세금을 내야 해요.')
  self.assertEqual(procedural_phrases('납부하지 않으면')[0],'돈을 내지 않으면')
  self.assertEqual(procedural_phrases('납부할 수 있어요.')[0],'돈을 낼 수 있어요.')
 def test_names_quotes_and_familiar_words_are_not_replaced(self):
  from easy_language import procedural_phrases
  for text in ['연세액과 산출세액','「세액 공제 안내」','가드레일과 홈페이지','납부기한','[납부해요] 버튼']:
   self.assertEqual(procedural_phrases(text),(text,[]))
 def test_amount_value_and_condition_are_unchanged(self):
  from easy_language import procedural_phrases
  text='세액에서 5%를 빼요. 2월 2일까지 납부하면 할인받아요.'
  changed,edits=procedural_phrases(text)
  self.assertTrue(edits);self.assertIn('세금 금액에서 5%',changed);self.assertIn('2월 2일까지 돈을 내면',changed);self.assertFalse(check_facts(changed,text))
