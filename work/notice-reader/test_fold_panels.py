"""Invariant tests use fictional panel text, not a published notice."""
import unittest
from types import SimpleNamespace as NS
from copy import deepcopy
from collections import Counter
import fold_panels as fp
from spread_geometry import digest,coincident,decorative

def page(note="연락 02-6611-8899",banner="공동 작업방",mark=0):
    def bit(s,x,y,w,h=12):
        return dict(text=s,bbox=[x,y,x+w,y+h])
    left=[bit('장소 이용 안내',30,10,130,17)]
    for i,s in enumerate(['대관', '출입', '숙지', '퇴실','정리']):
        y=55+80*i
        left+=[bit(s,25,y+3,50),bit('본인 확인 후 안내를 받아요.',111,y,140),bit('카드를 대면 문이 열려요.',111,y+14,140)]
    mid=[bit(note,420,430,100),bit('행복 마을',420,455,80)]
    right=[bit(banner,660,150,130,35),bit('사용 방법',710,240,95,20)]
    panels=[left,mid,right]
    proof=[dict(cuts=[300,600],panels=[dict(tables=[],fingerprint=digest(fp.strip(c)))for c in panels])]
    if mark:
        a=proof[0]['panels'][-1];a.update(overprint=a['fingerprint'],fingerprint=digest(fp.strip(right)*mark))
    rows=left+mid+right
    return (rows,900,600,'\n'.join(r['text']for r in rows),proof,[])
class FoldCase(unittest.TestCase):
    def test_three_sides(self):
        for args in (page(),page('안내소 www.space.example.kr','시설 예약 표지'),page(mark=2)):
            plan=fp.resolve(*args)
            self.assertTrue(plan)
            seq=fp.parts(plan)
            self.assertEqual([a.get('printed_band') for s,a in seq if 'printed_band'in a],['대관','출입','숙지','퇴실','정리'])
            self.assertEqual(Counter(fp.compact(args[3])),Counter(fp.compact(''.join(s for s,_ in seq))))
            self.assertEqual(seq[0][1]['column'],3)
            self.assertEqual(seq[-1][1]['column'],2)
    def test_no_inferred_folds(self):
        for a in (page('납부기한 02-2211-1313'),page('다른 방법'),page(banner='1월 3일까지'),page(mark=3)):
            self.assertFalse(fp.resolve(*a))
        args=page()
        args[5].append(dict(kind='cell_grid',cells=[dict(bbox=[20,20,560,560],text='분류')]))
        self.assertFalse(fp.resolve(*args))
        args=page()
        args[4][0]['panels'][0]['fingerprint']=digest('다른 숫자')
        self.assertFalse(fp.resolve(*args))
        args=page()
        args[0][1]['bbox']=[20,50,450,70]
        self.assertFalse(fp.resolve(*args))
    def test_actual_overprint(self):
        chars=[dict(text=x,x0=i*10,x1=(i+1)*10,top=128,bottom=140)for i,x in enumerate('2000년도일지')]
        self.assertFalse(coincident(chars))
        self.assertEqual(coincident(chars*2),digest('2000년도일지'))
        self.assertFalse(coincident(chars*2+chars[:2]))
        ghost=deepcopy(chars)
        ghost[1]['x1']+=1
        self.assertFalse(coincident(chars+ghost))
    def test_empty_frame_veto(self):
        t=NS(rows=[NS(cells=[(600,0,900,540)]),NS(cells=[(600,540,900,600)])])
        self.assertTrue(decorative(t,900,600,[]))
        self.assertFalse(decorative(t,900,600,[dict(x0=760,x1=790,top=550,bottom=573)]))
