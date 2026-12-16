import unittest,re,everyday as ed,action_phrases as ap,reader_language as lang
from everyday_roles import reword

def say(s,t=None):return reword(s,ap.compact(t or s),set())
def terms(s):return{ap.compact(k)for k,_ in ap.scan(s)}

class PrintedRoles(unittest.TestCase):
    def test_people(self):
        self.assertEqual(say('전시실 대관자와 이용자는 할인권을 받아요.'),'전시실을 빌려 쓰는 사람과 이용자는 할인권을 받아요.')
        self.assertEqual(say('무대 대관자가 청소해요.'),'무대를 빌려 쓰는 사람이 청소해요.')
        self.assertEqual(say('상주인력을 배치하지 않으면 이용할 수 없어요.'),'현장에 계속 있을 사람을 두지 않으면 이용할 수 없어요.')
    def test_card(self):
        self.assertIn('대관자',terms('전시실 대관자는 주차권을 받는다'))
        self.assertNotIn('대관자',terms('대표자(대관자)(서명)'))
        self.assertIn('무주택세대구성원',terms('주택의 임대 대상은 무주택세대구성원입니다.'))
        self.assertIn('직계존비속',terms('신청자와 배우자의 직계존비속이 소유한 주택입니다.'))
        self.assertNotIn('방면',terms('여러 방면에서 버스 운행을 검토합니다.'))
        self.assertNotIn('관내',terms('도서관 내 시설 이용에 주의하세요'))
    def test_territory(self):
        self.assertEqual(say('조사 장소는 가온군이 관리하는 지방도로예요.','조사 장소는 가온군 관내 지방도로'),'조사 장소는 가온군 안에 있는 지방도로예요.')
        self.assertEqual(say('조사 장소는 시청이 관리하는 건물이에요.','관내 소재지는 시청이 관리하는 건물'),'조사 장소는 시청이 관리하는 건물이에요.')
        self.assertEqual(say('조사 장소는 가온군이 관리하는 하천시설이에요.','소재지 관내 초등학교와 가온군 관리대상 하천시설'),'조사 장소는 가온군이 관리하는 하천시설이에요.')
    def test_amounts(self):
        self.assertEqual(say('입장료를 50% 감면받을 수 있어요.'),'입장료를 50% 할인받을 수 있어요.')
        self.assertEqual(say('입학금 전액을 내야 해요.'),'입학금을 모두 내야 해요.')
        self.assertEqual(say('참가비 전액을 환불받아요.'),'참가비를 모두 돌려받아요.')
        self.assertEqual(say('건강보험료 본인부담금 기준이에요.'),'본인이 내는 건강보험료 기준이에요.')
    def test_places(self):
        self.assertEqual(say('학동 교차로 방면으로 우회해요.'),'학동 교차로 쪽으로 우회해요.')
        self.assertEqual(say('서면으로 동의해야 해요.'),'문서로 동의해야 해요.')
    def test_preserve(self):
        for t in ['대표자(대관자) 칸에 이름을 적어요.','면사무소에서 서면으로 가는 길이에요.','전액 장학금은 신청할 수 없어요.',
                  '서명란에 대관자를 적으세요.','은행의 건강보험료 본인부담금 기준표예요.','입장료를 감면받을 수 있어요.',
                  '상주인력 배치표입니다.','상주인력을 구하려고 광고를 내요.','도시철도역 방면 표지판을 살펴봐요.']:
            with self.subTest(t):self.assertEqual(say(t),t)
        s='신청할 때 “입장료를 50% 감면받아요” 버튼을 눌러요.'
        self.assertEqual(ed.rewrite(s,s),s)
    def test_does_not_infer(self):
        self.assertEqual(say('버스정류장 옆 공원 방면으로 가요.','방향을 참고하세요.'),'버스정류장 옆 공원 방면으로 가요.')
        self.assertFalse(lang.difficult('같은 세대에 속한 사람 모두가 집이 없는 무주택세대구성원이에요.',['무주택세대구성원']))
    def test_spread(self):
        q='방염 성능이 있는 제품을 쓰세요.'
        self.assertEqual(say(q),'불이 번지는 것을 늦추거나 막는 제품을 쓰세요.')
        self.assertEqual(say('보도의 불법 점용을 조사해요.'),'보도를 법에 어긋나게 차지해 쓰는 일을 조사해요.')
