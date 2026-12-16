import unittest,copy
from test_physical_reading import unit
import reading_map as core
from reading_sources import spans
import notice_relations as rel
import action_reconcile as ar
from heading_scope import improve

class Clauses(unittest.TestCase):
    def test_calendar(self):
        printed='운영일은 2024년 6월 1일~6월 2일. 2차는 6월 4일(화).'
        x='6월 1일(토)부터 6월 2일(일), 6월 4일(화)에 열려요.'
        self.assertEqual(rel.printed_calendar(printed,x),'6월 1일부터 6월 2일, 6월 4일(화)에 열려요.')
        for t in ['6월 2일(목)','7월 3일(토)','7일(토요일)']:
            self.assertEqual(rel.printed_calendar(printed,t),t)
        self.assertEqual(rel.printed_calendar(printed+' 2025년 6월 1일','6월 1일(토)'), '6월 1일(토)')
    def test_contact(self):
        q='문의처 044 - 123 - 9000, 신청서: hello@ example.org'
        self.assertEqual(core.numeric_crosscheck('044-123-9000 / hello@example.org',q),[])
        self.assertIn('contact',core.numeric_crosscheck('042-123-9000',q))
        self.assertIn('mail',core.numeric_crosscheck('hello@example.com',q))
        self.assertIn('contact',core.numeric_crosscheck('042-123-9000','042\n1239 000'))
    def test_owner_relation(self):
        source='회의 개최일은 변경될 수 있음. 회의 안건은 개최일 2주 전까지'
        self.assertFalse(rel.relative_issues(source,'회의 개최일 2주 전까지 내세요.'))
        self.assertTrue(rel.relative_issues(source,'축제 개최일 2주 전까지 내세요.'))
        self.assertTrue(rel.relative_issues(source,'회의 개최 2주 후에 내세요.'))
    def test_separate_date(self):
        src='일 시 : 7월 2일 오후 4시 예정\n항목        요금        설명\n단체만        별도 문의'
        self.assertEqual(spans(src)[0],src.splitlines()[0])
        self.assertEqual(spans(src,table=True),[src])
        self.assertIsNone(rel.isolated_when('일시: 5월 4일 오후 1시\n단, 날씨에 따라  바뀔 수 있습니다.'))
    def test_labeled_title(self):
        content='도서관 외부 출입구 변경\n안내'
        u={'s':unit('도서관 외부 출입구 변경\n제 목\n 안내',page=1),
           'c':unit(content,page=1,kind='layout_cell',bbox=[3,4,7,9])}
        self.assertEqual(improve(None,[],list(u),u,core)['text'],'도서관 외부 출입구 변경 안내')
        u['c']['text']='잘못 읽은 다른 안내문'
        self.assertIsNone(improve(None,[],list(u),u,core))
    def test_preserve(self):
        src='제출 방법: 이메일 접수 (우편 접수 불가)'
        u={'x':unit(src),'s':unit('(우편 접수 불가)',parent_id='x')}
        a=dict(role='기간',text='기간 안내',spans=[dict(id='t',quote='기간 안내')])
        valid=[a];result={'passages':{'p2.4':{'page':2}}}
        c=dict(text='이메일로 접수하세요. 우편 접수는 받지 않아요.',fact_ids=['x','s'],sources=['p2.4'],unit_evidence=src+'\n(우편 접수 불가)',state='generated')
        guide=dict(recheck_sources=[dict(role='신청 방법',source_keys=['x'])])
        def attempt(item,things=u):
            result['items']=[dict(clauses=[item])]
            return ar.fill(result,things,guide,[dict(a)],core)
        self.assertEqual(len(attempt(c)),2)
        for other in (dict(state='needs_review'),dict(confirmation=True),dict(text='이메일로 접수하세요.'),dict(text='abc@example.org로 제출하세요.'),dict(source_facts=['1']),dict(coverage_warning=True),dict(unit_evidence='다른 서류')):
            self.assertEqual(len(attempt(dict(c,**other))),1,other)
        self.assertEqual(len(attempt(c,dict(u,s=unit('(토요일 가능)',parent_id='x')))),1)
        self.assertFalse(ar.propose('이 기관의 메일주소','대신 here@abc.org로 제출하세요.',['신청 방법'],''))
    def test_proof(self):
        self.assertTrue(ar.enough('4시까지 등록해요.','오늘 4시까지 등록해요. 다음 날 참여합니다.'))
        self.assertFalse(ar.enough('4시까지 등록해요.','오늘 3시까지 등록해요. 다음 날 참여합니다.'))
