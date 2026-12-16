"""A coverage decision is never an authorization to bypass the source."""
import unittest,copy
from types import SimpleNamespace
import retained_actions as ra
from action_finish import packed

class Preserve(unittest.TestCase):
    def setUp(self):
        self.book=SimpleNamespace(labels={1:'입장 시 신분증을 반드시 제출해야 합니다.',2:'서비스 안내'})
        self.initial=dict(sources=self.book.labels,기존안내=[dict(ids=[2],t='서비스 안내')],제목='행사 참여 안내')
        self.claim='입장할 때 신분증을 반드시 제출하세요.'
        self.targets=[dict(n=2,line=dict(role='준비물',ids=[1],t=self.claim))]
        self.guide={}
        ra.store(self.guide,self.targets,self.book,dict(decisions={'2':'same'}))
    def propose(self):
        return ra.preserve(self.guide,self.initial,lambda q:({'text':q['t']},None))
    def test_control(self):
        c,l=self.propose()
        self.assertEqual(c['a2']['t'],self.claim)
        self.assertEqual(ra.merge(dict(changes=[]),c,l)['changes'],[])
        for label in ra.OPTIONS[1:]:
            self.assertEqual(ra.merge(dict(changes=[],coverage={'a2':label}),c,l)['changes'],[])
        draft=ra.merge(dict(changes=[],coverage={'a2':ra.OPTIONS[0]}),c,l)
        self.assertEqual(draft['changes'],[c['a2']])
        self.assertFalse(any(x['t']==self.claim for x in self.initial['기존안내']))
        self.assertEqual(ra.finish(l,[])['counts'],{'review_not_completed':1})
        self.assertEqual(ra.finish(l,[dict(id=1,state='proof_mismatch')])['counts'],{'proof_mismatch':1})
    def test_changed_text_or_source(self):
        self.guide['action_history'][0]['t']=self.claim.replace('반드시','가끔')
        self.assertFalse(self.propose()[0])
        self.guide['action_history'][0]['t']=self.claim
        self.book.labels[1]+=' 해당자에 한해'
        self.assertEqual(self.propose()[1][0]['state'],'address_changed')
    def test_exact_coverage(self):
        self.initial['기존안내'].append(dict(ids=[1],t=self.claim))
        self.assertEqual(self.propose()[1][0]['state'],'intact')
    def test_failed_local(self):
        c,l=ra.preserve(self.guide,self.initial,lambda p:(None,'source_check:age'))
        self.assertFalse(c);self.assertEqual(l[0]['reason'],'source_check:age')
    def test_unsafe_first_vote(self):
        ra.store(self.guide,self.targets,self.book,dict(decisions={'2':'unsure'},reconciliation={'2':dict(disposition='inaccurate')}))
        self.assertEqual(self.propose()[1][0]['state'],'source_disagreed')
    def test_no_overwrite(self):
        c,l=self.propose()
        task,form=ra.offer('original',dict(properties=dict(changes='known')),self.initial,c)
        self.assertEqual(form['properties']['changes'],'known')
        self.assertIn('coverage',form['required'])
        rev=ra.merge(dict(changes=[c['a2']],coverage={'a2':ra.OPTIONS[0]}),c,l)
        self.assertEqual(len(rev['changes']),1)
        ra.trim(c,self.initial,l,packed,limit=10)
        self.assertEqual(c,{});self.assertEqual(l[0]['state'],'source_budget')
    def test_timelines(self):
        refs=['09:10~10:20\n활동 목공예 교실','10:20-11:00\n활동 도자기 그림']
        text='9:10부터 10:20까지 목공예를 해요. 10:20부터 11:00까지 도자기 그림을 그려요.'
        self.assertTrue(ra.timed_steps(refs,text))
        for wrong in (text.replace('11:00','11:01'),text.replace('도자기','목공예'),text.replace('9:10','12:20'),text+' 13:00 끝나요.'):
            self.assertFalse(ra.timed_steps(refs,wrong))
        self.assertFalse(ra.timed_steps(['09:10부터 10:20까지 자료 배포'],text.split('.')[0]))
