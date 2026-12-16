import unittest
import form_responsibility as fr
import source_matrix as matrix
def example():
    data=[]
    def put(x,y,s,w=30,h=20):data.append(dict(text=s,bbox=[x,y,x+w,y+h]))
    for i,n in enumerate(('사무명','청구인이 제출할 서류','담당 공무원 확인 사항','수수료')):put(30*i,0,n)
    put(0,20,'가입');put(0,40,'변경');put(0,60,'해지')
    put(30,20,'최근 사진',22);put(30,40,'변경 사유서',22);put(30,60,'반환 청구서',22)
    put(52,20,'※ 원본 필요',8,60)
    put(60,20,'거주확인서');put(60,60,'등록정보')
    put(90,20,'면제',30,40);put(90,60,'700원')
    return dict(kind='cell_grid',page=4,bbox=[0,0,120,80],cells=data)
def split(rec):
    def part(rows):return dict(page_geometry={'width':120},page=rec['page'],text=' '.join(q['text']for q in rows),layout_cells=rows)
    return {'a':part(rec['cells'][:6]),'b':part(rec['cells'][6:])}
class Form(unittest.TestCase):
    def test_role_column(self):
        r=example()
        orig=split(r)
        p=fr.apply(orig,[r])
        self.assertEqual(list(p),['a'])
        self.assertEqual(p['a']['printed_parts'],['a','b'])
        self.assertEqual(p['a']['text'],orig['a']['text']+'\n'+orig['b']['text'])
        tab=p['a']['table_context'][0]
        u=dict(matrix.table_rows(tab))
        self.assertEqual([v['responsibility']['check'] for v in u.values()],['거주확인서','','등록정보'])
        self.assertTrue(all('원본 필요' in q['text'] for q in u.values()))
        self.assertNotIn('700원',u[1]['text'])
        self.assertNotIn('면제',u[2]['text'])
        self.assertIn('반환 청구서',u[2]['text'])
        obj={}
        fr.hint(obj,u,{0:[31],1:[32],2:[33]},[2])
        self.assertEqual(obj['서류담당구분']['신청별근거'][0]['업무'],'해지')
    def test_incomplete_bounds(self):
        for edit in ({'text':'수령인'}, {'bbox':[40,0,60,20]}, {'bbox':None}, {'text':None}):
            r=example();r['cells'][1].update(edit)
            self.assertFalse(fr.read_grid(r))
        r=example();r['cells'][-1]['bbox'][1]=43
        self.assertFalse(fr.read_grid(r))
    def test_do_not_displace_foreign_text(self):
        r=example();orig=split(r)
        orig['b']['text']+=' 여기에 유의사항이 더 있어요.'
        self.assertEqual(fr.apply(orig,[r]),orig)
        orig=split(r);orig['b']['ocr']=True
        self.assertEqual(fr.apply(orig,[r]),orig)
    def test_submit(self):
        u=dict(matrix.table_rows(fr.read_grid(example())))
        refs=[u[0]]
        for s in ('거주 확인서도 추가로 내야 해요.','가입할 때 거주확인서를 준비하세요.','본인이 거주확인서를 직접 제출해요.','수수료를 적는 칸이 있어요.'):
            self.assertTrue(fr.verify(refs,s),s)
        for s in ('사진을 제출하고 거주확인서는 담당자가 확인해요.','거주확인서는 제출할 필요가 없어요.','거주확인서는 담당자가 확인하고 사진은 본인이 내세요.','거주확인서는 내지 않아도 돼요.'):
            self.assertFalse(fr.verify(refs,s),s)
        s='정보 조회에 동의하지 않으면 거주확인서를 내세요.'
        self.assertTrue(fr.verify(refs,s))
        refs.append({'text':'공동 이용 미동의 시 청구인이 직접 거주확인서를 제출합니다.'})
        self.assertFalse(fr.verify(refs,s))
        self.assertTrue(fr.verify(refs,'거주확인서를 내세요.'))
        self.assertTrue(fr.verify(refs,'동의하지 않으면 직접 내세요. 가입할 때 누구나 거주확인서를 제출하세요.'))
