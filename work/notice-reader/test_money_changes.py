from unittest import TestCase
import money_changes
import value_evidence
class Monthly(TestCase):
    rule='지원 대상은 70세 이상 주민\n※ 70세 미만은 월 3만원 지급\n지급액은 매월 5만원(기존 3만원)'
    case='70세 이상은 기존 매월 3만원에서 매월 5만원으로 올라요. 70세 미만은 매월 3만원을 받아요.'
    def test_owners_are_not_rates(self):
        self.assertEqual(money_changes.relation(self.rule,self.case),'proved')
        self.assertFalse(value_evidence.moved_price(self.rule,self.case))
        self.assertEqual(money_changes.relation(self.rule,'70세 이상은 매월 5만원, 70세 미만은 매월 3만원이에요.'),'proved')
    def test_owner_before_and_after(self):
        for w in ('70세 미만은 매월 5만원, 70세 이상은 매월 3만원이에요.',
                '70세 이상은 매월 5만원에서 매월 3만원으로 내려가요. 70세 미만은 매월 3만원을 받아요.',
                self.case.replace('올라요','내려가요'),
                self.case.replace('매월 5만원','매년 5만원')):
            with self.subTest(w=w):
                self.assertTrue(value_evidence.moved_price(self.rule,w))
    def test_not_general(self):
        self.assertTrue(value_evidence.moved_price('선물세트 4만원 과일 6만원','과일 4만원 선물세트 6만원'))
        self.assertIsNone(money_changes.relation('최대 10만원(당초 8만원)','8만원에서 10만원으로 올라요.'))
        self.assertIsNone(money_changes.relation(self.rule,'70세 이하라면 매월 5만원, 70세 초과면 매월 3만원이에요.'))
        self.assertIsNone(money_changes.relation('분기 5만원(소득 3만원)','금액은 5만원이에요.'))
    def test_count_amount_increase(self):
        for name in ('기존','이전','변경 전','당초','종전'):
            s=f'대관료 매월 4만원({name} 2만원)'
            self.assertEqual(money_changes.relation(s,'대관료가 매월 2만원에서 매월 4만원으로 올라요.'),'proved')
            self.assertTrue(value_evidence.moved_price(s,'대관료가 매월 4만원에서 매월 2만원으로 내려요.'))
