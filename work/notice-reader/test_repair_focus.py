import unittest,repair_focus as r
from types import SimpleNamespace

class Focus(unittest.TestCase):
    def test_ambiguous(self):
        b=SimpleNamespace(index={1:[10,11],2:[12]},labels={10:'창구로 직접 찾아오세요',11:'대리인은 미리 예약을 해야 합니다.',12:'그 밖의 일정은 별도 공고'})
        lines=[dict(text='창구로 오세요.',spans=[dict(id='X',quote=b.labels[10])]),dict(text='그 밖의 일정은 따로 알려요.',spans=[dict(id='Y',quote=b.labels[12])])]
        tg=[dict(n=3,read_again=dict(ids=[10,11])),dict(n=4,read_again=dict(ids=[11])),dict(n=5,style=True)]
        jobs=[dict(n=n,line=dict(t='예약 없이 대리인은 장갑을 가져가세요. 2040년 7월 12일입니다.'))for n in [3,4]]
        jobs.append(dict(n=5,style=0))
        data={};res=dict(lines=lines)
        self.assertTrue(r.prepare(data,tg,jobs,b,['X','Y'],res))
        self.assertEqual(data['retained'],[x['text']for x in lines])
        self.assertEqual(tg[0]['같은근거'],[1])
        self.assertNotIn('같은근거',tg[1])
        self.assertEqual(tg[2],dict(n=5,style=True))
        self.assertIn('대리인은',tg[0]['원문실마리'])
        for w in tg[0]['원문실마리']:self.assertIn(w,b.labels[11])
        self.assertNotIn('장갑',str(tg))
        self.assertNotIn('2040',str(tg))
        self.assertNotIn('예약 없이',str(tg))
        self.assertEqual(len(lines),2)
    def test_no_approximate_match(self):
        b=SimpleNamespace(index={1:[10,11]},labels={10:'아동만 가능',11:'어른만 가능'})
        self.assertFalse(r.retained(b,['x'],[dict(spans=[dict(id='x',quote='가능')])]))
