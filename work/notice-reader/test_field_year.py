from unittest import TestCase
import field_year as fy
class Year(TestCase):
    def setUp(self):
        self.doc="다음 내용으로 신청합니다.\n신청일자         년    월    일\n 신청인"
        self.line=dict(text='3. 신청일자 : 2031년 월 일',confidence=.5,box=[.085,.312,.38,.018])
        self.words=[dict(text=a,box=[l,.312,r,.329])for a,l,r in [('신청일자',.12,.21),('년',.30,.32),('월',.366,.387),('일',.442,.464)]]
    def route(self,alt=None,allowed=True):
        def proof(box,value,n):
            self.assertEqual(value,'2031');self.assertEqual(box,self.words[1]['box'])
            return allowed
        return fy.attach(self.doc,self.words,[self.line],alt or [self.line],proof)
    def test_native_ocr_year(self):
        value,record,moved,changes=self.route()
        self.assertEqual(value.count('신청일자'),1)
        self.assertIn('2031년 월',value)
        self.assertEqual(record,moved)
        self.assertEqual(record[0]['confidence'],.5)
        self.assertEqual(record[0]['box'],self.line['box'])
        self.assertEqual(changes[0]['checks'],3)
    def test_unlabelled(self):
        self.doc='   년    월    일';self.words=self.words[1:]
        self.line=dict(text='2031년',box=[.25,.312,.07,.018],confidence=.99)
        result=fy.attach(self.doc,self.words,[self.line],[self.line],lambda *a:True)
        self.assertEqual(result[0].strip(),'2031년    월    일')
    def test_conflict(self):
        v=self.route([dict(self.line,text='3. 신청일자 : 2037년 월 일')])
        self.assertEqual(v,(self.doc,[self.line],[],[]))
        self.assertEqual(self.route(allowed=False)[0],self.doc)
    def test_digit_present(self):
        self.doc=self.doc.replace('년','1992년')
        self.assertEqual(self.route()[0],self.doc)
    def test_repeated(self):
        self.doc=self.doc+'\n신청일자 년 월 일'
        self.assertEqual(self.route()[0],self.doc)
    def test_unrelated(self):
        self.words.append(dict(text='별도',box=[.61,.31,.7,.33]))
        self.assertEqual(self.route()[0],self.doc)
    def test_notice(self):
        for k in ['마감일자','출생일자','신고기한','신청 마감','신청 기간']:
            self.line.update(text=k+' : 2031년 월 일')
            self.assertFalse(fy.locate(self.line,[dict(self.words[0],text=k)]+self.words[1:]))
