import unittest
import scheduled_days as m,evidence_partitions as ep
class Appointments(unittest.TestCase):
    def setUp(self):
        self.a='• 홈페이지(www.example.org 11:30~19:00)'
        self.b='• 현장 접수 (14:00~16:00) 장애인에 한함'
        self.units=[dict(kind='table_row',table_cells={'columns':['구분','접수일정(예정)','비고'],'cells':['추가 신청','2027.02.03.(수) 예정',self.a+'\n'+self.b]})]
        self.units[0]['text']=self.src='구분: 추가 신청\n접수일정(예정): 2027.02.03.(수) 예정\n비고: '+self.a+'\n'+self.b
    def test_no_loss_of_tentative(self):
        text='2027년 2월 3일에 신청하세요.'
        got,err=m.revise(self.src,text)
        self.assertFalse(err);self.assertIn('3일(예정)',got)
        self.assertEqual(m.revise(self.src,got)[0],got)
        self.assertTrue(m.revise(self.src,'2027년 2월 3일로 확정됐어요.')[1])
        self.assertEqual(m.revise('2027.02.03. 강연 이후 참석자 추첨 예정',text)[0],text)
        self.assertEqual(m.revise('공고일: 2027.02.03.\n2027.02.03. 예정',text)[0],text)
        self.assertEqual(m.revise('2027년 2월 3일 예정이었으나 2월 5일로 변경',text)[0],text)
    def test_distinct_hours(self):
        self.assertTrue(m.independent([self.a,self.b]))
        self.assertFalse(m.association(self.units,'인터넷은 오전 11시 30분부터 오후 7시까지예요. 현장은 오후 2시부터 4시까지예요.'))
        for bad in ['홈페이지는 오후 2시부터 오후 4시까지예요.','온라인과 현장 신청 모두 오전 11시 30분부터 오후 7시까지예요.','창구에서는 오전 11시 30분부터 신청하세요.']:
            self.assertTrue(m.association(self.units,bad),bad)
        for second in ['• 방문 2회 가능','• 위와 동일하게 현장 접수 14:00~17:00','• 현장 접수 14:00~17:00인 경우에만','• 홈페이지 14:00~19:30']:
            self.assertFalse(m.independent([self.a,second]))
    def test_split_retains_all_proof(self):
        from reading_sources import compact
        bits=ep.partitions(self.units[0],self.src)
        self.assertEqual(len(bits),4)
        self.assertEqual(''.join(map(compact,bits)),compact(self.src))
        self.assertEqual(bits[-1],self.b)
