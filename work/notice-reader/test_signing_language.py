import unittest
from signing_language import revise,address
class Sign(unittest.TestCase):
    def test_choice(self):
        for f in ['(서명 또는 인)','(서명 또는 날인)','서명 또는 도장']:
            self.assertEqual(revise('보호자 '+f,'보호자가 서명하세요.'),'보호자가 서명하거나 도장을 찍으세요.')
        self.assertEqual(revise('청구인 (서명 또는 인감)','청구인이 서명해요.'),'청구인이 서명해요.')
        t='신청 연월일과 보호자의 서명 또는 도장을 적으세요.'
        self.assertEqual(revise('신청일 보호자(서명 또는 인)',t),'신청 연월일을 적고 보호자가 서명하거나 도장을 찍으세요.')
    def test_not_a_choice(self):
        t='방문자가 서명하세요.'
        for s in ['서명, 날인','서명 또는 인감증명서','서명 및 날인','자필 서명해야 함','직접 서명 후 날인','서명 또는 인(반드시 자필)','서명 또는 인. 전자서명 불가','서명 또는 인터넷 접수']:
            self.assertEqual(revise(s,t),t)
    def test_no_added_order(self):
        t='이름을 쓰고 서명한 뒤 도장을 찍거나 법인명을 적어 직인을 찍어요.'
        y=revise('성명과 서명 날인 또는 법인명과 법인 직인',t)
        self.assertIn('서명 날인',y)
        self.assertNotIn('뒤',y)
        self.assertEqual(y,revise('성명과 서명 날인 또는 법인명과 법인 직인',y))
        self.assertEqual(t,revise('서명 후 도장을 찍거나 법인명과 법인 직인',t))
    def test_field_is_not_alternative(self):
        t='유효 날짜와 성명을 적고 서명하세요. 회사가 확인하는 경우에는 회사명을 적고 직인을 찍으세요. 회장이 받아요.'
        s='성 명 (Name): (서명) 회 사 명 (Company): (직인)'
        y=revise(s,t)
        self.assertIn('유효 날짜를 적어요.',y)
        self.assertIn('직인(공식 도장)',y)
        self.assertTrue(y.endswith('회장이 받아요.'))
        for q in [s+'(필수)',s+' 서명 또는 직인',s+'(선택 가능)',s.replace('회사','회사').replace('회 사','기 관')]:
            self.assertEqual(revise(q,t),t)
    def test_proof_map(self):
        v={}
        address({1:'본인 자필 서명 필요',2:'행사 준비',3:'이름 (서명)',4:'(서명)'},v,{4})
        self.assertEqual(v['서명관련']['작성규칙후보'],[1])
        self.assertEqual(v['서명관련']['빈칸후보'],[3])
