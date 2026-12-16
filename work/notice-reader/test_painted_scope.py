"""Scope is printed twice, as PDF shapes and as matching text columns."""
from types import SimpleNamespace
from copy import deepcopy
import unittest
import painted_scope as ps
import binding_facts
import reading_map

def sample():
    page=SimpleNamespace(width=1000,height=1000,rects=[],images=[],curves=[],edges=[])
    lines=[];qs=[];seq=0
    for i,(y,z,items)in enumerate([(20,280,['악기 수리']),(320,850,['음향 장비','녹음 지원'])]):
        page.curves.append(dict(x0=22,x1=230,top=y,bottom=z,fill=True))
        cost='55만원'if not i else '26만원'
        lines.extend([dict(text='팀당 최대',bbox=[50,y+22,180,y+42]),dict(text=cost,bbox=[50,y+76,170,y+100])])
        for j,h in enumerate(items):
            top=y+j*260
            page.edges.append(dict(x0=266,x1=960,top=top,orientation='h'))
            heading='①②③'[seq]+' '+h
            lines.append(dict(text=heading,bbox=[269,top+20,560,top+54]))
            body='□ 내용 확인'
            lines.append(dict(text=body,bbox=[277,top+70,560,top+95]))
            src=heading+'\n'+body if j else '팀당 최대    '+heading+'\n'+cost+'    '+body
            seq+=1;qs.append(('p1.'+str(seq),dict(text=src,page=1)))
    return page,lines,qs

def linked():
    p,lines,q=sample()
    data=ps.align(q,ps.panel_shapes(p,lines))
    u={k+':u1':dict(source=k,text=g['text'].split('□')[0].strip(),page=1,kind='text')for k,g in data.items()}
    ps.bind(u,data)
    return data,u

class PositionedControls(unittest.TestCase):
    def test_two_way_check(self):
        p,ls,q=sample()
        for r in (p,):
            s=ps.panel_shapes(r,ls)
            v=ps.align(q,s)
            self.assertEqual(len(v),3)
            self.assertEqual(v['p1.3']['measure_band']['amount'],'26만원')
            self.assertEqual(v['p1.2']['measure_band']['members'],['p1.2','p1.3'])
            self.assertEqual(v['p1.1']['measure_band']['amount'],'55만원')
            self.assertIn('악기 수리',v['p1.1']['printed_order'])
        for before,after in [('팀당','개인당'),('녹음','음악'),('내용','내용 제외')]:
            p2=deepcopy(q)
            for k,t in p2:t['text']=t['text'].replace(before,after)
            self.assertIsNone(ps.align(p2,s))
    def test_borders_and_order(self):
        p,ls,q=sample();p.edges.pop()
        self.assertFalse(ps.panel_shapes(p,ls))
        p,ls,q=sample();p.curves[1]['bottom']=565
        self.assertFalse(ps.panel_shapes(p,ls))
        p,ls,q=sample();ls[-2]['text']='④ 예외'
        self.assertFalse(ps.panel_shapes(p,ls))
        p,ls,q=sample();p.images=[1]
        self.assertFalse(ps.panel_shapes(p,ls))
        p,ls,q=sample();ls.append(dict(text='별도',bbox=[100,168,250,198]))
        self.assertFalse(ps.panel_shapes(p,ls))
    def test_crossed_amount(self):
        p,u=linked()
        rate=u['p1.2:u1']['printed_scope']
        self.assertTrue(ps.errors(list(u),u,'녹음 지원은 최대 55만원이에요.'))
        self.assertTrue(ps.errors(['p1.3:u1'],u,'녹음 지원은 최대 26만원이에요.'))
        self.assertFalse(ps.errors(list(u),u,'녹음 지원은 최대 26만원이에요.'))
        src=ps.checked_offer(rate,list(u),u,reading_map)
        self.assertTrue(src)
        self.assertIn('녹음 지원',src['text'])
        self.assertIn('음향 장비',src['text'])
        self.assertNotIn('55',src['text'])
        self.assertEqual(set(v['id']for v in src['spans']),set(rate['titles']))
    def test_cannot_borrow_unsupported_item(self):
        p,u=linked()
        rate=u['p1.2:u1']['printed_scope'];rate['notes']=['missing']
        self.assertIsNone(ps.checked_offer(rate,list(u),u,reading_map))
        rate['notes']=[];rate['rate']='팀당최대999만원'
        self.assertIsNone(ps.checked_offer(rate,list(u),u,reading_map))
