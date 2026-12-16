import unittest
import decision_reconcile as editor,guide_protocol as gp,notice_relations as rel
import reading_equivalence as eq,heading_scope as headings,reading_map as rm

class DecisionTransfer(unittest.TestCase):
    def setUp(self):
        self.line=dict(role='제출',t='신분증을 가져가요.',ids=[10])
        self.checks=[dict(n=n,line=self.line) for n in range(5,11)]
        self.s=dict(decisions={'1':'keep','2':{'edit':'이름을 적어요.'},'3':{'rewrite':self.line},'4':{'covered':[2]}},
            reconciliation={'5':{'same':[1,2]},'6':{'join':[3]},'7':{'add':self.line},'8':'detail','9':'inaccurate','10':{'add':dict(self.line,ids=[])}},missing=[])
    def test_schema_has_no_floating_edits(self):
        sc=editor.extend(gp.decisions(['제출','날짜'],4),self.checks)
        self.assertNotIn('corrections',sc['properties'])
        self.assertEqual(len(sc['properties']['decisions']['required']),4)
        self.assertEqual(len(sc['properties']['reconciliation']['required']),6)
        self.assertEqual(set(sc['$defs']),{'route','action','change'})
        for name in ('route','change'):
            self.assertTrue(all('additionalProperties'in b and not b['additionalProperties'] or b.get('enum') for b in sc['$defs'][name]['anyOf']))
    def test_transport(self):
        res=editor.votes(self.s,self.checks,4)
        self.assertEqual(list(res['decisions'].values()),['keep','polish','correct','duplicate','duplicate','duplicate','correct','duplicate','duplicate','unsure'])
        self.assertEqual(res['edits'],[dict(n=2,t='이름을 적어요.')])
        self.assertEqual(res['corrections'],[dict(n=3,line=self.line),dict(n=7,line=self.line)])
        self.assertEqual(res['suppressed'],{4:[2]})
        self.assertNotIn('edits',self.s)
    def test_no_empty_coverage_or_cycles(self):
        for t in ([1],[],[True],[4],[9],['1'],['4'],[0],[''],{}):
            inp=dict(self.s,decisions={'1':{'covered':t},'4':{'covered':[1]}})
            out=editor.votes(inp,self.checks,4)
            self.assertEqual(out['decisions']['1'],'unsure')
            self.assertEqual(out['decisions']['4'],'unsure')
            self.assertEqual(out['decisions']['5'],'unsure')
    def test_no_alternative(self):
        self.assertEqual(editor.votes(dict(decisions={'1':{'rewrite':self.line}}),[],1)['corrections'],[dict(n=1,line=self.line)])
    def test_legacy_votes(self):
        raw=dict(decisions={'1':'keep'},edits=[],corrections=[])
        self.assertEqual(editor.votes(raw,[],1),raw)
class Attributions(unittest.TestCase):
    def test_day_meaning(self):
        q='접수 요일 (월, 수, 금) 오전 9시'
        self.assertFalse(rel.meaning_edges(q,'접수하는 요일은 월, 수, 금이에요.'))
        self.assertTrue(rel.meaning_edges(q,'교육 요일은 월, 수, 금이에요.'))
        self.assertTrue(rel.meaning_edges('배출 요일 준수(화, 목, 토)','수거 요일은 화, 목, 토입니다.'))
        self.assertFalse(rel.meaning_edges('도착일과 발송일은 매주 일요일','발송일은 언제나 일요일이에요.'))
    def test_object(self):
        self.assertTrue(rel.relative_issues('위원회의 안건은 개최일 4주 전 제출','행사일 4주 전에 내세요.'))
        self.assertFalse(rel.relative_issues('행사 개최일 4주 전 제출','행사일 4주 전에 내세요.'))
        self.assertTrue(rel.relative_issues('수령일 2주 후','배송 신청일 2주 후에 해요.'))
        self.assertTrue(rel.relative_issues('수령일 2주 후','수령일 2주 전이에요.'))
    def test_channels(self):
        self.assertTrue(rel.meaning_edges('교통 안내, 별빛대로 우회','별빛대로를 우회해요.'))
        self.assertFalse(rel.meaning_edges('별빛대로를 우회하세요','별빛대로를 우회해요.'))
    def test_amount(self):
        self.assertTrue(rel.meaning_edges('교육비 지원','쓴 돈만큼 지원해요.'))
        self.assertTrue(rel.meaning_edges('감면 대상 영수증','낸 만큼 세금을 줄여 줘요.'))
        self.assertFalse(rel.meaning_edges('영수증 금액 전액 환급','낸 만큼 돌려받아요.'))
        self.assertFalse(rel.meaning_edges('실비 지원, 최대 3만원 한도','본인이 낸 금액만큼 지원해요. 최대 3만 원이에요.'))
        self.assertTrue(rel.meaning_edges('실비 지원, 최대 3만원 한도','쓴 금액만큼 지원해요.'))
class EvidencePositions(unittest.TestCase):
    def test_same_schedule(self):
        a='6월 7일~6월 11일 9:00~16:00'
        b='6월 7일 ~ 6월 11일 운영시간 09:00 ~ 16:00'
        self.assertTrue(eq.same_hours(a,b))
        for wrong in ('6월 8일~6월 11일 9:00~16:00','6월 7일~6월 11일 9:00~16:30','6월 7일~6월 11일 19:00~16:00'):
            self.assertFalse(eq.same_hours(a,wrong))
    def test_short_day(self):
        self.assertEqual(eq.short_calendar('2026년 3월 6일~4.23일'),'2026년 3월 6일~4월 23일')
        self.assertEqual(eq.short_calendar('3월 6일~4.31일'),'3월 6일~4.31일')
        self.assertEqual(eq.short_calendar('3월 6일~4.5%'),'3월 6일~4.5%')
    def test_urls(self):
        self.assertEqual(eq.printed_url_entries('그림(https://sample.co.kr/a/b/?z=1)에서 받기'),{'https://sample.co.kr/a/b/?z=1'})
        self.assertEqual(eq.printed_url_entries('https://sample.co.kr/v2/를 눌러요'),{'https://sample.co.kr/v2/'})
        self.assertNotEqual(eq.printed_url_entries('https://sample.co.kr/b'),eq.printed_url_entries('https://sample.co.kr/b/apply'))
    def test_cover_must_be_printed(self):
        t='푸른교육센터\n「생활 교실」운영 안내'
        self.assertEqual(headings.front_matter([(1,dict(text=t))],dict(text='생활 교실」운영 안내'),lambda a:dict(text=a[0][1]))['text'],t)
        self.assertIsNone(headings.front_matter([(1,dict(text='생활 교실」운영 안내'))],dict(text='생활 교실」운영 안내'),lambda a:dict(text=a[0][1])))
        self.assertIsNone(headings.front_matter([(1,dict(text='붙임2 신청서'))],None,lambda a:dict(text=a[0][1])))
