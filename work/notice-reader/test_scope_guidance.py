import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
import progressive as pg
import scoped_guidance as sg
from grounded_phrases import simplify_checked,reading_aids
import service

def docs(*parts):
    return {f'p{i}.1':dict(page=i,text=t) for i,t in enumerate(parts,1)}
def run(src,answers,decisions=None):
    requests=[]
    def send(stage,j,instructions,data,*args):
        requests.append(data)
        if stage=='quick_draft':
            return dict(rows=[dict(ids=[i],h='조건' if i==1 else '단서',t=answers[i-1]) for i in data['assigned']])
        return dict(checks=[dict(i=t['i'],status=(decisions or {}).get(t['i'],'ok'),t='') for t in data['targets']])
    with TemporaryDirectory() as tmp,patch.object(pg,'send',side_effect=send),patch.object(pg,'hints',return_value=[]):
        r=pg.generate(src,Path(tmp),dict(references=[]))
        return service.connect_evidence(r,src),requests
def clauses(r):return [c for it in r['items'] for c in it['clauses']]

class ScopeIntegration(TestCase):
    def test_across_page(self):
        d=docs('입장료는 7000원입니다.','다만 미성년자는 제외됩니다.')
        r,q=run(d,['입장료는 7000원이에요.','다만 미성년자는 제외돼요.'])
        self.assertEqual(len(q),2)
        for request in q:self.assertEqual(request['linked'],[[1,2]])
        self.assertEqual(len(clauses(r)),1)
        c=clauses(r)[0]
        self.assertEqual(c['state'],'generated')
        self.assertTrue(c['linked_rule'])
        self.assertEqual(c['direct_sources'],list(d))
        self.assertEqual(pg.preview(d),[])
    def test_missing_child_does_not_release_parent(self):
        d=docs('주민은 지원을 받을 수 있습니다.','다만 휴학생은 제외됩니다.','접수 장소는 문화회관입니다.')
        for answer,choice in (('다만 재학생은 제외돼요.',{}),('다만 휴학생은 제외돼요.',{2:'unclear'})):
            r,_=run(d,['주민은 지원을 받을 수 있어요.',answer,'접수 장소는 문화회관이에요.'],choice)
            ok=[c['text']for c in clauses(r) if c['state']=='generated']
            self.assertEqual(ok,['접수 장소는 문화회관이에요.'])
            self.assertEqual(r['delivery']['affected_pages'],[1,2])
    def test_no_silent_detach(self):
        d=docs('신청기간: 2029년 1월 2일 ~ 2029년 1월 8일','단, 토요일은 제외됩니다.')
        r,q=run(d,['신청 기간은 2029년 1월 2일부터 2029년 1월 8일까지예요.','단, 토요일은 제외돼요.'])
        self.assertEqual(q[0]['assigned'],[1,2])
        self.assertTrue(clauses(r)[0].get('linked_rule'))
    def test_list_caption(self):
        d=docs('1. 신청 제외\n- 휴학생\n- 졸업생\n2. 접수기간: 4월 3일')
        u,_=pg.prepare(d)
        ctx=sg.list_context(u)
        self.assertEqual(len(ctx),2)
        self.assertTrue(sg.check_list_context(dict(ids=list(ctx),body='신청할 수 있어요.'),u,ctx))
        self.assertFalse(sg.check_list_context(dict(ids=list(ctx),body='두 경우는 신청할 수 없어요.'),u,ctx))
    def test_partition(self):
        self.assertEqual(sg.keep_together([['x'],['a'],['b'],['y']],[['a','b']]),[['x'],['a','b'],['y']])
        units={'a':dict(text='항목',page=1,kind='text'),'b':dict(text='주의사항',page=1,kind='section_heading'),'c':dict(text='다만, 학생은 제외',page=2,kind='text')}
        self.assertFalse(sg.linked_runs(units))
    def test_tables(self):
        rows=[dict(columns=['유형','금액','신청일'],cells=[a,b,c]) for a,b,c in [('청년','19만원','6월 3일'),('일반','8만원','7월 4일')]]
        self.assertFalse(sg.table_errors(rows,'청년은 19만 원, 6월 3일이에요. 일반은 8만 원, 7월 4일이에요.'))
        self.assertTrue(sg.table_errors(rows,'청년은 8만 원, 6월 3일이에요. 일반은 19만 원, 7월 4일이에요.'))
        self.assertTrue(sg.table_errors(rows,'청년은 19만 원, 7월 4일이에요. 일반은 8만 원, 6월 3일이에요.'))
    def test_moved_boundary(self):
        units={'a':dict(source='p1',kind='text',text='수강 제한\n-전문강사 또는 현장실습생'),
               'b':dict(source='p1',kind='text',text='- 일반인은 수강료 납부')}
        a=dict(ids=['a'],body='수강에 제한이 있어요.')
        b=dict(ids=['b'],body='전문강사 또는 현장실습생은 수강할 수 없어요. 일반인은 수강료를 내요.')
        left,right=sg.boundary_move(a,b,units)
        self.assertIn('현장실습생',left['body'])
        self.assertEqual(right['body'],'일반인은 수강료를 내요.')
        for bad in ['전문강사 또는 직장인은 수강할 수 없어요.', '전문강사 또는 현장실습생은 수강할 수 있어요.', '전문강사 또는 현장실습생은 9월에 수강할 수 없어요.']:
            self.assertIsNone(sg.boundary_move(a,dict(b,body=bad+' 일반인은 수강료를 내요.'),units))
        units['b']['source']='p2'
        self.assertIsNone(sg.boundary_move(a,b,units))
    def test_wrong_scope(self):
        self.assertTrue(sg.scope_errors('다만 보호자는 제외','다만 신청자는 제외돼요.'))
        self.assertTrue(sg.scope_errors('다만 학생은 제출 면제','다만 학생은 제출해야 해요.'))
        self.assertTrue(sg.scope_errors('요건을 모두 충족','둘 중 하나만 맞으면 돼요.'))
        self.assertTrue(sg.scope_errors('학생 제외','학생은 신청할 수 있고 보호자는 제외돼요.'))
        self.assertTrue(sg.scope_errors('학생 제외','학생은 제외되지 않아요.'))
        self.assertFalse(sg.scope_errors('학생 제외','학생은 신청할 수 없어요.'))
    def test_single_row_needs_subject(self):
        table=[dict(columns=['구분','지원금'],cells=['재학생','90만원'])]
        self.assertTrue(sg.table_errors(table,'90만원을 지원해요.'))
        self.assertFalse(sg.table_errors(table,'재학생은 90만원을 받아요.'))
    def test_bounds(self):
        self.assertEqual(sg.split_sense('15만원을 넘으면'),'15만원초과')
        for s in ['15만원을 넘지 않으면','15만원 이상','15만원을 넘어도']:
            self.assertEqual(sg.split_sense(s),s)

