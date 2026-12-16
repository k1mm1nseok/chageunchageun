import unittest
import everyday as ev
from decision_prose import run
class MeaningInAction(unittest.TestCase):
    def assertLine(self,s,evidence,match):
        t=ev.rewrite(s,evidence)
        self.assertIn(match,t)
        self.assertEqual(t,ev.rewrite(t,evidence))
    def test_status(self):
        self.assertLine('신청 완료 여부를 꼭 확인하세요.','신청 완료 여부 확인','신청이 끝났는지 꼭 확인하세요.')
        self.assertLine('신청 가능 여부를 확인해요.','신청 가능 여부 확인','신청할 수 있는지 확인해요.')
        self.assertLine('선발 여부를 확인해요.','선발 여부 확인','뽑혔는지 확인해요.')
        self.assertLine('수강 확정자에게 알려요.','수강 확정자 문자 발송','수업을 듣기로 확정된 사람에게')
    def test_roles(self):
        self.assertLine('돌봄 서비스 제공기관을 찾아요.','돌봄 서비스 제공기관','서비스를 제공하는 곳을')
        self.assertLine('지원 자격 요건을 모두 충족해야 해요.','모집 지원 자격 요건 충족','지원에 필요한 조건을 모두 갖춰야')
        self.assertLine('결과는 개별 통보해요.','합격 결과 개별 통보','따로 알려요')
        self.assertLine('사용한 곳은 원상 복구해야 해요.','시설은 사용 후 원상복구','원래 상태로 돌려놓아야 해요.')
    def test_finance(self):
        self.assertLine('원금 균등 분할 상환이에요.','대출 원금균등 분할 상환','빌린 원금을 같은 금액씩 나눠 갚아요.')
        self.assertLine('원리금 균등 분할 상환이에요.','대출 원리금균등 분할 상환','원금과 이자를 합쳐 같은 금액씩 나눠 갚아요.')
        self.assertLine('취득세 과세 대상 물건을 살펴봐요.','취득세 과세 대상 물건','취득세를 매기는 물건을')
    def test_modality(self):
        self.assertLine('거짓으로 내면 미선정돼요.','거짓일 때 미선정','거짓으로 내면 선정되지 않아요.')
        self.assertLine('이 경우 미선정될 수 있어요.','미선정 가능','이 경우 선정되지 않을 수 있어요.')
        self.assertLine('기한을 지키면 과태료에서 10%를 감경받아요.','과태료 10% 감경','과태료보다 10% 덜 내요.')
    def test_names(self):
        for t in ['「신청 완료 여부」를 선택하세요.','소유자의 동의 여부를 확인해요.','지원 자격 요건 확인서를 준비해요.',
                  '보훈 수당 지급 여부를 확인해요.','접수 완료 여부란에 표시해요.','동물등록증을 보여 주세요.',
                  '⑥ 과세 대상 면적에 적어요.','토지 소유자의 재직 여부를 확인해요.','접수 완료 여부를 확인하는 버튼을 누르세요.',
                  '선정 여부를 결정해요.','수강 확정자 명단에 이름이 있어요.','원상 복구 비용 정산서를 보내요.']:
            with self.subTest(t=t):self.assertEqual(ev.rewrite(t,t),t)
    def test_no_flipped_modality(self):
        from plain_review import preserves
        self.assertFalse(preserves('등록할 수 있어요.','등록하지 않을 수 있어요.'))
        self.assertFalse(preserves('골라서 준비할 수 있어요.','필요한 조건을 갖춰야 해요.'))
        self.assertFalse(preserves('자격을 갖춰야 해요.','자격을 갖춰도 돼요.'))
        self.assertFalse(preserves('선정되지 않을 수 있어요.','선정되지 않아요.'))
