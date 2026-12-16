"""Offline contract/failure tests. Synthetic examples are not model evaluations."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from general_reader import units_from, partitions, parse_rows, compile_result, generate
from service import connect_evidence, ReaderError


CASES = {
    'payment': ('납부 안내', [
        ('낼 돈과 기한', '납부자는 2026년 12월 10일까지 30000원을 납부해야 합니다.',
         '납부자', '2026년 12월 10일까지 30000원을 내야 해요.'),
        ('기한이 지나면', '납부 기한을 경과한 경우에는 담당 부서에 납부 방법을 문의해야 합니다.',
         '', '기한이 지났다면 담당 부서에 돈을 내는 방법을 물어보세요.')]),
    'school': ('학교 체험학습 안내', [
        ('내야 하는 서류', '참가 학생은 보호자 동의서를 제출해야 합니다.',
         '참가 학생', '보호자 동의서를 내야 해요.'),
        ('일정이 바뀌는 경우', '우천 시 체험학습 일정은 변경될 수 있습니다.',
         '', '비가 오면 체험학습 날짜가 바뀔 수 있어요.')]),
    'facility': ('시설 이용 안내', [
        ('이용 시간', '이용 시간은 09:00부터 18:00까지입니다.',
         '', '09:00부터 18:00까지 이용할 수 있어요.'),
        ('들어올 수 없는 때', '점검일에는 출입을 금지합니다. 다만, 점검 담당자는 출입할 수 있습니다.',
         '', '점검하는 날에는 들어갈 수 없어요. 다만 점검 담당자는 들어갈 수 있어요.')]),
    'decision': ('행정처분 안내', [
        ('결정에 이의가 있다면', '처분을 통지받은 날부터 30일 이내에 이의신청서를 제출할 수 있습니다.',
         '', '결정을 통지받은 날부터 30일 이내에 이의신청서를 낼 수 있어요.'),
        ('효력이 사라지는 경우', '허가를 받은 기관은 허가 취소 시 운영할 수 없습니다.',
         '허가를 받은 기관', '허가가 취소되면 운영할 수 없어요.')]),
    'emergency': ('시설 대피 안내', [
        ('밖으로 나가는 방법', '화재 시에는 계단으로 대피하십시오. 승강기는 사용하지 마십시오.',
         '', '불이 나면 계단으로 나가세요. 엘리베이터는 타지 마세요.')]),
    'benefit': ('지원 안내', [
        ('신청 조건', '신청자는 65세 이상이면서 수급권자 또는 차상위계층이어야 합니다.',
         '신청자', '65세 이상이고, 수급권자 또는 차상위계층이어야 해요.')]),
}

def example(name):
    title, values = CASES[name]
    passages = {f'p{i}.1': {'page': i, 'text': source} for i, (_, source, _, _) in enumerate(values, 1)}
    units = units_from(passages)
    rows = []
    for i, (heading, _, scope, easy) in enumerate(values, 1):
        rows.append({'ids': [key for key, unit in units.items() if unit['page'] == i], 'context': [],
            'heading': heading, 'scope': scope, 'body': easy, 'details': [], 'relation': 'plain',
            'kind': '안내', 'wording': []})
    return title, passages, units, rows

class GeneralReaderTests(unittest.TestCase):
    def test_pure_chapter_heading_is_not_misreported_as_an_omitted_condition(self):
        p={'p1':{'page':1,'text':'제8장 도서관 자원봉사자 운영에 관한 사항'},
           'p2':{'page':2,'text':'제9장 신청자는 65세 이상이어야 한다.'}}
        u=units_from(p);r=compile_result('안내',[],u,p)
        missing={k for i in r['items'] for c in i['clauses'] for k in c.get('fact_ids',[])}
        self.assertNotIn('p1:u1',missing);self.assertIn('p2:u1',missing)
    def test_form_reference_is_context_and_does_not_forge_coverage(self):
        from source_graph import attach_printed_context
        p={'p1':{'page':1,'text':'제3조【전시】 작품은 10점 이상이어야 한다. 별지 제2호서식을 제출한다.'},
           'p2':{'page':2,'text':'<별지 제2호서식>\n전시 신청서\n작품 사진 3점 첨부'},
           'p3':{'page':3,'text':'<별지 제9호서식>\n관계없는 서식'}}
        u=units_from(p);article=next(k for k,v in u.items() if '제3조' in v['text']);form=next(k for k,v in u.items() if '사진 3점' in v['text'])
        r=attach_printed_context([{'ids':[article],'context':[]},{'ids':[form],'context':[]}],u)
        self.assertIn(form,r[0]['context']);self.assertIn(article,r[1]['context'])
        self.assertEqual(r[1]['ids'],[form]);self.assertFalse(any(k.startswith('p3:') for k in r[0]['context']))
    def test_printed_article_scope_continues_across_pages_but_stops_at_appendix(self):
        from source_graph import attach_printed_context
        p={'p1.1':{'page':1,'text':'제8조【회원】 회원에게 적용한다.\n1) 책을 빌릴 수 있다.'},
           'p2.1':{'page':2,'text':'② 하루에 3권까지 빌릴 수 있다.\n제9조【방문자】 방문자는 책을 빌릴 수 없다.\n<별지 제1호서식>\n주소와 이름'}}
        u=units_from(p)
        opening=next(k for k,v in u.items() if '제8조' in v['text'])
        continued=next(k for k,v in u.items() if '②' in v['text'])
        appendix=next(k for k,v in u.items() if '별지' in v['text'])
        self.assertTrue(all(not ('제8조' in v['text'] and '제9조' in v['text']) for v in u.values()))
        rows=[{'ids':[continued],'context':[]},{'ids':[appendix],'context':[]}]
        attached=attach_printed_context(rows,u)
        self.assertEqual(attached[0]['context'],[opening]);self.assertFalse(attached[1]['context'])
        self.assertEqual(attached[0]['ids'],[continued]);self.assertEqual(rows[0]['context'],[])
    def test_six_document_domains_use_same_contract_and_preserve_scope(self):
        for name in CASES:
            with self.subTest(name=name):
                title, passages, units, rows = example(name)
                parse_rows({'title': title, 'rows': rows}, list(units), units)
                result = connect_evidence(compile_result(title, rows, units, passages), passages)
                self.assertEqual(result['state'], 'generated')
                self.assertEqual(result['coverage']['linked_count'], len(units))
                self.assertFalse(result['validation']['all_conditions_verified'])
                self.assertEqual({s['title'] for s in result['sections']}, {r['heading'] for r in rows})
                self.assertEqual([i['scope'] for i in result['items']], [r['scope'] for r in rows])

    def test_unlinked_sentence_and_exception_are_not_silently_skipped(self):
        _, passages, units, rows = example('facility')
        rows[1]['ids'] = rows[1]['ids'][:1]  # leave the explicit exception unlinked
        result = connect_evidence(compile_result('시설 안내', rows, units, passages), passages)
        self.assertEqual(result['state'], 'needs_review')
        self.assertTrue(any('다만' in i.get('source_excerpt', '') for i in result['issues']))
        self.assertTrue(any(c['kind'] == '확인 필요' for i in result['items'] for c in i['clauses']))

    def test_citing_paragraph_does_not_excuse_omitted_date(self):
        title, passages, units, rows = example('payment')
        rows[0]['body'] = '30000원을 내야 해요.'
        result = connect_evidence(compile_result(title, rows, units, passages), passages)
        self.assertEqual(result['state'], 'needs_review')
        self.assertTrue(any('날짜' in i['message'] for i in result['issues']))
        self.assertEqual(result['items'][0]['clauses'][0]['state'], 'needs_review')

    def test_neighboring_number_is_not_evidence_for_another_unit(self):
        passages = {'p1.1': {'page': 1, 'text': '이용자는 1000원을 내야 합니다. 기관은 30000원을 내야 합니다.'}}
        units = units_from(passages)
        rows = [dict(ids=[key], context=[], heading='낼 돈', scope='', body='30000원을 내야 해요.',
            details=[], relation='plain', kind='안내', wording=[]) for key in units]
        result = connect_evidence(compile_result('납부', rows, units, passages), passages)
        self.assertEqual(result['items'][0]['clauses'][0]['state'], 'needs_review')
        self.assertNotIn('30000원', result['items'][0]['clauses'][0]['text'])

    def test_wrong_role_is_detected_even_when_number_matches(self):
        title, passages, units, rows = example('decision')
        rows[1]['scope'] = '이용자'
        result = compile_result(title, rows, units, passages)
        self.assertTrue(any('적용 대상' in i['message'] for i in result['unit_issues']))
        checked = connect_evidence(result, passages)
        self.assertEqual(checked['items'][1]['scope'], '적용 대상 확인 필요')
        self.assertNotIn('운영할 수 없어요', checked['items'][1]['clauses'][0]['text'])

    def test_table_headers_are_not_limited_to_benefits(self):
        p = {'p2.1': {'page': 2, 'text': '시설 이용료', 'table_context': [{
            'columns': ['시설', '이용 시간', '요금', '제외', '문의'],
            'rows': [['체육관', '09:00', '1000원', '점검일', '02-123-4567']]}]}}
        units = units_from(p)
        table = [u for u in units.values() if u['kind'] == 'table_row']
        self.assertEqual(len(table), 1)
        self.assertIn('시설: 체육관', table[0]['text'])
        self.assertIn('제외: 점검일', table[0]['text'])

    def test_parenthetical_qualifier_has_parent_and_own_identity(self):
        p = {'p1.1': {'page': 1, 'text': '학생이 신청합니다(휴학생은 제외).'}}
        units = units_from(p)
        q = next(v for v in units.values() if v['kind'] == 'qualification')
        self.assertIn(q['text'], units[q['parent_id']]['text'])

    def test_nested_condition_keeps_mandatory_age_above_alternatives(self):
        title, passages, units, rows = example('benefit')
        rows[0].update(body='65세 이상이어야 해요. 아래 두 조건 중 하나에도 해당해야 해요.',
            details=['수급권자예요.', '차상위계층이에요.'], relation='any')
        result = connect_evidence(compile_result(title, rows, units, passages), passages)
        structure = result['items'][0]['clauses'][0]['reading_structure']
        self.assertIn('65세 이상', structure['lead'])
        self.assertEqual(structure['relation'], 'any')
        self.assertEqual(len(structure['details']), 2)

    def test_foreign_reference_and_incomplete_relations_rejected(self):
        title, _, units, rows = example('school')
        bad = copy.deepcopy(rows); bad[0]['ids'] = ['unknown']
        with self.assertRaises(ReaderError):parse_rows({'title': title, 'rows': bad}, list(units), units)
        bad = copy.deepcopy(rows); bad[0]['relation'] = 'all'; bad[0]['details'] = ['하나']
        with self.assertRaises(ReaderError):parse_rows({'title': title, 'rows': bad}, list(units), units)

    def test_partition_is_complete_disjoint_and_bounded(self):
        units = {str(i): {'text': '내용 ' * 500} for i in range(60)}
        groups = partitions(units)
        self.assertLessEqual(len(groups), 4)
        self.assertEqual([k for group in groups for k in group], list(units))

    def test_small_document_one_call_no_editor_retry_and_no_style_facts(self):
        title, passages, units, rows = example('school')
        def fake(payload, folder):
            sent = json.loads(payload['input'])
            self.assertEqual(sent['wording_references'], [])
            self.assertEqual(sent['source_units'], units)
            self.assertNotIn('original_document', sent)  # no double input copy
            return {'title': title, 'rows': rows}
        with tempfile.TemporaryDirectory() as temp, patch('general_reader.provider_call', side_effect=fake) as api:
            result = generate(passages, Path(temp), {'references': [{'role':'style_candidate_not_document_facts','id':'OLD'}]})
            self.assertEqual(api.call_count, 1)
            self.assertEqual(result['generation_plan']['editor_calls'], 0)
            self.assertEqual(result['generation_plan']['automatic_retries'], 0)

    def test_output_truncation_never_retries_or_masquerades_as_success(self):
        _, passages, _, _ = example('school')
        with tempfile.TemporaryDirectory() as temp, patch('general_reader.provider_call', side_effect=ReaderError('truncated')) as api:
            with self.assertRaises(ReaderError):generate(passages, Path(temp), {'references': []})
            self.assertEqual(api.call_count, 1)
            self.assertTrue((Path(temp) / 'general_parts/0/failure.json').exists())

    def test_failed_part_is_kept_as_missing_source_not_success(self):
        title, passages, units, rows = example('school')
        jobs = [[key for key, unit in units.items() if unit['page'] == page] for page in (1, 2)]
        def fake(payload, folder):
            if folder.name == '1': raise ReaderError('incomplete')
            return {'title': title, 'rows': [rows[0]]}
        with tempfile.TemporaryDirectory() as temp, patch('general_reader.partitions', return_value=jobs), patch('general_reader.provider_call', side_effect=fake) as api:
            result = connect_evidence(generate(passages, Path(temp), {'references': []}), passages)
            self.assertEqual(api.call_count, 2)
            self.assertEqual(result['state'], 'needs_review')
            self.assertEqual(result['generation_plan']['failed_parts'], [1])
            self.assertTrue(any(i['sources'] == ['p2.1'] for i in result['issues']))

    def test_table_extraction_uncertainty_does_not_disappear(self):
        title, passages, units, rows = example('payment')
        passages['p1.1']['extraction_warnings'] = ['표의 합쳐진 칸을 확인하지 못했어요.']
        result = connect_evidence(compile_result(title, rows, units, passages), passages)
        self.assertEqual(result['state'], 'needs_review')
        self.assertTrue(any(i['code'] == 'source_extraction' for i in result['issues']))

    def test_folios_require_extractor_metadata_and_amounts_survive(self):
        p={'p1.1':{'page':1,'text':'35'},'p1.2':{'page':1,'text':'1쪽','layout_role':'page_folio'}}
        units=units_from(p)
        self.assertEqual([u['text'] for u in units.values()],['35'])

    def test_yearless_source_date_accepts_explicit_year_but_wrong_day_does_not(self):
        from general_reader import missing_anchors
        self.assertFalse(missing_anchors('06. 22.', '2026년 6월 22일', '2026년 공고'))
        self.assertTrue(missing_anchors('06. 22.', '2026년 6월 23일', '2026년 공고'))

    def test_optional_document_cannot_be_rendered_as_all_required(self):
        title,passages,units,rows=example('school')
        rows[0].update(body='서류를 내세요.',details=['보호자 동의서','선택 서류: 학습계획서'],relation='all')
        result=connect_evidence(compile_result(title,rows,units,passages),passages)
        clause=result['items'][0]['clauses'][0]
        self.assertEqual(clause['state'],'needs_review')
        self.assertNotIn('reading_structure',clause)
        self.assertTrue(any('선택 사항' in i['message'] for i in result['issues']))


if __name__ == '__main__':
    unittest.main()
