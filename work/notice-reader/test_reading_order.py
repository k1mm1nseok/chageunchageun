import unittest
from reading_order import *
import copy
def accepted(count=12):
    return [dict(proposal=j,text=f'사용료는 {j}원이에요.',role='비용',spans=[dict(id=str(j))])for j in range(1,count+1)]
def fixture(xx,order=(4,2,8,1),secondary=(3,5,6,7,9,10,11,12)):
    return dict(purpose='이용',lines=xx,reading_order=dict(first=list(order),situations=[dict(topic='내는 돈',items=list(secondary))]))
def nums(xx):
    return [x['proposal']for x in xx if not x.get('when_needed')]

class Plan(unittest.TestCase):
    def test_route(self):
        xx=accepted()
        initial=copy.deepcopy(xx)
        rows=link_order(fixture(xx),xx)
        self.assertEqual([4,2,8,1],nums(rows))
        self.assertEqual(initial,xx)
        self.assertEqual(sorted([(x['text'],x['spans'])for x in xx]),sorted([(x['text'],x['spans'])for x in rows]))
    def test_proposal_missing(self):
        xx=accepted()
        valid=xx[2:]+[dict(proposal=-1,text='보완된 내용',role='비용',spans=[dict(id='100')])]
        rows=link_order(fixture(xx,order=[3,4,1,2,8,10],secondary=[7,5,6,9,11,12]),valid)
        self.assertNotIn(1,nums(rows))
        self.assertIn(-1,nums(rows))
        self.assertEqual(sorted(x['text']for x in valid),sorted(x['text']for x in rows))
    def test_unclear_route(self):
        xx=accepted()
        self.assertEqual(xx,link_order({},xx))
        self.assertEqual(xx,link_order(fixture(xx,[],[1,2,3,4,5,6,7,8,9,10,11,12]),xx))
        self.assertIn(5,nums(link_order(fixture(xx,[5,1,2,4,8]),xx)))
        self.assertIn(3,nums(link_order(fixture(xx,secondary=[True,False,9,3,3]),xx)))
    def test_keep_sensitive(self):
        xx=accepted()
        xx[2].update(role='신청 기간')
        xx[5].update(text='다만, 65세가 넘으면 내지 않아요.')
        xx[8].update(text='모든 이용자가 무료인 곳은 제외예요.',spans=[dict(id='8')])
        xx[9].update(source_note='필요하면 기준 날짜를 확인하세요.')
        self.assertTrue({3,6,9,10}<=set(nums(link_order(fixture(xx),xx))))
        self.assertEqual(len(xx),len(nums(link_order(dict(fixture(xx),purpose='안전'),xx))))
    def test_no_generated_title(self):
        xx=accepted();q=fixture(xx)
        q['reading_order']['situations'][0]['topic']='오늘만 무료'
        self.assertFalse(any(x.get('when_needed')for x in link_order(q,xx)))
        q['reading_order']['situations'][0]['topic']='연락할 곳'
        self.assertFalse(any(x.get('when_needed')=='연락할 곳'for x in link_order(q,xx)))
    def test_schema(self):
        from service import obj,STRING
        q=obj(dict(check=STRING))
        x=add_order(q)
        self.assertEqual(x['required'],['check','reading_order'])
        self.assertNotIn('reading_order',q['properties'])
        self.assertFalse(x['additionalProperties'])
