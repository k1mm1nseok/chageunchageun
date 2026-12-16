from unittest import TestCase
from copy import deepcopy
import decision_edit as d,reading_map as rm

class LastRead(TestCase):
    def setUp(self):
        q=['환경교육 참가 신청 안내','교육 신청자는 만 18세 이상입니다.','참가 신청은 9월 2일까지 가능합니다.',
           '신청서와 신분증 원본을 지참하여 방문 접수해야 합니다.','접수 확인 문자가 안 오면 전화로 문의하시기 바랍니다.']
        self.u={str(i):dict(kind='text',text=x,page=1,source='p1.1')for i,x in enumerate(q,1)}
        self.s=['교육은 만 18세 이상인 사람이 신청할 수 있어요.','9월 2일까지 신청할 수 있어요.']
        self.keys=list(self.u)
        self.rows=[dict(role='대상',text=t,spans=[dict(id=str(i),page=1,quote=q[i-1],ref='p1.1')])for i,t in enumerate(self.s,2)]
        self.guide={'address_count':len(q)}
        self.z=dict(target=0,problem='빠진 행동',role='준비물',t='신청서와 신분증 원본을 가지고 직접 방문해서 신청해야 해요.',ids=[4],anchor='신청서와 신분증 원본')
        self.j={'p1':dict(status='근거 충분',proof=4,phrase='지참하여 방문 접수')}
        self.book,self.initial=d.create({},self.u,self.keys,self.guide,self.rows,rm)
    def one(self,**kwargs):
        plan=dict(changes=[dict(self.z,**kwargs)])
        return d.proposals(plan,self.book,self.u,self.keys,self.rows,rm)
    def test_ok(self):
        checked,fail=self.one()
        self.assertEqual(fail,[])
        self.assertEqual(d.judge_schema(checked)['required'],['p1'])
        out=d.accepted(checked,self.j,self.u,self.book,rm,self.rows,fail)
        self.assertEqual(len(out),3)
        self.assertEqual(out[-1]['spans'][0]['id'],'4')
    def test_no_source_no_addition(self):
        for arg in [dict(ids=[4,100]),dict(ids=[]),dict(ids=[True]),dict(anchor='접수처의 지시'),
                    dict(t='신청서와 신분증을 9월 3일까지 내야 해요.'),dict(t='신청서에 없는 정보를 서류에 추가하세요.'),
                    dict(target=1),dict(target=-1),dict(target=4),dict(problem='어려운 표현')]:
            if arg.get('t','').startswith('신청서에 없는'):arg=dict(t='신청서에 적힌 내용이 원문에 없어요.')
            with self.subTest(arg=arg):self.assertFalse(self.one(**arg)[0])
    def test_foreign_evidence(self):
        checked,log=self.one()
        for change in [dict(proof=3),dict(phrase='모두 면제합니다'),dict(status='앞뒤 조건 빠짐')]:
            out=d.accepted(checked,{'p1':dict(self.j['p1'],**change)},self.u,self.book,rm,self.rows,log)
            self.assertEqual(out,self.rows)
    def test_hold_correct_names(self):
        self.assertTrue(d.identity('시설 사용 신청서와 신분증을 내세요.','신청서만 내세요.'))
        self.assertTrue(d.identity('12월 20일 2장','12월 21일 2장'))
        self.assertTrue(d.improvement({},'지급합니다','규정에서 그렇게 한정한다고 명시하지 않았어요.'))
    def test_offline_and_reopen(self):
        calls=[]
        def model(stage,*args):
            calls.append(stage)
            return dict(changes=[self.z])if len(calls)==1 else self.j
        task=lambda:d.run({},self.u,self.guide,self.keys,self.rows,rm,'memory',model)
        out=task()
        self.assertEqual(len(out),3)
        again=d.run({},self.u,self.guide,self.keys,self.rows,rm,None,model)
        self.assertEqual(out,again)
        self.u['4']['text']='다른 문구'
        self.assertEqual(task(),self.rows)
        self.assertEqual(calls,['guide_revision','guide_proof'])
    def test_optional_failure_keeps_previous(self):
        def fail(*a):raise TimeoutError()
        self.assertEqual(d.run({},self.u,self.guide,self.keys,self.rows,rm,'memory',fail),self.rows)
        self.assertEqual(self.guide['decision_edit_failed']['stage'],'suggest')
    def test_never_add_unseen_actor(self):
        self.assertFalse(self.one(t='누구나 신청서와 신분증을 내면 바로 받을 수 있어요.')[0])
        self.assertFalse(self.one(t='신청서와 신분증 제출은 단체에만 필요하다고 공고하지 않았어요.')[0])
