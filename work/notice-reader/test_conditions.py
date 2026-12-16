from unittest import TestCase
from condition_checks import relation_errors
from test_progressive import issue,passages
import progressive as pg
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from anchored_reading import plain_terms

class ConditionTests(TestCase):
    def test_relation_changes(self):
        for a,b in [
            ('30% 이하(90만원), 50% 이하(150만원)','30% 이하(150만원), 50% 이하(90만원)'),
            ('신청은 우편 또는 팩스, 신분증 또는 여권','우편으로 신청하고 신분증 또는 여권을 내요.'),
            ('우선 배정 기준','신청할 때 필요한 조건'),
            ('선발 예정','이미 뽑았어요.'),
            ('신고를 생략할 필요','신고를 생략할 필요가 없어요.'),
            ('지원을 확대하는 방안을 검토 중','지원을 늘렸어요.'),
            ('등본 또는 초본과 재직증명서','등본 또는 재직증명서'),
            ('월평균 급여','평균 급여'),
            ('명단을 공개하여 의견을 받음','명단을 공개한 뒤 의견을 받아요.'),
            ('각 사업의 총사업비 대비','총사업비와 비교해요.'),
            ('적격자를 선정한다','지원자는 대상자로 선정해요.'),
            ('이미 동의했다면 재신청 불필요','동의했다면 다시 신청하지 않아도 돼요.'),
            ('기초생활수급자','생활비를 받는 사람')]:
            with self.subTest(a=a):self.assertTrue(relation_errors(a,b));self.assertTrue(issue(a,b))
    def test_safe_changes(self):
        for a,b in [
            ('공고한 후 신청 접수','공고한 뒤 신청을 받아요.'),
            ('각 사업의 총사업비 대비','그 사업의 총사업비와 비교해요.'),
            ('적격자를 선정한다','지원자 중에서 자격에 맞는 사람을 뽑아요.'),
            ('동의 완료 후 재신청 불필요','동의를 다시 신청하지 않아도 돼요.'),
            ('월평균 소득','한 달 평균 얼마를 버는지'),
            ('지원 예정','지원할 계획이에요.'),
            ('제출할 필요가 없다','제출할 필요가 없어요.'),
            ('우선 선발','먼저 뽑아요.'),
            ('주민등록표 등·초본','주민등록표 등본과 초본'),
            ('30% 이하(90만원), 50% 이하(150만원)','50% 이하(150만 원), 30% 이하(90만 원)')]:
            with self.subTest(a=a):self.assertFalse(relation_errors(a,b))
    def test_foreign_subject(self):
        for status,t,blocked in [('ok','',1),('fix','재학생은 신청할 수 있어요.',1),('fix','도서관에서 신청할 수 있어요.',0)]:
            a=passages('도서관에서 신청 가능')
            a['context']=dict(page=2,text='구분',table_context=[dict(columns=['구분'],rows=[['재학생']])])
            prepared=pg.prepare({'p1.1':a['p1.1']})
            replies=[dict(rows=[dict(ids=[1],h='접수',t='재학생은 신청할 수 있어요.')]),dict(checks=[dict(i=1,status=status,t=t)])]
            with TemporaryDirectory() as folder,patch.object(pg,'send',side_effect=replies) as send:
                result=pg.generate(a,Path(folder),{'references':[]},prepared=prepared)
                self.assertEqual(result['semantic_review']['unresolved'],blocked)
                self.assertTrue(send.call_args.args[3]['targets'][0]['problems'])
    def test_simple(self):
        self.assertEqual(plain_terms('신분증을 지참해야 해요.','신분증 지참 필수'),'신분증을 가져가야 해요.')
