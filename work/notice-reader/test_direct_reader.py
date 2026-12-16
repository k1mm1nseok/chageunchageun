"""Source accounting and bounded repair; no external requests."""
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import direct_reader as d
from service import ReaderError

P={'p1.1':{'page':1,'text':'신청자는 65세 이상이어야 합니다.'},
   'p2.1':{'page':2,'text':'기존 평생교육 희망카드 사용 불가'}}

def row(key,text,topic='eligibility',scope='모든 신청자'):
    return {'ids':[key],'t':topic,'s':scope,'v':[text],'q':False}

def result(rows,duplicates=None,skips=None):
    return {'rows':rows,'duplicates':duplicates or [],'non_guidance':skips or []}

class DirectReaderTests(unittest.TestCase):
    def test_phone_citation_without_phone_text_requires_repair(self):
        p={'p1.1':{'page':1,'text':'오프라인 신청 문의 063-276-8319'}}
        f={'a':{'text':p['p1.1']['text'],'sources':['p1.1']}}
        self.assertIn('a',d.gaps(f,result([row('a','오프라인 신청은 문의하세요.','contact')]),p))
        self.assertFalse(d.gaps(f,result([row('a','오프라인 신청 문의: 063-276-8319','contact')]),p))

    def test_table_scope_alone_does_not_cover_lost_status_or_stolen_identity(self):
        self.assertFalse(d.table_predicate_present('사용기관 자격 상실','기관이 돈을 돌려줘요.'))
        self.assertFalse(d.table_predicate_present('타인 명의 도용','기관이 돈을 돌려줘요.'))
        self.assertTrue(d.table_predicate_present('사용기관 자격 상실','기관이 자격을 잃으면 돈을 돌려줘요.'))

    def test_regular_notice_is_one_complete_request(self):
        answer=result([row('p1.1u1','65세 이상이어야 해요.'),row('p2.1u1','기존 평생교육 희망카드는 사용할 수 없어요.','card','이용자')])
        with tempfile.TemporaryDirectory() as temp,patch.object(d,'edit_group',return_value=answer) as write,patch.object(d,'repair') as repair:
            r=d.generate(P,Path(temp),{'references':[]})
            self.assertEqual(write.call_count,1);self.assertEqual(len(write.call_args.args[0]),2);repair.assert_not_called()
            self.assertEqual({s for i in r['items'] for c in i['clauses'] for s in c['sources']},set(P))

    def test_missing_restriction_requires_one_repair(self):
        answer=result([row('p1.1u1','65세 이상이어야 해요.')],skips=['p2.1u1'])
        with tempfile.TemporaryDirectory() as temp,patch.object(d,'edit_group',return_value=answer),patch.object(d,'repair',return_value=[row('p2.1u1','기존 평생교육 희망카드는 사용할 수 없어요.','card','이용자')]) as repair:
            d.generate(P,Path(temp),{});self.assertEqual(repair.call_count,1)
            self.assertEqual(repair.call_args.args[1],{'p2.1u1'})

    def test_failed_repair_does_not_publish_or_loop(self):
        answer=result([row('p1.1u1','65세 이상이어야 해요.')],skips=['p2.1u1'])
        with tempfile.TemporaryDirectory() as temp,patch.object(d,'edit_group',return_value=answer),patch.object(d,'repair',return_value=[row('p2.1u1','카드를 준비하세요.','card')]) as repair:
            with self.assertRaises(ReaderError):d.generate(P,Path(temp),{})
            self.assertEqual(repair.call_count,1)
            self.assertEqual(json.loads((Path(temp)/'postflight.json').read_text())['missing_or_unverified'],['p2.1u1'])

    def test_unrelated_negative_cannot_prove_named_card_exclusion(self):
        facts={k:{'text':v['text'],'sources':[v['source']]} for k,v in d.source_units(P).items()}
        answer=result([row('p1.1u1','65세 미만은 사용할 수 없어요.'),row('p2.1u1','기존 평생교육 희망카드를 준비하세요.')])
        self.assertIn('p2.1u1',d.gaps(facts,answer,P))

    def test_explicit_fact_wins_over_duplicate_marker(self):
        answer=result([row('p1.1u1','65세 이상이어야 해요.'),row('p2.1u1','기존 평생교육 희망카드는 사용할 수 없어요.','card','이용자')],duplicates=[{'id':'p2.1u1','kept':'p1.1u1'}])
        with tempfile.TemporaryDirectory() as temp,patch.object(d,'edit_group',return_value=answer),patch.object(d,'repair') as repair:
            r=d.generate(P,Path(temp),{});repair.assert_not_called()
            self.assertEqual([i['scope'] for i in r['items']],['모든 신청자','이용자'])

    def test_identical_text_with_different_scopes_is_retained(self):
        from reading_editor import compile_edit
        facts={'a':{'text':'사용자는 신청 가능','sources':['p1.1']},'b':{'text':'기관은 신청 가능','sources':['p2.1']}}
        items=compile_edit(facts,result([row('a','신청할 수 있어요.',scope='이용자'),row('b','신청할 수 있어요.',scope='기관')]))
        self.assertEqual(len(items),2)

    def test_merge_retains_every_original_source_and_uncertainty(self):
        from finish_reader import apply_patch
        a=row('a','기한까지 카드를 준비하세요.','card','이용자')
        b=row('b','재발급도 같은 기한이에요.','card','이용자');b['q']=True
        original=result([a,b])
        edited=apply_patch(original,{'operations':[{'rows':[0,1],'t':'card','s':'이용자','v':'카드 발급과 재발급 모두 정해진 기한을 지켜야 해요.'}]})
        self.assertEqual(edited['rows'][0]['ids'],['a','b']);self.assertTrue(edited['rows'][0]['q'])
        self.assertEqual(len(original['rows']),2)

    def test_conflicting_final_edit_is_rejected(self):
        from finish_reader import apply_patch
        op={'rows':[0],'t':'card','s':'이용자','v':'카드를 준비하세요.'}
        with self.assertRaises(ReaderError):apply_patch(result([row('a','카드')]),{'operations':[op,op]})

    def test_card_deadline_alone_does_not_cover_loss_of_payment(self):
        p={'p1.1':{'page':1,'text':'카드 미발급 시 지원금 미부여(0원 처리)'}}
        facts={'a':{'text':p['p1.1']['text'],'sources':['p1.1']}}
        self.assertEqual(d.gaps(facts,result([row('a','카드 발급 기한을 지켜야 해요.','card')]),p),{'a'})
        self.assertFalse(d.gaps(facts,result([row('a','카드를 발급받지 않으면 지원금을 받지 못해요.','card')]),p))

    def test_real_pdf_merged_table_keeps_institution_actions(self):
        from service import extract_passages
        root=Path(__file__).resolve().parents[2]
        pdf=root/'outputs/data-collection/development/D05/original.pdf'
        passages=extract_passages(pdf.read_bytes())
        table=next(t for p in passages.values() for t in p.get('table_context',[]) if t['page']==7)
        institution=next(r for r in table['rows'] if ''.join(r[0].split())=='사용기관')
        third_party=next(r for r in table['rows'] if '제3자' in r[0])
        self.assertIn('상실한 경우',institution[1]);self.assertIn('동의 없이',institution[1])
        self.assertNotIn('동의 없이',third_party[1]);self.assertIn('등록취소',institution[2])

    def test_table_alias_attaches_only_to_matching_subject(self):
        facts={'a':{'text':'표','sources':['p1.1']},'b':{'text':'기관 자격 상실','sources':['p1.1'],'table_scope':'사용기관'}}
        e=result([row('a','처리돼요.','penalty','제3자'),row('a','기관 등록이 취소돼요.','penalty','사용기관')],duplicates=[{'id':'b','kept':'a'}])
        r=d.resolve_table_aliases(facts,e)
        self.assertNotIn('b',r['rows'][0]['ids']);self.assertIn('b',r['rows'][1]['ids']);self.assertEqual(r['duplicates'],[])

    def test_missing_dates_are_not_covered_by_referencing_whole_schedule(self):
        p={'p1.1':{'page':1,'text':'신청: 2026.7.1. 검토: 2026.7.2. 발표: 2026.7.3.'}}
        fs={'a':{'text':p['p1.1']['text'],'sources':['p1.1']}}
        self.assertEqual(d.gaps(fs,result([row('a','7월 1일 신청해요.','dates')]),p),{'a'})

    def test_optional_learning_plan_is_not_selection_criterion(self):
        p={'p1.1':{'page':1,'text':'소득기준 및 학습계획 입력 여부를 기준으로 우선 선발'}}
        fs={'a':{'text':p['p1.1']['text'],'sources':['p1.1']}}
        self.assertEqual(d.gaps(fs,result([row('a','학습계획은 선택이에요.','documents')]),p),{'a'})

    def test_extracted_table_cells_are_checked_as_original_evidence(self):
        from fact_checks import evidence_text,check_facts
        p={'page':1,'text':'지원 규모','table_context':[{'columns':['유형','인원'],'rows':[['일반','118명']]}]}
        self.assertFalse(check_facts('118명을 뽑아요.',evidence_text(p)))
        self.assertTrue(check_facts('119명을 뽑아요.',evidence_text(p)))

if __name__=='__main__':unittest.main()
