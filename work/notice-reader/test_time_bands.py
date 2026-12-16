"""No value comes from an assumed repetition of a blank cell."""
import unittest
from copy import deepcopy
import time_bands as tm
import reading_map
from types import SimpleNamespace
import ruled_tables as rt

def course(field='교육시간',owner='기초반',every=False):
    c=['출발지'if every else '강좌','날짜',field]+(['운행간격']if every else [])
    lines=[['4. 13.(목)','08:00~10:20'],['4. 14.(금)','09:00~11:00'],['4. 14.(금)','11:00~13:00'],['4. 15.(토)','08:30~10:30']]
    data={};boxes=[];body=[]
    for i,pair in enumerate(lines):
        a=[owner]+pair+([['20분','30분','50분','40분'][i]]if every else [])
        body.append(a);b=[[j,i+1,j+1,i+2]for j in range(len(a))];b[0]=[0,1,1,5];boxes.append(b)
        if i in [1,2]:b[1]=[1,2,2,4]
        k='p1.1:t0r'+str(i)
        data[k]=dict(source='p1.1',page=1,kind='table_row',table_cells=dict(columns=c,cells=a.copy()),
               text='\n'.join(w+': '+z for w,z in zip(c,a)))
    g=dict(columns=c,rows=body,header_boxes=[[j,0,j+1,1]for j in range(len(c))],cell_boxes=boxes)
    return data,{'p1.1':dict(page=1,text=field,table_context=[g])}
def note(u,dates):
    c=['장소']+['수업시간 / '+s for s in dates]
    u['p2.1:t0r0']=dict(source='p2.1',page=2,kind='table_row',table_cells=dict(columns=c,cells=['정문']+['08:00']*len(dates)),text='\n'.join(v+': 08:00' for v in c))

class Bands(unittest.TestCase):
    def test_projection(self):
        data,ps=course();tm.prepare(data,ps)
        self.assertTrue(len(tm.series(data))==1)
        first=next(iter(data));lines=[dict(role='내용',text='기초반이에요.',spans=[dict(ref='p1.1',page=1,id=first,quote='기초반')])]
        tm.attach(data,list(data),lines,reading_map)
        grid=lines[1]['calendar_rows'];self.assertEqual(len(grid['rows']),4)
        self.assertEqual(grid['rows'][2]['category'],'4월 14일(금)')
        self.assertEqual(grid['rows'][2]['period'],'오전 11시부터 오후 1시까지')
        self.assertIn('교육시간',lines[1]['text'])
    def test_never_guess_date(self):
        for mode in ['box','unexpected','split','duplicate','title','missing','blank','unclear','intro']:
            data,ps=course();g=ps['p1.1']['table_context'][0];k=list(data)[1]
            if mode=='box':g['cell_boxes'][2][1][1]=4
            if mode=='split':g['cell_boxes'][1][2][3]=1
            if mode=='unexpected':data[k]['table_cells']['cells'][2]='13:30~15:30'
            if mode=='duplicate':g['cell_boxes'][2][2]=g['cell_boxes'][1][2]
            if mode=='title':g['columns'][1]='예정일'
            if mode=='missing':del data[k]
            if mode=='blank':g['rows'][1][1]='';data[k]['table_cells']['cells'][1]=''
            if mode=='unclear':data[k]['source_quality']=True
            if mode=='intro':ps['p1.1']['text']='예시 수업'
            tm.prepare(data,ps);self.assertFalse(tm.series(data),mode)
    def test_day_and_period(self):
        u,p=course(field='운행시간',owner='국민 도서관',every=True);tm.prepare(u,p)
        data=list(u.values())
        for text in ('4월 14일(금) 오전 9시부터 오전 11시까지 30분 간격','4월 14일 09:00~13:00 운행'):
            self.assertFalse(tm.issues(data,text))
        for text in ('4월 14일 오전 9시부터 오전 11시까지 50분 간격','4월 15일 09:00~13:00','4월 14일 09:00~13:00 30분마다'):
            self.assertTrue(tm.issues(data,text))
        self.assertFalse(tm.whole(8,13,[(8,10),(11,13)]))
    def test_only_report_evidence_of_mismatched_days(self):
        u,p=course();tm.prepare(u,p)
        xs={z['printed_window']['d']for z in u.values()}
        note(u,['4. 13.(목)','4. 14.(금)','4. 20.(토)'])
        self.assertFalse(tm.differences(xs,u))
        note(u,['4. 13.(목)','4. 14.(금)','4. 13.(토)'])
        self.assertTrue(tm.differences(xs,u))
        first=next(iter(u));v=[dict(role='내용',text='일정이에요.',spans=[dict(id=first,ref='p1.1',page=1,quote='기초반')])]
        tm.attach(u,list(u),v,reading_map)
        self.assertIn('4월 13일',v[0]['schedule_note'])
        self.assertIn('4월 15일',v[0]['schedule_note'])
        self.assertEqual({z['page']for z in v[0]['spans']},{1,2})
        note(u,['4. 13.(목)','4. 14.(금)','4. 15.(토)'])
        self.assertIsNone(tm.differences(xs,u))
    def test_ends_assigned_to_dates(self):
        a='3월 21일(금) 07:00~19:00\n3월 22일(토) 08:00~18:00'
        self.assertTrue(tm.explicit_pairs(a,'3월 22일 오전 8시부터 오후 7시까지'))
        self.assertFalse(tm.explicit_pairs(a,'3월 22일 오전 8시부터 오후 6시까지'))
        self.assertFalse(tm.explicit_pairs(a,'3월 22일부터 3월 23일까지'))
    def test_open_outer_sides(self):
        row=lambda v:SimpleNamespace(cells=v)
        tab=SimpleNamespace(rows=[row([1,2,3,4])]+[row([None,2,3,None])for i in range(3)])
        self.assertEqual(rt.open_header_sides(tab),(0,3))
        tab.rows[1].cells[3]=4
        self.assertEqual(rt.open_header_sides(tab),(0,))
        tab.rows[1].cells[0]=1
        self.assertFalse(rt.open_header_sides(tab))
