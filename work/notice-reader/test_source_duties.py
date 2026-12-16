import unittest,source_duties as sd,required_actions as req
from types import SimpleNamespace
class Precise(unittest.TestCase):
    def test_months(self):
        self.assertEqual(sd.windows('2025년 1월부터 6월까지 운영합니다.'),sd.windows('운영기간 2025. 1. ~ 6.'))
        self.assertTrue(sd.brief_month('수업기간 2025. 1. ~ 06.'))
        self.assertEqual(sd.windows('2023년 12월부터 2024년 2월까지'),{(2023,12,2024,2)})
        for v in ('3월~7월','2025년 13월부터 16월','2024. 4. 3. ~ 7. 4.', '2024. 2. ~ 3.4.', '2025년 2월부터 1월까지'):
            self.assertFalse(sd.windows(v))
        self.assertFalse(sd.brief_month('통계 2024년 운영기간 2024.1.~3.'))
        self.assertTrue(('months',2024,3,2024,8) in req.marks('교육 기간 2024년 3월부터 8월'))
    def test_row_roles(self):
        a='등록 서류 3개월 안에 찍은 사진 2장 및 서약서'
        r=dict(responsibility=dict(task='회원권 재발급',submit=a,check='담당자 확인사항 주민등록등본'))
        self.assertTrue(sd.material_missing(r,'사진 2장 및 서약서'))
        self.assertTrue(sd.material_missing(r,'3개월 안에 찍은 사진을 내요.'))
        self.assertFalse(sd.material_missing(r,'3개월 이내 사진 2장과 서약서를 가져가요.'))
    def test_restore_by_id(self):
        labels={1:'구분: 재산요건\n내용: 재산가액 3억원 이하',2:'기타 혜택 기준 3억 원 이하',3:'운영기간 2024. 10. ~ 12.'}
        units={k:dict(text=v) for k,v in labels.items()}
        keys=list(units)
        book=SimpleNamespace(labels=labels,index={k:[k]for k in labels},raw={k:dict(i=k)for k in labels},payload={})
        def expect(rows):return set(sd.prompts(book,keys,units,rows))
        self.assertEqual(expect([dict(t=labels[2],ids=[2])]),{'1','3'})
        self.assertEqual(expect([dict(t=labels[1],ids=[1]),dict(t='2024년 10월부터 12월까지 운영해요.',ids=[3])]),set())
        book.payload['lower_confidence']=[1]
        self.assertEqual(expect([]),{'3'})
