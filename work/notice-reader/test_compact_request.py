"""Local regressions: reduce bookkeeping, never remove document facts."""
import copy
import json
import unittest
from service import compact_input,complete_link_records,connect_evidence
from test_reader import draft,PASSAGES

class CompactRequestTests(unittest.TestCase):
    def test_entire_source_and_reference_constraints_preserved(self):
        refs={'references':[dict(id='R',role='term_explanation_candidate',term='단어',explanation='설명',scope='이 문맥만',eligible_source_ids=['p1.1'],source_url='https://example.com',review_status='사용',original_example='원문 예시')]}
        original=copy.deepcopy(refs)
        value=json.loads(compact_input(PASSAGES,refs))
        self.assertEqual(value['original_document'],PASSAGES)
        for key in ('role','term','explanation','scope','eligible_source_ids'):
            self.assertEqual(value['wording_references'][0][key],refs['references'][0][key])
        self.assertNotIn('source_url',value['wording_references'][0]);self.assertEqual(refs,original)
    def test_citation_coverage_derived_without_certifying_meaning(self):
        d=draft();d['source_review']=[]
        complete_link_records(d,PASSAGES)
        self.assertEqual({r['source_id'] for r in d['source_review']},set(PASSAGES))
        self.assertTrue(all(r['origin']=='derived_citation_only' for r in d['source_review']))
        r=connect_evidence(d,PASSAGES)
        self.assertFalse(r['validation']['all_conditions_verified'])
        self.assertEqual(r['state'],'generated')
    def test_unmentioned_source_still_flagged_and_ambiguity_kept(self):
        d=draft();d['items']=d['items'][:1];d['source_review']=[]
        r=connect_evidence(complete_link_records(d,PASSAGES),PASSAGES)
        self.assertTrue(any(i['code']=='missing_coverage' and 'p2.1' in i['sources'] for i in r['issues']))
        d=draft();d['source_review'][0].update(disposition='uncertain',reason='해석 불명확')
        before=copy.deepcopy(d['source_review']);complete_link_records(d,PASSAGES)
        self.assertEqual(d['source_review'],before)

if __name__=='__main__':unittest.main()
