"""A new physical row renderer cannot drop a condition or borrow another column."""
import unittest
from copy import deepcopy
from matrix_navigator import reference
class Projection(unittest.TestCase):
    def setup(self,keys=('가','나','다'),cols=None):
        cols=cols or ['대상','한 달','한 해']
        vals=[[s,str(j*3000),'-' if j==2 else str(j*36000)]for j,s in enumerate(keys,1)]
        table=dict(method='physical_numeric_bands',page=1,rows=vals,columns=cols,
            cell_boxes=[[[0,1,2,3]for x in r] for r in vals])
        self.table=table
        self.u={'x:u1':dict(text='단위 : 원',page=1,source='x')}
        passage=dict(text='단위 : 원',page=1,table_context=[table])
        self.result=dict(passages={'x':passage},items=[dict(clauses=[])])
        self.lines=[dict(text='같은 줄에서 한 달과 한 해 기준을 확인하세요.',role='사용 방법')]
        self.cs=self.result['items'][0]['clauses']
        for i,row in enumerate(vals):
            k=f'x:t0r{i}';pairs=list(zip(cols,row));q='\n'.join(a+': '+b for a,b in pairs)
            self.u[k]=dict(text=q,table_cells=dict(cells=list(row),columns=list(cols)),source='x',page=1)
            self.cs.append(dict(state='generated',sources=['x'],direct_sources=['x'],fact_ids=[k],
                                typed_fields=dict(kind='matrix',fields=pairs)))
            self.lines.append(dict(role='내용',text=' '.join(a+' '+b for a,b in pairs),spans=[dict(id=k,ref='x',page=1,quote=q)]))
    def get(self):return reference(self.result,self.u,self.lines)
    def test_all(self):
        self.setup();v=self.get()
        self.assertEqual(v['replace'],[1,2,3]);self.assertEqual(v['number_start'],1)
        self.assertEqual(v['records'][1]['cells'][-1],'-')
        self.assertEqual(v['unit']['label'],'원')
    def test_instruction(self):
        self.setup();self.lines[1]['text']+=' 중복으로 신청할 수 없어요.'
        self.assertEqual(self.get()['replace'],[2,3])
    def test_repeated_key(self):
        self.setup(['처음','두 번째','처음']);self.assertFalse(self.get())
    def test_ambiguous_column(self):
        self.setup(cols=['인원','기준','기준']);self.assertFalse(self.get())
    def test_money(self):
        self.setup();self.table['rows'][0][1]='805';self.assertFalse(self.get())
        self.setup();self.cs[2]['typed_fields']['fields'][-1]=['한 해','833'];self.assertFalse(self.get())
        self.setup();self.u['x:t0r1']['text']+='\n신청 후 적용';self.assertFalse(self.get())
    def test_missing_proof(self):
        self.setup();self.cs.pop();self.assertFalse(self.get())
        self.setup();self.u['x:t0r2']['source_quality']='unclear';self.assertFalse(self.get())
        self.setup();self.cs[1]['checks']=['unit'];self.assertFalse(self.get())
        self.setup();self.table['cell_boxes'][0][2]=None;self.assertFalse(self.get())
        self.setup();self.table['rows'][2][1]=None;self.assertFalse(self.get())
    def test_other_context(self):
        self.setup();self.lines[1]['when_needed']='문의';self.assertFalse(self.get())
        self.setup();self.result['passages']['x']['table_context'].append(dict(self.table));self.assertFalse(self.get())
    def test_unproved_unit(self):
        self.setup();self.u['x:u1']['text']='단위 : 천원';self.assertIsNone(self.get()['unit'])
