from unittest import TestCase
from copy import deepcopy
import covered_reading as cr
import decision_edit as de
import reading_map as rm

class Shared(TestCase):
    def setUp(self):
        self.s='기한은 3월 7일이며 신청서를 작성해서 직접 방문하여 제출해야 합니다.'
        self.t='3월 7일까지 신청서를 써서 직접 방문해 제출하세요.'
        self.u={'s':dict(text=self.s,page=1,source='p1.1')}
        self.a=dict(role='할 일',text='신청서를 먼저 받아서 준비하세요. '+self.t,spans=[dict(id='s',ref='p1.1',page=1,quote=self.s)])
        self.b=dict(self.a,text=self.t)
        self.lines=[self.a,self.b]
        self.raw=cr.options(self.lines,self.u,de.eligible)
        self.verified=dict(c1=dict(judgement='같음',s1=self.t))
    def test_require_proof(self):
        self.assertEqual(self.raw,dict(c1=dict(유지=1,대조=2,문장=[self.t])))
        for h in [None,{},dict(c1=dict(judgement='같음',s1='직접 방문해 제출하세요.')),dict(c1=dict(judgement='일부다름',s1=self.t))]:
            self.assertEqual(cr.combine(self.lines,self.lines,self.raw,h,[]),self.lines)
        log=[]
        before=deepcopy(self.lines)
        self.assertEqual(cr.combine(self.lines,self.lines,self.raw,self.verified,log),[self.a])
        self.assertEqual(self.lines,before)
        self.assertEqual(log[0]['original'],self.b)
    def test_never_drop_qualifications(self):
        for t in ['3월 7일 이전에 신청서를 써서 직접 방문해 제출하세요.','3월 8일까지 신청서를 써서 직접 방문해 제출하세요.',
           '3월 7일까지 우편으로도 신청서를 써서 직접 방문해 제출하세요.','3월 7일까지 신청서를 써서 직접 방문해 제출하지 마세요.',
           '그때 3월 7일까지 신청서를 써서 직접 방문해 제출하세요.']:
            self.assertFalse(cr.supported(dict(self.b,text=t),self.a),t)
        self.assertFalse(cr.supported(dict(self.b,role='예외'),self.a))
    def test_context(self):
        for k in (dict(subject_title='다른 사람용'),dict(when_needed='추가'),dict(spans=[dict(id='s2',page=2,ref='p2.1',quote=self.s)])):
            self.assertFalse(cr.supported(dict(self.b,**k),self.a))
        z=dict(self.a,calendar_rows=[])
        self.assertEqual(cr.options([z,self.b],self.u,de.eligible),{})
    def test_plan(self):
        init=dict(같은근거대조=self.raw);p=dict(overlap=dict(c1='전부포함'))
        self.assertEqual(cr.requested(init,p),self.raw)
        for k in (dict(scope={'1':'보류'}),dict(overlap=dict(c1='각각필요')),dict(changes=[dict(target=2)])):
            self.assertFalse(cr.requested(init,dict(p,**k)))
        changed=[dict(self.a),self.b]
        self.assertEqual(cr.combine(self.lines,changed,self.raw,self.verified,[]),changed)
