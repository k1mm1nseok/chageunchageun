"""No paid calls: list facts, source boundaries and official glossary context."""
import copy
import unittest
from service import connect_evidence, ReaderError
from easy_language import normalize_structure, reading_notes
from test_reader import draft, PASSAGES
from rag import collect

class LanguageTests(unittest.TestCase):
    def test_disclosure_role_help_does_not_leak_into_privacy_consent(self):
        passages={'p1.1':{'page':1,'text':'정보공개 결정에 대한 이의신청은 제3자가 할 수 있습니다.'},
                  'p2.1':{'page':2,'text':'개인정보 제3자 제공에 동의합니다.'}}
        refs=collect(passages,include_style=False)['references']
        help=next(r for r in refs if r['id']=='HELP-admin-disclosure-third-party')
        self.assertEqual(help['eligible_source_ids'],['p1.1'])
        self.assertFalse(reading_notes(passages['p2.1']['text'],['p2.1'],[help]))
        self.assertTrue(reading_notes(passages['p1.1']['text'],['p1.1'],[help]))
    def test_payment_is_not_mistaken_for_internal_approval(self):
        refs=collect({'p1.1':{'page':1,'text':'카드로 결제합니다. 담당자의 결재를 받습니다.'}},include_style=False)['references']
        help=next(r for r in refs if r['term']=='결재')
        self.assertFalse(reading_notes('카드로 결제해요.',['p1.1'],[help]))
        self.assertTrue(reading_notes('담당자의 결재를 받아요.',['p1.1'],[help]))
    def structured(self):
        d=draft();c=d['items'][1]['clauses'][0]
        c.update(text='신청하려면 아래 조건이 필요해요.',details=['65세 이상이어야 해요.','서류를 내야 해요.'],relation='all')
        return d
    def test_details_checked_and_relations_kept(self):
        d=self.structured();before=copy.deepcopy(d)
        r=connect_evidence(d,PASSAGES)
        c=r['items'][1]['clauses'][0]
        self.assertEqual(c['state'],'generated')
        self.assertEqual(c['reading_structure']['relation'],'all')
        self.assertEqual(c['reading_structure']['details'],d['items'][1]['clauses'][0]['details'])
        self.assertEqual(d,before)
        self.assertEqual(normalize_structure(normalize_structure(d)),normalize_structure(d))
    def test_wrong_number_in_details_hidden(self):
        d=self.structured();d['items'][1]['clauses'][0]['details'][0]='19세 이상이어야 해요.'
        c=connect_evidence(d,PASSAGES)['items'][1]['clauses'][0]
        self.assertEqual(c['state'],'needs_review')
        for key in ('reading_structure','details','relation'):self.assertNotIn(key,c)
        self.assertNotIn('19세',c['text'])
    def test_incomplete_or_unknown_relation_rejected(self):
        for relation,details in [('any',['65세 이상이에요.']),('guess',[])]:
            d=self.structured();d['items'][1]['clauses'][0].update(relation=relation,details=details)
            with self.assertRaises(ReaderError):connect_evidence(d,PASSAGES)
    def test_retrieval_is_term_specific_not_generic_beneficiary(self):
        r=collect({'p1.1':{'page':1,'text':'실업급여 수급자는 안내를 확인합니다.'},
                   'p2.1':{'page':2,'text':'기초생활수급자 및 차상위계층은 서류를 냅니다.'}})
        refs=[x for x in r['references'] if x['role']=='curated_term_help']
        self.assertEqual({x['term'] for x in refs},{'기초생활수급자','차상위계층'})
        self.assertTrue(all(x['eligible_source_ids']==['p2.1'] for x in refs))
        self.assertEqual(reading_notes('차상위계층',['p1.1'],refs),[])
        notes=reading_notes('차상위계층',['p2.1'],refs)
        self.assertEqual(len(notes),1);self.assertTrue(notes[0]['source_url'].startswith('https://'))
    def test_generated_words_not_silently_rewritten(self):
        d=self.structured();d['items'][1]['clauses'][0]['text']='신청할 수 있습니다.'
        c=connect_evidence(d,PASSAGES)['items'][1]['clauses'][0]
        self.assertEqual(c['reading_structure']['lead'],'신청할 수 있습니다.')
        self.assertEqual(c['language_edits'],[])

if __name__=='__main__':unittest.main()

class SafetyTests(unittest.TestCase):
    def test_twelve_hour_time_equivalence_and_wrong_time(self):
        from fact_checks import check_facts
        self.assertEqual(check_facts('오전 9:00부터 오후 6:00까지. 낮 12:00부터 오후 1:00까지 쉬어요.','09:00~18:00. 12:00~13:00'),[])
        self.assertTrue(any(f['code']=='time_mismatch' for f in check_facts('오전 6:00','18:00')))
        self.assertEqual(check_facts('오후 1시','13:00'),[])
    def test_excluded_age_note_not_an_instruction(self):
        n=reading_notes('19세 미만 대상 수업에는 쓸 수 없어요.',['p1.1'],[])
        self.assertIn('적다는 뜻',n[0]['explanation']);self.assertNotIn('어려야',n[0]['explanation'])
    def test_keep_name_in_menu_has_no_foreign_definition(self):
        d=draft();d['items'][1]['clauses'][0].update(text='로그인해서 서류를 내요.',wording_references=['KEEP'])
        p=copy.deepcopy(PASSAGES);p['p2.1']['text']='누리집 접속→로그인→서류 제출'
        refs={'references':[{'id':'KEEP','role':'keep_original_name','term':'로그인','eligible_source_ids':['p1.1']}]}
        self.assertEqual(connect_evidence(d,p,refs)['items'][1]['clauses'][0]['state'],'generated')

class SavedReviewTests(unittest.TestCase):
    def test_review_bound_to_exact_draft(self):
        import tempfile,json,hashlib
        from pathlib import Path
        from server import attach_saved_review
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);(p/'draft.json').write_text('original')
            review={'draft_sha256':hashlib.sha256(b'original').hexdigest(),'findings':[{'sources':['p1.1'],'message':'검토에서 확인한 누락'}]}
            (p/'editorial-review.json').write_text(json.dumps(review))
            data={'issues':[],'passages':PASSAGES,'state':'generated'}
            self.assertEqual(len(attach_saved_review(copy.deepcopy(data),p)['issues']),1)
            (p/'draft.json').write_text('another response')
            self.assertEqual(attach_saved_review(copy.deepcopy(data),p)['issues'],[])
