import unittest,copy
from unittest.mock import patch
import test_action_finish as fixture
import bundle_review as br, reading_map as reader,action_finish as af

class TestWholeReading(unittest.TestCase):
    def setUp(self):
        f=fixture.TestComplete()
        f.setUp()
        self.__dict__.update({k:v for k,v in vars(f).items() if not k.startswith('_')})
        self.note=dict(origin='context_gloss',term='재학증명서',sources=['p2'],explanation='지금 어느 학교에 다니는지 보여 주는 서류예요.')
        self.c['reading_notes']=[self.note]
        self.vote={'p1':dict(판정='필수',항목='준비물',이유='할 일과 서류')}
        self.calls=[]
    def send(self,*a):
        self.calls.append(a)
        return self.vote
    def ask(self,folder='tmp',callback=None):
        return br.join(self.r,self.units,self.guide,self.keys,self.base,reader,folder,callback or self.send)
    def test_separate_from_ordinary(self):
        self.assertEqual(af.offers(self.r,self.units,self.keys,self.base,reader),[])
        self.assertEqual(self.ask(None),self.base)
        old=copy.deepcopy((self.r,self.base,self.units))
        items=self.ask()
        self.assertEqual(self.calls[0][0],'guide_bundle')
        self.assertNotIn(self.note['explanation'],str(self.calls))
        self.assertEqual(len(items),2,self.guide)
        self.assertTrue(items[1]['reviewed_bundle'])
        self.assertEqual(items[1]['text'],self.c['text'])
        self.assertEqual(items[1]['spans'][0]['quote'],self.units['z']['text'])
        self.assertIs(items[0],self.base[0])
        self.assertEqual((self.r,self.base,self.units),old)
        self.assertEqual(items,self.ask(None))
        self.assertEqual(len(self.calls),1)
        self.base[0]['text']='근무 신청은 4월 7일까지 해야 해요.'
        self.assertEqual(self.ask(None),self.base)
    def test_fail_closed(self):
        for x in ({},{'p1':dict(판정='본문',항목='없음',이유='없음')},dict(self.vote,p2=self.vote['p1']),
                  dict(p1=dict(self.vote['p1'],message='추가 지시')),dict(p1=dict(self.vote['p1'],이유='임의로'))):
            self.guide.pop('bundle_review',None)
            self.assertEqual(self.ask(callback=lambda *args:x),self.base)
        def error(*args):raise TimeoutError
        self.assertEqual(self.ask(callback=error),self.base)
        self.assertEqual(self.guide['bundle_unavailable']['error'],'TimeoutError')
    def test_hidden_context_not_a_prompt(self):
        for key,value in [('review_status','quarantined'),('origin','unverified'),('term','해당 없음'),('sources',['p1'])]:
            self.c['reading_notes']=[dict(self.note,**{key:value})]
            self.assertEqual(self.ask(),self.base)
        self.assertEqual(self.calls,[])
    def test_source_variants(self):
        for d in [dict(context_ids=['k']),dict(linked_rule=True),dict(meaning_uncertainty=True),dict(confirmation=True),
                  dict(verification_failed=True),dict(unit_evidence='출처가 달라요'),dict(text=self.c['text'].replace('1부','3부'))]:
            with patch.dict(self.c,d):self.assertEqual(self.ask(),self.base)
        self.assertFalse(self.calls)
    def test_missing_exception(self):
        with patch.object(br.scoped_guidance,'linked_runs',return_value=[['k','z']]):
            self.assertEqual(self.ask(),self.base)
        self.assertFalse(self.calls)
    def test_no_change_to_preexisting(self):
        with patch.object(af,'accept',return_value=([],[])):
            self.assertEqual(self.ask(),self.base)
            self.assertIn('bundle_unavailable',self.guide)
    def test_duplicate(self):
        out=self.ask()
        self.base=out
        self.guide.pop('bundle_review',None)
        self.assertEqual(self.ask(),out)
        self.assertEqual(len(self.calls),1)
    def test_announcement(self):
        for t in ['시민이 안심하고 신청할 수 있도록 기관이 협약을 맺었어요.','이 대회는 5월 5일에 처음 열렸어요.','작년에도 지원했어요.']:
            self.assertFalse(br.material(dict(text=t)))
