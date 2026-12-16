import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import progressive as pg
import evidence_units as eu
from layout_evidence import column_plan,column_text
from test_progressive import passages,issue
import service

class Isolation(TestCase):
    def run_reader(self,src,answers,judge):
        def reply(stage,idx,prompt,data,*args):
            if stage=='quick_draft':
                return dict(rows=[dict(ids=[n],h='안내',t=answers[n]) for n in data['assigned']])
            return judge(data['targets'])
        with TemporaryDirectory() as dir,patch.object(pg,'send',side_effect=reply):
            draft=pg.generate(src,Path(dir),dict(references=[]))
            result=service.connect_evidence(draft,src)
            audit=json.loads((Path(dir)/'review-audit.json').read_text())
            return result,audit,[c for i in result['items'] for c in i['clauses']]
    def test_source_ownership(self):
        self.assertEqual(pg.ROW['properties']['ids']['maxItems'],1)
        u,_=pg.prepare(passages('도서관 안내\n참가비 : 45,000원\n신청대상 : 중학생\n준비물 : 필기구'))
        self.assertEqual([v.get('field_label') for v in u.values()],[None,'참가비','신청대상','준비물'])
        self.assertTrue(all(v['source']=='p1.1' for v in u.values()))
    def test_failed_fee_cannot_drop_independent_fields(self):
        src=passages('수강료 : 7,000원\n제출서류 : 재학증명서 2부\n참가비 : 9,000원')
        def judge(t):return dict(ok=[row['i'] for row in t],fix=[],unclear=[])
        result,audit,cs=self.run_reader(src,{1:'수강료는 7,000원이에요.',2:'재학증명서 3부를 내세요.',3:'참가비는 9,000원이에요.'},judge)
        self.assertEqual(len(audit['blocked']),1)
        self.assertEqual(result['delivery']['status'],'incomplete')
        self.assertEqual(eu.coverage(pg.prepare(src)[0],result)['counts'],dict(unavailable=1,displayed=2))
        self.assertNotIn('3부',str(cs))
        self.assertEqual(next(c for c in cs if c.get('missing_explanation'))['source_excerpt'][0]['text'],'제출서류 : 재학증명서 2부')
    def test_literal_recovery_never_releases_wrong_draft(self):
        def judge(t):return dict(ok=[],fix=[dict(i=1,t='참가비는 6,000원이에요.')],unclear=[])
        src=passages('참가비 : 8,500원')
        r,a,c=self.run_reader(src,{1:'17,000원을 내요.'},judge)
        self.assertEqual(len(a['literal_recoveries']),1)
        self.assertEqual(c[0]['state'],'generated')
        self.assertIn('8,500원',c[0]['text'])
        self.assertNotIn('17,000',str(c));self.assertNotIn('6,000',str(c))
    def test_no_vote_and_unclear_are_not_approval(self):
        for ids in [[],[1]]:
            r,a,c=self.run_reader(passages('참가비 : 8,500원'),{1:'참가비는 17,000원이에요.'},lambda t:dict(ok=[],fix=[],unclear=ids))
            self.assertFalse(a['literal_recoveries'])
            self.assertTrue(c[0]['missing_explanation'])
    def test_restriction_kept_with_fee(self):
        src=passages('참가비 : 8,500원','※ 보호자는 면제됩니다.')
        r,a,c=self.run_reader(src,{1:'참가비는 8,500원입니다.',2:'보호자는 면제돼요.'},lambda t:dict(ok=[1],fix=[],unclear=[2]))
        self.assertFalse([v for v in c if v['state']=='generated'])
        self.assertEqual(r['delivery']['missing_unit_count'],2)
    def test_fallback_refuses_risky_units(self):
        u=dict(kind='text',text='수강료: 7,000원')
        for p in (dict(ocr=True),dict(extraction_warnings=['!']),dict(incomplete_extraction=True)):
            self.assertIsNone(eu.literal_field(u,p))
        for tail in ('부터',' (면제 대상 별도)','\n※ 다만 변동 가능',' 이하'):
            self.assertIsNone(eu.literal_field(dict(u,text=u['text']+tail),{}))
    def test_shared_units_need_correct_labels(self):
        src='이용료: 주간 15, 야간 25만원'
        self.assertFalse(issue(src,'주간은 15만원, 야간은 25만원이에요.'))
        for t in ['주간은 25만원, 야간은 15만원이에요.','주간은 15만원이에요.','15만원과 25만원이에요.']:
            self.assertTrue(issue(src,t))
        self.assertTrue(issue('요금: 연령 15, 성인 30만원','15만원, 30만원이에요.'))
    def test_once_is_not_a_route_number(self):
        self.assertFalse(issue('연 1회 지급','연 한 번 지급해요.'))
        self.assertTrue(issue('연 2회 지급','연 한 번 지급해요.'))
        self.assertTrue(issue('연 1회 지급','한 번 보세요.'))
    def test_repeated_or_continuation_fields(self):
        for src in ('대여료: 4만원\n대여료: 7만원','신청대상: 다음 중 하나\n접수기간: 9월','문의: 안내 및\n제출서류: 등록증'):
            self.assertEqual(len(pg.prepare(passages(src))[0]),1)
    def test_columns_require_full_order_and_no_crossing_cell(self):
        from types import SimpleNamespace
        left=['공원 공지','자전거는 입구에 세워요.','처음 오는 분은 등록해요.','연락처를 남기세요.']
        right=['마을 안내','행사 장소는 실내입니다.','입장권은 미리 신청해요.','비가 오면 취소해요.']
        words=[dict(text=t,x0=x,x1=x+165,top=i*24,bottom=i*24+15) for x,col in [(12,left),(295,right)] for i,t in enumerate(col)]
        original='\n'.join(a+'   '+b for a,b in zip(left,right))
        plan=column_plan(words,510,[])
        self.assertEqual(column_text(plan,original),['\n'.join(left),'\n'.join(right)])
        self.assertIsNone(column_plan(words,510,[SimpleNamespace(bbox=[2,3,500,150])]))
        self.assertIsNone(column_text(plan,original.replace('등록','삭제')))
        self.assertIsNone(column_text(plan,original+original))
    def test_no_cross_column_exceptions(self):
        p=passages('예약할 수 있어요.','다만 현장에서는 안 돼요.')
        for n,v in enumerate(p.values(),1):v['column']=n
        self.assertFalse(pg.scope.linked_runs(pg.prepare(p)[0]))
    def test_note_before_own_label_is_not_a_footnote(self):
        p=passages('신청 후 신청서를 받아요.','※ 월요일 제외\n개방 시간 : 10시~16시')
        self.assertFalse(pg.scope.linked_runs(pg.prepare(p)[0]))
