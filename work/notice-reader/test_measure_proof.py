import unittest
import measure_proof as mp,progressive as pg
from fact_checks import normalize
def check(s,t):
    u={'n':{'text':s,'source':'r','kind':'text','page':1}}
    return pg.verify(dict(ids=['n'],heading='안내',body=t),u,s)
class TestCorrespondence(unittest.TestCase):
    def test_birth(self):
        s='대상 1995~1998년생'
        self.assertFalse(check(s,'1995년생부터 1998년생까지 신청해요.'))
        self.assertFalse(check(s,'1995년부터 1998년까지 태어난 분이에요.'))
        for t in ('1998년생부터 1995년생까지','1995년 이전이나 1998년 이후에 태어난 사람','1995년부터 1998년까지 일한 사람','1996년생부터 1998년생까지','1998년생'):
            self.assertTrue(check(s,t),t)
        for text in ('1995~1998년 생산','1995~1998년 생활','1998~1996년생','번호 21999~2003년생'):
            self.assertEqual(mp.canonical(text),text)
    def test_cardinality(self):
        s='행사 참가 인원은 최소 4인에서 최대 7인까지'
        self.assertFalse(check(s,'참가 인원은 최소 4명, 최대 7명이에요.'))
        for t in ('참가 인원은 최소 7명, 최대 4명이에요.','참가 인원은 최소 4명, 최대 8명이에요.','참가 인원은 최대 7명이에요.'):
            self.assertTrue(check(s,t),t)
        for a in ('이용자는 최소 3인분에서 최대 4인분','이용자는 최소 3인에서 최대 5인실','제3조에 따른 5인','개인 3인','최소 3인 최대 4인','가족당 최대 4인용'):
            self.assertEqual(mp.canonical(a),a)
    def test_notation(self):
        s='계산 근거(24년 중위소득 기준)'
        t='2024년 중위소득을 기준으로 계산해요.'
        self.assertEqual(mp.direct(s,t),'24년 중위소득을 기준으로 계산해요.')
        for a in ('계산 근거(25년 중위소득 기준)','24년간 중위소득을 기준으로','경력 24년 중위소득 기준','24년 임금','2024년 중위소득과 24년 중위소득 기준'):
            self.assertEqual(mp.direct(a,t),t)
    def test_duration(self):
        s='조사 후 6개월 연장 가능. 전체 기간은 8개월 이내'
        b='조사 뒤 6개월 연장할 수 있어요. 전체 기간은 8개월을 넘지 않아요.'
        self.assertFalse(check(s,b))
        for a in ('전체 기간은 8개월을 넘지 않을 수 있어요.','기간은 8개월을 넘어요.','기간은 8개월 미만이에요.','기간은 9개월을 넘지 않아요.'):
            self.assertTrue(check(s,b.split('. ')[0]+'. '+a),a)
    def test_assignment(self):
        t='회원 한 명에게 발급되는 고유 번호예요.'
        s='회원 1인당 발급되는 고유번호'
        self.assertIn('1명당',mp.direct(s,t))
        for a in ['회원 중 1인에게 발급되는 고유번호','고객 1인당 발급되는 고유번호','회원 1인당 발급되는 고유번호 제외','회원 1명에게 고유번호 발급']:
            self.assertEqual(mp.direct(a,t),t)
