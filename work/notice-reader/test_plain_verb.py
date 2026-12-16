import unittest
from everyday import rewrite
from plain_verb import plain,complexity
from action_phrases import harder
class PlainVerb(unittest.TestCase):
    def test_actions(self):
        for s,r in [
            ('비용을 납부해야 해요.','비용을 내야 해요.'),
            ('신청서를 제출하지 않아도 돼요.','신청서를 내지 않아도 돼요.'),
            ('신청서를 작성해 제출하세요.','신청서를 작성해서 내세요.'),
            ('서류를 방문 제출하면 돼요.','서류를 직접 가서 내면 돼요.'),
            ('원본은 우편으로 발송해야 해요.','원본은 우편으로 보내야 해요.'),
            ('합격 결과를 개별 통보해요.','합격 결과를 따로 알려요.'),
            ('부부의 소득을 합산한 금액','부부의 소득을 합친 금액'),
            ('카드를 직접 수령하세요.','카드를 직접 받으세요.'),
            ('이름을 기재한 뒤 접수하세요.','이름을 적은 뒤 접수하세요.'),
            ('농지 소재지를 관할하는 곳에 신청합니다.','농지가 있는 곳을 담당하는 곳에 신청합니다.')]:
            self.assertEqual(plain(s),r)
    def test_identity(self):
        for s in ['이름을 기재한 명부를 가져가세요.','신청서 제출 버튼을 누르세요.','요금 납부확인서가 필요해요.','「신고 자료를 제출하세요」를 여세요.','카드를 발급·수령해요.','다른 사람의 수령 계좌는 안 돼요.','힘들면 잠깐 쉬세요.','소득 합산에서 제외될 수 있어요.']:
            self.assertEqual(s,rewrite(s,s))
    def test_motion(self):
        self.assertEqual(plain('여기에 거주하는 사람'), '여기에 사는 사람')
        self.assertEqual(plain('시내에 거주하지 않으면'), '시내에 살지 않으면')
        self.assertEqual(plain('소득을 합산할 수 없어요.'),'소득을 합칠 수 없어요.')
        self.assertEqual(plain('신고 서류를 이메일로 제출하세요.'),'신고 서류를 이메일로 보내세요.')
    def test_paragraph_length(self):
        t='해당하는 기간에만 신청할 수 있어요. '*6
        self.assertEqual(complexity(t,harder(t)),([],False))
        self.assertFalse(any(complexity('사과·배·포도를 팔아요.',['열거'])))
        self.assertTrue(any(complexity('물품 신청·접수·배정',['열거'])))
