import json,unittest
from unittest.mock import patch
from rag import collect
from service import compact_input,complete_link_records,SCHEMA
from easy_language import reading_notes
from term_matching import matches_term
from test_reader import draft,PASSAGES

class FirstDocumentTests(unittest.TestCase):
    def test_no_embedding_or_style_lookup_on_first_document_path(self):
        with patch('rag.engine',side_effect=AssertionError('should not load embeddings')):
            r=collect({'p1.1':{'page':1,'text':'신청할 때 준비할 구비서류와 지원금 환수 기준을 확인합니다.'}},include_style=False)
        self.assertFalse(r['metadata']['style_search_enabled'])
        self.assertTrue(any(x['term']=='환수' for x in r['references']))
        self.assertFalse(any(x['role']=='style_candidate_not_document_facts' for x in r['references']))
    def test_official_name_boundaries_and_spacing(self):
        self.assertTrue(matches_term('기초생활 수급자는 신청해요.',['기초생활수급자']))
        self.assertFalse(matches_term('비수급자입니다.',['수급자']))
        self.assertFalse(matches_term('공동인증서류를 냅니다.',['공동인증서']))
        self.assertTrue(matches_term('[로그인]→신청',['로그인']))
        self.assertTrue(matches_term('기초생활수급자나 차상위계층',['기초생활수급자']))
    def test_definition_context_is_checked_again_in_output(self):
        r=[{'id':'R','role':'term_explanation_candidate','term':'환수','explanation':'지급한 돈을 다시 거두는 것','eligible_source_ids':['p1.1'],'required_context_patterns':['지원금|돈'],'excluded_context_patterns':[]}]
        self.assertEqual(reading_notes('환수 조치',['p1.1'],r),[])
        self.assertEqual(len(reading_notes('지원금 환수 조치',['p1.1'],r)),1)
    def test_provider_not_asked_for_reference_ids(self):
        props=SCHEMA['properties']['items']['items']['properties']['clauses']['items']['properties']
        self.assertNotIn('wording_references',props)
        d=draft()
        for i in d['items']:
            for c in i['clauses']:c.pop('wording_references')
        complete_link_records(d,PASSAGES)
        self.assertTrue(all(c['wording_references']==[] for i in d['items'] for c in i['clauses']))
    def test_style_examples_never_enter_fast_request(self):
        r={'references':[{'role':'style_candidate_not_document_facts','term':'예시','explanation':'다른 공고의 조건'}]}
        sent=json.loads(compact_input(PASSAGES,r))
        self.assertEqual(sent['original_document'],PASSAGES)
        self.assertEqual(sent['wording_references'],[])

if __name__=='__main__':unittest.main()
