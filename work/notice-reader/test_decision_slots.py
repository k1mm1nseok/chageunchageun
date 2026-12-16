import unittest
from types import SimpleNamespace
import decision_slots as slots
import reading_map as rm
from service import obj
from guide_protocol import line
class Reconciliation(unittest.TestCase):
    def setUp(self):
        raw=['수업은 온라인으로 신청합니다.', '대신 신청하면 보호자의 동의서와 신분증을 가져오세요.', '결과는 오후에 게시합니다.']
        self.keys=['p1.1:u1','p1.2:u1','p1.3:u1']
        self.units={k:dict(source=k.split(':')[0],page=1,kind='text',text=q)for k,q in zip(self.keys,raw)}
        labels=dict(enumerate(raw,1))
        data={i:dict(i=i,q=q)for i,q in labels.items()}
        self.book=SimpleNamespace(raw=data,labels=labels,convert=lambda x:dict(role=x['role'],t=x['t'],support=[data[i] for i in x['ids']]))
        self.result=dict(lines=[dict(text='인터넷으로 수업을 신청해요.',role='신청 방법',proposal=1,spans=[dict(id=self.keys[0],quote=raw[0])])],counts={})
        self.proposed=dict(t=raw[1],role='준비물',ids=[2])
        self.checks=[dict(n=3,line=self.proposed)]
        self.review={'reconciliation':{'3':dict(disposition='same',into=[1])}}
    def ask(self):
        return slots.questions(self.result,self.checks,self.review,self.book)
    def supply(self,t=None,ids=[2]):
        item=dict(self.proposed,ids=ids)
        if t:item['t']=t
        answer={'대조결과':{'q1':{'add':item}}}
        slots.fulfill(self.result,self.ask(),answer,self.book,self.keys,self.units,rm)
    def test_recovered_after_revalidation(self):
        self.assertEqual(len(self.ask()),1)
        self.supply()
        self.assertEqual(self.result['decision_checks'][0]['status'],'added')
        self.assertEqual(self.result['lines'][1]['spans'][0]['id'],self.keys[1])
        self.assertEqual(self.ask(),[])
    def test_no_silent_routing(self):
        self.review['reconciliation']['3']['disposition']='inaccurate'
        self.assertEqual(self.ask(),[])
    def test_only_the_same_evidence(self):
        self.supply(ids=[1,3])
        self.assertEqual(1,len(self.result['lines']))
    def test_changed_amount(self):
        self.supply('대신 신청하면 보호자의 동의서와 신분증, 수수료 6,500원을 가져오세요.')
        self.assertEqual(1,len(self.result['lines']))
    def test_followup_repaired_independently(self):
        qs=self.ask()
        self.result['lines'].append(dict(text='대신 신청할 때 보호자 동의서와 신분증을 가져가세요.',spans=[],role='준비물'))
        slots.fulfill(self.result,qs,{'대조결과':{'q1':{'add':self.proposed}}},self.book,self.keys,self.units,rm)
        self.assertEqual(2,len(self.result['lines']))
    def test_slot_follows_original_and_no_draft(self):
        data={};schema=slots.request(data,obj({}),self.ask(),line(rm.ROLE),self.result)
        self.assertNotIn(self.proposed['t'],str(data))
        self.assertEqual(data['추가대조']['q1']['anchor'],[2])
        self.assertIn('대조결과',schema['required'])
    def test_wrong_respondent(self):
        self.supply('수업 결과는 오후에 게시합니다.')
        self.assertEqual(1,len(self.result['lines']))
    def test_negative_reply(self):
        for s in ['present','uncertain','secondary',{},None]:
            slots.fulfill(self.result,self.ask(),{'대조결과':{'q1':s}},self.book,self.keys,self.units,rm)
            self.assertEqual(1,len(self.result['lines']))
if __name__=='__main__':unittest.main()
