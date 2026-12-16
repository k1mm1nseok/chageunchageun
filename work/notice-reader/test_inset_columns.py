import unittest
from inset_columns import section,collect,frames,plan,content
from panel_flow import compact
class Fake:
    width=600;height=800
    def __init__(self):
        self.curves=[];self.rects=[]
        for x in [22,310]:
            self.curves.append(dict(x0=x,x1=x+268,top=157,bottom=712,height=555,width=268,fill=True))
        self.chars=[];self.rows=[]
        def push(x,y,s):
            self.rows.append(dict(text=s.replace('작업','작 업'),bbox=[x,y,x+len(s)*9,y+12]))
            self.chars.extend(dict(text=c,x0=x+9*i,x1=x+9*(i+1),top=y,bottom=y+12)for i,c in enumerate(s))
        push(75,35,'아래 안내사항을 모두 읽어 보세요. 안전하게 활동해요.')
        for i,(l,r)in enumerate(zip(
            ['설비 관리','모든 작업을 잠시 멈추세요.','기계가 갑자기 움직일 수 있어요.','고장이 났다면 알리세요.','수리는 기술자에게 맡기세요.','관리자에게 작업이 끝난 것을 알려주세요.'],
            ['행사 참여','번호표를 먼저 확인하세요.','시간이 지나면 참여할 수 없어요.','비가 오면 행사는 연기됩니다.','행사 장소에는 음식물을 가져가지 마세요.','나갈 때는 안내를 따라주세요.'])):
            push(32,180+i*45,l);push(325,180+i*45,r)
        push(65,750,'모두 안전하게 돌아가요. 다음에도 함께해요.')
        self.text='\n'.join('    '.join(z['text'].replace('작 업','작업') for z in self.rows if z['bbox'][1]==y)for y in sorted(set(r['bbox'][1] for r in self.rows)))
def use(p,obs=None):return plan(p.rows,600,800,p.text,collect(p),obs or [])
class Inset(unittest.TestCase):
    def test_reject_cut(self):
        self.assertIsNone(section(290,170,310,188,160,680,300))
        p=Fake();p.chars.append(dict(text='글',x0=299,x1=305,top=201,bottom=212))
        self.assertFalse(use(p))
        p=Fake();p.rects=p.curves[:1];p.curves=[]
        self.assertFalse(frames(p))
    def test_flow(self):
        p=Fake();self.assertEqual(len(frames(p)),1)
        # Realistic line density
        for i in range(5):
            y=500+26*i;text='모두 확인 후 들어오세요.'
            p.rows.insert(-1,dict(text=text,bbox=[325,y,516,y+12]))
            p.chars.extend(dict(text=c,x0=325+9*j,x1=334+9*j,top=y,bottom=y+12)for j,c in enumerate(text))
        p.text=p.text.rsplit('\n',1)[0]+('\n'+text)*5+'\n'+p.text.split('\n')[-1]
        h=use(p);self.assertTrue(h)
        z=content(h);txt='\n'.join(s for s,_ in z)
        self.assertEqual(sorted(compact(txt)),sorted(compact(p.text)))
        self.assertLess(txt.index('맡기세요'),txt.index('행사 참여'))
        self.assertEqual((z[0][1]['column'],z[-1][1]['column']),(3,4))
        self.assertNotIn('작 업',txt)
        self.assertFalse(use(p,[dict(rows=['안전 기준'])]))
        self.assertFalse(use(p,[dict(cells=[dict(bbox=[26,320,536,351])])]))
        p.chars[0]['text']='혀'
        self.assertFalse(use(p))
