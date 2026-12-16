import unittest
import directory_grid as dg

class Directory(unittest.TestCase):
    def setUp(self):
        self.labels=['번호','센터명','위치','1시간마다','하루 이용료']
        self.sample=dict(prefix='요금표',bbox=[0,10,100,80],
            physical=[dict(box=[0,10,50,70],text='2,000'),dict(box=[50,10,100,70],text='100')])
        self.words=[(0,1,30,8,'요금표'),(5,12,18,20,'2,000'),(60,11,70,17,'100')]
        self.text='요금표\n 2,000     100'
    def test_binding(self):
        self.assertTrue(dg.prove(self.sample,self.words,self.text,100,120))
        for a in ['요금표 2,000 10',self.text+'*예외',self.text+'원']:
            self.assertFalse(dg.prove(self.sample,self.words,a,100,120))
    def test_moved(self):
        self.words[1]=(54,25,65,34,'2,000')
        self.assertFalse(dg.prove(self.sample,self.words,self.text,100,120))
    def test_refuse(self):
        self.assertEqual(dg.roles(self.labels),dict(name=1,address=2,prices=[3,4]))
        for bad in ['성명','담당자명','본인','전화번호']:
            self.assertFalse(dg.roles([self.labels[0],bad,*self.labels[2:]]))
        self.assertFalse(dg.roles(self.labels+['주소지']))
        self.assertFalse(dg.roles(self.labels+['담당자 연락처']))
        self.assertFalse(dg.roles(self.labels+['위치']))
    def test_prefix(self):
        inputs={'p1.1':{'page':1,'text':'바뀐 이용 요금','page_geometry':{'width':301}},'p1.2':{'page':1,'text':'요금 단위(단위: 원) 1 2 3'}}
        parts=[{'prefix':'바뀐 이용 요금\n※ 반드시 별도 등록(단위: 원)','rows':[['a']],'columns':['b']}]
        self.assertFalse(dg.link(inputs,parts))
        self.assertIsNone(dg.separate(inputs)[1])
        parts[0]['prefix']='바뀐 이용 요금\n(단위: 원)'
        self.assertTrue(dg.link(inputs,parts))
        prose,table=dg.separate(inputs)
        self.assertNotIn('dir_source',prose['p1.1'])
        q={'passages':prose}
        dg.attach(q,table)
        self.assertEqual(q['rate_directory']['rows'],1)
        self.assertEqual(q['passages']['p1.rates']['page'],1)
