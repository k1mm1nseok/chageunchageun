import unittest
from shared_reading import pairs,anchored_order
from reading_order import link_order
from copy import deepcopy

def rows():
    return [dict(role='준비물',text=f'보호자가 {i}번째 서류를 준비해요.',spans=[dict(page=i//10+1,id=f'p1.{i}:u1')],proposal=i)for i in range(1,10)]

class KeepFacts(unittest.TestCase):
    def test_skip_unrelated(self):
        a=dict(n=1,line=dict(role='조건',ids=[1,2],t='보호자가 먼저 신청서를 작성해야 해요.'))
        b=deepcopy(a);b['n']=2;b['line']['ids']=[3]
        self.assertFalse(pairs([a,b],1))
        b['line']['ids']=[2,3];b['line']['t']+=' 주민센터에 본인이 내세요.'
        before=deepcopy([a,b])
        self.assertEqual([[1,2,[2]]],pairs([a,b],1))
        self.assertEqual(before,[a,b])
        b['line']['t']='회사 대표는 통장 사본을 준비하세요.'
        self.assertFalse(pairs([a,b],1))
    def test_reworded_in_place(self):
        original=rows()
        plan=dict(first=[2,1,3,4,5,6,7,8,9],situations=[])
        new=deepcopy(original)
        new[1]['text']='보호자가 서류 두 장을 준비해요.'
        expected=new[1]
        self.assertIs(expected,link_order(dict(lines=original,reading_order=plan),new,{id(expected):2})[0])
    def test_no_routing_by_words_alone(self):
        xx=rows()
        xx[1]['text']=xx[3]['text']
        plan=dict(first=[2,1,3,4,5,6,7,8,9],situations=[])
        self.assertIs(xx[1],link_order(dict(lines=xx,reading_order=plan),xx)[0])
    def test_move_full(self):
        xx=rows()
        xx[-1]['spans'][0]['id']='p1.2:u3'
        new=anchored_order(xx,{id(xx[-1])})
        self.assertIs(xx[-1],new[2])
        self.assertCountEqual(xx,new)
        xx[1]['subject']='부모'
        self.assertEqual(xx,anchored_order(xx,{id(xx[-1])}))
    def test_dont_break_references(self):
        xx=rows()
        xx[-1]['spans'][0]['id']='p1.2:u3'
        xx[2]['text']='다만, 이 경우에는 내지 않아도 돼요.'
        self.assertEqual(xx,anchored_order(xx,{id(xx[-1])}))
        xx[2]['text']='보호자는 작성하지 않아요.'
        xx[-1]['text']='그중 3명을 뽑아요.'
        self.assertEqual(xx,anchored_order(xx,{id(xx[-1])}))
