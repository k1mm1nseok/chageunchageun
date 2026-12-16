import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from meaning_contract import graph,validate_plan,render_tree,flatten,check_wordings
from planned_reader import compile_plan,parse_writing,generate
from general_reader import units_from
from service import connect_evidence
from document_context import context_bundle
from layout_evidence import word_lines,attach


def fixture():
    passages={'p1.1':{'page':1,'text':'성인이면서 학생 또는 교직원이면 이용할 수 있다.'},
              'p2.1':{'page':2,'text':'통지받은 날부터 30일 이내에 이의신청할 수 있다.'}}
    units=units_from(passages);k=next(iter(units))
    def atom(key,quote,role='condition'):
        return {'id':key,'op':'atom','role':role,'modality':'statement','children':[], 'evidence':[{'unit':k,'quote':quote}]}
    def group(key,op,children):
        return {'id':key,'op':op,'role':'information','modality':'statement','children':children,'evidence':[{'unit':k,'quote':passages['p1.1']['text']}]}
    rule={'id':'r','heading':'이용할 수 있는 사람','subject':'','root':'root','uncertainty':'','nodes':[
       atom('a','성인'),atom('b','학생'),atom('c','교직원'),atom('d','이용할 수 있다.','action'),
       group('choice','any',['b','c']),group('both','all',['a','choice']),group('root','if_then',['both','d'])]}
    text={'a':'성인이에요.','b':'학생이에요.','c':'교직원이에요.','d':'이용할 수 있어요.'}
    return passages,units,rule,text


