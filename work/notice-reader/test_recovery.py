"""Failure isolation tests, without provider calls or semantic-accuracy claims."""
import copy
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from general_reader import parse_partial, compile_result, units_from
from service import connect_evidence
from test_general_reader import example
from pdf_tables import read, inside_page

class RecoveryTests(unittest.TestCase):
    def test_editorial_stamp_is_not_an_action_deadline(self):
        from general_reader import missing_anchors
        source='자료는 반납해야 합니다. <개정 2026. 11. 2.>'
        self.assertEqual(missing_anchors(source,'자료를 돌려줘야 해요.',source),[])
        source='2026년 11월 2일부터 시행합니다. <개정 2026. 10. 1.>'
        self.assertTrue(missing_anchors(source,'시행합니다.',source))
        source='2026년 11월 2일까지 반납해야 합니다. <개정 2026. 10. 1.>'
        self.assertTrue(missing_anchors(source,'자료를 돌려줘야 해요.',source))

    def test_unknown_evidence_rejects_only_its_row_and_preserves_raw(self):
        title, _, units, rows=example('school')
        rows[0]['ids'].append('invented-id')
        answer={'title':title,'rows':rows};before=copy.deepcopy(answer)
        kept,audit=parse_partial(answer,list(units),units)
        self.assertEqual(kept,[rows[1]])
        self.assertEqual(answer,before)
        self.assertEqual([a['status'] for a in audit],['rejected','accepted'])

    def test_sequence_with_no_list_keeps_text_but_all_any_stay_strict(self):
        title,_,units,rows=example('school')
        for relation in ('sequence','all','any'):
            with self.subTest(relation=relation):
                row=copy.deepcopy(rows[0]);row['relation']=relation
                kept,_=parse_partial({'title':title,'rows':[row]},list(units),units)
                if relation=='sequence':
                    self.assertEqual(kept[0]['body'],row['body'])
                    self.assertEqual(kept[0]['relation'],'plain')
                else:self.assertEqual(kept,[])

    def test_known_context_does_not_claim_unassigned_coverage(self):
        title,_,units,rows=example('school')
        rows[0]['context']=rows[1]['ids'][:]
        kept,audit=parse_partial({'title':title,'rows':rows},rows[0]['ids'],units)
        self.assertEqual(len(kept),1)
        self.assertEqual(kept[0]['ids'],rows[0]['ids'])
        self.assertEqual(kept[0]['context'],rows[1]['ids'])
        self.assertEqual(audit[-1]['status'],'outside_assignment')

    def test_known_cross_part_evidence_is_kept_not_silently_dropped(self):
        title,_,units,rows=example('school')
        owned=rows[0]['ids'][:];rows[0]['ids']+=rows[1]['ids']
        kept,audit=parse_partial({'title':title,'rows':[rows[0]]},owned,units)
        self.assertEqual(kept[0]['ids'],rows[0]['ids'])
        self.assertEqual(audit[0]['cross_part_ids'],rows[1]['ids'])

    def test_missing_explanations_group_by_page_and_mark_incomplete(self):
        p={'p9.1':{'page':9,'text':'학생이 신청합니다. 교사는 신청할 수 없습니다.'},
           'p10.1':{'page':10,'text':'접수 뒤 변경할 수 없습니다.'}}
        units=units_from(p);draft=compile_result('학교 안내',[],units,p)
        result=connect_evidence(draft,p)
        self.assertEqual(len(result['items'][0]['clauses']),2)
        self.assertEqual(result['delivery']['missing_unit_count'],len(units))
        self.assertEqual(result['delivery']['affected_pages'],[9,10])
        self.assertEqual(result['delivery']['status'],'incomplete')
        self.assertFalse(result['delivery']['meaning_verified'])
        for c in result['items'][0]['clauses']:
            self.assertEqual(c['checks'],[]) # page labels are not document facts
            self.assertEqual(c['confirmation']['type'],'missing_explanation')

    def test_blocked_explanation_cannot_appear_as_complete(self):
        title,p,units,rows=example('payment');rows[0]['body']='90000원을 내야 해요.'
        result=connect_evidence(compile_result(title,rows,units,p),p)
        self.assertEqual(result['delivery']['status'],'incomplete')
        self.assertEqual(result['delivery']['affected_pages'],[1])
        self.assertEqual(result['delivery']['missing_unit_count'],0)

    def test_bad_table_does_not_erase_other_tables_or_pages(self):
        bad=SimpleNamespace(rows=[SimpleNamespace(cells=[(0,0,10,110)])])
        good=SimpleNamespace(rows=[SimpleNamespace(cells=[(0,0,10,20)])])
        pages=[SimpleNamespace(bbox=(0,0,100,100),extract_text=lambda:'원문',find_tables=lambda:[bad,good]),
               SimpleNamespace(bbox=(0,0,100,100),extract_text=lambda:'다음 쪽',find_tables=lambda:[good])]
        class PDF:
            def __enter__(self):return SimpleNamespace(pages=pages)
            def __exit__(self,*args):return False
        with patch.dict(sys.modules,{'pdfplumber':SimpleNamespace(open=lambda _:PDF())}),patch('pdf_tables.table_records',side_effect=lambda p,t,n:[{'page':n,'rows':[['보존']]}]):
            result=read('unused.pdf')
        self.assertEqual([r['page'] for r in result if r.get('rows')],[1,2])
        self.assertEqual(sum(r.get('warning_code')=='cell_outside_page' for r in result),1)
        self.assertFalse(inside_page(pages[0],(0,0,10,110)))

    def test_tax_glossary_requires_tax_context_and_does_not_replace_text(self):
        from rag import collect
        from easy_language import reading_notes
        p={'tax':{'page':1,'text':'자동차세 연납은 연세액에서 공제한 금액을 미리 내는 제도입니다.'},
           'other':{'page':2,'text':'공제회 회원을 모집합니다.'}}
        refs=collect(p,include_style=False)['references']
        tax=[r for r in refs if r['id'].startswith('HELP-tax-')]
        self.assertEqual({r['term'] for r in tax},{'연납','연세액','공제'})
        self.assertTrue(all(r['eligible_source_ids']==['tax'] for r in tax))
        self.assertTrue(all(not r['automatic_substitution'] for r in tax))
        self.assertTrue(reading_notes('연납으로 연세액에서 공제를 받아요.',['tax'],tax))

if __name__=='__main__':unittest.main()
