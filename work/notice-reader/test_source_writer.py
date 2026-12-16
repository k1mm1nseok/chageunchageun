import copy,json,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
from source_writer import batches,generate,merge_parts,write_part,source_units
from service import ReaderError,connect_evidence

class SourceWriterTests(unittest.TestCase):
    def fact(self,text='전북에 있는 등록 기관에서 사용해요.',scope='모두',sources=None):
        return dict(topic='where',scope=scope,text=text,sources=sources or ['p1.1'],uncertain=False)
    def test_partition_once_and_all_workers_receive_full_source(self):
        p={f'p{i}.1':{'page':i,'text':'가'*1300} for i in range(1,9)}
        jobs=batches(p);self.assertEqual(sum(jobs,[]),list(p));self.assertEqual(len(jobs),4)
        barrier=threading.Barrier(4);calls=[]
        def writer(source,ids,rag,folder):
            calls.append((copy.deepcopy(source),ids));barrier.wait(timeout=3)
            return {'facts':[self.fact(sources=ids)],'non_content':[],'repeated':[]}
        with tempfile.TemporaryDirectory() as tmp,patch('source_writer.write_part',side_effect=writer):
            result=generate(p,Path(tmp),{})
        self.assertEqual(len(calls),4);self.assertTrue(all(s==p for s,_ in calls))
        self.assertEqual(set(result['items'][0]['clauses'][0]['sources']),set(p))
    def test_different_scope_or_exception_not_deduplicated(self):
        p={'p1.1':{'text':'원문','page':1}}
        f=self.fact();g=self.fact(scope='노인 이용권');h=self.fact('원격 기관은 다른 시도에 있어도 사용할 수 있어요.',scope='AI 이용권')
        r=merge_parts([{'facts':[f,f,g,h],'non_content':[],'repeated':[]}],p)
        self.assertEqual(sum(len(i['clauses']) for i in r['items']),3)
        self.assertEqual({i['scope'] for i in r['items']},{'모두','노인 이용권','AI 이용권'})
    def test_unexplained_duplicate_cycle_cannot_pass_coverage(self):
        p={k:{'text':'신청 조건','page':1} for k in ['p1.1','p1.2']}
        r=merge_parts([{'facts':[],'non_content':[],'repeated':[{'source':'p1.1','covered_by':['p1.2']},{'source':'p1.2','covered_by':['p1.1']}]}],p)
        self.assertTrue(all(x['disposition']=='uncertain' for x in r['source_review']))
    def test_failed_worker_never_returns_success(self):
        p={str(i):{'page':1,'text':'가'*1000} for i in range(9)}
        with tempfile.TemporaryDirectory() as tmp,patch('source_writer.write_part',side_effect=ReaderError('failure')) as writer:
            with self.assertRaises(ReaderError):generate(p,Path(tmp),{})
            self.assertEqual(writer.call_count,3)
    def test_provider_schema_requires_every_source_unit(self):
        p={'p1.1':{'page':1,'text':'원문'},'p2.1':{'page':2,'text':'다른 원문'}}
        def provider(payload,folder):
            s=payload['text']['format']['schema'];self.assertEqual(s['required'],['p1.1u1'])
            f=self.fact();return {'p1.1u1':{'t':f['topic'],'s':f['scope'],'v':[f['text']],'r':f['sources'],'q':False,'c':''}}
        with tempfile.TemporaryDirectory() as tmp,patch('source_writer.provider_call',side_effect=provider):write_part(p,['p1.1'],{},Path(tmp))
    def test_inline_card_exclusion_becomes_required_unit(self):
        p={'p1.1':{'page':1,'text':'사용카드: 초록카드\n* 이 카드를 사용합니다. ※ 기존 파랑카드 사용 불가'}}
        u=source_units(p)
        self.assertTrue(any(x['text']=='※ 기존 파랑카드 사용 불가' for x in u.values()))
    def test_required_unit_cannot_hide_behind_cited_parent(self):
        p={'p1.1':{'page':1,'text':'○ 등록 카드 사용\n※ 기존 파랑카드 사용 불가'}}
        part={'facts':[self.fact('등록 카드를 써요.')],'non_content':[],'repeated':[],
              'unit_links':{'p1.1u1':['f0'],'p1.1u2':[]}}
        r=merge_parts([part],p)
        self.assertEqual(r['unit_issues'][0]['code'],'unexplained_unit')
    def test_unit_references_propagate_exact_parent_evidence(self):
        p={'p1.1':{'page':1,'text':'○ 신청은 7월 1일까지'},'p2.1':{'page':2,'text':'○ 신청은 7월 1일까지'}}
        parts=[{'facts':[self.fact('신청은 7월 1일까지예요.')],'non_content':[],'repeated':[], 'unit_links':{'p1.1u1':['f0']}},
               {'facts':[],'non_content':[],'repeated':[], 'unit_links':{'p2.1u1':['p1.1u1']}}]
        r=merge_parts(parts,p)
        self.assertEqual(set(r['items'][0]['clauses'][0]['sources']),set(p))
        self.assertEqual(len(r['items'][0]['clauses']),1)
    def test_model_cannot_claim_circular_unit_coverage(self):
        p={'p1.1':{'page':1,'text':'○ 원문'},'p2.1':{'page':2,'text':'○ 원문'}}
        part={'facts':[],'non_content':[],'repeated':[], 'unit_links':{'p1.1u1':['p2.1u1'],'p2.1u1':['p1.1u1']}}
        with self.assertRaises(ReaderError):merge_parts([part],p)

if __name__=='__main__':unittest.main()
