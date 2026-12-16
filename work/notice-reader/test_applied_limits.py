from unittest import TestCase
from applied_limits import repair,advice
import decision_scope

class CountAndSubject(TestCase):
    payer='고운시에서는 안전 교육을 지원합니다.\n신청대상 : 취업을 준비하는 청년\n※ 제외 대상 : 고용 중인 청년'
    t='고운시에 사는 취업을 준비하는 청년은 대상이에요. 이미 일하는 청년은 제외돼요.'
    value='교육을 신청한 청년에게 최초 1회에 한해 1인당 8만원의 지원금을 지급합니다.'
    u='교육을 신청한 청년이 대상이에요. 처음 교육을 신청하는 경우에 한해 1인당 8만원을 지급해요.'
    def test_named_holder(self):
        x='신청자 본인 이외에 다른 사람이 사용할 경우 신청자는 지원을 받을 수 없습니다.'
        s='신청자가 아닌 사람이 사용하면 신청자는 지원을 받을 수 없어요.'
        self.assertTrue(repair(x,s).startswith('신청자 본인이 아닌 다른 사람'))
        self.assertEqual(repair(x+' 가족 대리 허용',s),s)
        self.assertEqual(repair('신청자가 아닌 사람이 사용하는 경우',s),s)
    def test_home(self):
        text=repair(self.payer,self.t)
        self.assertEqual(text,self.t.split('사는 ')[1])
        self.assertTrue(advice(self.payer,self.t))
        self.assertEqual(advice(self.payer,text),[])
        self.assertTrue(decision_scope.errors(self.payer,self.t))
    def test_other_heads(self):
        for evidence in ['고운시민','신청일 당시 고운시에 주민등록','주소지','거주지','주민','전입']:
            self.assertEqual(self.t,repair(self.payer+evidence,self.t))
            self.assertEqual([],advice(self.payer+evidence,self.t))
    def test_ask(self):
        src=self.payer.replace('취업을 준비하는 청년','취업 준비생')
        self.assertEqual(repair(src,self.t),self.t)
        self.assertTrue(advice(src,self.t))
    def test_no_wholesale_delete(self):
        for t in (self.t.replace('사는','계속 사는'),self.t.replace('사는','실제로 사는'),
                  self.t.replace('사는','일하는'),self.t.replace('고운시','다른시')):
            self.assertEqual(t,repair(self.payer,t))
    def test_award(self):
        self.assertTrue(advice(self.value,self.u))
        y=repair(self.value,self.u)
        self.assertEqual(y,'교육을 신청한 청년이 대상이에요. 한 사람에게 한 번만 8만원을 지급해요.')
        self.assertEqual(advice(self.value,y),[])
        self.assertEqual(repair(self.value,y),y)
    def test_keeps_first_transaction(self):
        for s in ['최초로 신청한 사람', '생애 첫 이용', '처음으로 등록한 사람']:
            self.assertEqual(repair(s+self.value,self.u),self.u)
            self.assertEqual(advice(s+self.value,self.u),[])
        self.assertEqual(repair('1회에 한해 추가 신청하면 8만원을 지급합니다.',self.u),self.u)
    def test_ambiguous_counts(self):
        for z in (self.u.split('. ')[1],self.u.replace('교육을 신청한','교육을 듣는'),self.u.replace('지급','감액')):
            self.assertEqual(repair(self.value,z),z)
            self.assertTrue(advice(self.value,z))
