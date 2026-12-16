import unittest
from unittest.mock import patch
from copy import deepcopy
import relation_check as r
import decision_edit as de,reading_map as rm
import test_decision_edit as samples
class CrossRead(unittest.TestCase):
 def setUp(self):
  x=samples.LastRead();x.setUp();self.x=x
  self.before=deepcopy(x.rows);self.sent=[]
  # A new requirement from a real labelled unit beyond the old sentence.
  self.add=' 신청서와 신분증 원본을 가지고 직접 방문해서 신청해야 해요.'
  self.repair=dict(status='일부보완',source=4,quote='신청서와 신분증 원본',reading=x.rows[0]['text']+self.add,ids=[2,4])
  self.v=dict(p1=dict(status='근거 충분',proof=4,phrase='지참하여 방문 접수'))
  self.first=dict(changes=[],scope={'1':'수정'})
 def serve(self,stage,*args):
  self.sent.append(stage)
  self.assertLessEqual(self.sent.count('guide_relation_review'),1)
  if stage=='guide_revision':return self.first
  if stage=='guide_proof':return dict(r1=self.repair)
  if stage=='guide_relation_review':
   if not self.v:raise TimeoutError()
   return self.v
  raise AssertionError(stage)
 def run_stage(self):
  x=self.x
  with patch.object(de.decision_risks,'locate',return_value={1:['괄호속제한']}):
   return de.replay_legacy({},x.u,x.guide,x.keys,x.rows,rm,'memory',self.serve)
 def test_fix_and_replay(self):
  out=self.run_stage()
  self.assertEqual(self.sent,['guide_revision','guide_proof','guide_relation_review'])
  self.assertEqual(self.before,self.x.rows)
  self.assertEqual(out[0]['text'],self.before[0]['text']+self.add)
  self.assertEqual(out[1],self.before[1])
  self.assertEqual(self.x.guide['relation_review']['cases'][0]['state'],'applied')
  self.assertEqual(self.run_stage(),out)
  self.assertEqual(len(self.sent),3)
  self.x.guide['relation_review']['digest']='changed'
  self.assertEqual(self.run_stage(),self.before)
 def test_strict_local(self):
  self.repair.update(reading=self.repair['reading'].replace('18','19'))
  self.assertEqual(self.run_stage(),self.before)
  self.assertEqual(len(self.sent),2)
 def test_cannot_prove(self):
  self.repair.update(quote='원문에 적혀 있지 않은 서류')
  self.assertEqual(self.run_stage(),self.before)
  self.assertEqual(len(self.sent),2)
  self.assertEqual(self.x.guide['relation_review']['cases'][0]['state'],'no_contrary_proof')
 def test_actor_disagrees(self):
  self.repair.update(status='일치')
  self.assertEqual(self.run_stage(),self.before)
  self.assertEqual(len(self.sent),2)
 def test_unrelated_results_stay(self):
  x=self.x
  initial=dict(x.initial,관계확인={1:['행위자수와결과']})
  other=dict(x.rows[1],text='다른 주제의 확인된 설명이에요.')
  out=[x.rows[0],other]
  q=r.todo(initial,self.first,[])
  self.v=None
  appeared=r.finish(q,dict(r1=self.repair),x.rows,out,x.book,initial,x.u,x.keys,rm,x.guide,None,'mem',self.serve)
  self.assertIs(appeared,out)
  self.assertTrue(x.guide['relation_review']['error']=='TimeoutError')
 def test_change_already_applied(self):
  x=self.x
  self.assertEqual(r.choose({'r1':dict(n=1)},dict(r1=self.repair),x.rows,[dict(x.rows[0]),x.rows[1]],x.book,[],de.strict_quote),[])
 def test_no_weaker_gate(self):
  self.v['p1']['phrase']='다른 기한이었어요.'
  self.assertEqual(self.run_stage(),self.before)
  self.assertEqual(self.x.guide['relation_review']['cases'][0]['state'],'proof_mismatch')
 def test_target_not_known(self):
  self.assertEqual(r.todo(dict(self.x.initial,관계확인={1:['여러대상에같은제한']}),dict(scope={'2':'수정'}),[]),{})
 def test_linked_dispute_only(self):
  x=self.x
  i=dict(x.initial,관계확인={1:['자격제한']})
  record=dict(cases=[dict(finding='적용오류',target=1,source=2,quote='만 18세 이상',state='not_verified')])
  result=r.clarify(x.rows,x.rows,record,i,self.first)
  self.assertTrue(result[0]['scope_disputed'])
  self.assertIn('원문 1쪽',result[0]['source_note'])
  self.assertEqual(result[0]['text'],x.rows[0]['text'])
  self.assertEqual(x.rows,self.before)
  for params in (dict(source=1),dict(quote='연관이 없는 문서'),dict(state='applied'),dict(finding='일부보완')):
   rec=dict(cases=[dict(record['cases'][0],**params)])
   self.assertEqual(r.clarify(x.rows,x.rows,rec,i,self.first),x.rows)
  self.assertEqual(r.clarify(x.rows,x.rows,record,i,dict(scope={'1':'보류'})),x.rows)
