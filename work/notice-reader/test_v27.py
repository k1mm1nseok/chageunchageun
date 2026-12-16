import unittest
import scope_repairs as sr
from test_fresh_rules import inspect
from general_reader import missing_anchors
from grounded_phrases import simplify_checked

class EquivalentNotIdentical(unittest.TestCase):
    def test_date_ranges(self):
        src='이의 신청 2030. 3. 12. ~ 2030. 4. 15.'
        self.assertFalse(inspect(src,'2030년 3월 12일부터 4월 15일까지 이의 신청을 해요.'))
        for answer in ['2031년 3월 12일부터 4월 15일까지','2030년 3월 12일부터 4월 14일까지','2030년 3월 12일 발표. 4월 15일 신청']:
            self.assertTrue(inspect(src,answer))
        self.assertTrue(inspect('2030.12.25. ~ 2031.1.3.', '2030년 12월 25일부터 1월 3일까지예요.'))
    def test_unrelated_anchors(self):
        src='오전 7시 15분부터 8:00까지 1588-2222'
        self.assertFalse(missing_anchors(src,'07:15부터 08:00까지 1588-2222',''))
        for ans in ('7:15~08:01 1588-2222','07:15~08:00 1588-2223','07:15~20:00 1588-2222'):
            self.assertTrue(missing_anchors(src,ans,''))
    def test_currency_and_ban(self):
        self.assertFalse(inspect('연구비로 격려금 지원','격려금을 연구비로 줘요.'))
        self.assertTrue(inspect('출입금지 지역','들어가도 돼요.'))
        self.assertTrue(inspect('대리 제출 금지','대리 제출도 가능해요.'))
    def test_strict_comparison(self):
        self.assertFalse(inspect('비용 37만원 초과 시 신고','37만 원을 초과하면 신고해요.'))
        for comp in ('이상','미만','이하','을 초과하지 않으면','을 넘지 않으면'):
            self.assertTrue(inspect('비용 37만원 초과 시 신고','37만원'+comp+' 신고해요.'))
    def test_action_ownership(self):
        s='기존 회원은 참여 불가'
        self.assertFalse(inspect(s,'기존 회원은 참여 대상에서 제외돼요.'))
        for a in ['신규 회원은 참여 대상에서 제외돼요.','기존 회원은 지원 대상에서 제외돼요.','기존 회원은 참여 대상에서 제외되지 않아요.','기존 회원은 참여할 수 있어요.']:
            self.assertTrue(inspect(s,a),a)
    def test_address_roles(self):
        a='입주자 또는 보호자는 입주자의 주소지에서 방문 신청해요.'
        self.assertEqual(sr.restore_owner(a,'방문접수: 입주자(또는 보호자) 주소지'),'입주자 또는 보호자의 주소지에서 방문 신청해요.')
        self.assertEqual(sr.restore_owner(a,'입주자(또는 보호자)가 방문접수: 입주자의 주소지'),a)
    def test_unrelated_step(self):
        u={'x':dict(text='증명서가 없는 경우\n① 준비',kind='text',page=1),
           'y':dict(text='② 회원 등록\n이름 입력, 연락처 확인\n증명서가 있는 경우 로그인 → 접수',kind='text',page=2)}
        self.assertFalse(sr.confirm_step_case(u,'y'))
        u['x']['text']='증명서가 있는 경우\n① 준비'
        self.assertTrue(sr.confirm_step_case(u,'y'))
        a='증명서가 있는 경우에는 회원 등록을 해요.'
        self.assertIn('이름을 입력해요. 연락처를 확인해요.',sr.restore_steps(a,u['y']['text']))
        self.assertEqual(sr.restore_steps(a,u['y']['text'].replace('연락처 확인','연락처 확인 생략')),a)
    def test_days(self):
        u={'a':dict(text='발급 요청 후 3일 내 발송',source='p1',kind='text'),'b':dict(text='※ 공휴일 제외\n영업 시간: 09:00~12:00',source='p1',kind='text')}
        a=dict(ids=['a'],body='요청 후 3일 안에 발송해요.')
        b=dict(ids=['b'],body='공휴일을 제외하고 09:00~12:00 운영해요.')
        result=sr.pair_day_exception(a,b,u)
        self.assertEqual(result['ids'],['a','b'])
        self.assertIn('이 기간을 셀 때 공휴일은 빼요.',result['body'])
        u['b']['source']='p2'
        self.assertIsNone(sr.pair_day_exception(a,b,u))
    def test_wording(self):
        self.assertEqual(simplify_checked('동절기에 이용해요.','동절기 이용'),'겨울철에 이용해요.')
        self.assertEqual(simplify_checked('동절기안전센터에 문의해요.','동절기안전센터'),'동절기안전센터에 문의해요.')
    def test_age_qualifier(self):
        from grounded_phrases import shared_age_note
        self.assertIn('보호자',shared_age_note('만 40세 이상 신청자 또는 보호자','만40세이상 신청자·보호자'))
        for s in ('만40세이상 신청자·보호자 모두','만40세이상 신청자 또는 보호자','만40세이상 신청자·만40세이상 보호자'):
            self.assertIsNone(shared_age_note(s,s))
