"""Only enable sheet projection if all columns and all unquoted matter survive."""
import unittest,copy
import tariff_grid as grid

def mock():
    tags=['시설','시간대','주중','휴일']
    v=[['연습실','08:00~09:00','2,300','5,800'],['연습실','10:00~11:00','2,500','6,000'],['열람실','12:00~18:00','8,000','9,100']]
    physical=[];rows=[]
    for i,entries in enumerate([tags]+v,1):
        rects=[]
        for j,word in enumerate(entries):
            b=[j*100,20*i,(j+1)*100,20*(i+1)]
            physical.append(dict(t=word,bbox=b))
            rects.append(b)
        if i>1:rows.append(rects)
    sheet=dict(title='공간 대여료',header_bottom=40,bbox=[0,20,400,100],columns=tags,rows=v,
               physical=physical,cell_boxes=rows,header_boxes=[q['bbox']for q in physical[:4]])
    sheet['spec']=grid.classify(sheet)
    return sheet
def data(t):
    s=t['title']+'\n'+'\n'.join(' '.join(r)for r in [t['columns']]+t['rows'])
    tokens=[(30,4,122,16,t['title'])]+[(v[0]+10,v[1]+3,v[2]-10,v[3]-3,z['t'])for z in t['physical'] for v in [z['bbox']]]
    p={'p1.1':dict(page=1,page_geometry={'width':400,'height':130},text=s)}
    return p,s,tokens
class Proof(unittest.TestCase):
    def test_display(self):
        t=mock()
        self.assertTrue(grid.intact(t))
        self.assertEqual(t['spec']['kind'],'rates')
        p,s,tokens=data(t)
        self.assertTrue(grid.proof(t,s,tokens))
        shown=grid.fold(p,{1:t})
        units,draft,guide=grid.compile_tariffs(shown)
        self.assertEqual(draft['semantic_review']['rows'],3)
        self.assertEqual(len(guide['lines']),1)
        self.assertEqual(draft['items'][0]['clauses'][2]['typed_fields']['fields']['fees'],[['주중','8,000'],['휴일','9,100']])
        self.assertNotIn('원',draft['items'][0]['clauses'][1]['text'])
    def test_reverse_prices_reject(self):
        t=mock();p,s,tokens=data(t)
        tokens[7],tokens[8]=tokens[7][:-1]+tokens[8][-1:],tokens[8][:-1]+tokens[7][-1:]
        self.assertFalse(grid.proof(t,s,tokens))
        v=t['rows'][0];v[-2],v[-1]=v[-1],v[-2]
        self.assertFalse(grid.intact(t))
        z=t['cell_boxes'][0];z[-2],z[-1]=z[-1],z[-2]
        self.assertFalse(grid.intact(t))
    def test_extra_note_or_warning(self):
        t=mock();p,s,tokens=data(t)
        self.assertFalse(grid.proof(t,s+'\n단, 신분증 지참.',tokens))
        p['p1.1']['extraction_warnings']=['확인할 부분 있음']
        self.assertFalse(grid.fold(p,{1:t}))
        p['p1.1']['text']+=' 9,000';p['p1.1'].pop('extraction_warnings')
        self.assertFalse(grid.fold(p,{1:t}))
    def test_same_name_variant(self):
        v={'columns':['품목','단위','요금','실내','실외','비고'],
          'rows':[['신발','1회','5,000','●','','일반'],['신발','1회','8,000','●','','고급'],['의자','1대','3,000','','●','사용자 반납']],
          'cell_boxes':[[[j,10*i,j+1,10*i+10]for j in range(6)]for i in range(3)]}
        v['spec']=grid.classify(v)
        self.assertEqual(grid.build_view(v,1)['who'],['신발','고급'])
        self.assertEqual(grid.build_view(v,1)['locations'],['실내'])
        self.assertNotIn('불가',grid.describe(grid.build_view(v,1)))
        v['rows'][0][-1]='고급'
        self.assertFalse(grid.classify(v))
        v['rows'][0][-1]='일반'
        v['rows'][2][-2]='○'
        self.assertFalse(grid.classify(v))
    def test_explicit_costs(self):
        self.assertEqual(grid.plain_note('재료비 사용자 부담'),'재료비는 이용하는 사람이 내요.')
        self.assertEqual(grid.plain_note('신분증 1개 포함'),'신분증 1개가 포함돼요.')
        self.assertEqual(grid.plain_note('단, 교재비 제외'),'단, 교재비 제외')
