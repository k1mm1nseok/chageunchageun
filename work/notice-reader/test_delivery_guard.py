from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from test_progressive import issue,passages
import progressive as pg,service,delivery_guard as dg,layout_evidence as layout
from fact_checks import normalize
class DeliveryTests(TestCase):
    def test_century_proof(self):
        src='공고 제2031-8호\n접수 31. 4. 7.(월) 09:00 ~ 31. 4. 8.(화) 18:00'
        answer='2031년 4월 7일(월) 09:00부터 4월 8일(화) 18:00까지예요.'
        self.assertFalse(issue(src,answer))
        self.assertTrue(issue(src,answer.replace('18:00','18:30')))
        self.assertTrue(issue(src,answer.replace('2031년','1931년')))
        self.assertNotIn('2031년',normalize('31. 4. 7.(월)','1931 2031'))
        self.assertNotIn('2031년',normalize('31. 2. 30.(금)','2031'))
        self.assertFalse(issue('기간 2031 4. 7.(월) ~ 8.(화) 18:00','2031년 4월 7일(월)부터 4월 8일(화) 18:00까지예요.'))
    def test_limit(self):
        s='학생 1인 최대 30만원, 직장인 1인 최대 50만원'
        t='학생은 1명당 최대 30만 원, 직장인은 1명당 최대 50만 원이에요.'
        self.assertFalse(issue(s,t))
        self.assertTrue(issue(s,t.replace('30','XX').replace('50','30').replace('XX','50')))
        self.assertTrue(issue(s,t.replace('최대','')))
        self.assertTrue(issue(s,t.replace('1명당','전체')))
    def test_booklet_roundtrip(self):
        plan={'booklet':True,'panels':[[{'text':x} for x in p] for p in [('첫째','10만 원'),('둘째','50만 원')]]}
        self.assertEqual(layout.column_text(plan,'첫째 둘째\n10만원 50만원'),['첫째\n10만 원','둘째\n50만 원'])
        self.assertIsNone(layout.column_text(plan,'첫째 둘째\n50만 원 10만원'))
        self.assertIsNone(layout.column_text(plan,'첫째 둘째\n10만원 50만원\n추가 조건'))
    def test_repair_once(self):
        src=passages('신청자는 이용료 8000원을 내야 합니다.','접수 장소는 도서관입니다.')
        for mode in ('valid','wrong','repeat','unclear','fault'):
            def fake(stage,n,prompt,data,*args):
                if stage=='quick_draft':
                    return dict(rows=[dict(ids=[1],h='이용료',t='신청자는 이용료를 내야 해요.'),dict(ids=[2],h='장소',t='도서관에서 접수해요.')])
                if stage=='quick_check':return dict(ok=[x['i'] for x in data['targets']],fix=[],unclear=[])
                self.assertEqual(stage,'quick_repair')
                self.assertEqual(data['sources'],{1:src['p1.1']['text']})
                self.assertNotIn('도서관',str(data))
                if mode=='fault':raise service.ReaderError('failed')
                v='신청자는 이용료 8000원을 내야 해요.'
                return dict(ok=[],fix=[dict(i=1,t=v.replace('8000','9000') if mode=='wrong' else v)]*(2 if mode=='repeat' else 1),unclear=[1] if mode=='unclear' else [])
            with TemporaryDirectory() as tmp,patch.object(pg,'send',side_effect=fake) as calls,patch.object(pg,'hints',return_value=[]):
                draft=pg.generate(src,Path(tmp),{'references':[]})
                self.assertEqual(calls.call_count,3)
                self.assertEqual(draft['generation_plan']['repaired_units'],int(mode=='valid'))
                self.assertEqual(service.connect_evidence(draft,src)['delivery']['status']=='generated',mode=='valid')
