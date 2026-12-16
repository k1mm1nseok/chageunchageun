import unittest,copy,json
from meaning_wire import decode,WIRE_SCHEMA
from meaning_contract import graph,render_tree,flatten
from service import ReaderError

class WireTests(unittest.TestCase):
 def leaf(self,quote,role='condition'):
  return {'op':'atom','role':role,'modality':'statement','claim':quote,'refs':['u']}
 def sample(self):
  e=[{'unit':'u','quote':'성인이고 학생 또는 교직원'}]
  return {'title':'대상','coverage':[],'rules':[{'id':'r','heading':'이용 대상','subject':[],'uncertainty':'','tree':{'op':'all','children':[self.leaf('성인'),{'op':'any','children':[self.leaf('학생'),self.leaf('교직원')],'refs':['u']}],'refs':['u']}}]}
 def test_relations_generate_valid_owned_ids(self):
  source={'u':{'text':'성인이고 학생 또는 교직원'}};r=decode(self.sample(),{'u':{'text':'성인이고 학생 또는 교직원'}})['rules'][0];graph(r,source)
  self.assertEqual(len({n['id'] for n in r['nodes']}),5)
  nodes={n['id']:n for n in r['nodes']};self.assertEqual(nodes[nodes[r['root']]['children'][1]]['op'],'any')
 def test_quote_checks_still_reject_invented_condition(self):
  r=decode(self.sample(),{'u':{'text':'성인이고 학생 또는 교직원'}})['rules'][0]
  with self.assertRaises(ValueError):graph(r,{'u':{'text':'학생만'}})
 def test_unknown_wire_fields_are_rejected(self):
  raw=self.sample();raw['rules'][0]['tree']['guessed']='yes'
  with self.assertRaises(ReaderError):decode(raw)
 def test_schema_fixes_relation_arity_and_requires_evidence(self):
  alternatives=WIRE_SCHEMA['$defs']['node']['anyOf']
  binary=next(n for n in alternatives if 'if_then' in n['properties']['op']['enum'])
  self.assertEqual(binary['properties']['children']['minItems'],2);self.assertEqual(binary['properties']['children']['maxItems'],2)
  self.assertTrue(all(n['properties'].get('evidence',n['properties'].get('refs'))['minItems']==1 for n in alternatives))

class GroundedClaimTests(WireTests):
 def test_coverage_is_built_from_real_references_not_model_assertions(self):
  raw=self.sample();raw.pop('coverage');source={'u':{'text':'성인이고 학생 또는 교직원'},'unseen':{'text':'신청 기한은 2월 2일'}}
  result=decode(raw,source,['u','unseen'])
  self.assertEqual([c['unit'] for c in result['coverage']],['u'])
  self.assertEqual(result['coverage'][0]['rules'],['r'])
 def test_parenthetical_qualification_keeps_parent_context(self):
  raw={'title':'안내','rules':[{'id':'r','heading':'해당 대상','subject':[],'uncertainty':'','tree':{'op':'atom','role':'condition','modality':'statement','claim':'1차 선정 포기자도 포함해요.','refs':['q']}}]}
  source={'u':{'text':'1차 선정자(선정 포기자 포함)'},'q':{'text':'(선정 포기자 포함)','parent_id':'u'}}
  rule=decode(raw,source,['u','q'])['rules'][0];graph(rule,source)
  self.assertEqual([e['unit'] for e in rule['nodes'][0]['evidence']],['q','u'])
 def test_audit_corrections_preserve_unmodified_original_claims(self):
  from test_meaning import fixture
  from planned_reader import parse_writing
  p,u,r,t=fixture()
  for n in r['nodes']:
   if n['op']=='atom':n['claim']=t[n['id']]
  raw={'corrections':[{'rule':'r','node':'a','text':'성인이어야 해요.'}],'reviews':[{'rule':'r','verdict':'supported','reason':''}],'source_findings':[]}
  texts,reviews,issues,findings=parse_writing(raw,[r],u)
  self.assertEqual(texts['r']['a'],'성인이어야 해요.');self.assertEqual(texts['r']['b'],t['b']);self.assertFalse(issues['r'])
