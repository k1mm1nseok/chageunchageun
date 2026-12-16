import copy,unittest
import added_value as av
class Difference(unittest.TestCase):
    def test_same_source(self):
        text='도서관 입구에서 회원증을 먼저 보여 주세요.'
        before=[('책을 빌리려면 도서관 입구에서 회원증을 먼저 보여 주세요.',['k'])]
        self.assertTrue(av.classify(text,['k'],'도서관 입구에서 회원증 제시',before))
        self.assertFalse(av.classify(text,['r'],'도서관 입구에서 회원증 제시',before))
        self.assertFalse(av.classify(text,['k','z'],'도서관 입구에서 회원증 제시',before))
    def test_action_changes(self):
        same='행사를 신청하고 나서 먼저 학생증과 통장을 확인하고 입구에 있는 담당자에게 '
        common=same+'서류를 제출하세요.'
        for diff in ['신청서 1부를','신청서 2부를','예외 서류를','개인 도장도 찍고 서류를',
                     '휴일에는 별도 서류를','보호자가 대신 서류를','기한 전에만 서류를','사본을 추가로']:
            text=same+diff+' 제출하세요.'
            self.assertFalse(av.classify(text,['a'],text,[(common,['a'])],'있는 담당자에게'),diff)
        self.assertEqual(av.numbers('10시부터 11시까지 서류 3부를 제출'),{'10시','11시','3부'})
    def test_send_copy(self):
        brief={'핵심':[{'ids':[17,18]}],'상황':[{'n':2,'ids':[8]}],'본문후보':[{'p':1,'ids':[18,8]}]}
        original=copy.deepcopy(brief);sent=av.annotate(brief)
        self.assertEqual(brief,original)
        self.assertEqual(sent['본문후보'][0]['이미읽은핵심'],[1])
        self.assertEqual(sent['본문후보'][0]['이미읽은상황'],[2])
