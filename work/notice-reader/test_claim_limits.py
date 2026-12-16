import unittest
import claim_limits as c,outcome_force as f

class Limit(unittest.TestCase):
    def test_only_interest(self):
        for name in ['할부금','임대료','상환금','월 이용료']:
            for cost in ['가 없어요.','를 내지 않아요.','는 0원이에요.']:
                text='만 45세 이상이면 '+name+cost
                source=name+'의 경우 만 45세 이상은 무이자'
                fixed=f.restore(source,text)
                self.assertEqual(fixed,'만 45세 이상이면 '+name+'에 이자가 붙지 않아요.')
                self.assertEqual(f.restore(source,fixed),fixed)
                self.assertTrue(c.hints(source,text))
    def test_do_not_patch_other_targets(self):
        text='30세 미만이면 할부금은 0원이에요.'
        for s in ['상환금은 30세 미만은 무이자','할부금은 30세 미만은 무이자 할부 가능',
                  '할부금의 경우 만 30세 미만은 무이자','할부금의 경우 30세 이상은 무이자',
                  '할부금의 경우 30세 미만은 무이자가 아님','할부금의 경우 30세 미만은 무이자 적용 여부 심사',
                  '할부금의 경우 30세 미만은 무이자, 일부 전액면제','할부금은 30세 미만은 채무이자 면제',
                  '납부할 의무이자 시민의 권리','할부금은 30세 미만은 무이자 또는 할부금 면제']:
            self.assertEqual(c.fees(s,text),text,s)
    def test_advice_is_local(self):
        s='흡연 금지, 폭염 시 야외활동 자제 및 취사 금지'
        text='담배를 피우지 마세요. 더울 때는 야외에서 활동하지 마세요. 불을 피우지 마세요.'
        correct=text.replace('활동하지 마세요','활동하지 않는 게 좋아요')
        self.assertEqual(f.restore(s,text),correct)
        self.assertEqual(f.restore(s,correct),correct)
        self.assertTrue(c.hints(s,text))
        self.assertEqual(c.advisory('혼잡할 때는 방문 자제','직접 방문하지 마세요.'),'직접 방문하지 않는 게 좋아요.')
    def test_no_softening_of_bans(self):
        for s in ['외출 자제. 야간 외출 금지','외출 금지','응급실 방문 자제','외출자 제외','외출 자제하지 마세요']:
            self.assertEqual(c.advisory(s,'외출하지 마세요.'),'외출하지 마세요.')
        for msg in ['절대 외출하지 마세요.','외출하는 게 좋아요.','외출하지 마세요. 외출하지 마세요.']:
            self.assertEqual(c.advisory('외출 자제',msg),msg)
