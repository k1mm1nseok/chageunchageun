import unittest
import verified_lists as vl

def sheet(rows=None):
    if rows is None:rows=[['도예','3. 4.(수) ~ 3. 7.(토)'],['목공','3. 5.(목) ~ 3. 7.(토)']]
    cols=['강좌명','접수 기간']
    return {'p1.1:t1r'+str(n):dict(page=1,source='p1.1',kind='table_row',text='\n'.join(h+': '+v for h,v in zip(cols,cells)),table_cells=dict(columns=cols,cells=cells)) for n,cells in enumerate(rows)}

def line(units,s='분야에 따라 접수 기간이 달라요.'):
    return dict(role='신청 기간',text=s,spans=[dict(id=k,page=1,ref='p1.1',quote=x['text'])for k,x in units.items()])
class Dates(unittest.TestCase):
    def test_all(self):
        u=sheet();r=line(u)
        vl.add_dates([r],u)
        self.assertEqual([v['period']for v in r['calendar_rows']['rows']],['3월 4일(수)부터 3월 7일(토)까지','3월 5일(목)부터 3월 7일(토)까지'])
        self.assertEqual(vl.period('2027년 10월 10일'), '2027년 10월 10일')
        for bad in ['2025년 2월 29일','12. 3.~ 1. 3.','1. 5. ~ 1. 6. 추후 변경','1. 5. ~ 6.','2월 1일(수) 단, 하루 전','2025. 10. 10.(토)']:
            self.assertIsNone(vl.period(bad),bad)
    def test_partial(self):
        u=sheet();r=line(u)
        r['spans'].pop()
        vl.add_dates([r],u)
        self.assertNotIn('calendar_rows',r)
        for tag in ['source_quality','unresolved_columns','diagram_context','parent_id','section_owner','column']:
            u=sheet();r=line(u)
            next(iter(u.values()))[tag]='a'
            vl.add_dates([r],u)
            self.assertNotIn('calendar_rows',r)
    def test_unrelated(self):
        u=sheet();r=line(u,'도예와 목공은 일정이 서로 달라요.')
        vl.add_dates([r],u)
        self.assertNotIn('calendar_rows',r)
        for rows in [[['도예','5.1.'],['도예','5.2.']],[['모두','5.1.'],['예시','5.2.']],[['도예','5.1. 이후'],['목공','5.2.']]]:
            u=sheet(rows);r=line(u);vl.add_dates([r],u)
            self.assertNotIn('calendar_rows',r)
class Repeats(unittest.TestCase):
    def test_approved_only(self):
        u=sheet()
        keep=line(u,'당첨된 뒤에 등록해야 해요.');same=line(u,'당첨 뒤에 등록해야 해요.')
        a,trace=vl.consolidate([keep,same])
        self.assertEqual(a,[keep]);self.assertEqual(trace[0]['alternate'],same['text'])
        for other in [dict(same,role='비용'),dict(same,subject='기타'),dict(same,when_needed='추가',source_note='원문 확인'),dict(same,text='당첨 뒤에 등록할 수 있어요.'),dict(same,spans=same['spans'][1:])]:
            self.assertEqual(len(vl.consolidate([keep,other])[0]),2)
        self.assertEqual(len(vl.consolidate([dict(keep,when_needed='추가'),same])[0]),2)
