import json, unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import pair_lookup as q
import progressive as pg
from grounded_phrases import simplify_checked
from condition_checks import timing_errors
from expression_bank import editorial_checks

def phrases(s):
    return {h['label']:h['text'] for h in q.lookup(s) if h['label']}

class TestPairLookup(unittest.TestCase):
    def test_snapshot(self):
        self.assertTrue(q.status()['enabled'])
        self.assertEqual(q.status()['counts'],dict(direct_gov24=136,authored_contrast=40,topics=37,phrases=68,with_phrases=86))
        self.assertTrue(all(set(d)=={'ref','grams','topic','pairs'} for d in q.load()[0]))
        for d in q.load()[0]:
            self.assertTrue(d['grams'])
            self.assertNotRegex(str(d['pairs']),r'[0-9@]|https')
    def test_no_unverified_fallback(self):
        with TemporaryDirectory() as tmp:
            bad=Path(tmp)/'file';bad.write_text('{}')
            try:
                with patch.object(q,'INDEX',bad),self.assertLogs(level='WARNING'):
                    q.load.cache_clear()
                    self.assertEqual(q.lookup('익익월에 지급'),[])
                    self.assertFalse(q.status()['enabled'])
            finally:q.load.cache_clear()
    def test_surface(self):
        self.assertEqual(phrases('익익월에 지급'),{'익익월':'두 달 뒤'})
        self.assertEqual(set(phrases('익월과 익익월에 지급')),{'익월','익익월'})
        self.assertEqual(phrases('우편은 마감일 소인분까지 유효하다.'),{'소인분':'우체국 도장이 찍힌 우편물'})
        self.assertIn('도착분',phrases('등기우편은 마감일 도착분까지 유효하다.'))
        self.assertNotIn('소인분',phrases('등기우편은 마감일 도착분까지 유효하다.'))
        self.assertIn('예산을 다 쓰면',phrases('예산 소진 시 조기 마감될 수 있다.').values())
        self.assertNotIn('예산 소진 시',phrases('예산 소진 시까지 접수'))
        self.assertIn('예산을 다 써서',phrases('예산 소진으로 사업 종료').values())
    def test_no_confusable(self):
        for t in ('전월세 신고','전월 세입자 상담','연중무휴','가드레일 정비','수수료 면제 여부 검토 중','방문 신청 메뉴 클릭','대리 신청 버튼','우선지원대상기업','예산 소진 시점 조사','신청한 사람이 많아요.','기관의 기수혜자 제외','「재제출」','https://example.org/방문신청'):
            self.assertFalse(phrases(t),t)
        self.assertFalse(q.plan({'a':{'source_quality':'bad','text':'방문 신청'}},['a']))
    def test_no_scope_leak(self):
        plan=q.plan({'a':{'text':'익월에 신청'},'b':{'text':'납부 기한은 다음 영업일까지 자동 연장됩니다.'}},['a','b'])
        h={};n={'a':7,'b':9}
        q.attach(h,{},['a'],n,plan)
        self.assertEqual(h['표현 예시'],[([7],'익월','다음 달')])
        self.assertNotIn('납부',str(h))
        old={'풀이':[([7],'익월','다음 달')]}
        q.attach(old,{},['a'],n,plan)
        self.assertNotIn('표현 예시',old)
    def test_preserve(self):
        for source,wrong,correct in [
            ('우편은 마감일 소인분까지 인정','마감일에 도착해야 해요.','마감일까지 우체국 도장이 찍혀야 해요.'),
            ('우편은 마감일 도착분까지 인정','우체국 소인이 있어야 해요.','마감일까지 접수처에 도착해야 해요.'),
            ('신청 익익월에 지급','다음 달에 줘요.','두 달 뒤에 줘요.'),
            ('신청 익월에 지급','다다음 달에 줘요.','다음 달에 줘요.'),
            ('이용일 전월 1일','이용하는 다음 달 1일','이용하는 달의 바로 전 달 1일')]:
            self.assertTrue(timing_errors(source,wrong),wrong)
            self.assertFalse(timing_errors(source,correct),correct)
        self.assertFalse(timing_errors('전월세 세입자','다음 달'))
    def test_rewrite(self):
        for t,easy in [('익익월에 지급해요.','다다음 달에 지급해요.'),('직접 방문 신청할 수 없어요.','직접 가서 신청할 수 없어요.'),
            ('예산 소진 시까지 접수해요.','예산을 다 쓸 때까지 접수해요.'),('예산 소진 시 마감해요.','예산을 다 쓰면 마감해요.'),
            ('신청서를 재제출하지 않아도 돼요.','신청서를 다시 제출하지 않아도 돼요.')]:
            self.assertEqual(simplify_checked(t,t),easy)
            self.assertEqual(simplify_checked(t,'별도 안내'),t)
            self.assertEqual(simplify_checked(t,'「'+t+'」'),t)
        self.assertTrue(editorial_checks('본인이 신청해요. 본인이 신청해요.','본인이 신청'))
    def test_luna_payload(self):
        src='등기우편은 마감일 소인분까지 유효합니다.'
        seen=[]
        def fake(stage,j,instructions,body,*args):
            seen.append(stage)
            self.assertEqual(body['sources'],{1:src})
            self.assertIn(([1],'소인분','우체국 도장이 찍힌 우편물'),body['review_aids']['표현 예시'])
            self.assertNotIn('gov24',str(body))
            self.assertNotIn('rank',str(body))
            if stage=='quick_draft':return dict(rows=[dict(ids=[1],h='접수 기한',t='마감일까지 도착해야 해요.')])
            self.assertIn(1,body['must_fix_or_unclear'])
            return dict(checks=[dict(i=1,t='',status='ok')])
        with TemporaryDirectory() as tmp,patch.object(pg,'send',side_effect=fake),patch.object(pg,'hints',return_value=[]):
            pg.generate({'p':dict(text=src,page=1)},Path(tmp),{'references':[]})
            self.assertEqual(seen,['quick_draft','quick_check'])
            self.assertTrue(json.loads((Path(tmp)/'review-audit.json').read_text())['blocked'])
            self.assertTrue(json.loads((Path(tmp)/'pair-search.json').read_text())['units'])
