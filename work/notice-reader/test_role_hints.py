import unittest
import json
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import role_hints as h
import service,progressive
from test_fresh_rules import inspect

class RoleTest(unittest.TestCase):
    def test_load(self):
        self.assertEqual(h.version(),h.EXPECTED)
        with patch.object(h,'MODEL',Path('/no-model')),self.assertLogs(level='WARNING'):
            self.assertIsNone(h.load.__wrapped__())
    def test_multi(self):
        t='만 19세 이상 주민은 신청할 수 있습니다. 소득이 낮은 가구를 우선 선정합니다. 다만 이미 지원받은 가구는 제외합니다.'
        self.assertTrue({'지원대상','우선순위','예외'}<=set(h.inspect(t)['roles']))
        with patch.object(h,'load',return_value=None):
            self.assertIn('우선순위',h.inspect(t)['roles'])
    def test_no_transfer(self):
        u={str(i):dict(text=s,page=1,source='p',kind='text')for i,s in enumerate(['지원 대상','- 명단에 등록된 사람','연락처','- 상담실'])}
        r=h.plan(u,list(u))
        self.assertEqual(r['1']['heading'],'0')
        self.assertNotIn('heading',r['3'])
        u['1']['source']='q'
        self.assertNotIn('heading',h.plan(u,list(u))['1'])
        u['1']['source_quality']='bad'
        self.assertNotIn('1',h.plan(u,list(u)))
    def test_no_other_fact(self):
        self.assertNotIn('우선순위',h.inspect('우선지원대상기업의 증빙서류')['roles'])
        self.assertNotIn('신청기한',h.inspect('납부기한은 6월 7일입니다.')['roles'])
        self.assertFalse(h.inspect('9월 3일에 접수를 마감한 결과 140명이 지원했다.')['roles'])
        self.assertNotIn('예외',h.inspect('서면 제출이 가능하다.')['roles'])
    def test_method_requires_evidence(self):
        with patch.object(h,'suggested',return_value=['신청방법']):
            for t in ('방문 수거합니다.', '방문 인원은 두 명입니다.', '공고문을 참고하세요.', '인터넷 품질 조사'):
                self.assertNotIn('신청방법',h.inspect(t)['roles'])
            self.assertIn('신청방법',h.inspect('기관에 방문하여 서류를 제출합니다.')['roles'])
    def test_row_guide_is_scoped(self):
        units={'a':dict(kind='table_row',table_cells=dict(columns=['연령','지원내용'],cells=['30세','수업료']),text='연령 30세 지원내용 수업료'),
               'b':dict(kind='text',text='강당의 위치')}
        hints=h.aids(h.plan(units,list(units)),list(units),{'a':1,'b':2})
        self.assertIn(([1],h.GUIDES['표']),hints)
        self.assertNotIn('수업료',str(hints))
    def test_event(self):
        source='신청은 3월 1일부터 3월 12일까지이며 결과 발표는 3월 21일입니다. 이용권 사용 기한은 6월 30일입니다.'
        self.assertEqual(h.events(source)[1],{'3월 1일':'신청기한','3월 12일':'신청기한','3월 21일':'결과발표','6월 30일':'사용기한'})
        self.assertFalse(h.events('신청은 2월 11일, 발표는 2월 11일입니다.')[1])
        self.assertEqual(h.events('이의신청 기한은 3월 17일입니다.')[1],{'3월 17일':'이의신청'})
        self.assertTrue(inspect(source,source.replace('3월 21일','TMP').replace('6월 30일','3월 21일').replace('TMP','6월 30일')))
    def test_owner(self):
        src='졸업생을 우선 선발합니다. 재학생은 별도 신청합니다.'
        self.assertFalse(h.conflicts(src,'졸업생을 먼저 뽑아요. 재학생은 따로 신청해요.'))
        self.assertTrue(h.conflicts(src,'재학생을 먼저 뽑아요. 졸업생은 따로 신청해요.'))
    def test_scoped_hints(self):
        r=h.plan({'x':{'text':'직장인 우선 선정'},'y':{'text':'신청은 4월 8일, 발표는 5월 1일입니다.'}},['x','y'])
        self.assertEqual(h.aids(r,['x'],{'x':4,'y':5}),[([4],h.GUIDES['순서'])])
    def test_end_to_end(self):
        src='신청은 2월 4일까지, 발표는 3월 7일입니다.'
        seen=[]
        def fake(stage,j,instructions,body,*args):
            seen.append(stage)
            self.assertIn(([1],h.GUIDES['일정']),body['review_aids']['점검'])
            self.assertEqual(body['sources'],{1:src})
            if stage=='quick_draft':return dict(rows=[dict(ids=[1],h='일정',t='신청은 3월 7일까지, 발표는 2월 4일이에요.')])
            self.assertIn(1,body['must_fix_or_unclear'])
            return dict(checks=[dict(i=1,t='',status='ok')])
        with TemporaryDirectory() as name,patch.object(progressive,'send',side_effect=fake),patch.object(progressive,'hints',return_value=[]):
            d=progressive.generate({'p':dict(text=src,page=1)},Path(name),{'references':[]})
            self.assertEqual(seen,['quick_draft','quick_check'])
            self.assertTrue(json.loads((Path(name)/'review-audit.json').read_text())['blocked'])
            self.assertNotIn('신청은 3월 7일',str(d))