class ReadingRules(TestCase):
    def test_safety(self):
        for s in ['「신청 자격을 충족해야 해요」','신분증을 지참하지 않아도 돼요.','도로 옆 가드레일','신청할 수 없는 사람이에요.','[주민등록상 주소지]','기한이 지나지 않은 경우예요.']:
            self.assertEqual(simplify_checked(s,s),s)
        self.assertEqual(simplify_checked('주민등록상 주소지는','신청 방법'),'주민등록상 주소지는')
    def test_grammar(self):
        for s,w in [('주민등록상 주소지에서','주민등록에 적힌 주소에서'),('주소지 관할 주민센터','주소지를 담당하는 주민센터'),
                     ('서류 미제출 시','서류를 내지 않으면'),('내구연한이 지나지 않았으면','정해진 사용 기간이 아직 지나지 않았으면'),
                     ('자격 기준을 충족해야 해요.','자격 기준에 맞아야 해요.')]:
            self.assertEqual(simplify_checked(s,s),w)
    def test_note(self):
        def notes(s,source=None):
            c=dict(text=s,reading_notes=[],state='generated',sources=['p'])
            reading_aids(c,source or s,[])
            return c['reading_notes']
        self.assertEqual(notes('지원액은 218천 원이에요.')[0]['explanation'],'218,000원과 같은 금액이에요.')
        self.assertFalse(notes('1만 218천 원'))
        self.assertFalse(notes('11.5천 원'))
        self.assertFalse(notes('17천 원','18천 원'))
        self.assertFalse(notes('본세'))
        self.assertTrue(notes('지방세 본세'))
