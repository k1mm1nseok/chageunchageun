import unittest
import prerequisites as h
class PairedSteps(unittest.TestCase):
    def test_forms(self):
        q='□ 재학증명서 (발급통수 : ) □ 졸업증명서 (발급통수 : )'
        t='발급받을 증명서 종류와 통수도 표시하거나 적어요.'
        body='재학증명서 또는 졸업증명서에 표시하고 각각 발급통수를 적어요.'
        got=h.choices(t,q,body,t)
        self.assertIn('몇 부',got);self.assertIn('재학증명서',got)
        self.assertNotIn('하나만',got)
        self.assertFalse(h.choices(t,q+' □ 기타',body,t))
        self.assertFalse(h.choices(t,q,body.replace('재학','경력'),t))
    def test_print_size(self):
        q='용지(A3, A4)를 무료 배부합니다.'
        t='신청하면 용지를 무료로 드려요.'
        body='용지는 A3, A4 크기로 무료로 나눠줘요.'
        self.assertIn('A3, A4',h.dim(t,q,body,t))
        self.assertFalse(h.dim(t,q,body.replace('A4','A5'),t))
        self.assertFalse(h.dim('이곳에서 신청하세요.',q,body,t))
    def test_required_period(self):
        t='자료를 비치하세요.'
        self.assertIn('늘',h.standing(t,'안내 자료 상시 비치 요청','자료를 항상 비치해야 해요.',t))
        self.assertFalse(h.standing(t,'신청 기간 상시 비치 요청','항상 비치',t))
        self.assertFalse(h.standing(t,'자료를 비치해야 합니다. 언제나 신청 가능','항상 비치',t))
    def test_before_and_after(self):
        x='학교에서 심사해요.'
        q='먼저 소속 학교에 신청해야 함'
        y='지원을 받으려면 먼저 소속 학교에 신청해야 해요.'
        self.assertTrue(h.advance(x,q,y,x).startswith(y))
        self.assertFalse(h.advance(x,q.replace('학교','기관'),y,x))
        self.assertFalse(h.advance(x,q,y,y))
    def test_calc(self):
        t='전체 금액과 공제 금액을 적어요.'
        q='③ 전체 금액 ④ 공제 금액 ⑤ 남은 금액(=③-④)'
        b='③ 전체 금액에서 ④ 공제 금액을 뺀 값을 ⑤ 남은 금액에 적어요.'
        self.assertIn('뺀',h.worksheet(t,q,b,t))
        self.assertFalse(h.worksheet(t,q.replace('-','+'),b,t))
        self.assertFalse(h.worksheet(t,q.replace('③-④','④-③'),b,t))
        self.assertFalse(h.worksheet(t,q.replace('④','⑨'),b,t))
