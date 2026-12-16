"""Offline tests. Neither the model nor the evaluation corpus is used."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import progressive as pg
import plain_review as reading
import source_quality

class ReadingTests(TestCase):
    src='전기요금 납부 유예를 신청할 수 있습니다.'
    draft='전기요금 납부 유예를 신청할 수 있어요.'
    easy='전기요금을 나중에 낼 수 있도록 신청할 수 있어요.'

    def exercise(self,review,repair=None):
        first=dict(rows=[dict(ids=[1],h='요금',t=self.draft)])
        replies=[first,review]
        if repair:replies.append(repair)
        with TemporaryDirectory() as f,patch.object(pg,'send',side_effect=replies) as call:
            result=pg.generate({'p1.1':dict(text=self.src,page=1)},Path(f),{'references':[]})
            audit=json.loads((Path(f)/'plain-review.json').read_text())
            self.assertEqual(call.call_count,len(replies))
            self.assertEqual(call.call_args_list[1].args[3]['must_fix_or_unclear'],[1])
            self.assertNotIn('ok',call.call_args_list[1].args[4]['properties'])
            self.assertIn('납부 유예',audit['first']['1'])
            return result,audit

    def test_draft_and_review(self):
        result,a=self.exercise(dict(fix=[dict(i=1,t=self.easy)],unclear=[]))
        clause=result['items'][0]['clauses'][0]
        self.assertEqual((clause['text'],clause['sources']),(self.easy,['p1.1']))
        self.assertEqual(a['cleared'],[1])
        self.assertEqual(a['second'],[])

    def test_empty_edit_or_legacy_ok_cannot_clear_difficulty(self):
        for review in (dict(ok=[1],fix=[],unclear=[]),dict(fix=[dict(i=1,t=self.draft)],unclear=[])):
            result,a=self.exercise(review,dict(ok=[],fix=[dict(i=1,t=self.easy)],unclear=[]))
            self.assertEqual(a['changed'],[1])
            self.assertEqual(a['remaining'],{})
            self.assertEqual(result['items'][0]['clauses'][0]['text'],self.easy)

    def test_loss_of_meaning_is_never_an_improvement(self):
        for bad in (self.draft,'전기요금 지원을 신청할 수 있어요.','전기요금을 나중에 내야 해요.',
                    '전기요금을 3월에 내도록 신청할 수 있어요.', '전기요금을 나중에 낼 수 있어요.'):
            result,a=self.exercise(dict(ok=[1],fix=[],unclear=[]),dict(ok=[],fix=[dict(i=1,t=bad)],unclear=[]))
            self.assertIn('1',a['remaining'])
            self.assertEqual(result['items'][0]['clauses'][0]['text'],self.draft)
            self.assertEqual(a['changed'],[])

    def test_unverified_is_not_retried(self):
        result,a=self.exercise(dict(fix=[],unclear=[1]))
        self.assertEqual(a['cleared'],[])
        self.assertEqual(result['semantic_review']['unresolved'],1)

    def test_context_and_names(self):
        units={'x':dict(text='세금을 부과·징수방식으로 바꿉니다.'),
               'y':dict(text='소인 1명과 성인 2명이에요.'),
               'z':dict(text='우편은 소인 날짜로 확인합니다.')}
        hints=source_quality.scoped_hints([],units,units)
        self.assertEqual([ks for ks,n,g in hints if n=='소인'],[['z']])
        self.assertEqual([ks for ks,n,g in hints if n=='부과·징수'],[['x']])
        self.assertFalse(reading.issues('만 18세 이상이고 3일 이내에 신청하세요.',[('이상',''),('이내','')]))
        self.assertFalse(reading.issues('「결격 사유」를 읽어 주세요.',[('결격 사유','')]))
        self.assertTrue(reading.issues('해당 권한을 위임받은 자에 한하여 발급합니다.',[]))

    def test_meaning(self):
        self.assertFalse(reading.preserves('원하면 신고할 수 있어요.','반드시 신고해야 해요.'))
        self.assertFalse(reading.preserves('이렇게 바꾸려는 계획이에요.','이렇게 바꿨어요.'))
        self.assertFalse(reading.preserves('18세 이상만 신청할 수 있어요.','18세 미만만 신청할 수 있어요.'))
        self.assertFalse(reading.preserves('원하면 신고할 수 있어요.','신고할 수 없어요.'))
        self.assertFalse(reading.preserves('두 조건을 모두 확인해야 해요.','한 조건을 확인해야 해요.'))
        self.assertFalse(reading.preserves('요금을 분할 납부해요.','요금을 내요.',[('분할 납부','')]))

    def test_repairs_respect_existing_budget(self):
        base=dict(targets=[{}]*11,sources={},context_only={})
        unit=dict(kind='text',text=self.src)
        pending={i:(i,dict(ids=['a'],body=self.draft),['납부 유예'],[]) for i in range(1,5)}
        self.assertEqual(reading.append_jobs(base,pending,{'a':unit},[],{}),{1:1})
        self.assertEqual(len(base['targets']),12)
        self.assertFalse(reading.append_jobs(dict(targets=[],sources={},context_only={}),pending,
                                              {'a':dict(unit,text='문'*5300)},[],{}))
