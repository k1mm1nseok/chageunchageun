from unittest import TestCase
import source_addresses as addr
from decision_guard import explicit_ban,polarity_errors

class Suffix(TestCase):
    labels={i:'서류를 지정된 곳에 낸다.' for i in range(1,6)}
    targets=[dict(n=1,line=dict(ids=[1,2])),dict(n=2,line=dict(ids=[3])),dict(n=3,line=dict(ids=[4,5])),dict(n=4,line=dict(ids=[5]))]
    def setUp(self):
        self.r=dict(edits=[dict(n=1,t='신청을 마치고 서류를 내세요. (1~2)'),dict(n=2,t='여기에서 서류를 내세요. (3)'),dict(n=4,t='여기서 서류를 받으세요. (8)')],corrections=[dict(n=3,line=dict(t='세 사람이 모여 서류를 내세요. (4, 5)',ids=[4,5]))])
    def test_batch(self):
        edited,a=addr.review(self.r,self.targets,self.labels)
        self.assertEqual(len(a),3)
        self.assertTrue(self.r['edits'][0]['t'].endswith(')'))
        self.assertTrue(edited['edits'][0]['t'].endswith('요.'))
        self.assertEqual(edited['corrections'][0]['line']['ids'],[4,5])
        self.assertTrue(edited['edits'][2]['t'].endswith('(8)'))
    def test_real_values(self):
        for text in ['접수 기간 (1~2)','중요한 수량 1 ∼ 2','수시 (1–2)명']:
            self.assertFalse(addr.review(self.r,self.targets,dict(self.labels)|{1:text})[1])
        self.r['corrections'][0]['line']['t']='자료가 매우 많아요. (4~5일)'
        self.assertFalse(addr.review(self.r,self.targets,self.labels)[1])
    def test_sparse_addresses(self):
        self.r['edits'][0]['t']='수업에 참여하세요. (1~3)'
        self.assertFalse(addr.review(self.r,self.targets,self.labels)[1])
class Limit(TestCase):
    def setUp(self):
        self.s='팀당 한 번 신청 가능, 중복 신청 불가. 중복 신청 시 선정 취소'
        self.t='한 팀은 한 번 신청할 수 있어요. 중복 신청하면 선정이 취소돼요.'
    def test_do_not_reduce_scope(self):
        self.assertTrue(polarity_errors(self.s,self.t))
        revised=explicit_ban(self.s,self.t)
        self.assertIn('중복 신청은 할 수 없어요.',revised)
        self.assertIn('취소돼요.',revised)
        self.assertEqual(revised,explicit_ban(self.s,revised))
        self.assertFalse(polarity_errors(self.s,revised))
    def test_unsafe_addition(self):
        for s in ['중복 신청 시 제외', '중복 신청 불가피. 중복 신청 시 취소',self.s+' 다만 다른 분야는 가능','중복 신청 불가, 다른 행사 중복 참여 시 등록 취소',self.s.replace('중복 신청 불가','신입생만 중복 신청 불가')]:
            self.assertEqual(explicit_ban(s,self.t),self.t)
        bad='중복 신청이 가능해요. 중복 신청하면 선정이 취소돼요.'
        self.assertEqual(explicit_ban(self.s,bad),bad)
