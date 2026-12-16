import unittest
from measure_matrix import plan
from copy import deepcopy

class MergedRecords(unittest.TestCase):
    def case(self):
        heads=['지역명','분류','집계수','비율']
        data=[['강변','가','2','20%'],['강변','나','8','80%'],['광장','가','6','60%'],['광장','나','4','40%']]
        lines=[' '.join(heads)]+[' '.join(row[int(i%2):])for i,row in enumerate(data)]
        p=dict(text='\n'.join(lines),page=1)
        boxes=[[[0,10+i//2*20,10,30+i//2*20]]+[[10*j,10+i*10,10*j+10,20+i*10]for j in range(1,4)]for i in range(4)]
        t=dict(method='merged_cell_rectangles_and_header_paths',rows=data,columns=heads,cell_boxes=boxes,
            header_boxes=[[j*10,0,j*10+10,10]for j in range(4)],physical_text=heads+[v for i,r in enumerate(data)for v in r[int(i%2):]])
        return p,t
    def test_multi_axis_adjacent_values(self):
        p,t=self.case()
        y=plan(p,t,{'a':p})
        self.assertEqual(len(y),4)
        self.assertEqual(y[1]['fields'],[('지역명','강변'),('분류','나'),('집계수','8'),('비율','80%')])
        self.assertEqual(y[2]['fields'][0][1],'광장')
        self.assertEqual(y[0]['key_columns'],2)
        self.assertIsNone(plan(p,t,{'a':p,'b':p}))
        self.assertIsNone(plan(p,t,{'a':dict(p,ocr=True)}))
    def test_reject_swap_of_values_or_owners(self):
        p,t=self.case()
        p['text']=p['text'].replace('2 20%','8 80%').replace('나 8 80%','나 2 20%')
        self.assertIsNone(plan(p,t,{'a':p}))
        p,t=self.case()
        t['cell_boxes'][1][0][3]+=10
        self.assertIsNone(plan(p,t,{'a':p}))
    def test_wrong_label_with_matching_numeric_order(self):
        p,t=self.case()
        p['text']=p['text'].replace('강변','강호').replace('광장','강변').replace('강호','광장')
        self.assertIsNone(plan(p,t,{'a':p}))
    def test_no_value_shared_across_records(self):
        p,t=self.case()
        t['cell_boxes'][0][-1][3]+=10
        self.assertIsNone(plan(p,t,{'a':p}))
    def test_avoid_unsupported_rules(self):
        p,t=self.case()
        t['rows'][0][1]='만 18세 이상'
        self.assertIsNone(plan(p,t,{'a':p}))
        p,t=self.case()
        p['text']=p['text'].replace('2 20%', '22 0%')
        self.assertIsNone(plan(p,t,{'a':p}))
