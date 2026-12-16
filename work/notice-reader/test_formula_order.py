import unittest,formula_order as fo
class Formula(unittest.TestCase):
    def test_subtract(self):
        for src,wrong,expected in [
           ('환급액 = 납부액 - 사용료','사용료에서 납부액을 뺀 금액을 돌려드려요.','납부액에서 사용료를 뺀 금액을 돌려드려요.'),
           ('남은 일수 = 근무일수 – 결근일수','결근일수에서 근무일수를 빼요.','근무일수에서 결근일수를 빼요.'),
           ('수령액은 지급총액−세금','지방세를 세금으로 보고, 여기서 지급총액을 뺀 차액을 받아요.','지방세를 세금으로 보고, 지급총액에서 세금을 뺀 차액을 받아요.'),
           ('세액 = 산출세액 － 감면세액','산출세액을 감면세액에서 뺀 금액이에요.','산출세액에서 감면세액을 뺀 금액이에요.'),
        ]:
            with self.subTest(src=src):
                self.assertTrue(fo.issues(src,wrong))
                self.assertEqual(fo.restore(src,wrong),expected)
                self.assertFalse(fo.issues(src,expected))
                self.assertEqual(fo.restore(src,expected),expected)
    def test_no_expansion(self):
        s='납입금 - 이용료'
        wrong='이용료에서 납입금을 빼요.'
        for source in ['잔금 (납입금 - 이용료) × 0.2','납입금 - 이용료 + 부담액','2024년 - 2026년',s+'\n보증금 - 세금','생활비 - 신청자격',s+' 아님']:
            self.assertEqual(fo.restore(source,wrong),wrong)
        for text in ['이용료에서 납입금을 빼지 않아요.', '가상 예시로 '+wrong, '“'+wrong+'”라고 적어요.', '이용료에서 납입금을 뺀 금액이 아니에요.', '이용료에서 보증금을 빼요.','이용료에서 납입금을 빼고 사용료를 더해요.']:
            self.assertEqual(fo.restore(s,text),text)
    def test_no_unverified_amount(self):
        self.assertFalse(fo.issues('잔여액=환급금-가산금','가산금에서 환급금을 빼지 않아요.'))
        self.assertTrue(fo.issues('수익=매출액-필요경비','필요경비 - 매출액'))
        self.assertFalse(fo.issues('수익=매출액-필요경비','매출액에서 경비를 뺀 금액이에요.'))

import address_pair as ap
class Addresses(unittest.TestCase):
    def grid(self,a,b):
        return [dict(table_cells=dict(columns=['이전 주소','바꿀 위치'],cells=[a,b]))]
    def test_mixed_place(self):
        for a,b in [('솔빛면 구름리\n169-2','솔빛면 호수리\n514-3'),('하얀구 해안길 201','하얀구 바닷길 235')]:
            import re
            (n,x,i),(m,y,j)=a.split(),b.split()
            bad=f'{n} {y} {i}에서 {y} {j}로 옮겨요.'
            right=bad.replace(y,x,1)
            g=self.grid(a,b)
            self.assertEqual(ap.restore(g,bad,a+' '+b),right)
            self.assertTrue(ap.check(g,bad))
            self.assertFalse(ap.check(g,right))
            self.assertEqual(ap.restore(g,right),right)
            self.assertEqual(ap.restore(g,bad,b),bad)
            self.assertEqual(ap.restore(g+ self.grid(a,a.replace(x,y)),bad),bad)
            self.assertEqual(ap.restore(self.grid(a,b.replace(m,'마음읍')),bad),bad)
            self.assertEqual(ap.restore(g,'예시 '+bad),'예시 '+bad)
            g[0]['ocr']=True
            self.assertEqual(ap.restore(g,bad),bad)
    def test_numbers(self):
        g=self.grid('모래면 물결리 169-2','모래면 하늘리 514')
        for text in ['하늘리 169-21', '물결리 514호', '하늘리 169-2번 버스', '물결리 514.7㎡', '물결리 514-3','물결리 514명이에요.']:
            self.assertEqual(ap.restore(g,text),text)
