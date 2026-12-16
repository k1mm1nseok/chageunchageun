"""No model or network. Use invented documents to test structure, not file names."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import action_plan as plan
import progressive as pg

def unit(text, **kwargs):
    return dict(source='p1.1',text=text,page=1,kind='text',**kwargs)

def schedule(label='원서접수'):
    lines=['사업 안내','기간 : 2031. 4. 6. 09:00 ~ 4. 21. 12:00',label,
           '방법 : 웹사이트 온라인 접수','평가 예정일 4. 29.']
    return unit('\n'.join(lines),layout_evidence=[dict(text=t,bbox=[x,i*10,x+50,i*10+8])
                    for i,(t,x) in enumerate(zip(lines,[10,50,10,50,10]))])
def result(u):
    return dict(presentation='general_document',passages={'p1.1':dict(page=1,text=u['text'])},
                items=[dict(clauses=[dict(fact_ids=['s'],missing_explanation=True)])])
class ActionPlan(TestCase):
    def test_no_cross_course(self):
        src={'a':unit('과정명 : 목공 입문'),'b':unit('대상 초등학생'),
             'c':unit('과정명 : 작곡 입문'),'d':unit('대상 성인')}
        self.assertEqual(plan.partitions(src)['d'],('c','작곡 입문'))
        self.assertNotEqual(plan.partitions(src)['b'],plan.partitions(src)['d'])
    def test_stage(self):
        for text,role in [('이의 신청 접수처','appeal'),('합격자 서류 제출','post'),('신청서 접수','apply'),('처리기간 3일','response')]:
            self.assertEqual(plan.stage(text),role)
    def test_adjacent_stages_separate_without_loss(self):
        u=schedule()
        split=plan.isolate_periods({'s':u})
        self.assertEqual(len(split),3)
        self.assertEqual('\n'.join(x['text'] for x in split.values()),u['text'])
        self.assertEqual(set(x['source'] for x in split.values()),{'p1.1'})
        r=result(u);plan.attach(r,{'s':u})
        q,=r['action_plan']['quotes']
        self.assertNotIn('평가',q['text'])
        self.assertTrue(r['items'][0]['clauses'][0]['missing_explanation'])
    def test_ambiguous_column_ocr_appeal_not_promoted(self):
        for u in (schedule('이의신청'),dict(schedule(),source_quality={'ocr':1}),
                  dict(schedule(),layout_evidence=[]),dict(schedule(),unresolved_columns=True)):
            r=result(u);plan.attach(r,{'s':u})
            self.assertFalse(r['action_plan']['quotes'])
    def test_cannot_reuse_rejected_or_changed_claim(self):
        u=schedule();r=result(u);r['passages']['p1.1']['text']='접수는 다음 달입니다.'
        plan.attach(r,{'s':u});self.assertFalse(r['action_plan']['quotes'])
    def test_optional_purpose_hint_uses_existing_draft(self):
        a={'p1.1':{'page':1,'text':'작업실은 식당 옆에 있습니다.'}}
        with TemporaryDirectory() as folder,patch.object(pg,'hints',return_value=[]),patch.object(pg,'send',return_value=dict(purpose='reference',rows=[dict(h='위치',ids=[1],t='작업실은 식당 옆에 있어요.')])) as send:
            r=pg.generate(a,Path(folder),{'references':[]})
            self.assertEqual(send.call_count,1)
            self.assertEqual(r['meaning_plan']['purpose'],'reference')
