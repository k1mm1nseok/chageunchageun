import unittest, re
from everyday import rewrite
from action_phrases import STYLE
class PublicActions(unittest.TestCase):
 def test_two_humans(self):
  a='위임자는 서명하고 위임받는 사람의 주소를 적어요.'
  self.assertEqual(rewrite(a,a),'일을 맡기는 사람은 서명하고 대신 일을 처리하는 사람의 주소를 적어요.')
  b='위임자격을 증명해야 해요.'
  self.assertEqual(rewrite(b,b),b)
 def test_copy_scope(self):
  for x in ('신청서와 통장 사본을 한 부씩 내세요.','영수증 또는 계약서 사본을 준비하세요.','자격증 사본 1부를 내세요.'):
   self.assertEqual(rewrite(x,x),x.replace('사본','복사본'))
  x='원본과 통장 사본을 비교해요.'
  self.assertEqual(rewrite(x,x),x)
 def test_auth(self):
  x='메뉴에서 “본인 인증”을 누르세요. 본인 인증을 마친 뒤 신청하세요.'
  self.assertEqual(rewrite(x,x),'메뉴에서 “본인 인증”을 누르세요. 본인이 맞는지 확인한 뒤 신청하세요.')
 def test_name(self):
  a='본인 명의의 통장을 준비해요.'
  self.assertEqual(rewrite(a,a),'본인 이름으로 등록한 통장을 준비해요.')
  a='본인 명의의 통장 사본을 준비해요.'
  self.assertNotIn('등록한 통장 사본',rewrite(a,a))
 def test_ambiguous(self):
  a='세입자는 대리인을 지정할 수 있어요.'
  self.assertEqual(rewrite(a,'점포나 사무실을 빌린 세입자도 신청할 수 있다'),a)
  self.assertIn('집을 빌린 사람은',rewrite(a,'아파트 세입자도 대리인 지정 가능'))
  self.assertIsNone(STYLE.search('영상정보, 실내외, 국내외'))
  self.assertIsNotNone(STYLE.search('채택 안건 상정'))
 def test_yearly(self):
  a='연납을 신청할 수 있어요.'
  self.assertEqual(rewrite(a,'보험료를 연납하는 경우'),a)
  self.assertIn('한꺼번에',rewrite(a,'지방세 연납 신청'))
 def test_literal(self):
  a='메뉴에서 “안내예요. 본인 인증을 마친 뒤 신청하세요.”를 선택하세요.'
  self.assertEqual(rewrite(a,a),a)
