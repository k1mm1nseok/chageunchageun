import unittest
import outcome_force as f

class Force(unittest.TestCase):
    def test_mixed(self):
        a='납입금이 무효 처리가 되어 다시 납부해야 하며 처벌받을 수 있음.'
        b='납입금이 무효가 되어 다시 내야 할 수 있고 처벌을 받을 수 있어요.'
        self.assertEqual(f.restore(a,b),'납입금이 무효가 되어 다시 내야 하고 처벌을 받을 수 있어요.')
    def test_integrity(self):
        b='허위 정보로 신청하면 보조금을 돌려줘야 할 수 있어요.'
        a='허위 신청 시 보조금 환수'
        self.assertEqual(f.restore(a,b),'허위 정보로 신청하면 보조금을 돌려줘야 해요.')
        for ex in [a+' 가능',a+' 대상이 될 수 있음',a+' 검토',a+'할 수 있다',a+'하지 않음',a+' 여부 결정',a+' 예정',a+' 조치될 수 있음',a+'. 다른 경우 환수하지 않는다.',a.replace('허위','거주'),a.replace('환수','일부 환수 예정')]:
            self.assertEqual(f.restore(ex,b),b,ex)
    def test_planned(self):
        t='예산이 부족해 접수를 일찍 마감할 수 있어요.'
        self.assertEqual(f.restore('예산 부족으로 신청 접수 조기 마감.',t),t.replace('마감할 수 있어요','마감해요'))
        self.assertEqual(f.restore('예산 부족으로 신청 접수 조기 마감 예정',t),t)
        self.assertEqual(f.restore('여름 방학 접수 조기 마감',t),t)
    def test_amount(self):
        t='기업은 매월 31만원씩 내요.'
        self.assertEqual(f.restore('31만원씩 납입',t),'기업은 31만원씩 내요.')
        for a in ['매월 31만원씩','31만원씩 3개월','매달 31만원씩','131만원씩','월 31만원씩']:
            self.assertEqual(f.restore(a,t),t)
    def test_form(self):
        t='활동확인서와 수료증을 내세요.'
        self.assertEqual(f.restore('활동확인서(수료증) 제출',t),'활동확인서(수료증)을 내세요.')
        self.assertEqual(f.restore('활동확인서 및 수료증 제출',t),t)
        self.assertEqual(f.restore('활동확인서(수료증) 제출',t.replace('내세요','각각 내세요')),t.replace('내세요','각각 내세요'))
    def test_exclusion(self):
        t='기한을 지키지 않으면 지원이 취소될 수 있어요.'
        self.assertEqual(f.restore('기한 미준수 시 지원 대상에서 제외(취소) 통보',t),'기한을 지키지 않으면 지원이 취소돼요.')
        for decision in ['취소 가능','취소 통보 예정','참여 제한 안내','취소 여부 심의','대상에서 제외(취소) 통보할 수 있음']:
            self.assertEqual(f.restore('기한 미준수 시 지원 '+decision,t),t)