class MeaningTests(unittest.TestCase):
    def test_nested_and_or_is_rendered_without_flattening(self):
        p,u,r,t=fixture();graph(r,u);b=render_tree(r,t)
        self.assertEqual(b[0]['relation'],'if_then')
        self.assertEqual(b[0]['children'][0]['children'][0]['relation'],'all')
        self.assertEqual(b[0]['children'][0]['children'][0]['children'][1]['relation'],'any')
        self.assertEqual(len([x for x in flatten(b) if x=='성인이에요.']),1)
    def test_cycle_is_rejected(self):
        p,u,r,t=fixture();r['nodes'][-1]['children'][0]='root'
        with self.assertRaises(ValueError):graph(r,u)
    def test_forged_quote_is_rejected(self):
        p,u,r,t=fixture();r['nodes'][0]['evidence'][0]['quote']='창원시에 사는 성인'
        with self.assertRaises(ValueError):graph(r,u)
    def test_unknown_unit_is_rejected(self):
        p,u,r,t=fixture();r['nodes'][0]['evidence'][0]['unit']='fake'
        with self.assertRaises(ValueError):graph(r,u)
    def test_dangling_and_unused_atoms_are_rejected(self):
        p,u,r,t=fixture();r['nodes'][4]['children'][1]='missing'
        with self.assertRaises(ValueError):graph(r,u)
        p,u,r,t=fixture();n=copy.deepcopy(r['nodes'][0]);n['id']='unused';r['nodes'].append(n)
        with self.assertRaises(ValueError):graph(r,u)
    def test_missing_atom_and_invented_number_are_rejected(self):
        p,u,r,t=fixture();t.pop('a');self.assertTrue(check_wordings(r,t,u))
        p,u,r,t=fixture();t['a']='19세 이상이어야 해요.';self.assertTrue(check_wordings(r,t,u))
    def test_source_id_does_not_exempt_missing_deadline(self):
        p,u,r,t=fixture();key='p2.1:u1';r['nodes'][0]['evidence'].append({'unit':key,'quote':'이의신청'})
        raw={'title':'안내','rules':[r],'coverage':[{'unit':k,'kind':'content','rules':['r'],'duplicate_of':'','reason':'기록'} for k in u]}
        plan=validate_plan(raw,u,list(u))
        self.assertTrue(any(i['code']=='plan_anchor_missing' for i in plan['issues']))
    def test_dropped_unit_is_not_certified_by_rule_coverage(self):
        p,u,r,t=fixture();plan=validate_plan({'title':'안내','rules':[r],'coverage':[]},u,list(u))
        self.assertEqual(sum(i['code']=='source_unaccounted' for i in plan['issues']),2)
    def test_substantive_condition_cannot_be_hidden_as_header(self):
        p,u,r,t=fixture();raw={'title':'안내','rules':[r],'coverage':[{'unit':'p2.1:u1','kind':'heading','rules':[],'duplicate_of':'','reason':'제목'}]}
        self.assertTrue(any(i['code']=='source_accounting' for i in validate_plan(raw,u,list(u))['issues']))
    def test_nonidentical_duplicate_is_rejected(self):
        p,u,r,t=fixture();raw={'title':'안내','rules':[r],'coverage':[{'unit':'p2.1:u1','kind':'duplicate','rules':[],'duplicate_of':'p1.1:u1','reason':'중복'}]}
        self.assertTrue(any(i['code']=='source_accounting' for i in validate_plan(raw,u,list(u))['issues']))
    def test_same_text_under_different_subjects_is_not_a_duplicate(self):
        p,u,r,t=fixture();u['p2.1:u1']['text']=u['p1.1:u1']['text']
        raw={'title':'안내','rules':[r],'coverage':[{'unit':'p2.1:u1','kind':'duplicate','rules':[],'duplicate_of':'p1.1:u1','reason':'같은 글'}]}
        self.assertTrue(any(i['code']=='source_accounting' for i in validate_plan(raw,u,list(u))['issues']))
    def test_nonnumeric_condition_cannot_be_hidden_as_heading(self):
        p,u,r,t=fixture();u['p2.1:u1']['text']='관내 거주자에 한함'
        raw={'title':'안내','rules':[r],'coverage':[{'unit':'p2.1:u1','kind':'heading','rules':[],'duplicate_of':'','reason':'짧은 제목'}]}
        self.assertTrue(any(i['code']=='source_accounting' for i in validate_plan(raw,u,list(u))['issues']))
    def test_writer_cannot_replace_semantic_tree(self):
        p,u,r,t=fixture();raw={'wordings':[{'rule':'r','node':k,'text':v} for k,v in t.items()],
          'reviews':[{'rule':'r','verdict':'supported','reason':'원문 대조'}],'source_findings':[]}
        output=parse_writing(raw,[r],u);self.assertFalse(output[2]['r'])
        raw['wordings'].append({'rule':'r','node':'root','text':'아무나 이용해요.'})
        self.assertTrue(parse_writing(raw,[r],u)[2]['r'])
    def test_no_review_does_not_mean_accepted(self):
        p,u,r,t=fixture();raw={'wordings':[{'rule':'r','node':k,'text':v} for k,v in t.items()],'reviews':[],'source_findings':[]}
        self.assertTrue(parse_writing(raw,[r],u)[2]['r'])
    def test_invalid_explanation_never_renders_tree(self):
        p,u,r,t=fixture();plan={'title':'예시','rules':[r],'coverage':[],'issues':[]}
        draft=compile_plan(plan,{'r':t},{'r':{'verdict':'incorrect','reason':'대상 오류'}},{},u,p)
        response=connect_evidence(draft,p,{'references':[]})
        self.assertFalse(response['items'][0]['clauses'][0].get('semantic_blocks'))
        self.assertEqual(response['delivery']['status'],'incomplete')
    def test_valid_tree_survives_service_validation(self):
        p,u,r,t=fixture();p.pop('p2.1');u.pop('p2.1:u1')
        plan={'title':'예시','rules':[r],'coverage':[],'issues':[]}
        response=connect_evidence(compile_plan(plan,{'r':t},{'r':{'verdict':'supported','reason':'원문 대조'}},{},u,p),p,{'references':[]})
        self.assertTrue(response['items'][0]['clauses'][0]['semantic_blocks'])
        self.assertFalse(response['meaning_plan']['meaning_verified'])
    def test_named_external_law_cannot_link_same_number_internal_article(self):
        from source_graph import structure
        u={'a':{'source':'p1','page':1,'text':'제1조(목적) 조례 제2조에 따른다.'},
           'b':{'source':'p2','page':2,'text':'제2조(별도 규칙) 내부 문서 조항이다.'}}
        g=structure(u)
        self.assertEqual(g['blocks']['a']['referenced_blocks'],[])
        self.assertTrue(any(x['reason']=='external_instrument' for x in g['unresolved_references']))
    def test_required_action_cannot_be_weakened_to_optional(self):
        from meaning_contract import modality_issues
        self.assertTrue(modality_issues({'id':'a','op':'atom','role':'action','modality':'required'},'서류를 낼 수 있어요.'))
        self.assertFalse(modality_issues({'id':'a','op':'atom','role':'action','modality':'required'},'서류를 내야 해요.'))
    def test_prohibited_action_does_not_get_positive_action_picture(self):
        from meaning_visuals import choose
        r={'uncertainty':'','nodes':[{'id':'a','op':'atom','role':'action','modality':'prohibited'}]}
        self.assertIsNone(choose(r,{'a':'카드로 결제하면 안 돼요.'}))
        r['nodes'][0]['modality']='required'
        self.assertEqual(choose(r,{'a':'서류를 준비해야 해요.'})['asset'],'document')
    def test_ocr_normalized_boxes_map_back_to_original_page(self):
        p={'p1':{'page':1,'text':'날짜 안내','ocr_lines':[{'text':'날짜 안내','box':[.1,.2,.3,.1]}]}}
        attach(p,[{'kind':'layout_lines','page':1,'width':600,'height':800,'lines':[]}])
        self.assertEqual(p['p1']['layout_evidence'][0]['bbox'][:3],[60,160,240])
        self.assertAlmostEqual(p['p1']['layout_evidence'][0]['bbox'][3],240)
    def test_context_never_counts_as_explained(self):
        p,u,r,t=fixture();bundle=context_bundle(u,['p2.1:u1'])
        self.assertEqual(bundle['assigned_units'],['p2.1:u1'])
        self.assertIn('p1.1:u1',bundle['context_units'])
    def test_layout_keeps_parallel_columns_separate(self):
        ws=[{'text':'신청자','x0':10,'x1':50,'top':20,'bottom':30}, {'text':'담당자','x0':310,'x1':350,'top':20,'bottom':30}]
        lines=word_lines(ws,600);self.assertEqual(len(lines),2);self.assertTrue(all(l['parallel_segments'] for l in lines))
        p={'p1':{'page':1,'text':'신청자'}};attach(p,[{'kind':'layout_lines','page':1,'width':600,'height':800,'lines':lines}])
        self.assertEqual(len(p['p1']['layout_evidence']),1)
        self.assertEqual(p['p1']['layout_evidence'][0]['bbox'],[10,20,50,30])
    def test_unless_binds_only_its_subtree(self):
        p,u,r,t=fixture();r['nodes'][4]['op']='unless';b=render_tree(r,t)
        nested=b[0]['children'][0]['children'][0]['children'][1]
        self.assertEqual(nested['relation'],'unless');self.assertEqual(nested['children'][1]['relation'],'exception')
        self.assertEqual(b[0]['children'][0]['children'][0]['children'][0]['node_id'],'a')

if __name__=='__main__':unittest.main()
