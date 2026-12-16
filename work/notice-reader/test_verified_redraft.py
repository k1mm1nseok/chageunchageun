import unittest
import decision_edit as ed,reading_map as core,everyday,plain_steps
from reading_sources import AddressBook
def run(new,anchor='원리금균등분할상환',orig=None):
    facts=['대부 사업 참가 안내','신청 대상 근로자','연 이율 2%','대출 기간 24개월 이내 원리금균등분할상환 (거치기간 없음)']
    us={str(i):dict(kind='text',text=t,source='p1.1',page=1)for i,t in enumerate(facts,1)}
    keys,b=core.sources(us);book=AddressBook(us,keys,b,[])
    rows=[dict(role='비용',text=orig or '연 이자는 2%예요. 최대 24개월 동안 원금과 이자를 나누어 갚아요.',
               spans=[dict(id='3',quote=facts[2],ref='p1.1',page=1),dict(id='4',quote=facts[3],ref='p1.1',page=1)])]
    z=dict(target=1,problem='빠진 행동',role='비용',t=new,ids=[3,4],anchor=anchor)
    checked,trace=ed.proposals(dict(changes=[z]),book,us,keys,rows,core)
    return us,book,rows,checked,trace
class Amend(unittest.TestCase):
    new='연 이자는 2%예요. 최대 24개월 동안 거치기간 없이 원금과 이자를 균등하게 나누어 갚아요.'
    def test_verdict_still_needed(self):
        us,b,rows,checked,trace=run(self.new)
        self.assertTrue(checked,trace)
        self.assertIn('합쳐 같은 금액',checked[0][2]['text'])
        self.assertNotIn('거치기간',checked[0][2]['text'])
        self.assertEqual({s['id']for s in checked[0][2]['spans']},{'3','4'})
        for decision in [None,{},dict(p1=dict(status='근거가 다름',proof=4,phrase='원리금균등분할상환')),
             dict(p1=dict(status='근거 충분',proof=3,phrase='원리금균등분할상환'))]:
            self.assertEqual(ed.accepted(checked,decision,us,b,core,rows,[]),rows)
        right=dict(p1=dict(status='근거 충분',proof=4,phrase='원리금균등분할상환'))
        final=ed.accepted(checked,right,us,b,core,rows,[])
        self.assertIn('매번',final[0]['text'])
        self.assertNotIn('매번',rows[0]['text'])
    def test_names_numbers_links(self):
        self.assertFalse(run(self.new.replace('24','36'))[3])
        self.assertFalse(run(self.new,anchor='중도상환수수료')[3])
        self.assertFalse(run(self.new,orig='연 이자 2%는 대출확인서에서 확인하세요.')[3])
    def test_rate_distinction(self):
        s='원금과 이자를 균등하게 나누어 갚아요.'
        for ref in ('원금 균등분할상환','원리금 균등 및 원금 균등분할상환','일부 상환','원리금균등상환 또는 체증식'):
            self.assertEqual(s,everyday.rewrite(s,ref))
        self.assertIn('실제로 쓴 비용',everyday.rewrite('숙박비는 실비 최대 3만 원을 지원해요.','숙박비 지원 실비 3만원 한도'))
        self.assertNotIn('실제로 쓴 비용',everyday.rewrite('실비를 지급해요.','보험금 지급 실비 보상'))
    def test_word_boundary(self):
        d={'problem':'조건과 예외'}
        self.assertNotEqual(ed.improvement(d,'처음 신청하는 분이에요.','다음 조건에 해당해야 해요.',verified_binding=True),'formal_regression')
        self.assertEqual(ed.improvement(d,'숙소가 정해져요.','당해 연도 안에 숙소가 정해져요.',verified_binding=True),'formal_regression')
