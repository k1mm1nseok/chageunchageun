import unittest
from repair_groups import groups,replacement_components

class RepairGroupingTests(unittest.TestCase):
    def test_independent_errors_do_not_form_one_oversized_retry(self):
        u={str(i):{'text':'가'*1800} for i in range(3)}
        p={'rules':[],'ownership':{},'issues':[{'code':'source_unaccounted','unit_ids':list(u)}]}
        self.assertEqual([g['units'] for g in groups(p,{}, {},u)],[['0'],['1'],['2']])
    def test_connected_rules_are_not_partially_replaced(self):
        u={k:{'text':'가'*1500} for k in 'abcd'}
        p={'rules':[{'id':k,'uncertainty':'','nodes':[]} for k in ['r1','r2','r3']],
           'ownership':{'r1':['a','b'],'r2':['b','c'],'r3':['d']},'issues':[]}
        reviews={r:{'verdict':'supported'} for r in ['r1','r2','r3']}
        g=groups(p,reviews,{'r1':[{'code':'bad'}]},u)
        self.assertEqual(g[0]['units'],['a','b','c']);self.assertEqual(g[0]['rules'],['r1','r2'])
    def test_supported_rule_with_uncertainty_is_reexamined(self):
        u={'a':{'text':'외부 법령에 따른다.'}}
        p={'rules':[{'id':'r','uncertainty':'추가 기준 불명','nodes':[]}], 'ownership':{'r':['a']},'issues':[]}
        self.assertEqual(len(groups(p,{'r':{'verdict':'supported'}},{},u)),1)
    def test_correct_rule_without_findings_is_not_regenerated(self):
        p={'rules':[{'id':'r','uncertainty':'','nodes':[]}],'ownership':{'r':['a']},'issues':[]}
        self.assertEqual(groups(p,{'r':{'verdict':'supported'}},{},{'a':{'text':'안내'}}),[])
    def test_replacement_closes_old_and_new_rule_boundaries(self):
        c=replacement_components({'old':['a','b']},{'new':['b','c'],'separate':['d']},['a','b','c','d'])
        self.assertEqual(c,[{'a','b','c'},{'d'}])
    def test_grouped_source_findings_are_all_kept(self):
        from planned_reader import parse_writing
        raw={'wordings':[],'reviews':[],'source_findings':[{'unit':'a, b','reason':'빠짐'}]}
        out=parse_writing(raw,[],{'a':{'text':''},'b':{'text':''}})
        self.assertEqual(out[3],[{'unit':'a','reason':'빠짐'},{'unit':'b','reason':'빠짐'}])
    def test_unknown_source_in_grouped_finding_is_rejected(self):
        from planned_reader import parse_writing
        from service import ReaderError
        with self.assertRaises(ReaderError):
            parse_writing({'wordings':[],'reviews':[],'source_findings':[{'unit':'a, fake','reason':'빠짐'}]},[],{'a':{'text':''}})
