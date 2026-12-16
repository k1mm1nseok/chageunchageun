import unittest,copy
import notation_proof as np
import reading_map as rm,retained_actions as ra
from reading_sources import AddressBook
from unittest.mock import patch
class Notation(unittest.TestCase):
    def setUp(self):
        self.age='회원은 만 9–16세 미만인 경우 직접 교육장에 방문해 신청합니다.'
        self.answer='회원은 만 9세 이상 16세 미만이면 직접 교육장에 가서 신청하세요.'
        self.other='교육 시간은 오후 한 시부터예요.'
        self.u={'x':dict(kind='text',source='p1.1',page=1,text=self.age),'y':dict(kind='text',source='p2.1',page=2,text=self.other)}
        self.keys,b=rm.sources(self.u);self.book=AddressBook(self.u,self.keys,b,[])
        self.line=dict(t=self.answer,ids=[1],role='신청 방법')
        self.original=[dict(role='일정',text=self.other,spans=[dict(id='y',page=2,quote=self.other,ref='p2.1')])]
    def test_clear_age(self):
        for sep in ['~','～','–','-','∼']:
            with self.subTest(sep=sep):
                for lo,hi in [(3,12),(9,17),(55,75)]:
                    for end in ('이하','미만'):
                        src=f'만 {lo} {sep} {hi}세 {end}인 시민만 참여 가능'
                        body=f'만 {lo}세 이상 {hi}세 {end}인 시민만 참여할 수 있어요.'
                        self.assertTrue(np.equivalent(src,body)[1])
                        self.assertFalse(np.equivalent(src,body.replace('이상','초과'))[1])
                        self.assertFalse(np.equivalent(src,body.replace(end,'이하'if end=='미만'else'미만'))[1])
    def test_scope(self):
        for candidate in [self.answer.replace('회원','보호자'),self.answer.replace('만 ',''),self.answer.replace('9세','8세'),
                          self.answer.replace('16세','17세'),self.answer+' 보호자는 26세 이하여야 해요.',self.answer.replace('9세 이상 ','')]:
            self.assertFalse(np.equivalent(self.age,candidate)[1],candidate)
        for printed in ['만 9~16세', '만 9.16세 미만','9~16세 미만','만 9–16개월 미만','만 16–9세 미만',
                        '만 9–16세 미만과 20세 초과','만 9–16세 미만이 아닙니다', '만 9–16세 미만이 아닌 경우']:
            self.assertFalse(np.equivalent(printed,'만 9세 이상 16세 미만이면 돼요.')[1],printed)
    def test_no_migration(self):
        src='단체의 대표 3인 명의로만 제출할 수 있습니다.'
        self.assertTrue(np.equivalent(src,'대표자 3명의 이름으로만 내세요.')[1])
        for msg in ['가족 3명 이름으로만 내세요.', '대표 3명이나 아이가 내세요.', '대표 3명의 이름으로 내세요.', '대표 1명당 3명이에요.',
                    '대표자 3명 이름으로만 내고 보호자 3명이 가세요.','대표자의 3인 가구만 내세요.']:
            self.assertFalse(np.equivalent(src,msg)[1],msg)
        self.assertTrue(np.equivalent('세대별 대표 1인이 응답','대표 1명이 응답해요.')[1])
        self.assertFalse(np.equivalent('세대별 대표 1인이 응답','신청인 1명이 응답해요.')[1])
    def test_original_gates(self):
        before=copy.deepcopy(self.u)
        lp=self.book.convert(self.line)
        self.assertIn('quantity_mismatch',rm.inspect(lp,self.keys,self.u)[1])
        got,err=rm.inspect(lp,self.keys,self.u,paired_notation=True)
        self.assertEqual(err,[])
        self.assertEqual(got['spans'][0]['quote'],self.age)
        self.assertEqual(before,self.u)
        for t in [self.answer.replace('미만','이하'),self.answer.replace('9세','10세'),self.answer+' 7만 원을 내세요.',self.answer+' 3월 2일까지 준비해요.']:
            got,err=rm.inspect(dict(lp,t=t),self.keys,self.u,paired_notation=True)
            self.assertIsNone(got)
            self.assertTrue(err)
        for field in ('ocr','unresolved_columns','diagram_context','table_cells'):
            other=copy.deepcopy(self.u);other['x'][field]=True if field!='table_cells'else {'columns':['text'],'cells':[self.age]}
            self.assertTrue(rm.inspect(lp,self.keys,other,paired_notation=True)[1])
    def prepare(self):
        a={'votes':{'1':'correct'}}
        v={'decisions':a['votes'],'corrections':[dict(n=1,line=copy.deepcopy(self.line))]}
        targets=[dict(n=1,line=self.line)]
        ra.store(a,targets,self.book,v);np.capture(a,targets,self.book,v)
        return a
    def test_after_commit(self):
        a=self.prepare()
        old=copy.deepcopy(self.original)
        new,log=np.keep(a,self.original,self.u,self.keys,rm)
        self.assertEqual(old,self.original)
        self.assertEqual([z['text']for z in new],[self.answer,self.other])
        self.assertEqual(np.keep(a,new,self.u,self.keys,rm)[0],new)
        self.assertEqual(log[0]['state'],'applied')
    def test_modified_vote_or_source(self):
        for path in ['action_history','reviewed_notation','votes','evidence']:
            a=self.prepare();u=copy.deepcopy(self.u)
            if path=='votes':a['votes']['1']='unsure'
            elif path=='evidence':u['x']['text']=self.age.replace('미만','이하')
            else:a[path][0]['t']+=' 적혀 있는지 확인하세요.'
            self.assertEqual(np.keep(a,self.original,u,self.keys,rm)[0],self.original)
