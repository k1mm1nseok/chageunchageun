import copy,json,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
from service import generate_document,ReaderError
from test_reader import draft
from fact_checks import omitted_cautions

class IntegratedTests(unittest.TestCase):
    def test_parallel_writers_all_receive_full_source(self):
        passages={f'p{i}.1':{'page':i,'text':'공고 조건 '+('내용 '*200)} for i in range(1,21)}
        barrier=threading.Barrier(3);seen=[]
        def writer(p,folder,rag,groups=None):
            seen.append((copy.deepcopy(p),groups));barrier.wait(timeout=3)
            d=draft();d['items']=[i for i in d['items'] if i['group'] in groups]
            for filename in ('request.json','provider.json','usage.json'):(folder/filename).write_text('{}')
            return d
        with tempfile.TemporaryDirectory() as tmp,patch('service.request_luna',side_effect=writer) as mocked:
            result=generate_document(passages,Path(tmp),{'references':[]})
            self.assertEqual(mocked.call_count,3)
            self.assertEqual(len(result['items']),2)
            self.assertTrue(all(p==passages for p,_ in seen))
            self.assertEqual(len(json.loads((Path(tmp)/'provider.json').read_text())['parts']),3)
    def test_failed_branch_never_publishes_partial_success(self):
        passages={str(i):{'text':'내용'*500,'page':1} for i in range(20)}
        def writer(p,folder,rag,groups=None):
            if '지원 내용' in groups:raise ReaderError('test failure')
            d=draft();d['items']=[i for i in d['items'] if i['group'] in groups];return d
        with tempfile.TemporaryDirectory() as tmp,patch('service.request_luna',side_effect=writer) as mocked:
            with self.assertRaises(ReaderError):generate_document(passages,Path(tmp),{})
            self.assertEqual(mocked.call_count,3)
            self.assertTrue((Path(tmp)/'parts/use/failure.json').exists())
    def test_location_restriction_not_satisfied_by_organization_name(self):
        p={'p1.1':{'page':1,'text':'○ 사용기관 전북 내 등록 사용기관\n :'}}
        clause=lambda text:[{'text':text,'sources':['p1.1'],'state':'generated'}]
        self.assertTrue(omitted_cautions(p,clause('전북평생교육원의 홈페이지에서 기관을 확인해요.')))
        self.assertTrue(omitted_cautions(p,clause('전북 안의 기관을 이용하도록 권장해요.')))
        self.assertFalse(omitted_cautions(p,clause('전북 안에 있는 등록된 기관에서 사용해야 해요.')))
    def test_other_region_and_no_region_assumption(self):
        p={'p1.1':{'page':1,'text':'사용처: 부산 관내 등록 기관'}}
        self.assertTrue(omitted_cautions(p,[]))
        p['p1.1']['text']='사용처: 등록된 기관'
        self.assertEqual(omitted_cautions(p,[]),[])

if __name__=='__main__':unittest.main()

class CompletenessTests(unittest.TestCase):
    def test_patch_preserves_unedited_data_and_source_checks(self):
        from completeness import apply_edits
        from service import connect_evidence
        from test_reader import PASSAGES
        d=draft();before=copy.deepcopy(d)
        fixed=copy.deepcopy(d['items'][1]['clauses'][0]);fixed['text']='65세 이상이어야 해요.'
        r=apply_edits(d,{'replacements':[{'item':1,'clause':0,'value':fixed}],'additions':[],'source_review':[]},PASSAGES)
        self.assertEqual(d,before);self.assertEqual(r['items'][0],d['items'][0])
        self.assertEqual(connect_evidence(r,PASSAGES)['items'][1]['clauses'][0]['state'],'generated')
        fixed['text']='19세 이상이어야 해요.'
        r=apply_edits(d,{'replacements':[{'item':1,'clause':0,'value':fixed}],'additions':[],'source_review':[]},PASSAGES)
        self.assertEqual(connect_evidence(r,PASSAGES)['items'][1]['clauses'][0]['state'],'needs_review')
    def test_patch_indices_cannot_silently_target_other_clauses(self):
        from completeness import apply_edits
        from test_reader import PASSAGES
        d=draft()
        for index in (-1,99):
            with self.assertRaises(ReaderError):apply_edits(d,{'replacements':[{'item':index,'clause':0,'value':{}}],'additions':[],'source_review':[]},PASSAGES)

class TypedRegressionTests(unittest.TestCase):
    def test_pdf_money_value_after_label_requires_single_unambiguous_field(self):
        from fact_checks import quantities
        source='○ 이용권 한도액 만원 을 초과한 비용은 본인 부담\n (35 )'
        self.assertIn(('35','만원'),quantities(source))
        self.assertNotIn(('35','만원'),quantities('한도액 만원 및 다른 금액 원\n (35 )'))
        self.assertNotIn(('35','만원'),quantities('한도액 만원 20명\n (35 )'))
    def test_use_period_synonym_does_not_remove_other_missing_cautions(self):
        p={'p1.1':{'text':'사용기간은 변경될 수 있음','page':1}}
        c=[{'text':'이용 기간은 바뀔 수 있어요.','sources':['p1.1']}]
        self.assertEqual(omitted_cautions(p,c),[])
        self.assertTrue(omitted_cautions(p,[{'text':'신청 기간은 바뀔 수 있어요.','sources':['p1.1']}]))
    def test_duplicate_removal_cannot_remove_its_own_replacement(self):
        from completeness import apply_edits
        from test_reader import PASSAGES
        d=draft()
        with self.assertRaises(ReaderError):apply_edits(d,{'replacements':[],'additions':[],'source_review':[],'removals':[{'item':0,'clause':0,'preserved_at':[{'item':0,'clause':0}]}]},PASSAGES)
