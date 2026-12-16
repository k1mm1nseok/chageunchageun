import unittest
import outcome_pairs as m,decision_risks as risks

class Compare(unittest.TestCase):
    src='심의 결과에 따라 지원이 중단될 수 있습니다.\n처리 의무를 지키지 않을 경우 지원이 중단되거나 지원금을 반환해야 할 수 있습니다.'
    old='책을 받아 가세요. 심의 결과나 처리 의무를 지키지 않은 경우 지원이 중단될 수 있고, 지원금을 돌려줘야 할 수도 있어요.'
    split='심의 결과에 따라 지원이 중단될 수 있어요. 처리 의무를 지키지 않으면 지원이 중단되거나 지원금을 돌려줘야 할 수 있어요.'
    def test_different(self):
        self.assertTrue(m.association(self.src,self.old))
        self.assertIsNone(m.association(self.src,self.split))
        self.assertTrue(m.restored(self.src,self.old,self.split))
        self.assertEqual(m.safe_alternative(self.src,self.old,self.split),'책을 받아 가세요. '+self.split)
        self.assertTrue(risks.corrected_binding(self.src,self.old,self.split))
        self.assertEqual('outcomes_merged',risks.integrity(self.src,self.split,self.old))
    def test_no_silent_discard(self):
        self.assertIsNone(m.safe_alternative(self.src,self.old,self.split.split('.')[0]))
        self.assertFalse(m.restored(self.src,self.old,'심의 결과에 따라 지원이 중단될 수 있어요. 다른 이유로 돌려줘야 해요.'))
        self.assertFalse(m.restored(self.src,self.old,'처리 의무를 지키지 않으면 지원이 중단될 수 있어요. 심의 결과에 따라 중단되거나 돈을 돌려줘야 해요.'))
    def test_same_rule(self):
        self.assertIsNone(m.association(self.src.replace('될 수 있습니다.','되거나 지원금을 반환해야 할 수 있습니다.'),self.old))
        self.assertIsNone(m.association(self.src,'지원이 중단되거나 돈을 돌려줘야 할 수 있어요.'))
        self.assertIsNone(m.association('서류를 받는 날이에요.',self.old))
    def test_different_domain(self):
        src='공정 평가에 따라 예약이 취소될 수 있음. 입장 질서를 위반 시 예약이 취소되거나 이용이 제한됨.'
        self.assertTrue(m.association(src,'공정 평가 또는 입장 질서를 위반하면 예약이 취소되거나 이용이 제한돼요.'))
        self.assertEqual([[1,2]],m.hints(dict(enumerate(src.split('. '),1))))
    def test_veto(self):
        choice={4:{'target':4}}
        for val in ('맞음','보류',''):
            self.assertEqual([],m.append(dict(changes=[],scope={'4':val}),{},choice)['changes'])
        c=dict(changes=[],scope={'4':'수정'})
        self.assertEqual([{'target':4}],m.append(c,{},choice)['changes'])
        self.assertEqual([],c['changes'])
        self.assertEqual(1,len(m.append(m.append(c,{},choice),{},choice)['changes']))
