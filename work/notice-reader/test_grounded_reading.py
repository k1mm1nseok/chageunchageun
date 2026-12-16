"""Regressions for merged headers, literal blanks and contextual RAG senses."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from pdf_tables import merged_grid
from rag import collect
from easy_language import reading_notes
from term_matching import matches_term
from fact_checks import check_facts, evidence_text


class GroundedReadingTests(unittest.TestCase):
    def test_jurisdiction_is_not_automatically_a_residence_requirement(self):
        from source_constraints import residence_conflicts
        self.assertTrue(residence_conflicts('해당 지역에 사는 성인만 신청해요.','관내 성인 중 담당자가 위촉한 사람'))
        self.assertFalse(residence_conflicts('해당 지역에 사는 성인이 신청해요.','관내 거주 성인이 신청한다.'))
        self.assertFalse(residence_conflicts('기관이 담당하는 지역의 성인 중 위촉한 사람이에요.','관내 성인 중 위촉한 사람'))
    def test_person_quota_is_not_a_different_unit_from_people(self):
        self.assertEqual(check_facts('1인당 5권까지 빌릴 수 있어요.','1인 5권 이내'),[])
        self.assertTrue(check_facts('1인당 5000원이에요.','총 5000원이에요.'))
        self.assertEqual(check_facts('1명이 2권까지 신청해요.','매월 1인 2권까지 신청할 수 있다.'),[])
        self.assertEqual(check_facts('4명 이상이어야 해요.','최소 4인 이상이어야 한다.'),[])
        self.assertTrue(check_facts('4명 미만이에요.','최소 4인 이상이어야 한다.'))
    def test_form_cells_are_read_once_without_invented_column_names(self):
        from pdf_tables import table_records
        boxes=[(0,0,50,10),(50,0,100,10),(0,10,100,70)]
        words={boxes[0]:'전시희망일자',boxes[1]:'년 월 일',boxes[2]:'시설을 사용한 뒤 정리해야 합니다. '*12}
        page=SimpleNamespace(bbox=(0,0,100,100),crop=lambda c:SimpleNamespace(extract_text=lambda:words[c]))
        table=SimpleNamespace(bbox=(0,0,100,70),rows=[SimpleNamespace(cells=boxes[:2]),SimpleNamespace(cells=[boxes[2],None])])
        result=table_records(page,table,1)[0]
        self.assertEqual(result['kind'],'cell_grid');self.assertEqual(len(result['cells']),3)
        self.assertNotIn('columns',result);self.assertFalse(result['header_relationships_inferred'])
    def grid(self):
        cells={
            (0,0,10,20):'서류', (10,0,30,10):'방법', (30,0,40,20):'대상',
            (10,10,20,20):'온라인', (20,10,30,20):'파일 제출',
            (0,20,10,30):'동의서', (10,20,20,30):'○', (20,20,30,30):'',
            (30,20,40,40):'학생', (0,30,10,40):'선택 자료',
            (10,30,20,40):'○', (20,30,30,40):'',
        }
        rows=[[(0,0,10,20),(10,0,30,10),None,(30,0,40,20)],
              [None,(10,10,20,20),(20,10,30,20),None],
              [(0,20,10,30),(10,20,20,30),(20,20,30,30),(30,20,40,40)],
              [(0,30,10,40),(10,30,20,40),(20,30,30,40),None]]
        page=SimpleNamespace(crop=lambda bbox:SimpleNamespace(extract_text=lambda:cells[bbox]))
        table=SimpleNamespace(bbox=(0,0,40,40),rows=[SimpleNamespace(cells=row) for row in rows])
        return page,table

    def test_merged_headers_keep_online_and_file_columns_distinct(self):
        page,table=self.grid();result=merged_grid(page,table)
        self.assertEqual(result['columns'],['서류','방법 / 온라인','방법 / 파일 제출','대상'])
        self.assertEqual(result['rows'][0],['동의서','○','','학생'])
        self.assertEqual(result['rows'][1],['선택 자료','○','','학생'])
        self.assertEqual(result['cell_boxes'][0][3],result['cell_boxes'][1][3])
        self.assertNotEqual(result['cell_boxes'][0][2],result['cell_boxes'][1][2])

    def test_missing_rectangle_is_not_filled_from_previous_row(self):
        page,table=self.grid();table.rows[-1].cells[2]=None
        self.assertIsNone(merged_grid(page,table))

    def test_payment_points_are_not_emphasis(self):
        p={'p1.1':{'page':1,'text':'카드에 지원금 포인트를 충전합니다. 결제할 때 씁니다.'}}
        with patch('rag.engine',side_effect=AssertionError('no embedding load')):
            result=collect(p,include_style=False)
        self.assertFalse(any(r['term']=='포인트' and r['explanation']=='강조점' for r in result['references']))

    def test_published_mapping_is_candidate_not_user_facing_definition(self):
        p={'p1.1':{'page':1,'text':'카드를 다른 사람에게 양도하면 안 됩니다.'}}
        result=collect(p,include_style=False)
        candidates=[r for r in result['references'] if r['term']=='양도하다']
        self.assertTrue(candidates)
        self.assertEqual(candidates[0]['role'],'wording_candidate_not_definition')
        self.assertFalse(candidates[0]['automatic_substitution'])
        self.assertEqual(reading_notes('양도하다',['p1.1'],candidates),[])

    def test_korean_verb_endings_without_substring_collision(self):
        self.assertTrue(matches_term('기관에서 심의해요.',['심의']))
        self.assertTrue(matches_term('신청을 도와줄 대리인이에요.',['대리인']))
        self.assertTrue(matches_term('돈을 납부해야 합니다.',['납부']))
        self.assertTrue(matches_term('서류를 제출하면 돼요.',['제출']))
        self.assertFalse(matches_term('공동인증서류라는 이름',['공동인증서']))
        self.assertFalse(matches_term('비수급자는 제외',['수급자']))

    def test_coordinate_line_is_evidence_not_current_date_inference(self):
        p={'text':'신청기간 : 2026. 월) 10:00 ~ 07. 01.(수) 18:00\n06. 22.(',
           'coordinate_reading_lines':['신청기간 : 2026. 06. 22.(월) 10:00 ~ 07. 01.(수) 18:00']}
        evidence=evidence_text(p)
        self.assertEqual(check_facts('2026년 6월 22일 오전 10시',evidence,evidence),[])
        self.assertTrue(check_facts('2027년 6월 22일 오전 10시',evidence,evidence))

    def test_table_and_its_text_never_go_to_different_writers(self):
        from general_reader import partitions
        units={'a':{'source':'p1','text':'가'*6000},'b':{'source':'p2','text':'나'*2500},
               'c':{'source':'p2','text':'다'*2500},'d':{'source':'p3','text':'라'*1000}}
        jobs=partitions(units)
        self.assertEqual(len(jobs),2)
        self.assertTrue(any('b' in job and 'c' in job for job in jobs))

    def test_owned_context_is_normalized_without_certifying_meaning(self):
        from general_reader import parse_rows
        from test_general_reader import example
        title,_,units,rows=example('school')
        key=rows[1]['ids'][0];rows[0]['context']=[key]
        output=parse_rows({'title':title,'rows':rows},list(units),units)
        self.assertIn(key,output[0]['ids']);self.assertNotIn(key,output[0]['context'])

    def test_payment_amount_supplies_glossary_context_after_line_wrap(self):
        p={'p1':{'page':1,'text':'30000원을 납부해\n야 합니다.'}}
        refs=collect(p,include_style=False)['references']
        self.assertTrue(any(r['term']=='납부' and 'p1' in r['eligible_source_ids'] for r in refs))

    def test_source_label_lists_allow_punctuation_not_paraphrases(self):
        from source_constraints import scope_located
        self.assertTrue(scope_located('학생, 교직원','학생과 교직원에게 적용합니다.'))
        self.assertTrue(scope_located('AI·디지털 이용권','AI‧디지털 이용권'))
        self.assertFalse(scope_located('모든 주민','일부 주민에게 적용합니다.'))

    def test_online_authentication_mark_is_not_file_submission(self):
        from source_constraints import submission_conflicts
        row={'columns':['제출서류','제출 방법 / 온라인 작성(인증)','제출 방법 / 파일(스캔) 별도 첨부'],
             'cells':['신분증 사본(본인인증)','○','']}
        self.assertTrue(submission_conflicts('신분증 사본을 온라인으로 제출하세요.',[row]))
        self.assertFalse(submission_conflicts('온라인에서 본인인증을 해요.',[row]))
        row['cells'][-1]='○'
        self.assertFalse(submission_conflicts('신분증 사본을 파일로 제출하세요.',[row]))

    def test_explicit_penalty_is_not_softened_to_maybe(self):
        from source_constraints import certainty_conflicts
        self.assertTrue(certainty_conflicts('불이익을 받을 수 있어요.','규정을 위반하면 불이익 부과'))
        self.assertFalse(certainty_conflicts('불이익을 받을 수 있어요.','규정을 위반하면 불이익을 받을 수 있음'))
        self.assertFalse(certainty_conflicts('불이익을 받아요.','규정을 위반하면 불이익 부과'))

    def test_common_rule_cannot_silently_be_narrowed_to_table_subject(self):
        from source_constraints import subject_conflicts
        p={'p1':{'table_context':[{'columns':['구분','시간'],'rows':[['방문자','09:00'],['직원','08:00']]}]}}
        self.assertTrue(subject_conflicts('방문자는 동쪽 문으로 들어가요.','동쪽 문으로 출입합니다.',p))
        self.assertFalse(subject_conflicts('방문자는 동쪽 문으로 들어가요.','방문자는 동쪽 문으로 출입합니다.',p))
        self.assertFalse(subject_conflicts('동쪽 문으로 들어가요.','동쪽 문으로 출입합니다.',p))

    def test_chapter_grouping_keeps_every_clause_and_its_scope(self):
        import copy
        from general_reader import group_source_chapters
        items=[{'group':'a','heading':'청소 시간','scope':'관리자','clauses':[{'text':'월요일에 청소해요.','fact_ids':['p1:u1']}]},
               {'group':'b','heading':'금지 행동','scope':'방문자','clauses':[{'text':'뛰지 마세요.','fact_ids':['p2:u1']}]},
               {'group':'c','heading':'퇴실 시간','scope':'방문자','clauses':[{'text':'문을 닫기 전에 나가요.','fact_ids':['p2:u2']}]}]
        before=copy.deepcopy(items)
        result,sections=group_source_chapters(items,[],{'p1':{'text':'Ⅰ 시설 관리\n청소'},'p2':{'text':'Ⅱ 이용 규칙\n안내'}})
        self.assertEqual([s['title'] for s in sections],['시설 관리','이용 규칙'])
        self.assertEqual([i['clauses'] for i in result],[i['clauses'] for i in before])
        self.assertEqual([i['scope'] for i in result],[i['scope'] for i in before])

if __name__=='__main__':unittest.main()
