"""No network: verify that earlier notice facts stay out of this notice's prompt."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from service import analyze_pdf
from verified_examples import DB,select_units
from wording_context import select
from reviewed_terms import supplement
from rag import collect

@unittest.skipUnless(DB.is_file(),'reviewed source DB required')
class VerifiedExamples(unittest.TestCase):
    def test_style_pair_through_upload_and_both_writing_stages(self):
        text='도우미 1인당 월 한도액을 42만 원에서 60만 원으로 변경합니다.'
        passages={'p1.1':{'page':1,'text':text}}
        stages=[]
        def local_response(payload,folder,timeout=90):
            data=json.loads(payload['input'])
            name=folder.parent.name
            stages.append(name)
            pairs=[r for r in data['wording_references'] if r['id'].startswith('reviewed-api-')]
            self.assertTrue(any('월 한도액' in r['original_example'] for r in pairs))
            self.assertFalse(any('128만 원' in r['explanation'] for r in pairs))
            self.assertIn('60만 원',str(data['source_units']))
            if name=='meaning_extract':
                return {'title':'도우미 지원','difficult_terms':[],'rules':[{'id':'r','heading':'지원 금액','subject':[],
                    'uncertainty':'','tree':{'op':'atom','role':'action','modality':'statement','claim':text,'refs':[data['assigned_units'][0]]}}]}
            rule=data['meaning_rules'][0]
            return {'corrections':[],'reviews':[{'rule':rule['id'],'verdict':'supported','reason':''}],'source_findings':[]}
        with tempfile.TemporaryDirectory() as folder,patch('service.extract_passages',return_value=passages),patch('planned_reader.provider_call',side_effect=local_response):
            analyze_pdf(b'%PDF-test',Path(folder))
        self.assertEqual(stages,['meaning_extract','meaning_write'])

    def test_bird_flu_and_computing_contexts_remain_distinct(self):
        p={'a':{'text':'농가에서 고병원성 AI가 발생해 방역을 강화한다.'},'b':{'text':'문서를 AI 기술로 분석한다.'}}
        refs=supplement(p,collect(p,include_style=False))['references']
        disease=[r for r in refs if '조류인플루엔자' in r['explanation']]
        self.assertTrue(disease)
        self.assertTrue(all(r['eligible_source_ids']==['a'] for r in disease))
        self.assertFalse(any('컴퓨터' in r['explanation'] and 'a' in r['eligible_source_ids'] for r in refs))

    def test_cross_document_condition_example_and_numeric_template(self):
        text='신청자는 65세 이상이면서 수급권자 또는 차상위계층에 해당해야 합니다.'
        passages={'p':{'text':text,'page':1}}
        rag=supplement(passages,collect(passages,include_style=False))
        result=select(rag,{'u':{'source':'p','text':text}},['u'])
        self.assertIn('reviewed-structure/both_and_choice',{r['id'] for r in result})
        numeric=[r for r in result if r['id'].startswith('reviewed-range-example/')]
        self.assertTrue(numeric)
        self.assertTrue(all('〈원문의 수치와 단위〉' in r['explanation'] for r in numeric))
        self.assertTrue(all(r['do_not_copy_dates_amounts_or_eligibility'] for r in numeric))

    def test_action_omissions_are_rejected(self):
        from example_coverage import missing_action
        self.assertTrue(missing_action('식품 안전 인증 취득 지원','식품 안전 인증 수요가 늘었습니다.'))
        self.assertTrue(missing_action('지정 주체: 기관(장관명의 지정서 발급) *위탁: 협회','협회가 관련 업무를 맡습니다.'))
        self.assertFalse(missing_action('식품 안전 인증 취득 지원','식품 안전 인증을 받도록 돕습니다.'))

    def test_example_with_gloss_supplies_only_the_gloss(self):
        import sqlite3
        with sqlite3.connect(DB.resolve().as_uri()+'?mode=ro',uri=True) as db:
            text=db.execute("SELECT p.original FROM pairs p JOIN excerpt_edits e ON p.id=e.pair_id WHERE e.original='증빙서류' ORDER BY p.id LIMIT 1").fetchone()[0]
        refs=select_units({'u':{'text':text,'source':'current'}},['u'])
        self.assertTrue(any(r['reference_kind']=='wording' and r['original_example']=='증빙서류' and '서류' in r['explanation'] for r in refs))

    def test_reference_masks_equivalent_calendar_parts_and_units(self):
        from verified_examples import example_texts
        old,easy=example_texts('2010.12.8.부터 7개월 이내, 5만 원', '2010년 12월 8일부터 7개월을 넘지 않으며 5만 원')
        for part in ('〈연도 1〉','〈월 1〉','〈일 1〉','〈수치 1〉개월','〈수치 2〉만 원'):
            self.assertIn(part,old)
            self.assertIn(part,easy)
        self.assertNotIn('2010',old+easy)
        start,end=example_texts('2023.5.4.','2023년 5월 5일')
        self.assertIn('〈일 1〉',start)
        self.assertIn('〈일 2〉',end)

    def test_homographs_need_the_right_sense_in_the_query(self):
        from verified_examples import eligible_word
        for term,yes,no in [
            ('소요되는','공사에 소요되는 예산을 확보합니다.','예산 확정에 소요되는 시간은 이틀입니다.'),
            ('안장','국립묘지 안장 심의를 진행합니다.','자전거 안장 높이를 조절합니다.'),
            ('산재','노동 현장의 산재 예방 대책입니다.','시설이 전국에 산재해 있습니다.'),
            ('사전에','사전에 신청해 주세요.','국어사전에 실린 말입니다.'),
        ]:
            self.assertTrue(eligible_word(yes,term))
            self.assertFalse(eligible_word(no,term))

    def test_only_approved_components_in_serving_database(self):
        import sqlite3
        from verified_examples import signature
        self.assertTrue(signature())
        with sqlite3.connect(DB.resolve().as_uri()+'?mode=ro',uri=True) as db:
            previous=DB.parent.parent/'recheck-v2'/'serving.sqlite'
            with sqlite3.connect(previous.as_uri()+'?mode=ro',uri=True) as prior:
                held={k for k, in prior.execute("select id from pairs where status='quality_hold'")}
                self.assertEqual(len(held),294)
            fixes={r['pair'] for r in map(json.loads,(DB.parent/'repairs.jsonl').read_text().splitlines())}
            self.assertEqual(held,fixes)
            self.assertEqual(db.execute("select count(*) from pairs where status='quality_hold'").fetchone()[0],0)
            for tab,field in [('search','rowid'),('excerpt_edits','pair_id'),('structures','pair_id')]:
                self.assertEqual(db.execute(f"select count(*) from {tab} t join pairs p on p.id=t.{field} where p.status!='usable'").fetchone()[0],0)
            self.assertFalse(db.execute("select 1 from excerpt_edits where original='소요되는' and easy='걸리는'").fetchone())
            self.assertIn('4~6급',db.execute('select easy from pairs where id=11686').fetchone()[0])

    def test_unrelated_sentence_has_no_example(self):
        self.assertEqual(select_units({'u':{'text':'안녕하세요. 좋은 하루 보내세요.','source':'p'}},['u']),[])
