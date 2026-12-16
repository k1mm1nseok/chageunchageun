import unittest,json,sqlite3
from unittest.mock import patch
import hybrid_rank as h
from verified_examples import DB,signature,select_units
from wording_context import select
from reviewed_terms import supplement
from rag import collect

@unittest.skipUnless((h.DIR/'rank.json').is_file(),'local hybrid index is required')
class HybridTests(unittest.TestCase):
    def test_vectors_bound_to_reviewed_rows(self):
        cfg,areas,keys,positions,mat,gloss=h.index(signature())
        with sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True) as db:
            self.assertEqual(list(keys),[r[0] for r in db.execute("select id from pairs where status='usable' order by id")])
        self.assertIsNone(h.index('different-release'))
        self.assertEqual(len(gloss),48)
        self.assertEqual(len(mat),4021)
    def test_boundaries(self):
        self.assertFalse(h.in_clause('개인 사유 재산에 해당합니다.','사유','해당'))
        self.assertFalse(h.in_clause('계약에 기한 신청입니다.','기한','신청'))
        self.assertFalse(h.in_clause('가족과 함께 배우자!','배우자','가족'))
        self.assertTrue(h.in_clause('서류 제출 기한이 지나면 신청할 수 없습니다.','기한','제출'))
    def test_only_transfer_gloss(self):
        u={'a':dict(source='pageA',text='결정에 이의신청을 할 때 필요한 서류를 접수합니다.'),
           'b':dict(source='pageB',text='다음 주에는 비가 옵니다.')}
        r=h.extra_terms(signature(),u,list(u),[])
        x=next(a for a in r if a['term']=='이의신청')
        self.assertEqual(x['eligible_source_ids'],['pageA'])
        self.assertFalse(x['automatic_substitution'])
        self.assertNotIn('original_example',x)
        self.assertFalse(h.extra_terms(signature(),u,list(u),r))
    def test_application_path_and_without_encoder(self):
        t='임대차 계약에서 임차인과 임대인의 의무를 확인합니다.'
        passages={'p':dict(page=1,text=t)}
        rag=supplement(passages,collect(passages,include_style=False))
        u={'u':dict(source='p',text=t)}
        with patch('hybrid_rank.nearest',wraps=h.nearest) as search:
            selected=select(rag,u,['u'])
            self.assertTrue(any(r.get('term') in ('임차인','임대인') for r in selected))
            self.assertIsNotNone(search.call_args.args[-1])
        with patch('hybrid_rank.encoder',side_effect=ImportError('offline')),self.assertLogs('hybrid_rank'):
            self.assertEqual(h.batch_vectors(signature(),[t+' 새 입력']),{})
    def test_particles_and_spaces(self):
        for text in ['서류 사본과 신청서를 우편접수로 내세요.', '서류 사본을 우편 접수로만 받습니다.']:
            u={'p':dict(source='p',text=text)}
            self.assertIn('우편접수',{r['term'] for r in h.extra_terms(signature(),u,['p'],[])})
        self.assertFalse(h.in_clause('비우편접수로 발송','우편접수','발송'))

    def test_data_partition(self):
        inventory=json.loads((h.DIR/'inventory.json').read_text())
        self.assertEqual(sum(inventory['held'].values()),24434)
        self.assertEqual(sum(inventory['task_assignments'].values()),41278)
        groups={}
        for r in map(json.loads,(h.DIR/'retrieval-training.jsonl').read_text().splitlines()):
            self.assertEqual(groups.setdefault(r['group'],r['role']),r['role'])
