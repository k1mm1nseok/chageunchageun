import unittest
import everyday as e
def out(s,src=None):return e.rewrite(s,src or s)
class Context(unittest.TestCase):
    def test_contrast_of_application_and_public_management(self):
        source='공동주택 관리주체는 입주민에게 안내방송을 해야 한다.'
        t=out('공동주택 관리주체는 입주민에게 안내방송을 해야 해요.',source)
        self.assertIn('공동주택을 관리할 책임이 있는 사람이나 기관은 입주민에게',t)
        x='청소차 관리주체에게 문의하세요.'
        self.assertEqual(out(x),x)
    def test_particle_and_sense(self):
        self.assertIn('카드를 쓸 수 있는 기간이',out('카드 유효기간이 끝나면 알려 주세요.'))
        self.assertIn('효력이 있어요',out('허가 유효기간은 2029년 6월 10일까지예요.'))
        self.assertIn('남은 자리를',out('잔여석을 신청할 수 있어요.'))
        self.assertIn('도구와 자료는',out('교구재는 우편으로 받아요.'))
        self.assertIn('직접 내야 하는 돈은',out('이 사업은 자부담은 없어요.','비용 자부담 없음'))
        self.assertIn('세금을 낼 의무가 생기는 날',out('주민세 납세의무가 생기는 날에 확인해요.'))
        for t in ['식품의 유효기간은 1년이에요.','통장 이름은 ‘교구재’예요.','용적률 계산에는 건물의 연면적을 씁니다.','제적 등본을 내세요.','군부대 부대시설 사용료는 금액표를 보세요.']:
            self.assertEqual(out(t),t)
    def test_inline(self):
        self.assertIn('다른 도서관',out('도서관 상호대차는 어렵습니다.'))
        self.assertIn('일자리를 연결',out('취업 준비와 취업 알선을 돕는 일이에요.'))
        self.assertIn('도움이 필요한지',out('사례관리가 가능한 복지기관에서 신청하세요.'))
        self.assertEqual(out('시내버스는 9시부터 10시까지 출발해요. 배차 간격은 20분이에요.'),'시내버스는 9시부터 10시까지 20분 간격으로 출발해요.')
        self.assertIn('학생 자격을 잃을 수 있어요',out('학기에 복학하지 않으면 제적될 수 있어요.','학생 복학하지 않을 경우 제적 처리'))
