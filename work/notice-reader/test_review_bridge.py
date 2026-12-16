"""Both request paths, with synthetic input and local provider stubs only."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import review_bridge as b
import service


def units(*lines):
    return {str(i):dict(text=text,source='p',page=1) for i,text in enumerate(lines,1)}


class ReviewBridge(unittest.TestCase):
    def test_offline_fallback(self):
        self.assertTrue(b.status()['enabled'])
        with tempfile.TemporaryDirectory() as folder,patch.object(b,'INDEX',Path(folder)/'missing.sqlite'):
            with self.assertLogs(level='WARNING'):
                self.assertIsNone(b.load.__wrapped__())
                b.INDEX.write_bytes(b'wrong database')
                self.assertIsNone(b.load.__wrapped__())
        with patch.object(b,'load',return_value=None):
            data={'hints':['기존 풀이']}
            self.assertEqual(b.attach(data,b.retrieve(units('지방세'),['1']),['1']),'')
            self.assertEqual(data,{'hints':['기존 풀이']})

    def test_context_and_exclusions(self):
        for text in ['의원에서 예방접종을 받습니다.', '이전 지출한 비용', '공 고 문', '공포 영화 안내',
                     '경비 근무 안내', '하자 보수 안내', '공사 하자', '가드레일', '부산 서면역', '제출 기한이 아닌 납부 기한']:
            self.assertEqual(b.load().find(text)[0],[],text)
        self.assertTrue(b.load().find('조례 공포 후 시행합니다.')[0])
        self.assertFalse(b.load().find('공포 영화 상영. 조례 개정 안내')[0])
        self.assertFalse(b.load().find('조건부승인서입니다.')[0])

    def test_hints_are_local_and_older_help_wins(self):
        u=units('조건부승인은 별도 안내합니다.','조건부승인 안내','체납처분은 따로 알립니다.')
        prev=[dict(term='조건부승인',role='keep_original_name',eligible_units=['1'])]
        found=b.retrieve(u,list(u),prev)
        self.assertNotIn('1',found)
        self.assertNotIn('풀이',b.aids(found,['3']))
        self.assertEqual(b.aids(found,['3'])['풀어쓸 말'],[(['3'],'체납처분')])
        self.assertEqual(b.aids(found,['2'])['풀이'][0][0],['2'])
        self.assertFalse(b.aids(found,[]))

    def test_word_boundaries(self):
        for s in ['조건에 해당하면 제출이 가능합니다.', '아이디어라면 제한 없이 신청 가능', '서면제출']:
            self.assertNotIn(2,b.cues(s))
        self.assertIn(2,b.cues('비용 납부를 면제합니다.'))
        self.assertIn(2,b.cues('수수료를 면제한다.'))
        self.assertNotIn(4,b.cues('주민등록표 등본 제출'))
        from term_matching import sense_allowed
        self.assertFalse(sense_allowed('이하','운영위원회(이하 “위원회”)'))
        self.assertTrue(sense_allowed('이하','월 60만원 이하'))

    def test_changed_deadlines(self):
        u=units('퇴원일로부터 30일 이내, 출산일로부터 1년 이내')
        draft=b.aids(b.retrieve(u,['1']),['1'])
        self.assertIn('점검',draft)
        for fragment in ('90일','2년','바우처','15559'):
            self.assertNotIn(fragment,str(draft))
        self.assertFalse(b.retrieve(units('장미가 피었습니다.'),['1']))

    # Exercise the parallel plan and the original two body passes separately.
    @patch.dict("os.environ", NOTICE_GUIDE="1", NOTICE_DISABLE_API="0")
    def test_web_upload(self):
        data={'a':dict(page=1,text='본점 또는 주사업장이 충남에 있어야 하며 투자 제한 기업은 제외합니다.'),
              'b':dict(page=1,text='조건부승인을 받으면 별도로 안내합니다.'),
              'c':dict(page=1,text='체납처분은 서면으로 통지합니다.')}
        requests=[];plans=[]
        def fake(req,folder,timeout):
            stage=folder.parent.name
            body=json.loads(req['input'])
            if stage=='guide_plan':
                plans.append(body)
                return None  # exercise the body fallback
            requests.append((stage,body))
            if stage=='quick_draft':
                return dict(rows=[dict(ids=[n],h='안내',t=body['sources'][str(n)]) for n in body['assigned']])
            return dict(checks=[dict(i=r['i'],t='',status='ok') for r in body['targets']])
        with tempfile.TemporaryDirectory() as tmp,patch('service.extract_passages',return_value=data),patch('service.provider_call',side_effect=fake):
            result=service.analyze_pdf(b'%PDF-mock',Path(tmp),progress=lambda e:None)
            folder=Path(tmp)/result['request_id']
            saved=json.loads((folder/'retrieval.json').read_text())
            self.assertTrue(saved['metadata']['review_index']['enabled'])
            self.assertTrue((folder/'review-search.json').exists())
        self.assertEqual(len(plans),1)
        self.assertTrue(plans[0]['sources'])
        self.assertEqual([name for name,_ in requests],['quick_draft','quick_check'])
        first=requests[0][1]
        self.assertTrue(any(h[1]=='서면' for h in first['hints']))
        self.assertIn([[2],'조건부승인','따로 지켜야 할 조건이 붙은 승인'],first['review_aids']['풀이'])
        self.assertIn([[3],'체납처분'],first['review_aids']['풀어쓸 말'])
        for _,body in requests:
            self.assertIn('점검',body['review_aids'])
            for word in ['전북','보증상품','19014','gov:','참여기관']:
                self.assertNotIn(word,str(body))
            self.assertEqual(len(body['sources']),3)

    def test_planned_upload(self):
        text='주관기관은 설립 후 2년 이상이어야 하며 참여기관은 제외합니다.'
        stages=[]
        def fake(req,folder,timeout=90):
            body=json.loads(req['input'])
            stage=folder.parent.name
            stages.append((stage,body))
            if stage=='meaning_extract':
                return {'title':'신청 안내','difficult_terms':[],'rules':[{'id':'r','heading':'기관','subject':[],
                     'uncertainty':'','tree':{'op':'atom','role':'action','modality':'statement','claim':text,'refs':[body['assigned_units'][0]]}}]}
            rule=body['meaning_rules'][0]
            return {'corrections':[],'reviews':[{'rule':rule['id'],'verdict':'supported','reason':''}],'source_findings':[]}
        with tempfile.TemporaryDirectory() as tmp,patch('service.extract_passages',return_value={'p':dict(text=text,page=1)}),patch('planned_reader.provider_call',side_effect=fake):
            service.analyze_pdf(b'%PDF-mock',Path(tmp))
        self.assertEqual([s for s,_ in stages],['meaning_extract','meaning_write'])
        for _,body in stages:
            self.assertIn('점검',body['review_aids'])
            self.assertIn('2년',str(body['source_units']))
            self.assertNotIn('3년',str(body['review_aids']))
            self.assertNotIn('2830',str(body['review_aids']))


if __name__=='__main__':unittest.main()
