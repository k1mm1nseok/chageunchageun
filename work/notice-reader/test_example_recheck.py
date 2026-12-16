"""Regression checks for the frozen set of previously served or held RAG pairs."""
import json
import sqlite3
import unittest
from verified_examples import DB,eligible_word,example_texts,select_units,signature

class Ambiguity(unittest.TestCase):
    def test_word_requires_compatible_use(self):
        for term,yes,no in [
            ('수령','등기우편으로 서류 수령 시','지원금 조사 대상 나무의 수령 100년'),
            ('감면','진료비 감면 대상','징역형 감면 대상'),
            ('정관','법인의 정관 변경','정관 수술 비용 변경'),
            ('수주','지역업체가 공사를 수주할 전망','공사 계약 수주 전'),
            ('사전에','서비스를 사전에 진단합니다','사전에 실려 있는 표현을 확인합니다')]:
            with self.subTest(term=term):
                self.assertTrue(eligible_word(yes,term))
                self.assertFalse(eligible_word(no,term))

    def test_masking_urls_and_grouped_numbers(self):
        a,b=example_texts('75,000명, 7, 8월 hdcon.kisa.or.kr','75000명, 7, 8월 hdcon.kisa.or.kr')
        self.assertEqual(a,b)
        self.assertIn('〈수치 2〉, 〈수치 3〉월',a)
        self.assertNotIn('kisa',b)

    def test_no_unmatched_value_in_any_served_explanation(self):
        import re
        a,b=example_texts('5.27~6.28', '5월 27일부터 6월 28일까지')
        self.assertEqual(a.replace('~','부터 ')+'까지',b)
        self.assertNotIn('월',example_texts('1.5~2.5%', '1.5%에서 2.5%')[0])
        if not DB.is_file():
            self.skipTest('rechecked search database required')
        with sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True) as db:
            for k,src,tgt in db.execute("select id,original,easy from pairs where status='usable' and easy!='' union all select pair_id,original,easy from excerpt_edits"):
                src,tgt=example_texts(src,tgt)
                self.assertLessEqual(set(re.findall(r'〈[^〉]+〉',tgt)),set(re.findall(r'〈[^〉]+〉',src)),k)

@unittest.skipUnless(DB.is_file(),'rechecked search database required')
class Recheck(unittest.TestCase):
    def test_ledger_and_all_access_paths(self):
        folder=DB.parent
        stats=json.loads((folder/'stats.json').read_text())
        self.assertEqual(signature(),stats['version'])
        decisions=list(map(json.loads,(folder/'pairs.jsonl').read_text().splitlines()))
        self.assertEqual(len({r['pair'] for r in decisions}),4021)
        self.assertEqual(sum(r['previous']=='hold' for r in decisions),1005)
        active={r['pair'] for r in decisions if r['current']!='hold'}
        words={r['pair'] for r in decisions if r['current']=='wording'}
        with sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True) as db:
            for sql in ['select rowid from search','select id from pairs where status="usable"','select pair_id from quality_offsets']:
                self.assertEqual(active,{k for k, in db.execute(sql)})
            self.assertEqual(words,{k for k, in db.execute('select pair_id from excerpt_edits')})
            self.assertEqual(words,{k for k, in db.execute("select id from pairs where status='usable' and easy=''")})
            self.assertTrue({k for k, in db.execute('select pair_id from structures')}<=active-words)
            for k,s in db.execute('select pair_id, spans from quality_offsets'):
                self.assertTrue(json.loads(s),k)

    def test_repaired_splits_are_returned_once(self):
        with sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True) as db:
            for k,parts in [(10015,('가족','단기보호시설','훈련')),(25079,('월','자영업자')),(25080,('신용 회복','명','직업 정보')),(28455,('의료기관','출퇴근','제외','취소'))]:
                text=db.execute('select original from pairs where id=?',(k,)).fetchone()[0]
                hits=select_units({'a':{'source':'p','text':text}},['a'])
                matches=[r for r in hits if r['original_example']==example_texts(text,'')[0]]
                self.assertEqual(len(matches),1,k)
                for part in parts:self.assertIn(part,matches[0]['explanation'])
            self.assertNotIn('사업단장',db.execute('select easy from pairs where id=907').fetchone()[0])
            row=db.execute('select status,original,easy,spans from pairs join quality_offsets on id=pair_id where id=5732').fetchone()
            self.assertEqual(row[0],'usable')
            self.assertIn('3분 이내',row[1])
            self.assertIn('3분을 넘지 않아야',row[2])
            self.assertTrue(json.loads(row[3]))

    def test_revision_phases_and_unrelated_addresses(self):
        def query(text):
            return select_units({'u':{'text':text,'source':'current'}},['u'])
        new=query('개정 후 공익사업 투자이민 펀드에 투자하여 영주 자격을 받은 경우 배우자와 자녀도 영주 자격을 받을 수 있습니다.')
        self.assertTrue(any(r['id']=='reviewed-api-19337' for r in new))
        self.assertNotIn('미혼',str(new))
        old=query('기존에는 공익사업 투자이민 펀드에 투자한 사람의 배우자와 미혼자녀는 거주 자격을 받았습니다.')
        self.assertTrue(any(r['id']=='reviewed-api-19340' for r in old))
        self.assertFalse(any(r['id']=='reviewed-api-19337' for r in old))
        reply=query('접수처는 관할 행정복지센터입니다.')
        self.assertTrue(any(r['original_example']=='접수처' and '서류' in r['explanation'] for r in reply))
        self.assertNotIn('정부과천청사',str(reply))
        self.assertNotIn('507호',str(reply))

    def test_restored_examples_reachable(self):
        repairs=list(map(json.loads,(DB.parent/'repairs.jsonl').read_text().splitlines()))
        self.assertEqual(len(repairs),294)
        for r in repairs:
            items=select_units({'q':{'source':'p','text':r['evidence']}},['q'])
            expected=example_texts(r['original'],r['easy'])
            matches=[e for e in items if (e['original_example'],e['explanation'])==expected]
            self.assertEqual(len(matches),1,r['pair'])
            self.assertEqual(matches[0]['role'],'style_only_not_document_facts')
