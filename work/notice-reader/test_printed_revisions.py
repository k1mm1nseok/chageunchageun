import unittest
from types import SimpleNamespace
from printed_revisions import detect,project,attach,compact

class OriginalInkTests(unittest.TestCase):
    def make(self,left='12. 9. 13:20',right='12. 11. 09:30',y=4.2,colour=(.1,.2,.9),distance=4):
        def text(s,x,ink):
            return [dict(text=c,x0=x+6*i,x1=x+6*i+6,top=0,bottom=10,non_stroking_color=ink)for i,c in enumerate(s)]
        l=len(left)*6
        return SimpleNamespace(lines=[dict(x0=0,x1=l,top=y,bottom=y,width=l,height=0,linewidth=.4,stroke=True)],
             chars=text(left,0,(.14,))+text(right,l+distance,colour))
    def test_adjacent_amount_and_date(self):
        for a,b in [('12. 9. 13:20','12. 11. 09:30'),('2027년 2월 1일 ~ 3월 4일','2027년 2월 1일 ~ 3월 8일'),
                    ('13:30','15:00'),('164,000원','165,000원'),('20만원','28만원'),('80%','60%')]:
            with self.subTest(a=a):
                item,=detect(self.make(a,b))
                self.assertEqual((item['cancelled'],item['active']),(compact(a),compact(b)))
    def test_not_underlines_rules_amount_columns_or_unrelated(self):
        for page in (self.make(y=7.3),self.make(y=9.1),self.make(y=.2),self.make(colour=(0.,)),
                     self.make('3.5.','17:00'),self.make('일반 신청자','대리인'),self.make(distance=48),
                     self.make('8만원','700%'),self.make('30,000원','40,000원부터50,000원')):
            self.assertEqual(detect(page),[])
    def test_both_cancelled(self):
        p=self.make('12:15','13:00')
        p.lines.append(dict(p.lines[0],x0=34,x1=64))
        self.assertEqual(detect(p),[])
    def stack(self):
        pair=detect(self.make())
        txt='전달 12. 9. 13:20  12. 11. 09:30'
        return [txt],[dict(page=1,kind='layout_lines',lines=[dict(text=txt)],strike_pairs=pair),
                      dict(page=1,columns=['방식','마감'],rows=[txt.split(' ',1)])]
    def test_native_table_projection(self):
        pages,records=self.stack()
        audit=project(pages,records,{})
        self.assertEqual(pages,['전달 12. 11. 09:30'])
        self.assertEqual(records[-1]['rows'][0][1],'12. 11. 09:30')
        raw=dict(page=1,text=pages[0]);attach({'p1.1':raw},audit)
        self.assertIn('13:20',raw['printed_revisions'][0]['cancelled'])
    def test_conservative(self):
        for i in range(6):
            pages,records=self.stack()
            if i==0:pages[0]+='\n'+pages[0]
            if i==1:records[0]['lines'][0]['text']='원문 다름'
            if i==2:records[0]['column_plan']={'part':1}
            if i==3:pages[0]='변경 전      변경 후\n'+pages[0]
            if i==4:records[-1]['rows'][0][1]='12.9.13:20'
            raw=repr((pages,records))
            self.assertFalse(project(pages,records,{1:{}} if i==5 else {}),i)
            self.assertEqual(repr((pages,records)),raw)
    def test_mixed_ocr_only_native(self):
        pages,records=self.stack();suffix='\n\n[사진에서 추가로 읽은 글자]\n표지 사진 12월'
        pages[0]+=suffix
        self.assertTrue(project(pages,records,{1:{'mixed_native_ocr':True}}))
        self.assertTrue(pages[0].endswith(suffix))
        pages,records=self.stack()
        pages[0]+=suffix+' 12.9.13:20'
        self.assertFalse(project(pages,records,{1:{'mixed_native_ocr':True}}))
