# coding: utf-8
import copy
import unittest
from fact_checks import check_facts
from easy_language import simplify, reading_notes
from validation import validate_guidance

class TypedFactsTests(unittest.TestCase):
    def test_abbreviated_year_requires_unique_document_year(self):
        self.assertEqual(check_facts('2026년 12월 31일까지','‘26년 12월 31일까지','2026년 모집'),[])
        self.assertTrue(check_facts('2026년 12월 31일까지','‘26년 12월 31일까지','1926년 및 2026년'))
    def test_person_rate_equivalent_but_total_is_not(self):
        self.assertEqual(check_facts('1명당 35만원','1인당 35만원'),[])
        self.assertTrue(check_facts('1명 35만원','1인당 35만원'))
    def test_reversed_single_field_not_arbitrary_table(self):
        self.assertEqual(check_facts('154명','○ 지원내용 명 : 154'),[])
        self.assertTrue(check_facts('154명','명 원\n35 154'))
    def test_date_pairs_not_number_bag(self):
        self.assertTrue(check_facts('2026년 7월 6일','2026년 6월 7일'))
    def test_wrong_age_boundary(self):
        self.assertTrue(check_facts('65세 초과','65세 이상'))
    def test_day_month_mismatch_and_amount_remain_blocked(self):
        self.assertTrue(check_facts('2026년 7월 1일','2026년 6월 1일'))
        self.assertTrue(check_facts('35만원','35원'))
    def test_year_never_inferred_from_current_clock(self):
        self.assertTrue(check_facts('2026년 12월 31일','12월 31일'))
    def test_language_preserves_conditions_and_familiar_terms(self):
        text='65세 이상이고 차상위계층인 사람만 신청할 수 있습니다. 홈페이지에서 신청해야 합니다.'
        easy,_=simplify(text)
        self.assertIn('65세 이상이고 차상위계층인 사람만',easy)
        self.assertIn('홈페이지',easy)
        self.assertEqual(check_facts(easy,text),[])
    def test_no_unsupported_offline_to_visit_change(self):
        text='오프라인 신청은 우편으로 해야 합니다.'
        self.assertIn('오프라인',simplify(text)[0])
    def test_no_notice_specific_numeric_rules(self):
        for age in [19,30,65,80]:
            n=reading_notes(f'{age}세 미만', ['p1.1'],[])[0]
            self.assertIn(f'{age}세는 포함하지 않아요',n['explanation'])
    def test_specific_uncertainty_preserved(self):
        p={'p1.1':{'page':1,'text':'온라인 신청만 가능. 방문이 필요한 경우 사전 문의.'}}
        t='방문 신청이 가능한지는 기관에 먼저 문의해야 합니다.'
        d={'title':'안내','items':[{'group':'준비서류와 절차','heading':'신청 방법','clauses':[
            {'text':t,'kind':'확인 필요','sources':['p1.1'],'wording_references':[]}]}],
            'source_review':[{'source_id':'p1.1','disposition':'explained','reason':'문의 안내'}]}
        r=validate_guidance(d,p,{'references':[]})
        self.assertIn('문의해야 해요',r['items'][0]['clauses'][0]['text'])
        self.assertEqual(r['items'][0]['clauses'][0]['confirmation']['type'],'source_ambiguity')
        self.assertFalse(r['validation']['all_conditions_verified'])

if __name__=='__main__':unittest.main()

class OmissionTests(unittest.TestCase):
    def test_citation_does_not_mean_all_qualifiers_retained(self):
        from fact_checks import omitted_cautions
        p={'p1.1':{'page':1,'text':'사용기간은 2026년 12월 31일까지입니다.\n※ 사용기간은 이용현황에 따라 변경될 수 있습니다.'}}
        c=[{'text':'2026년 12월 31일까지 쓸 수 있어요.','sources':['p1.1']}]
        self.assertEqual(omitted_cautions(p,c)[0]['code'],'missing_change_caution')
        c[0]['text']+=' 사용기간은 바뀔 수 있어요.'
        self.assertEqual(omitted_cautions(p,c),[])
    def test_unrelated_notice_date_change_not_covered(self):
        from fact_checks import omitted_cautions
        p={'p1.1':{'page':1,'text':'※ 신청기간은 변경될 수 있습니다.'}}
        c=[{'text':'사용기간은 바뀔 수 있어요.','sources':['p1.1']}]
        self.assertTrue(omitted_cautions(p,c))

class SourceNotationTests(unittest.TestCase):
    def test_restore_abbreviated_year_does_not_guess_century(self):
        from fact_checks import restore_source_year_notation
        text,edits=restore_source_year_notation('2023년 8월 이전','앱을 \'23년 8월 이전 설치')
        self.assertEqual(text,"'23년 8월 이전");self.assertTrue(edits)
        self.assertEqual(restore_source_year_notation('2024년 8월','2023년 8월')[0],'2024년 8월')
        self.assertTrue(check_facts('2024년 8월','2023년 8월'))
    def test_clock_representation_not_duration_or_day_shift(self):
        self.assertEqual(check_facts('오전 9시부터 24시까지','9시부터 24시까지'),[])
        self.assertTrue(check_facts('오후 9시','9시'))
        self.assertTrue(check_facts('0시까지','24시까지'))
        self.assertEqual(check_facts('밤 12시까지','24시까지'),[])
        from fact_checks import normalize
        self.assertEqual(normalize('9시간 동안'),'9시간 동안')
