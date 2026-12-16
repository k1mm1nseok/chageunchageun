"""Regression tests, no paid requests or evaluation-set access."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import progressive as pg
import service

def passages(*rows):
    return {f'p1.{i}':dict(text=s,page=1) for i,s in enumerate(rows,1)}

def issue(src,draft):
    units=pg.units_from(passages(src))
    return pg.verify(pg.row(list(units),'안내',draft),units,src)

class ProgressiveTests(TestCase):
    def test_bad_numbers_and_conditions(self):
        for a,b in [
            ('65세 이상','만 65세 이상'),('만 18세 이상','18세 이상'),('65세 이상','65세 초과'),
            ('월 30만원','월 30원'),('주 37.5시간','주 37시간'),
            ('2026. 11. 9(월) 09:00','2026년 11월 9일(화) 09:00'),
            ('수급권자 또는 차상위계층','수급권자이고 차상위계층'),
            ('주말 제외','주말에 신청해요.'),('입장 금지','입장하세요.'),
            ('관내 동주민센터','지역에 사는 사람만 가능해요.'),
            ('의무 이행 시 20% 할인','의무를 지키면 할인해요.')]:
            with self.subTest(a=a):self.assertTrue(issue(a,b))
        self.assertFalse(issue('65세 이상','65세 이상인 사람이에요.'))
        self.assertFalse(issue('2027년 01월 05일(화)','2027년 1월 5일(화)'))

    def test_foreign_and_duplicate_ids(self):
        units=pg.units_from(passages('첫 내용','다른 내용'))
        keys=list(units)
        for ids in ([2],[True],[1,2],[1,1],[],[0]):
            rows=pg.decode(dict(rows=[dict(ids=ids,h='대상',t='가짜')]),keys[:1],keys,units)
            self.assertEqual(rows[0]['body'],'')
    def test_quotes(self):
        a=passages('신청 기간은 11월 1일부터 3일까지예요.','제출 기한은 10월 말입니다.')
        a['p1.2']['ocr']=True
        self.assertEqual(pg.preview(a),[dict(id='p1.1',page=1,text=a['p1.1']['text'])])

    def run_mock(self,a,responses):
        events=[]
        with TemporaryDirectory() as folder,patch.object(pg,'hints',return_value=[]),patch.object(pg,'send',side_effect=responses) as calls:
            draft=pg.generate(a,Path(folder),{'references':[]},events.append)
            return service.connect_evidence(draft,a),events,calls.call_count

    def test_local_only(self):
        result,events,calls=self.run_mock(passages('모집인원: 20명'),[])
        self.assertEqual(calls,0)
        self.assertEqual(result['semantic_review']['status'],'local_template')

    def test_plain(self):
        result,events,calls=self.run_mock(passages('도서관은 공원 옆에 있습니다.'),[dict(rows=[dict(h='위치',ids=[1],t='도서관은 공원 옆에 있어요.')])])
        self.assertEqual(calls,1)
        self.assertEqual(result['semantic_review']['targets'],0)

    def test_bad_approval_does_not_override_checks(self):
        a=passages('신청 나이는 65세 이상입니다.')
        for reply in [dict(checks=[dict(i=1,status='ok',t='')]),dict(checks=[]),service.ReaderError('요청 실패'),
                      dict(checks=[dict(i=1,status='fix',t='만 65세 이상이에요.')]),
                      dict(checks=[dict(i=1,status='fix',t='65세 이상이에요.')]*2)]:
            result,events,calls=self.run_mock(a,[dict(rows=[dict(ids=[1],h='나이',t='18세면 돼요.')]),reply])
            self.assertEqual(calls,2)
            self.assertNotIn('18세',str(events)+str(result))
            self.assertEqual(result['delivery']['status'],'incomplete')
            self.assertEqual(result['delivery']['affected_pages'],[1])

    def test_recover_missing_without_another_loop(self):
        result,events,calls=self.run_mock(passages('65세 이상 신청 가능 (학생은 제외)'),[
            dict(rows=[]),dict(checks=[dict(i=1,status='fix',t='65세 이상이면 신청할 수 있어요. 학생은 제외해요.')])])
        self.assertEqual(calls,2)
        self.assertEqual(result['delivery']['status'],'generated')
        self.assertEqual(len(result['items'][0]['clauses'][0]['fact_ids']),2)

    def test_early_text_never_uses_generated_conditions(self):
        result,events,calls=self.run_mock(passages('모집인원: 12명','신청 대상은 지역 주민입니다.'),
            [dict(rows=[dict(ids=[2],h='대상',t='누구나 가능해요.')]),
             dict(checks=[dict(i=1,status='ok',t=''),dict(i=2,status='unclear',t='')])])
        self.assertEqual([e['type'] for e in events],['simple','review'])
        self.assertIn('12명',str(events))
        self.assertNotIn('누구나',str(events)+str(result))
        self.assertEqual(result['delivery']['status'],'incomplete')

class GroundedReadingTests(TestCase):
    def test_per_person_quantities(self):
        self.assertFalse(issue('1인 3권 이내로 한다.','1명은 3권 이내로 빌려요.'))
        self.assertTrue(issue('1인 3권 이내로 한다.','모두 합쳐 3권이에요.'))
    def test_alternatives_scope(self):
        self.assertFalse(issue('세대주 또는 세대원','세대주나 세대원이 신청해요.'))
        self.assertTrue(issue('세대주 또는 세대원','누구나 신청해요.'))
        self.assertTrue(issue('세대주 또는 세대원','세대주나 학생이 신청해요.'))
    def test_stamp(self):
        self.assertFalse(issue('도서 신청서 제출 <별지 제4호서식 개정 2024. 2. 1.>','도서 신청서를 내요.'))
        self.assertTrue(issue('제출 마감 2024. 2. 1.','서류를 내요.'))
    def test_refund_definite(self):
        self.assertTrue(issue('조치사항: 부당 금액 환수','부당 금액을 돌려줘야 할 수 있어요.'))
    def test_quoted_names_kept(self):
        from anchored_reading import plain_terms
        self.assertEqual(plain_terms('「납부하면」','납부'), '「납부하면」')
        self.assertEqual(plain_terms('보험료를 공제해요.','보험료 공제'),'보험료를 공제해요.')
    def test_period_not_guessed(self):
        from anchored_reading import restore_period
        u=dict(coordinate_reading_lines=['○ 신청기간 : 2025. 9. 2.(화) 10:00 ~ 9. 3.(수) 18:00'])
        self.assertIn('9월 3일',restore_period(u,'기한을 지켜 주세요.'))
        self.assertIsNone(restore_period(u,'4월까지 신청해요.'))
        self.assertIsNone(restore_period(dict(u,source_quality={'ocr':True}),'주의하세요.'))
        self.assertIsNone(restore_period(dict(coordinate_reading_lines=['신청기간 : 2025. 9. 2. ~ 9. 3. 단, 주말 제외']),'알려요.'))
    def test_only_complete_rows(self):
        from anchored_reading import eligibility_from_fields
        u=dict(table_cells={'columns':['구분','신청대상','지원규모'],'cells':['정기 모집','21세 이상 성인 중 대학생 등 ※ 2004.01.01.이전 출생한 자','32명 내외']})
        self.assertIn('32명 내외',eligibility_from_fields(u))
        u['table_cells']['cells'][1]+=' 재학생 제외'
        self.assertIsNone(eligibility_from_fields(u))
    def test_no_new_subject(self):
        from anchored_reading import location_field
        t='청년은 서울 안에 있는 등록 가맹점에서 쓸 수 있어요. 단, 온라인은 제외해요.'
        self.assertEqual(location_field({'text':'○ 사용처 서울 내 등록 가맹점'},t),'사용처는 서울 안에 있는 등록 가맹점이에요. 단, 온라인은 제외해요.')
        self.assertIsNone(location_field({'text':'○ 사용처 서울 내 등록 가맹점 중 청년 전용'},t))
