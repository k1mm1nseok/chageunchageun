import unittest
from copy import deepcopy
import page_frames as pf,source_matrix as sm
class Container(unittest.TestCase):
    def row(self,text,kind='text',**kw):
        return dict(text=text,kind=kind,page=1,source='a',**kw)
    def make(self,x=None,y=None):
        x=x or '이용하려는 사람은 관리사무소에 본인의 신분증을 가지고 방문해 주세요. 대리 신청은 할 수 없습니다.'
        y=y or '※ 본인이 학생이라면 접수하기 전에 본인의 사진이 인쇄된 학생증을 준비해 주세요.'
        b=[25,35,561,618]
        cb=x+'\n'+y
        u=dict(a=self.row(x),b=self.row(y),c=self.row(cb,'layout_cell',bbox=b,header_relationships_inferred=False))
        q=dict(a=dict(text=x+'\n'+y,page=1,page_geometry=dict(coordinate_system='original_pdf_points_top_left',width=600,height=800),layout_cells=[dict(text=cb,bbox=b)]))
        return u,q
    def test_aliases_back_to_all_physical_text(self):
        a,b=self.make();before=deepcopy(b)
        after=pf.collect(a,b)
        self.assertEqual(list(after),['a','b'])
        self.assertEqual(b['a']['layout_cells'],before['a']['layout_cells'])
        links=b['a']['verified_frame_links'][0]['links']
        self.assertEqual(''.join(pf.tight(a[k]['text'])[i:j]for k,i,j in links),pf.tight(a['c']['text']))
        self.assertEqual(pf.collect(after,b),after)
    def test_addition_or_omission_refuses(self):
        for word in ['신청','※','없습','사람','사진','본인의']:
            a,b=self.make()
            c=a['c']['text'].replace(word,'',1)
            b['a']['layout_cells'][0]['text']=a['c']['text']=c
            self.assertIn('c',pf.collect(a,b))
    def test_splits_and_quality(self):
        for patch in [dict(page=2),dict(kind='table_row'),dict(unresolved_columns=True),dict(column='right'),dict(parent_id='c'),dict(ocr=True)]:
            a,b=self.make();a['a'].update(patch);self.assertIn('c',pf.collect(a,b))
        a,b=self.make();a['a']['article']='학생';a['b']['article']='기관'
        self.assertIn('c',pf.collect(a,b))
        a,b=self.make();a['c']['bbox']=[20,20,500,500]
        self.assertIn('c',pf.collect(a,b))
    def test_number_shift_requires_an_independent_line_and_the_same_frame(self):
        h='참가자는 이용 전에 본인 확인을 해야 하며 보호자의 서명이 필요합니다.'
        alt='여름 체험 가능 연령은 7 ~ 15세 어린이'
        raw=h+'\n여름 체험 가능 연령은 7 ~ 세 어린이\n15'
        a,b=self.make(x=raw)
        a['a']['coordinate_reading_lines']=[alt];b['a']['coordinate_reading_lines']=[alt]
        self.assertEqual(sm.proof_text(a['a']),raw)
        original=h+'\n'+alt
        a['c']['text']=b['a']['layout_cells'][0]['text']=original+'\n'+a['b']['text']
        revised=pf.collect(a,b)
        self.assertNotIn('c',revised);self.assertEqual(sm.proof_text(revised['a']),original)
        self.assertEqual(revised['a']['text'],raw)
        for altered in [alt.replace('15','14'),alt.replace('7 ~ 15','15 ~ 7'),alt.replace('세','일'),alt.replace('7 ~ 15','7 / 15')]:
            a['a']['coordinate_reading_lines']=[altered]
            self.assertIn('c',pf.collect(a,b))
