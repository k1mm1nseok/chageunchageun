import unittest,copy
import outline_edges,clause_links
class Panels(unittest.TestCase):
    def setup(self,other=False,cross=False,caption='제외대상',ambiguous=False,order='②'):
        u={}
        ih=18
        def add(k,parts):
            a=[' '.join(x.split())for x in parts];ls=[]
            for w in a:
                y=self.y;self.y+=ih
                ls.append(dict(text=w,bbox=[52,y,200,y+ih-1],panel_number=1,parallel_segments=ambiguous))
            u[k]=dict(kind='text',source='p',page=1,layout_evidence=ls,text='\n'.join(a),column=2 if cross and k=='d' else 1)
        self.y=35
        add('a',['다만, 담당자가 필요하다고 인정하면 예외적으로 신청 가능',caption])
        add('b',['① 다른 분야의 장학금을 받는 학생'])
        add('c',['② 공공기관에서 제공하는 서비스 중'])
        add('d',[order+' 비슷한 분야의 서비스를 이용하는 사람'])
        add('e',['③ 다른 지원을 받은 학생'])
        original='\n'.join(v['text']for v in u.values())
        if other:u['d']['layout_evidence'][0]['bbox'][0]=230
        revised=outline_edges.separate(u,{'p':dict(text=original)})
        self.assertEqual(outline_edges.tight(original),outline_edges.tight(''.join(v['text']for v in revised.values())))
        clause_links.index(revised)
        return revised
    def test_separation(self):
        v=self.setup()
        self.assertEqual(v['a:caption']['text'],'제외대상')
        self.assertNotIn('제외대상',v['a']['text'])
        self.assertFalse('d'in v)
        self.assertEqual(v['c']['text'].count('②'),2)
        self.assertTrue(all(v[k]['list_role']=='excluded'for k in ('b','c','e')))
    def test_not_adjacent(self):
        self.assertIn('d',self.setup(other=True))
        self.assertIn('d',self.setup(cross=True))
    def test_new_number(self):
        self.assertIn('d',self.setup(order='③'))
    def test_no_title_guess(self):
        self.assertNotIn('a:caption',self.setup(caption='지난해 이용한 경우 제외대상'))
        self.assertNotIn('a:caption',self.setup(ambiguous=True))
