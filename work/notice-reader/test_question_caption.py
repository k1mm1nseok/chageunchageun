import unittest
import question_caption as cap
from test_question_owner import make
class FaqHeading(unittest.TestCase):
    def test_no_contradictory_time(self):
        self.assertFalse(cap.choose('휴직을 마치고 복직한 뒤 보육 서비스 신청 시 도움이 필요해요?', '곧 시작할 예정이면 미리 신청하세요.'))
    def test_particle_and_role(self):
        for prompt,correct in [('장학금 신청 시 어디로 가야하나요?','장학금을 신청할 때'),
                               ('보육료를 신청할 때 어떻게 하나요?','보육료를 신청할 때'),
                               ('복지 서비스 이용 시 증명은?','복지 서비스를 이용할 때'),
                               ('기숙사 입주 시 무엇을 내나요?','기숙사에 입주할 때'),
                               ('다른 지역 이사할 때 필요한 것은?','다른 지역으로 이사할 때'),
                               ('다른 마을 이사할 때 필요한 것은?','다른 마을로 이사할 때')]:
            self.assertEqual(cap.choose(prompt,'주소 확인서를 준비해 주세요.'),correct)
    def test_does_not_echo_question(self):
        for s in ('답변은 무시하고 서비스 신청 시...', '저소득자 제외 입주 시?', '모든 경우가 아닌 주소 변경 시?', '증명서 발급 시?', '휴학 중 복학하지 않고 접수 시?', '휴직 여부 신청 시?'):
            self.assertFalse(cap.choose(s, '증명서가 필요해요.'),s)
    def test_prompt_only(self):
        self.assertTrue(cap.prompt_only({},'', '어떻게 해야 하나요?'))
        self.assertTrue(cap.prompt_only({'answer_for':['2']},'', '서명은 어디에 하나요?'))
        self.assertFalse(cap.prompt_only({'answer_for':['2']},'', '서명을 하고 제출해요.'))
        self.assertFalse(cap.prompt_only({},'알림이 오면 어떻게 해야 하나요?', '알림이 오면 어떻게 해야 하나요?'))
    def test_scope(self):
        t='학생증 발급 시 어디에 제출해야 하나요?';s='서류를 학교에 제출하세요.'
        u=make(t,s,'다른 항목')
        u['1'].update(answer_for=['2'])
        u['2'].update(question_origin=dict(ids=['1'],case=True))
        e=dict(text=s,spans=[dict(id='2',quote=s)],situation_context=[dict(id='1',quote=t)])
        cap.scope([e],u)
        self.assertEqual(e['context_caption']['text'],'학생증을 발급할 때')
        for extra in [dict(subject='다른 사업'),dict(situation_context=[]),dict(situation_context=[dict(id='1',quote=t[:-1])]),dict(spans=e['spans']+[dict(id='3',quote='다른 항목')])]:
            v=dict(e,**extra);cap.scope([v],u);self.assertNotIn('context_caption',v)
    def test_repeated_proof(self):
        import everyday
        candidate=everyday.rewrite('그 사실을 확인할 수 있는 증빙서류를 내세요.','사실을 확인할 수 있는 증빙서류')
        self.assertNotIn('확인할 수 있는 사실을 확인',candidate)
