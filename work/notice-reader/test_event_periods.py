import event_periods as ev
import binding_facts
import unittest
import reading_map as rm
class DisjointDays(unittest.TestCase):
    def setUp(self):
        self.a='2030. 1. 4.(금) 08시 ~ 1. 6.(일) 22시'
        self.b='2030. 1. 8.(화) 10시 ~ 12시 / 4일간'
        self.label='재료비 납부'
        self.condition='※ 입금이 늦으면 신청이 취소됩니다.'
    def page(self):
        left=self.label
        right='\n'.join([self.a,self.b,self.condition])
        plain=left+' '+self.a+'\n신청기간 '+self.b
        edges=[dict(text=s,bbox=a)for a,s in zip([[0,0,1,9],[1,0,4,9],[4,0,7,9]],['신청기간',left,right])]
        p={'p':dict(text=plain+'\n'+self.condition,page=1,layout_cells=edges)}
        u={str(n):dict(kind='text'if n<2 else 'layout_cell',source='p',page=1,text=t)for n,t in enumerate([plain,self.condition,left,right])}
        return u,p
    def test_scope(self):
        u,p=self.page()
        q=ev.prepare(binding_facts.mark(u,p),p)
        self.assertEqual(set(q),{'0','1'})
        self.assertEqual(q['1']['text'],self.condition)
        t=q['0']['window_evidence']['text']
        self.assertTrue(t.startswith('재료비 납부'))
        self.assertIn('1월 8일',t)
        self.assertIn('4일간',t)
        self.assertNotIn('늦',t)
        lines=[]
        ev.complete(lines,q,list(q),rm)
        self.assertEqual(len(lines),1)
        self.assertEqual(lines[0]['text'],t)
        ev.complete(lines,q,list(q),rm)
        self.assertEqual(len(lines),1)
    def test_bad_count_date_or_time(self):
        for alt in (self.b.replace('4일간','5일간'),self.b.replace('화','일'),self.b.replace('10시','14시'),self.b.replace('8.','5.'),self.b+' 별도 신청'):
            self.assertFalse(ev.parsed([self.a,alt]),alt)
    def test_geometry_change(self):
        for mode in ('overlap','extra','ocr','unseen','wrong_header'):
            u,p=self.page()
            if mode=='overlap':p['p']['layout_cells'][1]['bbox'][3]=6
            if mode=='extra':p['p']['layout_cells'][2]['text']+='\n※ 신입생 제외'
            if mode=='ocr':p['p']['ocr']=True
            if mode=='unseen':p['p']['text']+=' 가족 할인 안 됨'
            if mode=='wrong_header':p['p']['layout_cells'][0]['text']='이사날짜'
            self.assertEqual(len(ev.prepare(binding_facts.mark(u,p),p)),4)
    def test_extra_actor_safe(self):
        u,p=self.page();q=ev.prepare(binding_facts.mark(u,p),p)
        mixed=[dict(id='0',quote=q['0']['text']),dict(id='1',quote=self.condition)]
        t='납부는 날짜를 지켜야 해요. '+self.condition
        self.assertEqual(ev.supply(t,mixed,list(q),q,rm),(mixed,t))
    def test_blank_header(self):
        self.assertFalse(ev.heading('제외 대상 추가모집'))
        self.assertFalse(ev.heading('대기 접수 100명'))
        self.assertIsNotNone(ev.heading('정기 구독 신청'))
if __name__=='__main__':unittest.main()
