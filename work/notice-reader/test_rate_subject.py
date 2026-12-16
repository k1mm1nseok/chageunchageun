from unittest import TestCase
import binding_facts as bf

class ShareTest(TestCase):
    def test_exact(self):
        for role,post in [('수강생','이'),('이용자','가'),('학생','이'),('근로자','가')]:
            rate='17.5%'
            s='교육비를 먼저 냅니다.\n교육비의 '+role+' 부담분('+rate+')에 한해 지급'
            y=role+post+' 부담한 교육비 '+rate+'만 지급해요.'
            expected='교육비 가운데 '+role+post+' 내는 몫인 '+rate+'만 지급해요.'
            self.assertEqual(bf.fix_base(s,y),expected)
            self.assertEqual(bf.fix_base(s,expected),expected)
            self.assertTrue(bf.scalar_errors(s,y))
            self.assertFalse(bf.scalar_errors(s,expected))
    def test_full_clause(self):
        s='교재비는 1회 최대 3만원 지원\n단체인 경우 학생 부담금(30%)에 한하여 지원\n실제로 지출한 만큼 지원'
        y='최대 3만 원을 지원해요. 단체는 학생이 낸 교재비 30%만 지원해요.'
        self.assertEqual(bf.fix_base(s,y),'최대 3만 원을 지원해요. 단체는 교재비 가운데 학생이 내는 몫인 30%만 지원해요.')
    def test_no_guess(self):
        s='수강료 학생 부담금(30%) 지원'
        y='학생이 낸 수강료 30%만 지원해요.'
        for a in ('수강료 기업 부담금(30%) 지원',s+' 중단',s+' 제외',s+' 불가',s+'은 하지 않음',s+'과 장학금 40% 지급',s+' 및 학생 부담금 지원',s.replace('수강료','치료비'),s.replace('30','45'),s.replace('학생','신청인')):
            self.assertEqual(bf.fix_base(a,y),y,a)
        for a in (y.replace('학생','보호자'),y.replace('30','3'),y.replace('지원해요','지원하지 않아요'),y.replace('수강료','적립금')):
            self.assertEqual(bf.fix_base(s,a),a)
    def test_physical_percentage(self):
        for s in ['근로자가 이미 낸 의료비의 30% 지원','근로자 부담금 가운데 30%만 지원','기본급 30% 지원']:
            y='근로자가 낸 의료비의 30%만 지원해요.'
            self.assertEqual(bf.fix_base(s,y),y)
