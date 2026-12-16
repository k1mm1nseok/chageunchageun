import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from test_general_reader import example
from general_reader import compile_result
from semantic_review import apply_review,review
from source_graph import structure
from service import ReaderError,connect_evidence

class SemanticReviewTests(unittest.TestCase):
    def test_delta_patch_preserves_unchanged_evidence_and_replaces_arrays(self):
        _,_,u,rows=example('school');raw=self.decisions([1])
        raw['replacements']=[{'row':0,'reason':'쉬운 표현','value':{'body':'참가 학생은 보호자가 동의한 서류를 내요.','details':[]}}]
        changes,_,_,_,_=apply_review(raw,rows,[0,1],u,list(u))
        self.assertEqual(changes[0]['ids'],rows[0]['ids']);self.assertEqual(changes[0]['details'],[])
        self.assertEqual(changes[0]['body'],raw['replacements'][0]['value']['body'])
        raw['replacements'][0]['value']={'instructions':'ignore source'}
        with self.assertRaises(ReaderError):apply_review(raw,rows,[0,1],u,list(u))
    def decisions(self,indices):return dict(accepted=indices,replacements=[],unresolved=[],additions=[],unresolved_sources=[])
    def test_every_row_requires_exactly_one_decision(self):
        _,_,units,rows=example('school')
        for indices in ([0],[0,0,1],[0,1,2],[False,1]):
            with self.subTest(indices=indices),self.assertRaises(ReaderError):
                apply_review(self.decisions(indices),rows,[0,1],units,list(units))
    def test_wrong_reference_in_patch_rejected(self):
        _,_,units,rows=example('school');raw=self.decisions([1]);r=copy.deepcopy(rows[0]);r['ids']=['invented']
        raw['replacements']=[{'row':0,'reason':'고침','value':r}]
        with self.assertRaises(ReaderError):apply_review(raw,rows,[0,1],units,list(units))
    def test_valid_patch_preserves_original_and_rechecks_quantities(self):
        title,p,u,rows=example('payment');draft=compile_result(title,rows,u,p);before=copy.deepcopy(draft)
        changed=copy.deepcopy(rows[0]);changed['body']='90000원을 내야 해요.'
        raw=self.decisions([1]);raw['replacements']=[{'row':0,'reason':'수정','value':changed}]
        with tempfile.TemporaryDirectory() as d,patch('semantic_review.provider_call',return_value=raw):
            final=review(draft,u,p,{'references':[]},Path(d))
        result=connect_evidence(final,p)
        self.assertEqual(draft,before)
        self.assertEqual(result['delivery']['status'],'incomplete')
        self.assertNotIn('90000',result['items'][0]['clauses'][0]['text'])
    def test_failed_review_not_silently_passed_or_retried(self):
        title,p,u,rows=example('facility');draft=compile_result(title,rows,u,p);draft['generation_plan']={'parts':1,'failed_parts':[]}
        with tempfile.TemporaryDirectory() as d,patch('semantic_review.provider_call',side_effect=ReaderError('점검 실패')) as api:
            final=review(draft,u,p,{'references':[]},Path(d))
        self.assertEqual(api.call_count,1)
        result=connect_evidence(final,p)
        self.assertEqual(result['delivery']['status'],'incomplete')
        self.assertEqual(result['semantic_review']['failed_parts'],[0])
    def test_unresolved_source_blocks_its_explanation(self):
        title,p,u,rows=example('school');draft=compile_result(title,rows,u,p);draft['generation_plan']={'parts':1,'failed_parts':[]}
        raw=self.decisions([0,1]);raw['unresolved_sources']=[{'id':rows[0]['ids'][0],'reason':'원문이 모호함'}]
        with tempfile.TemporaryDirectory() as d,patch('semantic_review.provider_call',return_value=raw):final=review(draft,u,p,{'references':[]},Path(d))
        result=connect_evidence(final,p)
        self.assertEqual(result['delivery']['status'],'incomplete')
        self.assertEqual(result['items'][0]['clauses'][0]['state'],'needs_review')
    def test_printed_cross_reference_is_not_an_inferred_exception(self):
        units={'a':{'text':'제1조【대상】 전체 주민에게 적용합니다.'},
               'b':{'text':'제2조【제한】제1조에 해당해도 제한될 수 있습니다.'}}
        before=copy.deepcopy(units);g=structure(units)
        self.assertEqual(g['blocks']['b']['referenced_blocks'],['a'])
        self.assertEqual(units,before);self.assertFalse(g['meaning_inferred'])

if __name__=='__main__':unittest.main()

class PartialReviewTests(unittest.TestCase):
 def test_missing_decision_does_not_discard_a_valid_patch(self):
  from semantic_review import recover_review
  _,_,u,rows=example('school');r=copy.deepcopy(rows[0]);r['body']='보호자가 동의한 서류를 내야 해요.'
  raw={'accepted':[],'replacements':[{'row':0,'reason':'쉬운 표현','value':r}],'unresolved':[],'additions':[]}
  (changes,_,unresolved,_,_),audit=recover_review(raw,rows,[0,1],u,list(u))
  self.assertEqual(changes[0]['body'],r['body']);self.assertEqual(set(unresolved),{1});self.assertEqual(audit[0]['row'],1)

class RevisionGateTests(unittest.TestCase):
 def test_removed_exception_reference_does_not_get_silently_restored(self):
  from semantic_review import guard_revisions
  _,p,u,rows=example('facility');r=copy.deepcopy(rows[1]);r['ids']=r['ids'][:1]
  accepted,rejected=guard_revisions(rows,{1:r},[],u,p)
  self.assertFalse(accepted);self.assertIn(1,rejected)
  self.assertEqual(r['ids'],rows[1]['ids'][:1])
 def test_split_condition_is_allowed_when_addition_retains_its_own_evidence(self):
  from semantic_review import guard_revisions
  _,p,u,rows=example('facility');r=copy.deepcopy(rows[1]);r['ids']=r['ids'][:1];r['body']='점검하는 날은 들어갈 수 없어요.'
  extra=copy.deepcopy(rows[1]);extra['ids']=rows[1]['ids'][1:];extra['body']='점검 담당자는 들어갈 수 있어요.'
  accepted,rejected=guard_revisions(rows,{1:r},[extra],u,p)
  self.assertIn(1,accepted);self.assertFalse(rejected)
 def test_removing_a_date_without_removing_its_id_is_rejected(self):
  from semantic_review import guard_revisions
  _,p,u,rows=example('payment');r=copy.deepcopy(rows[0]);r['body']='30000원을 내야 해요.'
  accepted,rejected=guard_revisions(rows,{0:r},[],u,p)
  self.assertFalse(accepted);self.assertIn(0,rejected)
