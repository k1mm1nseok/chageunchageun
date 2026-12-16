import unittest
from unittest.mock import patch
from copy import deepcopy
import decision_edit as de,reading_map as rm,retained_actions as keep
import test_decision_edit as sample

class Isolation(unittest.TestCase):
    def setUp(self):
        x=sample.LastRead()
        x.setUp();self.x=x
        self.with_candidate=deepcopy(x.guide)
        keep.store(self.with_candidate,[dict(n=1,line=x.z)],x.book,{})
    def transaction(self,g):
        x=self.x;trace=[]
        def send(stage,i,prompt,body,schema,folder,bound):
            trace.append(deepcopy([stage,i,prompt,body,schema,bound]))
            return dict(changes=[x.z])if stage=='guide_revision'else x.j
        rows=de.run({},x.u,g,x.keys,x.rows,rm,'memory',send)
        return trace,rows
    def test_same_edits_and_votes(self):
        tx,rows=self.transaction(self.x.guide)
        self.assertEqual([v[0] for v in tx],['guide_revision','guide_proof'])
        self.assertEqual(len(rows),3)
        self.assertEqual((tx,rows),self.transaction(self.with_candidate))
        self.assertNotIn('보류후보',tx[0][3])
    def test_pending_is_not_visible(self):
        x=self.x;baseline=deepcopy(x.rows)
        de.audit_tail({},x.u,self.with_candidate,x.keys,x.rows,rm)
        self.assertEqual(x.rows,baseline)
        self.assertNotIn('error',self.with_candidate['action_audit'])
        self.assertTrue(self.with_candidate['action_audit']['entries'])
    def test_failure_keeps_proven_changes(self):
        x=self.x;g=self.with_candidate
        _,out=self.transaction(g)
        baseline=deepcopy(out)
        with patch.object(keep,'preserve',side_effect=RuntimeError()):
            de.audit_tail({},x.u,g,x.keys,out,rm)
        self.assertEqual(g['action_audit']['error'],'RuntimeError')
        self.assertEqual(baseline,out)
        self.assertEqual(de.run({},x.u,g,x.keys,x.rows,rm,None,None),out)
