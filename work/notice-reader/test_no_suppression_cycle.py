import unittest
import decision_reconcile as dr,reading_map as rm,guide_protocol as gp,clause_links as cl
class ReferenceGraph(unittest.TestCase):
    def test_bound(self):
        for n in (1,2,5,11,31,65):
            v=dr.extend(gp.decisions(['주의할 점'],n),[{'n':n+1}])
            self.assertNotIn('covered',str(v['$defs']['change']))
            for name,statement in v['properties']['decisions']['properties'].items():
                if int(name)==1:
                    self.assertEqual(statement,{'$ref':'#/$defs/change'})
                else:
                    t=statement['anyOf'][-1]['properties']['covered']
                    self.assertEqual((t['minItems'],t['items']['minimum'],t['items']['maximum']),(1,1,int(name)-1))
            for a in v['$defs']['route']['anyOf']:
                for key,spec in a.get('properties',{}).items():
                    if key in ('same','join'):self.assertEqual(spec['items']['maximum'],n)
    def test_circular(self):
        v=dict(decisions={'1':{'covered':[3]},'2':'unsure'},reconciliation={'3':{'same':[1]}})
        lowered=dr.votes(v,[dict(n=3)],2)
        res=dict(lines=[],rejected=[dict(n=i,reasons=['review']) for i in [1,2,3]])
        dr.broken_receivers(res,lowered,2)
        self.assertEqual(res.get('recheck_transfer'),[1])
        raw=dict(lines=[dict(role='대상',t='처음 읽는 내용',support=[dict(i=1,q='생각')])]*3)
        jobs=rm.repairable(res,raw,dict(doubt=[1,2,3],fix=[]),[],{})
        self.assertEqual([j['original']for j in jobs],[1])
        retry=cl.repair_context(jobs[0],dict(role='대상',t='처음 읽는 내용',ids=[7]),None)
        self.assertEqual(retry['read_again'],dict(role='대상',ids=[7]))
        self.assertNotIn('line',retry);self.assertFalse(res['lines'])
    def test_failed_anchor(self):
        v=dict(suppressed={2:[1]})
        a=dict(rejected=[dict(n=2,reasons=['editorial'])])
        dr.broken_receivers(a,v,2);self.assertNotIn('recheck_transfer',a)
        a['rejected'].append(dict(n=1,reasons=['number_mismatch']))
        dr.broken_receivers(a,v,2);self.assertEqual(a['recheck_transfer'],[2])
