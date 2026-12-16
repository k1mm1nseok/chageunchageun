"""Regressions for the local path, scope restrictions and service hand-off."""
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from service import ReaderError,connect_evidence
from meaning_contract import graph,check_wordings,action_conflicts
from planned_reader import generate
from meaning_wire import decode
from fact_checks import check_facts
from local_reading import prepared
from wording_context import select,prompt_refs
from reviewed_terms import supplement
from rag import collect
from term_matching import local_match
from easy_language import enrich


class LocalReading(unittest.TestCase):
    def test_pure_fields_use_no_network(self):
        p={f'p1.{i}':dict(page=1,text=t) for i,t in enumerate(
            ['납부기한: 2026년 6월 30일','본인부담금: 15,000원','신청기간: 6월 2일~6월 20일'])}
        with tempfile.TemporaryDirectory() as f,patch('planned_reader.provider_call') as api:
            result=connect_evidence(generate(p,Path(f),{'references':[]}),p)
            api.assert_not_called()
        self.assertEqual(result['meaning_plan']['local_uses'],3)
        self.assertEqual(result['semantic_review']['status'],'local_template')
        self.assertEqual(result['delivery']['status'],'generated')
        self.assertFalse(result['delivery']['meaning_verified'])
        self.assertEqual([(c['text'],c['sources']) for i in result['items'] for c in i['clauses']],
            [('돈은 2026년 6월 30일까지 내야 해요.',['p1.0']),('본인이 내는 돈은 15,000원이에요.',['p1.1']),
             ('신청은 6월 2일부터 6월 20일까지예요.',['p1.2'])])

    def test_no_scope_shortcut(self):
        for text in ['본인부담금: 10만원 이하','신청기간: 4월 1일~5월 15일 (공휴일 제외)',
                     '납부기한: 받은 날부터 30일','신청기간: 5월 1일 ~ 예산 소진 시까지',
                     '증빙서류를 제출하지 않아도 됩니다.','만 18세 이상이며 거주하는 사람은 신청할 수 있습니다.',
                     '신청서를 제출해야 합니다. 다만 다음의 경우는 예외입니다.',
                     '접수처: 2025년 6월 1일','모집인원: 30명 내외','세금을 분납할 수 없어요.']:
            self.assertIsNone(prepared({'text':text}),text)
        for metadata in (dict(kind='qualification'),dict(table_cells={'a':1}),dict(source_quality={'ocr':True}),dict(parent_id='p')):
            self.assertIsNone(prepared(dict(text='모집인원: 30명',**metadata)))
    def test_action_deadline(self):
        t=prepared({'text':'증빙서류를 7월 10일까지 제출하여야 합니다.'})
        self.assertEqual(t['modality'],'required')
        self.assertEqual(t['claim'],'증빙서류를 7월 10일까지 내야 해요.')
        self.assertTrue(t['origin'].startswith('notice-v11/'))
        self.assertEqual(prepared({'text':'서울에 거주하는 주민은 신청할 수 있습니다.'})['claim'],'서울에 살고 있는 주민은 신청할 수 있어요.')
    def test_wrapped_range(self):
        self.assertIn('12. 31.(목)까지',prepared({'text':'접수기간:\n2026. 6. 15.(월) ~ 12. 31.(목)'})['claim'])
        self.assertFalse(check_facts('11월 20일(금)까지','11. 20(금) 09:00〜18:00'))
        self.assertTrue(check_facts('11월 20일(금)까지','11. 20%'))
        self.assertTrue(check_facts('11월 20일(금)까지','11. 21(토)'))
    def test_conflicting_direction(self):
        self.assertTrue(action_conflicts('돈을 나누어 갚는 대출이에요.','등록금 분할대출'))
        self.assertTrue(action_conflicts('나눠 빌리는 방식','원금 분할상환'))
        self.assertFalse(action_conflicts('등록금을 나누어 빌려요.','등록금 분할대출'))
    def test_ambiguous_context(self):
        r=dict(term='경정',role='wording_candidate_not_definition')
        for text in ['레저세 경정 경륜 경마','세금이 줄어요. 경정 대회에서 이겼습니다.','경찰 경정이 세금을 냈습니다.']:
            self.assertFalse(local_match(r,text))
        self.assertTrue(local_match(r,'세액을 바로잡는 경정 청구를 합니다.'))
        self.assertFalse(local_match(dict(term='환수',required_context_patterns=['지원금']), '지원금 지급 안내입니다. 물을 환수합니다.'))
        self.assertFalse(local_match(dict(term='신청',explanation='기관에 지원이나 급여를 요청하는 것'),'대회 참가 신청 안내'))
    def test_across_channels(self):
        p={'p':dict(page=1,text='레저세에는 경마, 경정 등이 있어요.'),'q':dict(page=1,text='세액 경정 청구 안내입니다.')}
        r=supplement(p,collect(p,include_style=False))
        got=[a for a in r['references'] if a['term']=='경정']
        self.assertTrue(got)
        self.assertTrue(all(x['eligible_source_ids']==['q'] for x in got))
        u={k:dict(source=k,text=v['text']) for k,v in p.items()}
        self.assertFalse([x for x in prompt_refs(select(r,u,['p'])) if x.get('term')=='경정'])
        c={'text':'재산세 분납 안내예요.','sources':['p']}
        enrich(c,[],'재산세 분납 신청을 받습니다.')
        self.assertTrue(any(t['term']=='분납' for t in c['reading_notes']))
    def test_server_reconstructs_leaf_in_tree(self):
        units={'x':{'text':'본인부담금: 500원'},'y':{'text':'단, 다자녀는 제외됩니다.'}}
        root={'op':'unless','refs':['x','y'],'children':[{'op':'reuse','unit':'x'},
              {'op':'atom','refs':['y'],'claim':'다자녀는 제외돼요.','role':'condition','modality':'statement'}]}
        raw={'title':'예외','rules':[dict(id='r',tree=root,subject=[],uncertainty='',heading='비용')]}
        ready={'x':prepared(units['x'])['claim']}
        result=decode(raw,units,list(units),ready);rule=result['rules'][0]
        nodes=graph(rule,units)
        self.assertEqual(nodes['n0']['op'],'unless')
        self.assertEqual(nodes['n1']['evidence'][0]['quote'],units['x']['text'])
        self.assertFalse(check_wordings(rule,{k:v['claim'] for k,v in nodes.items() if 'claim' in v},units))
        for opts in (None,{'x':'10원이에요.'}):
            with self.assertRaises(ReaderError):decode(raw,units,list(units),opts)
        with self.assertRaises(ReaderError):decode(raw,units,['y'],ready)
        root['children'][0]['claim']='아무나 가능합니다.'
        with self.assertRaises(ReaderError):decode(raw,units,list(units),ready)
    def test_server_mixed_document(self):
        p={'p':dict(page=1,text='본인부담금: 500원'),'q':dict(page=1,text='신청은 주민센터에서 받습니다.')}
        def provider(payload,folder,timeout):
            d=json.loads(payload['input'])
            if folder.parent.name=='meaning_extract':
                opts=payload['text']['format']['schema']['$defs']['node']['anyOf']
                self.assertEqual(opts[0]['properties']['refs']['items']['enum'],['q:u1'])
                self.assertEqual(opts[-1]['properties']['unit']['enum'],['p:u1'])
                return dict(title='신청 안내',difficult_terms=[],rules=[
                    dict(id='a',heading='금액',subject=[],uncertainty='',tree={'op':'reuse','unit':'p:u1'}),
                    dict(id='b',heading='신청',subject=[],uncertainty='',tree=dict(op='atom',refs=['q:u1'],claim='주민센터에서 신청해요.',role='action',modality='statement'))])
            self.assertEqual(d['meaning_rules'][0]['nodes'][0]['claim'],'본인이 내는 돈은 500원이에요.')
            return dict(corrections=[],reviews=[dict(rule=r['id'],verdict='supported',reason='') for r in d['meaning_rules']],source_findings=[])
        with tempfile.TemporaryDirectory() as f,patch('planned_reader.provider_call',side_effect=provider) as api:
            result=connect_evidence(generate(p,Path(f),{'references':[]}),p)
        self.assertEqual(api.call_count,2)
        self.assertEqual(result['meaning_plan']['local_uses'],1)
        self.assertEqual(result['delivery']['status'],'generated')

    def test_boundaries_are_complete(self):
        from easy_language import reading_notes
        for value in ['15,000원 이하','만 18세 이상','2.5만원 미만']:
            notes=reading_notes(value,['p'],[])
            self.assertEqual(notes[0]['term'],value)
        self.assertEqual(reading_notes('1억 500만원 이하',['p'],[]),[])
