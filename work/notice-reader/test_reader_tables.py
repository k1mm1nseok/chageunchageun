import unittest
from reader_tables import attach
class PrintedLists(unittest.TestCase):
    def setUp(self):
        self.src='전달 장소   주 소\n센터A 안내실   동산구 앞길 1\n센터B 안내실   계곡구 큰길 2\n센터C 안내실   화교구 풀길 3'
        self.demo='각 센터 안내실에서 받아요. 주소는 센터A 동산구 앞길 1, 센터B 계곡구 큰길 2, 센터C 화교구 풀길 3이에요. 신분증이 필요해요.'
        self.a=['구분','성인 및 보호자','어린이']
        self.pairs=[['기본시간 3시간 이하','200원','100원'],['기본시간 4시간 이하','300원','130원']]
        self.u={i:dict(table_cells=dict(columns=self.a,cells=c)) for i,c in enumerate(self.pairs)}
        self.s=[dict(id=i,quote='\n'.join(h+': '+z for h,z in zip(self.a,c))) for i,c in enumerate(self.pairs)]
        self.t='시간에 따라 달라요. 기본시간 3시간 이하는 성인·보호자 200원, 어린이 100원이에요. 4시간 이하는 각각 300원, 130원이에요. 수요일은 쉬어요.'
    def result(self,text=None,addr=False):
        ln=dict(text=text or self.t,spans=[dict(id='k',quote=self.src)]if addr else self.s)
        attach([ln],self.u)
        return ln.get('display_table')
    def test_address_rows(self):
        out=self.result(self.demo,True)
        self.assertEqual(out['rows'][1]['cells'],['센터B 안내실','계곡구 큰길 2'])
        self.assertEqual(out['after'],'신분증이 필요해요.')
        for t in [self.demo.replace('2,','4,'),self.demo.replace('센터B','센터A'),self.demo.replace('안내실','사무실'),self.demo.replace(' 1,',' 1(월요일만),')]:
            self.assertFalse(self.result(t,True))
    def test_mandatory_order(self):
        self.assertEqual(self.result()['rows'][1]['cells'],self.pairs[1])
        for t in ['300원, 135원','130원, 300원','300원부터, 130원','300원, 주말만 130원']:
            self.assertFalse(self.result(self.t.replace('300원, 130원',t)))
        self.assertFalse(self.result(self.t.replace('이하는','미만은')))
        self.assertFalse(self.result(self.t.replace('·',' 또는 ')))
    def test_source_proof(self):
        self.s[1]['quote']=self.s[1]['quote'].splitlines()[0]
        self.assertFalse(self.result())
