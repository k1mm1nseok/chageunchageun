import unittest
from collections import Counter
import arrow_paths as p
class Arrows(unittest.TestCase):
    def setUp(self):
        self.boxes=[(x,y,x+40,y+30)for y in (10,65)for x in (10,70,130)]
        self.arr=[('▶',60,25),('▶',120,25),('▼',150,52),('◀',120,80),('◀',60,80)]
        self.names=['참가신청','심사','승인통보','수령','접수비 입금','시설계약']
        self.src=lambda b:self.names[self.boxes.index(b)]
    def test_single_directed_path(self):
        doc=p.connect(self.boxes,self.arr,self.src)
        self.assertEqual([p.labels(d)for d in doc],[['참가신청','심사','승인통보','시설계약','접수비입금','수령']])
        for d in (list(reversed(self.arr)),[self.arr[i]for i in (0,3,4,1,2)]):
            self.assertEqual(doc,p.connect(self.boxes,d,self.src))
        rev=[({'▶':'←','◀':'→','▼':'↑'}[g],x,y)for g,x,y in self.arr]
        self.assertEqual(p.labels(doc[0])[::-1],p.labels(p.connect(self.boxes,rev,self.src)[0]))
    def test_no_unprinted_order(self):
        for arr in (self.arr+[('▲',30,52)],self.arr+[('▼',90,52)],self.arr+[self.arr[0]],self.arr[:-1]+[('▶',60,80)]):
            self.assertEqual(p.connect(self.boxes,arr,self.src),[])
    def test_two_readings(self):
        g=p.connect(self.boxes,self.arr,self.src)[0]
        w=[(*b,self.src(b))for b in self.boxes]+[(x-3,y-3,x+3,y+3,k)for k,x,y in self.arr]
        self.assertTrue(p.check(g,w))
        self.assertFalse(p.check(g,w[1:]))
        self.assertFalse(p.check(g,w+[(60,50,68,56,'그런데')]))
        self.assertFalse(p.check(g,w[:-1]+[(30,80,35,88,'◀')]))
        self.assertFalse(p.check(g,w[:-1]+[(57,77,63,83,'▶')]))
    def test_contiguous_characters(self):
        g=p.connect(self.boxes,self.arr,self.src)[0]
        raw=' '.join(self.names)+''.join(z[0]for z in self.arr)
        self.assertEqual(p.locate('계획'+raw+'확인',p.counter(g)),p.flat(raw))
        # The first character of the first box and next heading are
        # identical. Even the shifted interval matches: never guess.
        self.assertIsNone(p.locate('계획'+raw+'참고',p.counter(g)))
        self.assertIsNone(p.locate(raw+raw,p.counter(g)))
        self.assertIsNone(p.locate(raw.replace('◀','▶'),p.counter(g)))
        self.assertIsNone(p.locate(raw.replace('입금','미입금'),p.counter(g)))
    def test_forward_passage_only(self):
        names=['공지','서류심사','참가계약','참가비입금','진행회의','행사시작']
        old='참가비를 입금하고 참가계약을 진행해요.'
        t='참가계약을 진행하고 참가비를 입금해요.'
        self.assertEqual(p.proposal(old,t,names),(t,[3,2],[2,3]))
        self.assertIsNone(p.proposal(t,old,names))
        self.assertIsNone(p.proposal('참가비를 입금하기 전에 참가계약을 진행해요.',t,names))
        self.assertIsNone(p.proposal('온라인에서 '+old,t,names))
        self.assertIsNone(p.proposal('행사 시작 후 참가계약을 진행해요.',t,names))
        self.assertIsNone(p.proposal(old,'참가계약을 진행하고 행사 시작 전에 참가비를 입금해요.',names))
        self.assertIsNone(p.proposal(old,'서류 심사를 진행하고 참가비를 입금해요.',names))
