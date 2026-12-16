import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from test_progressive import passages
import progressive as pg
import service

class Checks(unittest.TestCase):
    def test_explicit_only(self):
        for response in [None, {},dict(ok=[1],fix=[]),dict(ok=[True],fix=[],unclear=[]),
             dict(ok=[1],fix=[dict(i=1,t='')],unclear=[]),dict(ok=[1],fix=[],unclear=[],extra=0)]:
            self.assertFalse(pg.review_entries(response))
        self.assertEqual(pg.review_entries(dict(ok=[1],fix=[dict(i=2,t='수정')],unclear=[3])),
          [dict(i=1,status='ok',t=''),dict(i=3,status='unclear',t=''),dict(i=2,status='fix',t='수정')])
    def test_balance(self):
        for n in range(250):
            grid={i:dict(t='가'*(i%4*100),problems=[]) for i in range(n)}
            groups=pg.review_batches(grid)
            self.assertEqual([i for g in groups for i in g],list(grid))
            self.assertLessEqual(len(groups),4)
            self.assertTrue(all(groups))
        small={i:dict(t='안내',problems=[]) for i in range(23)}
        self.assertEqual(sorted(map(len,pg.review_batches(small))),[11,12])
    def test_duplicate_and_missing_block(self):
        src=passages('지원 대상은 65세 이상입니다.')
        draft=dict(rows=[dict(ids=[1],h='대상',t='지원 대상은 65세 이상이에요.')])
        for review,valid in [(dict(ok=[1],fix=[],unclear=[]),True),(dict(ok=[],fix=[],unclear=[]),False),
            (dict(ok=[1],fix=[],unclear=[1]),False),(dict(ok=[],fix=[dict(i=1,t='지원 대상은 60세 이상이에요.')],unclear=[]),False)]:
            with TemporaryDirectory() as tmp,patch.object(pg,'send',side_effect=[draft,review]),patch.object(pg,'hints',return_value=[]):
                response=service.connect_evidence(pg.generate(src,Path(tmp),{'references':[]}),src)
                self.assertEqual(response['delivery']['status']=='generated',valid)
    def test_directory_no_inferred_role(self):
        table=dict(columns=['지역','기관명','전화번호'],rows=[['북구','가나다','123-4567'],['서구','다라마','321-4321']],bbox=[1,2,3,4])
        original='지역 기관명 전화번호\n북구 가나다 123-4567\n서구 다라마 321-4321'
        src={'s':dict(page=1,text=original,table_context=[table],coordinate_reading_lines=['북구 가나다 123-4567'])}
        u,_=pg.prepare(src)
        self.assertEqual(len(u),2)
        self.assertTrue(all(pg.contact_line(v)for v in u.values()))
        self.assertEqual(src['s']['text'],original)
        with TemporaryDirectory() as tmp,patch.object(pg,'send') as send:
            draft=pg.generate(src,Path(tmp),{'references':[]})
            self.assertFalse(send.called)
            self.assertEqual(draft['generation_plan']['draft_calls'],0)
            self.assertIn('321-4321',str(draft))
            self.assertNotIn('판매소',str(draft))
        src['s']['text']='안내\n'+original+'\n※ 사전에 예약하세요.'
        self.assertEqual(pg.unique_table_input(src)['s']['text'].strip(),'안내\n\n※ 사전에 예약하세요.')
        src['s']['text']=original.replace('다라마','바뀐이름')
        self.assertEqual(pg.unique_table_input(src),src)
        src['s'].update(ocr=True,text=original)
        self.assertEqual(pg.unique_table_input(src),src)
        self.assertIsNone(pg.contact_line(dict(kind='table_row',table_cells=dict(columns=['자격','연락처'],cells=['학생','112-2222']))))
    def test_durations(self):
        from general_reader import missing_anchors
        for unit in ('년','일','개월','시간'):
            src='2'+unit+'간 유지'
            self.assertFalse(missing_anchors(src,'2'+unit+' 동안 유지해요.',src))
            for after in ['2'+unit+' 이내','3'+unit+' 동안','2'+unit+' 이후']:
                self.assertTrue(missing_anchors(src,after,src))
    def test_mixed_groups_use_existing_review(self):
        src=passages('접수는 4월 1일입니다.','참여비는 5000원입니다.','다만, 학생은 제외합니다.')
        seen=[]
        def fake(stage,j,instructions,data,*args):
            seen.append(stage)
            if stage=='quick_draft':return dict(rows=[dict(ids=[1,2,3],h='안내',t='잘못 섞인 내용')])
            self.assertEqual([t['ids']for t in data['targets']],[[1],[2,3]])
            self.assertEqual(data['must_fix_or_unclear'],[1,2])
            return dict(ok=[],unclear=[],fix=[dict(i=1,t='접수는 4월 1일이에요.'),dict(i=2,t='참여비는 5000원이에요. 다만 학생은 제외해요.')])
        with TemporaryDirectory() as tmp,patch.object(pg,'send',side_effect=fake),patch.object(pg,'hints',return_value=[]):
            result=service.connect_evidence(pg.generate(src,Path(tmp),{'references':[]}),src)
            self.assertEqual(seen,['quick_draft','quick_check'])
            self.assertEqual(result['delivery']['status'],'generated')
            self.assertNotIn('잘못 섞인 내용',str(result))
    def test_branch_alias_preserves_polarity(self):
        from scope_repairs import restore_steps
        s='③ 방문 접수\n이름 입력, 전화번호 확인\n등기우편물을 받지 않은 경우 신청 → 직접 제출'
        a='우편물을 받지 않은 분은 신청하고 직접 제출해요.'
        self.assertIn('이름을 입력해요.',restore_steps(a,s))
        for b in [a.replace('받지 않은','받은'),a.replace('우편물을','생필품을')]:
            self.assertEqual(restore_steps(b,s),b)
    def test_unsupported_owner(self):
        from test_progressive import issue
        self.assertTrue(issue('운영시간 09:00~18:00','판매소 현황에는 운영시간이 09:00~18:00로 나와요.'))
        self.assertFalse(issue('운영시간 09:00~18:00','운영시간은 09:00~18:00예요.'))
