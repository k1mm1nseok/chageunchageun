import step_frames as sf
import unittest,copy
class Direction(unittest.TestCase):
    def setUp(self):
        self.values=[['신청','학생','-'],['서류 심사','담당자','접수 후 3일 내'],['결정','학교','심사 후 5일 내 (2일 연장 가능)']]
        self.rect=[];self.words=[]
        for i,vs in enumerate(self.values):
            x=1+i*56
            cols=[[x,y,x+45,y+25]for y in(10,35,60)]
            self.rect.append(dict(cells=cols,box=[x,10,x+45,85],values=vs))
            self.words.extend((a+2,b+2,c-1,d-3,t)for (a,b,c,d),t in zip(cols,vs))
            if i<2:self.words.append((x+49,13,x+51,18,'→'))
        self.lines=['신청 → 서류 심사 → 결정','학생 담당자 학교','- 접수 후 3일 내 심사 후 5일 내 (2일 연장 가능)']
        self.p={'foo':dict(text='\n'.join(self.lines),page=2,layout_evidence=[dict(text=t,bbox=[3,13+i*25,155,20+i*25])for i,t in enumerate(self.lines)])}
    def test_paths(self):
        self.assertEqual(sf.grouped(self.rect),[self.rect])
        self.assertTrue(sf.check(self.rect,self.words))
        sf.attach(self.p,[(2,self.rect)])
        u={'a':dict(source='foo',kind='text',text=self.lines[0]),'b':dict(source='foo',kind='text',text='\n'.join(self.lines[1:]))}
        sf.bind(u,self.p)
        self.assertEqual(u['a']['printed_steps'],u['b']['printed_steps'])
        req={};sf.guidance(req,u,{'a':[21],'b':[22]},list(u))
        self.assertEqual(req['세로칸절차']['표'][0]['ids'],[21,22])
        self.assertTrue(sf.error(list(u.values()),'서류 심사는 2일 연장할 수 있어요.'))
        self.assertFalse(sf.error(list(u.values()),'학교는 5일 안에 결정해요. 2일 더 늘릴 수 있어요.'))
    def test_bad(self):
        self.assertFalse(sf.check(self.rect,self.words[:-1]))
        self.assertFalse(sf.check(self.rect,[v for v in self.words if v[-1]!='→']))
        self.p['foo']['text']+='xxx'
        self.p['foo']['layout_evidence'][1]['text']='학교'
        sf.attach(self.p,[(2,self.rect)])
        self.assertNotIn('step_chains',self.p['foo'])
        broken=copy.deepcopy(self.rect);broken[1]['cells'][0][1]+=2
        self.assertFalse(sf.grouped(broken))
        self.rect[-1]['values'][-1]='정해지지 않음'
        self.assertFalse(sf.grouped(self.rect))
