import unittest,copy
import action_finish as finish,reading_map as reader

class TestComplete(unittest.TestCase):
    def setUp(self):
        self.units={'k':dict(kind='text',source='p1',text='근무 신청은 4월 7일까지입니다.',page=1),
                    'z':dict(kind='text',source='p2',text='접수할 때 재학증명서 1부를 방문 제출해야 합니다.',page=2)}
        self.c=dict(state='generated',fact_ids=['z'],sources=['p2'],direct_sources=['p2'],
                    unit_evidence=self.units['z']['text'],text='접수할 때 재학증명서 1부를 직접 방문해서 내야 해요.')
        self.r=dict(items=[dict(clauses=[self.c])],passages={'p1':dict(page=1),'p2':dict(page=2)})
        self.keys=list(self.units)
        self.base=[dict(text='근무 신청은 4월 7일까지예요.',role='신청 기간',spans=[dict(id='k',page=1,ref='p1',quote=self.units['k']['text'])])]
        self.guide=dict(address_count=2,purpose='신청')
        self.move=dict(p=1,why='할 일과 서류',role='준비물')
    def run_editor(self,callback=None,live=True):
        def send(*args):return dict(add=[self.move],ahead=[])
        return finish.join(self.r,self.units,self.guide,self.keys,self.base,reader,'tmp'if live else None,callback or send)
    def test_actions(self):
        a=copy.deepcopy(self.base)
        out=self.run_editor()
        self.assertEqual(len(out),2)
        self.assertEqual(self.base,a)
        self.assertEqual(out[0],a[0])
        self.assertEqual(out[1]['text'],self.c['text'])
        self.assertEqual(out[1]['spans'][0]['quote'],self.units['z']['text'])
        self.assertEqual(out,self.run_editor(live=False))
        self.c['text']='접수할 때 재학증명서 1부가 필요해요.'
        self.assertEqual(self.run_editor(live=False),a)
    def test_forgery(self):
        for move in [dict(self.move,p=2),dict(self.move,p=True),dict(self.move,role='가능해요'),dict(self.move,t='새로 쓸 수 없어요.'),dict(self.move,reason='확인')]:
            self.guide.pop('completed_read',None)
            self.assertEqual(self.run_editor(lambda *args:dict(add=[move],ahead=[])),self.base)
    def test_exclusions(self):
        for field,changed in [('text','접수할 때 재학증명서 3부를 방문해서 내야 해요.'),('sources',['p1']),('state','pending'),('unit_evidence','재학증명서'),('reading_notes',['보완 필요'])]:
            init=self.c.copy()
            self.c[field]=changed
            self.assertEqual(finish.offers(self.r,self.units,self.keys,self.base,reader),[])
            self.c.clear();self.c.update(init)
        self.units['z']['unresolved_columns']=True
        self.assertEqual(self.run_editor(),self.base)
    def test_failure(self):
        def fail(*args):raise TimeoutError()
        self.assertEqual(self.run_editor(fail),self.base)
        self.assertEqual(self.guide['finish_unavailable']['error'],'TimeoutError')
        self.assertEqual(self.run_editor(live=False),self.base)
    def test_more_than_title(self):
        extra=self.run_editor()[1]
        self.assertEqual(finish.offers(self.r,self.units,self.keys,self.base+[extra],reader),[])
        other=dict(extra,text='접수할 때 필요한 서류가 있어요.')
        self.assertEqual(len(finish.offers(self.r,self.units,self.keys,self.base+[other],reader)),1)
    def test_promote(self):
        option=self.run_editor()[1]
        self.guide.pop('completed_read')
        active=self.base[0]
        self.base=[active,dict(option,when_needed='준비물')]
        out=self.run_editor(lambda *a:dict(add=[],ahead=[2]))
        self.assertEqual(out,[active,option])
        self.assertIn('when_needed',self.base[1])
    def test_cross_owner(self):
        self.units['k'].update(printed_subject='교실 신청',section_owner='k')
        self.units['z'].update(printed_subject='동아리 신청',section_owner='z')
        self.c.update(context_ids=['k'],sources=['p1','p2'],unit_evidence=self.c['unit_evidence']+'\n'+self.units['k']['text'])
        self.assertFalse(finish.offers(self.r,self.units,self.keys,self.base,reader))
    def test_distinct_phrase_only(self):
        removed=self.run_editor(lambda *a:dict(add=[dict(self.move,delta='다른 문서 문구')],ahead=[]))
        self.assertEqual(removed,self.base)
        self.assertEqual(self.guide['completed_read']['kept_in_detail'][0]['reason'],'invalid_difference')
        self.guide.pop('completed_read')
        kept=self.run_editor(lambda *a:dict(add=[dict(self.move,delta='재학증명서')],ahead=[]))
        self.assertEqual(len(kept),2)
        self.assertEqual(self.run_editor(live=False),kept)
