"""Offline flow tests, not evidence of model accuracy or user comprehension."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from plain_language_policy import grounded_terms,wording_tasks,residual_report
from meaning_wire import decode
from wording_context import select
from easy_language import reading_notes,quality
from rag import collect


class LanguageFlowTests(unittest.TestCase):
    def test_unseen_compound_must_exist_in_its_cited_source(self):
        units={'a':{'source':'p1','text':'도서 반납기한 경과 시 이용을 제한한다.'},
               'b':{'source':'p2','text':'회원카드를 가져오세요.'}}
        terms,rejected=grounded_terms([{'term':'반납기한 경과','refs':['a']},
            {'term':'반납기한 경과','refs':['b']},{'term':'신용등급','refs':['a']}],units)
        self.assertEqual(terms,[{'term':'반납기한 경과','refs':['a']}])
        self.assertEqual(len(rejected),2)

    def test_references_follow_local_terms_not_first_eighteen_document_hits(self):
        units={'u':{'source':'p','text':'거주 사실을 소명해야 합니다.'}}
        refs=[{'id':str(i),'role':'wording_candidate_not_definition','term':'무관한표현'+str(i),
               'eligible_source_ids':['p'],'explanation':'다른 내용'} for i in range(30)]
        refs.append({'id':'last','role':'wording_candidate_not_definition','term':'소명',
                     'eligible_source_ids':['p'],'explanation':'설명'})
        with patch('wording_context.pairs',return_value=[]):
            selected=select({'references':refs},units,['u'])
        self.assertEqual([r['id'] for r in selected],['last'])

    def test_all_local_matches_survive_retrieval_without_embeddings(self):
        cards=[{'id':f'c{i}','kind':'api_reviewed_reference','term':f'용어{i}',
                'source_evidence_type':'published_term_mapping_not_complete_definition',
                'audit':{'status':'사용'},'text':f'풀이{i}'} for i in range(60)]
        passages={f'p{i}':{'text':f'용어{i} 안내','page':i+1} for i in range(60)}
        with patch('rag.CARDS',cards),patch('rag.engine',side_effect=AssertionError('No embeddings')):
            refs=collect(passages,include_style=False)
        self.assertEqual(len(refs['references']),60)
        self.assertEqual(refs['metadata']['omitted_reference_candidates'],0)

    def test_source_sense_survives_simplified_context_and_does_not_cross_topics(self):
        ref={'id':'r','role':'term_explanation_candidate','term':'환수','aliases':['환수'],
             'explanation':'준 돈을 돌려받는 것이에요.','eligible_source_ids':['p'],
             'required_context_patterns':['지원금|돈'],'excluded_context_patterns':[]}
        self.assertTrue(reading_notes('환수해요.',['p'],[ref],'지원금을 환수한다.'))
        self.assertFalse(reading_notes('환수해요.',['other'],[ref],'지원금을 환수한다.'))
        self.assertFalse(reading_notes('환수해요.',['p'],[ref],'도로의 이름을 바꾼다.'))

    def test_familiar_names_and_wrong_senses_are_not_rewritten(self):
        passages={'p':{'page':1,'text':'로그인 후 카드 포인트를 적립해요. 가드레일을 설치해요.'}}
        refs=collect(passages,include_style=False)['references']
        self.assertFalse(any(r['term']=='포인트' and r['role']=='wording_candidate_not_definition' for r in refs))
        keep=[r for r in refs if r['role']=='keep_original_name']
        for r in keep:
            self.assertFalse(reading_notes(r['term'],['p'],[r],passages['p']['text']))

    def test_residual_vocabulary_does_not_become_a_fact_failure(self):
        units={'u':{'source':'p','text':'체납액은 12월 10일까지 납부한다.'}}
        rules=[{'id':'r','nodes':[{'id':'n','op':'atom','claim':'체납액을 12월 10일까지 내요.',
                                 'evidence':[{'unit':'u','quote':units['u']['text']}]}]}]
        terms=[{'term':'체납액','refs':['u']}]
        tasks=wording_tasks(rules,units,[],terms)
        self.assertFalse(tasks[0]['terms'][0]['definition_available'])
        report=residual_report(rules,units,[],terms,{'r':{'n':rules[0]['nodes'][0]['claim']}})
        self.assertFalse(report['human_comprehension_verified'])
        self.assertEqual(report['items'][0]['retained_terms_to_check'][0]['term'],'체납액')
        self.assertIn('unexplained_term',{x['code'] for x in quality('체납액을 내요.',[],[],['체납액'])})

    def test_existing_two_stage_call_receives_term_tasks_and_keeps_deadline(self):
        from planned_reader import generate
        from service import connect_evidence
        passages={'p1.1':{'page':1,'text':'신청서의 보완 여부를 12월 10일까지 확인해야 한다.'}}
        calls=[]
        def provider(payload,folder,timeout=90):
            calls.append(payload); data=json.loads(payload['input'])
            if folder.parent.name=='meaning_extract':
                key=data['assigned_units'][0]
                return {'title':'서류 안내','difficult_terms':[{'term':'보완 여부','refs':[key]}],
                    'rules':[{'id':'r','heading':'서류 확인','subject':[],'uncertainty':'',
                              'tree':{'op':'atom','role':'action','modality':'required',
                                      'claim':'신청서의 보완 여부를 12월 10일까지 확인해야 해요.','refs':[key]}}]}
            self.assertEqual(folder.parent.name,'meaning_write')
            self.assertIn('reading_tasks',data)
            self.assertTrue(any(t['term']=='보완 여부' for task in data['reading_tasks'] for t in task['terms']))
            rule=data['meaning_rules'][0];atom=next(n for n in rule['nodes'] if n['op']=='atom')
            return {'corrections':[{'rule':rule['id'],'node':atom['id'],
                                   'text':'신청서에 더 적거나 고칠 내용이 있는지 12월 10일까지 확인해야 해요.'}],
                    'reviews':[{'rule':rule['id'],'verdict':'supported','reason':''}],'source_findings':[]}
        with tempfile.TemporaryDirectory() as temp,patch('planned_reader.provider_call',side_effect=provider):
            rag=collect(passages,include_style=False)
            result=generate(passages,Path(temp),rag)
            result=connect_evidence(result,passages,rag)
            self.assertTrue((Path(temp)/'meaning_write/0/reading-tasks.json').exists())
            self.assertTrue((Path(temp)/'language-review.json').exists())
        self.assertEqual(len(calls),2)
        clauses=[c for i in result['items'] for c in i['clauses']]
        self.assertTrue(any('12월 10일까지' in c['text'] and c.get('semantic_blocks') for c in clauses))
        self.assertEqual(result['generation_plan']['repair_calls'],0)
        self.assertFalse(result['language_review']['human_comprehension_verified'])


if __name__=='__main__':unittest.main()
