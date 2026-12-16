import unittest
import condition_links as cut, form_columns as forms, source_matrix, reading_map as rm
from reading_sources import AddressBook
import guide_protocol as gp,verified_repairs as groups

def mk_table():
    labels=['왼쪽 항목','이 항목의 칸']
    def field(y,vals):
        return [dict(bbox=[0,y,50,y+20],text=vals[0]),dict(bbox=[50,y,250,y+20],text=vals[1])]
    boxes=[c for i,vals in enumerate([['참가 날짜','20 년 월 일\n※ 일주일에 2일까지만 신청 가능'],
           ['필요 장비','장비 대여 불가'],['신청 시간','12:00~13:00']]) for c in field(20*i,vals)]
    return dict(columns=labels,rows=[['행사 신청','\n'.join(k['text']for k in boxes)]],
                field_rectangles=[boxes],method='vertical_form_areas')

class Forms(unittest.TestCase):
    def unit(self,t):return dict(next(source_matrix.table_rows(t))[1],page=1,source='x')
    def test_lossless(self):
        u=self.unit(mk_table());ks=['t'];us={'t':u}
        parts=u['printed_form_fields']
        self.assertEqual(forms.slim(''.join(parts)),forms.slim(u['text']))
        self.assertEqual(len(parts),4)
        book=AddressBook(us,ks,{'sources':{1:u['text']}},[])
        line=dict(ids=[2],t='일주일에 2일까지만 신청할 수 있어요.',role='주의할 점')
        w=book.convert(line);self.assertEqual([s['q'] for s in w['support']],parts[:2])
        self.assertEqual(book.addresses(w)['ids'],[1,2])
        self.assertTrue(rm.inspect(w,ks,us)[0])
        self.assertFalse(rm.inspect(book.convert(dict(line,t='장비를 빌릴 수 있어요.',ids=[3])),ks,us)[0])
        self.assertFalse(rm.inspect(book.convert(dict(line,t='신청 시간은 12:00~13:00예요.')),ks,us)[0])
    def test_crossing(self):
        t=mk_table();t['field_rectangles'][0][1]['bbox'][3]+=2
        self.assertNotIn('printed_form_fields',self.unit(t))
        t=mk_table();t['rows'][0][1]+=' 유료'
        self.assertNotIn('printed_form_fields',self.unit(t))
    def test_cutoff(self):
        us=dict(a=dict(text='연령 신청일 기준 만 23세 이하인 사람',source='a',page=1),
                b=dict(text='※ 연령의 기준은 면접일 기준\n주소와 연락처',source='b',page=1))
        keys=list(us);result=dict(lines=[])
        cut.show_both(result,us,keys,rm)
        self.assertEqual(len(result['lines']),1)
        self.assertEqual(len(result['lines'][0]['spans']),2)
        cut.show_both(result,us,keys,rm)
        self.assertEqual(len(result['lines']),1)
        self.assertNotIn('연락처',str(result))
        for args in [dict(source_quality='bad'),dict(section_owner='next'),dict(page=3),
                dict(text='면접일 기준'),dict(text='연령 기준은 신청일 기준')]:
            self.assertFalse(cut.two_bases(dict(us,b=dict(us['b'],**args)),keys))
        self.assertFalse(cut.two_bases(dict(us,a=dict(us['a'],text=us['a']['text']+' 단, 장기 신청자 제외')),keys))

class Rebinding(unittest.TestCase):
    def setUp(self):
        self.us={str(i):dict(source=str(i),page=1,text=t)for i,t in enumerate(['접수 6월 24일','교육비 5만원','이동 수단 자동차'])}
        self.ks=list(self.us)
        self.book=AddressBook(self.us,self.ks,{'sources':{int(k)+1:u['text']for k,u in self.us.items()}},[])
        self.first=dict(role='주의할 점',t='접수는 6월 24일이에요.',ids=[1])
        self.next=dict(role='주의할 점',t='교육비는 5만원이에요.',ids=[2])
        self.jobs=[dict(n=1,original=3,line=self.book.convert(dict(self.first,ids=[1,2])))]
    def test_schema(self):
        base=gp.repair_schema(['주의할 점'],[2])
        schema=groups.schema(base,self.jobs+[dict(n=2,style=True)])
        self.assertEqual(schema['required'],['answers','complete'])
        self.assertEqual(schema['properties']['answers']['required'],['1','2'])
        self.assertEqual(set(groups.schema(base,[])['properties']),{'complete'})
        message=groups.instruction(gp.REPAIR)
        self.assertNotRegex(message,r'edits에|fix에|unclear에')
        z=groups.unpack(dict(answers={'1':'unclear','2':dict(wording='잘 읽어요.')}),self.jobs+[dict(n=2,style=True)],self.book)
        self.assertEqual(z['unclear'],[1]);self.assertEqual(z['edits'][0]['t'],'잘 읽어요.')
    def split(self,other):
        z=groups.unpack(dict(answers={'1':dict(lines=[self.first,other])}),self.jobs,self.book)
        res=dict(lines=[],corrections=[],counts={},rejected=[dict(n=3)])
        groups.independent(res,z,self.jobs,self.ks,self.us,rm)
        return res
    def test_partial(self):
        self.assertEqual(len(self.split(self.next)['lines']),2)
        self.assertEqual(len(self.split(self.first)['lines']),0)
        for other in [dict(self.next,t='교육비는 3만원이에요.'),dict(self.next,ids=[3]),dict(self.next,t='그 경우에는 교육비는 5만원이에요.')]:
            z=self.split(other)
            self.assertEqual(len(z['lines']),1);self.assertTrue(z['rejected'])
    def test_example(self):
        self.assertIn('예를 들어',groups.example_prefix(dict(t='수업은 오후예요.',support=[dict(i=1,q='예시) 수업은 오후')]),self.us,self.ks)['t'])

class Required(unittest.TestCase):
    def test_dropdown(self):
        src='* 표는 필수 입력사항입니다.\n신청인 구분*\n이용 수단 *\n선택\n휴대전화\n주소*\n성별 (선택입력)'
        self.assertEqual(forms.mandatory_fields(src),['신청인 구분','이용 수단','주소'])
        for s in ['이용 수단은 선택이고, 주소는 꼭 써요.','신청인 구분은 비워도 돼요.','주소는 선택 입력이에요.','주소를 적지 않아도 돼요.']:
            self.assertTrue(forms.reversed_requirement(src,s),s)
        for s in ['이용 수단은 선택해야 해요.','성별은 선택이고 주소도 써요.','주소를 선택하세요.','신청인 구분을 선택합니다.']:
            self.assertFalse(forms.reversed_requirement(src,s),s)
        self.assertFalse(forms.reversed_requirement('이동 방법 *\n선택','이동 방법은 선택이에요.'))
    def test_cross_line(self):
        u={'a':dict(text='* 표시된 항목은 필수 입력사항이에요.',page=2,source='a'),
           'b':dict(text='공연 시간 *\n선택\n전화번호 *',page=2,source='b')}
        b=AddressBook(u,list(u),{'sources':{1:u['a']['text'],2:u['b']['text']}},[])
        self.assertIn('공연 시간',b.payload['starred_fields'][0]['required'])
        _,errors=rm.inspect(b.convert(dict(ids=[2],role='작성할 칸',t='공연 시간은 선택 사항이에요.')),list(u),u)
        self.assertIn('별표',str(errors))
