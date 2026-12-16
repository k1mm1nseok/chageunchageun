import unittest
import action_phrases, reader_language as l, everyday as e,in_sentence as i
class Transpose(unittest.TestCase):
    def test_teaching(self):
        cell='표 계산 및 엑셀 기초\n- 계산식 연습\n- 조건부 서식 지정'
        phrase='조건부 서식을 활용해요.'
        self.assertIn('조건에 맞는 칸',e.rewrite(phrase,cell))
        self.assertTrue(action_phrases.applicable('조건부 서식',cell))
        self.assertFalse(action_phrases.applicable('조건부 서식',cell+'\n신청서 쓰기'))
        self.assertEqual(e.rewrite(phrase,'서약서 신청 시 조건부 서식 활용'),phrase)
    def test_signed_by(self):
        t='작성 날짜와 신청인(대표자)의 서명 또는 도장을 적어요.'
        s='신청인(대표자) (서명 또는 인)'
        self.assertEqual(e.rewrite(t,s),'작성 날짜를 적고 신청인(대표자)이 서명하거나 도장을 찍어요.')
        t='신청인 칸에는 서명 또는 도장을 표시해요.'
        self.assertEqual(e.rewrite(t,s),'신청인 칸에는 서명하거나 도장을 찍어요.')
        self.assertEqual(e.rewrite(t,'이름과 서명 및 날인'),t)
    def test_precaution(self):
        t='물이 차기 전에도 침수된 도로는 지날 수 없어요.'
        self.assertIn('물에 잠긴 도로',e.rewrite(t,'침수된 도로 통제'))
        self.assertEqual(e.rewrite('침수된 휴대폰을 제출해요.','침수된 제품 보상 보험'),'침수된 휴대폰을 제출해요.')
        self.assertEqual(e.rewrite('침수경보를 확인해요.','침수경보 발령 시'),'침수경보를 확인해요.')
    def test_not_certain(self):
        t='이 강좌는 폐강될 수도 있어요.'
        self.assertEqual(e.rewrite(t,'신청자 부족 시 폐강 가능, 수업'), '이 강좌는 열리지 않을 수도 있어요.')
        self.assertEqual(e.rewrite(t,'강좌 시작 후 중도 폐강 가능'),t)
    def test_interest(self):
        t='은행 대출 이자의 일부를 보전해 줄 수 있어요.'
        self.assertIn('일부를 지원해 줄 수 있어요',e.rewrite(t,'금리 이차보전, 이자 지원'))
        self.assertEqual(e.rewrite(t,'보전산지 이자'),t)
    def test_part(self):
        s='주택의 전유부 수선 및 공용부분 수선'
        a=i.proposal('전유부 수선은 건물에 사는 사람이 신청해요.',s)
        self.assertTrue(a and '따로 소유하는' in ''.join(a))
        self.assertFalse(i.proposal('전유부 수선이라고 적혀 있는 메뉴를 눌러요.',s))
        self.assertFalse(action_phrases.applicable('급수','수학 급수 시험'))
    def test_names(self):
        t='온라인 교육에서 조건부 서식 메뉴를 누르세요.'
        self.assertEqual(e.rewrite(t,'엑셀 조건부 서식'),t)
        s='작품은 3일간 온라인 공개검증을 받아요.'
        new=e.rewrite(s,'수상 후보작 3일간 공개검증')
        self.assertIn('3일간 온라인에 공개해요',new)
        self.assertTrue(l.same_digits(s,new,'3일간'))
