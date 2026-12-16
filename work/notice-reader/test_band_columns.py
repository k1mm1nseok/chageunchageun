from unittest import TestCase
import band_columns as bc, panel_flow as pf
import copy

class Flow(TestCase):
    def setUp(self):
        left=['모집대상','안내를 읽고 동아리 활동을 원하는','성인이면 신청할 수 있습니다.','단, 보호자 동행은 필요하지 않습니다.']
        right=['준비물','신청하는 사람의 사진 한 장과','처음 신청할 때는 신분증도 함께','준비하여 방문해 주시기 바랍니다.']
        self.rows=[dict(text='누구나 함께 하는 활동',bbox=[42,18,512,51]),
                   dict(text='함께 참여해 주세요.',bbox=[42,89,464,105])]
        for j,side in enumerate((left,right)):
            for i,t in enumerate(side):
                x=25+290*j;y=190+i*31
                self.rows.append(dict(text=t,bbox=[x,y,x+(55 if i==0 else 225),y+18]))
        self.rec=dict(lines=copy.deepcopy(self.rows))
        self.source='\n'.join(['누구나 함께 하는 활동','함께 참여해 주세요.']+['    '.join(k)for k in zip(left,right)])
    def plan(self,grids=None):
        return bc.plan(self.rows,600,800,self.source,self.rec,grids or [])
    def test_independent(self):
        actual=self.plan();self.assertTrue(actual)
        self.assertEqual(actual['verified_glyph_count'],len(pf.compact(self.source)))
        got=pf.blocks(actual)
        self.assertIn('모집대상',got[2][0])
        self.assertNotIn('신분증',got[2][0])
        self.assertIn('사진 한 장',got[3][0])
        self.assertEqual([3,3,1,2],[z['column']for t,z in got])
        self.assertEqual(got[2][1]['print_span'],[190,301])
    def test_reject_blending(self):
        self.assertIsNone(self.plan([[22,5,550,592]]))
        self.rec['lines'][3]['bbox'][2]=326
        self.assertIsNone(self.plan())
    def test_do_not_infer_a_word(self):
        self.rec['lines'][-1]['text']+='2'
        self.assertIsNone(self.plan())
        self.rec['lines']=self.rows;self.source+=' 1'
        self.assertIsNone(self.plan())
    def test_keeps_normal_tables(self):
        for old,new in [('준비물','평일'),('모집대상','토요일')]:
            self.source=self.source.replace(old,new)
            for row in self.rows+self.rec['lines']:row['text']=row['text'].replace(old,new)
        self.assertIsNone(self.plan())
    def test_never_break_header(self):
        self.rows[1]['bbox'][3]=191
        self.assertIsNone(self.plan())
