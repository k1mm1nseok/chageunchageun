from unittest import TestCase
from raster_fields import strips,relevant,anchored,join
from copy import deepcopy
class Bridges(TestCase):
    def setUp(self):
        self.native='작은 도서관 단체 신청\n  신청 서류 원본 부, 사본 부\n담당자에게 전달하세요.'
        self.words=[dict(text=t,box=[x,.242,x+.09,.264]) for t,x in zip(['신청','서류','원본','부,','사본','부'],[.12,.22,.35,.5,.59,.78])]
        self.row=dict(text='신청 서류 원본 1부, 사본 3부',confidence=1,box=[.1,.24,.8,.026])
        self.condition=dict(text='※ 첫 신청은 사진도 1장 제출',confidence=1,box=[.126,.27,.74,.021])
        self.rows=[self.row,self.condition]
    def join(self,other=None):
        return join(self.native,self.words,self.rows,self.rows if other is None else other,[self.condition])
    def test_missing_unit(self):
        self.assertTrue(relevant(self.native))
        new,whole,moved,log,bad=self.join()
        self.assertEqual(len(moved),2)
        self.assertEqual(len(whole),2)
        self.assertEqual(log[0]['notes'],1)
        self.assertEqual(len(bad),0)
        self.assertIn('원본 1부, 사본 3부\n※ 첫 신청은 사진도 1장 제출',new)
    def test_never_overwrite_printed_number(self):
        for q in ('서류 1부와 신청서 2부','보증금 4만원','금리 2.1%','참가비 월 1,000원'):
            self.assertFalse(anchored(q.replace('1','8'),q))
    def test_unsafe(self):
        base='제출할 서류 원본 부와 사본 부'
        for a in ('제출할 서류 원본 -2부와 사본 3부','제출할 서류 원본 2~5부와 사본 3부',
                  '제출할 서류 사본 2부와 원본 3부','제출할 서류 원본 1.2부와 사본 3부'):
            self.assertFalse(anchored(a,base))
        self.assertFalse(anchored('담당자 회신 2026년 월 일','담당자 회신 년 월 일'))
    def test_disputed(self):
        alt=deepcopy(self.rows)
        alt[0]['text']=alt[0]['text'].replace('3','8')
        native,_,moved,log,bad=self.join(alt)
        self.assertEqual(native,self.native)
        self.assertFalse(moved)
        self.assertTrue(bad)
        self.assertFalse(log)
    def test_note_needs_close_match(self):
        alt=deepcopy(self.rows);alt[1]['text']='※ 첫 신청은 사진도 2장 제출'
        self.assertEqual(self.join(alt)[2],[self.row])
        self.condition['box'][1]=.4
        self.assertEqual(self.join()[2],[self.row])
    def test_unique_band(self):
        self.native+='\n'+self.native
        self.assertFalse(self.join()[2])
    def test_numberless_labels(self):
        images='\n'.join(' 2 1 image 910 120 rgb 3 8 image no %d 0 600 600 113B'%i for i in range(8))
        self.assertEqual(strips(images),{2})
        self.assertFalse(strips(images.replace('910','57')))
