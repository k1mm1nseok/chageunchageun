import unittest
from compared_group import attach
class PairedCriteria(unittest.TestCase):
    def test_bound(self):
        t='신청하려면 만 28세 이하여야 해요.'
        src='접수 대상\n1. 대학생, 취업준비생, 청년으로서 만 28세 이하'
        proof=src.replace('취업준비생','구직자')
        self.assertIn('대학생, 구직자, 청년',attach(proof,t,[{}]))
        self.assertEqual(t,attach(proof,t,[{'ocr':True}]))
        self.assertEqual(t,attach(proof.replace('이하','미만'),t,[{}]))
        self.assertEqual(t,attach(proof+' 제외',t,[{}]))
        self.assertEqual(t,attach(proof.replace('접수 대상','제외 대상'),t,[{}]))
        self.assertEqual(t,attach(proof.replace('청년으로서','청년 이외의 사람으로서'),t,[{}]))
        self.assertEqual(t,attach(proof.replace('구직자','영화관'),t,[{}]))
    def test_only_one(self):
        s='지원 대상\n등록장애인, 한부모가구로 기준 중위소득 90% 미만'
        t='신청하려면 기준 중위소득 90% 미만이어야 해요.'
        out=attach(s,t,[{}])
        self.assertIn('한부모가구예요.',out)
        self.assertEqual(out,attach(s,out,[{}]))
        for source in [s+'\n'+s.replace('등록장애인','사업자'),s.replace('대상','대상 예시'),s.replace('미만','이하')]:
            self.assertEqual(attach(source,t,[{}]),t)
