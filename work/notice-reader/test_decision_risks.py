import unittest
import decision_risks as r
import reader_language as easy
from service import obj

class Relations(unittest.TestCase):
    def test_scope_signal(self):
        self.assertIn('선택한쪽에조건추가',r.inspect('선불로 결제한 경우 또는 이용료가 없는 경우 바로 입장','이용료가 없어도 먼저 결제하면 이용할 수 있어요.'))
        self.assertIn('한쪽을먼저지시',r.inspect('직접 방문하거나 우편으로 제출하세요.','직접 방문하세요. 창구에 내거나 우편으로 제출하세요.'))
        self.assertIn('예외의전제',r.inspect('정당한 사유 없이 2차례 불참한 경우 선정 제외','2번 안 오면 선정 대상에서 제외돼요.'))
        self.assertIn('행위자수와결과',r.inspect('한 가구에서 둘이 접수하면 한 명이라도 당첨 시 전원 무효','한 가구에서 중복 당첨되면 신청이 무효예요.'))
        self.assertIn('확정과가능',r.inspect('예산 소진 시 접수 즉시 마감','예산이 다 떨어지면 접수가 끝날 수 있어요.'))
    def test_citation_is_not_a_list(self):
        s='관련법 제4조에 따른 급여 중 하나를 받는 가구에 지원합니다.'
        self.assertEqual(r.integrity(s,'','아동비, 돌봄비, 교육비 중 하나를 받아야 해요.'),'invented_categories')
        self.assertIsNone(r.integrity(s+' 아동비, 돌봄비, 교육비 등','','아동비, 돌봄비, 교육비 중 하나를 받아야 해요.'))
        self.assertIsNone(r.integrity(s,'','법에서 정한 급여 중 하나를 받는 가구가 지원받아요.'))
    def test_binding(self):
        s='기관에서 승인 전 상태(검토 중)에 한해 취소할 수 있습니다.'
        old='기관에서 신청한 경우에만 취소할 수 있어요.'
        self.assertTrue(r.agency_switch(s,old))
        self.assertTrue(r.corrected_binding(s,old,'기관에서 승인하기 전에만 취소할 수 있어요.'))
        self.assertFalse(r.corrected_binding(s,old,'기관에서 승인하기 전에도 취소할 수 있어요.'))
        self.assertFalse(r.agency_switch(s+' 기관에서 신청한 경우에 적용',old))
    def test_limits(self):
        s='신청일부터 3일\n이내에 취소 가능.\u2029다른 업종은 신청일부터 3일 이내에만 변경.'
        t='신청일부터 3일 이내에 취소할 수 있어요. 다른 업종은 변경할 수 있어요.'
        n='신청일부터 3일 이내에 취소할 수 있어요. 다른 업종은 신청일부터 3일 이내에만 바꿀 수 있어요.'
        self.assertTrue(r.separate_limit(s,t,n))
        self.assertFalse(r.separate_limit(s.split('\u2029')[0],t,n))
        self.assertFalse(r.separate_limit(s,t,n.replace('3일 이내에만','3일 이후에만')))
    def test_keep_unrelated_named_form(self):
        self.assertEqual(list(easy.formal_names('받을 물건이 없어도 이 요청 신청서를 내세요.')),['이 요청 신청서'])
        self.assertFalse(easy.keeps_names('기존 계좌 변경 신청서를 내세요.','신청서를 내세요.'))
    def test_partial_review_cannot_remove_claim(self):
        init={'관계확인':{3:['처리시점']}}
        self.assertFalse(r.review_plan(dict(scope={}),init,[(1,{'target':3},None)],[]))
        self.assertFalse(r.review_plan(dict(scope={'3':'보류'}),init,[(1,{'target':3},None)],[]))
        self.assertIn('scope',r.prepare('t',obj({}),init)[1]['required'])
