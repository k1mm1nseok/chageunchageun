import unittest
import cross_cells as m
def flat(rows):return [list(range(i*len(t),(i+1)*len(t)))for i,t in enumerate(rows)]
class Measures(unittest.TestCase):
    def dates(self,h='정기 휴관일',a='3,4,5',b='',c='7일'):
        t=[['공간','2월','3월','4월'],['본관',a,b,c]]
        return m.calendar(h,t,flat(t))
    def test_embedded_blanks(self):
        self.assertEqual(self.dates()['data'][0][1],[[3,4,5],[],[7]])
        self.assertEqual(m.compact_days([3,4,5,7]),'3~5일, 7일')
        self.assertEqual(self.dates(a='1,2,27,28',b='31',c='30')['data'][0][1][-1],[30])
    def test_no_unit_no_grant(self):
        for x in [dict(a='2,29'),dict(a='4,4,5'),dict(h='월별 모집 인원'),dict(h='수거 일수'),dict(a='13~18'),dict(b='미정'),dict(b='-'),dict(a='28')]:
            self.assertFalse(self.dates(**x))
    def prices(self,name='입장료',first='1,300',second='2,100',unit='(원)',note='단체 요금 별도'):
        a=[['대상','평일'+unit,'토요일'+unit,'비고'],['학생',first,second,note],['일반','2500','3000','']]
        return m.prices(name,a,flat(a),[])
    def test_prices_keep_notes_with_owner(self):
        self.assertEqual(self.prices()['data'],[[['학생'],['1,300원','2,100원'],0],[['일반'],['2500원','3000원'],None]])
        self.assertEqual(self.prices()['notes'],['단체 요금 별도'])
        self.assertEqual(self.prices(first='무료',second='0')['data'][0][1],['무료','0원'])
    def test_questionable_charges(self):
        for opts in [dict(second='2,100만 원'),dict(name='매출'),dict(unit=''),dict(first=''),dict(first='1,00'),dict(second='2,100~5,000원'),dict(second='-')]:
            self.assertFalse(self.prices(**opts))
    def test_parent_header_and_shared_physical_amount(self):
        table=[['시설명','이용료(원)','이용료(원)'],['시설명','단체','개인'],['큰방','300','300'],['작은방','100','200']]
        idx=[[0,1,1],[0,2,3],[4,5,5],[6,7,8]]
        a=m.prices('시설 이용료',table,idx,[])
        self.assertEqual(a['values'],[['이용료(원)','단체'],['이용료(원)','개인']])
        idx[3][2]=5
        self.assertIsNone(m.prices('시설 이용료',table,idx,[]))
    def test_half_empty_cell_requires_both_readers_to_agree(self):
        row=dict(heading=[([0,0,40,5],'이용료')],physical=[([0,5,40,20],'단체'),([40,5,80,20],'')],box=[0,5,80,20])
        words=[(1,1,10,4,'이용료'),(1,7,8,19,'단체')]
        self.assertTrue(m.check(row,m.Counter('이용료단체'),words,80,20))
        self.assertFalse(m.check(row,m.Counter('이용료단체'),words+[(42,10,55,18,'무료')],80,20))
    def test_mismatched_heading(self):
        self.assertFalse(m.heading([dict(x0=10,top=12,x1=90,bottom=27,text='변경 전 이용료')],(0,40,100,100)))
