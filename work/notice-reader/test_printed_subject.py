import unittest
import reading_map as rm,clause_links,heading_scope,printed_subject as scope,sentence_editor
from reading_sources import AddressBook

def document(text):
    return {str(i):dict(text=t,page=1,source='p1.'+str(i),kind='text')for i,t in enumerate(text)}
def sample():
    return document(['1  공방 이용 안내\n[문의: 1234]', '❍ 대상 : 주민', '❍ 장소 : 작은 광장', '붙임 1 공방 이용 신청서 ... p.2','2  시민 연구공모 신청\n[담당자 : 4321]', '❍ 대상 : 학생', '접수는 오전 9시부터예요.','공통 사항','1인 1회만 신청할 수 있어요.'])

class Subjects(unittest.TestCase):
    def test_bound(self):
        u=sample()
        u.update(a=dict(text='붙임 1 공방 이용 신청서',kind='text',page=2,source='p2.1'),
                 b=dict(text='세부 일정',page=2,kind='text',source='p2.2'))
        clause_links.index(u);clause_links.index(u)
        self.assertEqual(u['1']['section_owner'],'0')
        self.assertEqual(u['a']['section_owner'],'0')
        self.assertEqual(u['b']['section_owner'],'0')
        self.assertEqual(u['6']['section_owner'],'4')
        self.assertNotIn('section_owner',u['8'])
        b=AddressBook(u,list(u),{'sources':{i:v['text']for i,v in enumerate(u.values(),1)}},[])
        self.assertIn('programme_sections',b.payload)
        self.assertTrue(scope.ownership_errors(['2','5'],u))
        self.assertFalse(scope.ownership_errors(['2','b'],u))
        self.assertEqual(scope.scope_run([['0','1','4','6','8']],u),[['0','1'],['4','6'],['8']])
    def test_balanced(self):
        t=[]
        for i,n in enumerate(('연구 장학금','청년 수업','직장인 강좌'),1):t.extend([str(i)+'. '+n+' 신청 안내','○ 대상 : 누구나','○ 신청기간 : 7월'])
        u=document(t);clause_links.index(u)
        self.assertEqual(len({u[k].get('section_owner')for k in u}),3)
        self.assertEqual(u['8']['section_owner'],'6')
        u=document(['1. 모집안내','신청 후 서류 전달','2. 제출서류','서류는 공통','3. 신청자격','참고하세요'])
        clause_links.index(u);self.assertFalse(any(x.get('section_owner')for x in u.values()))
    def test_conflicting_annex(self):
        u=sample();u['0']['text']='1 2027년 공방 이용 안내\n[문의: 1234]'
        u.update(a=dict(text='붙임 1 2025년 공방 이용 신청서',kind='text',page=2,source='p2.1'))
        clause_links.index(u)
        self.assertNotIn('section_owner',u['a'])
        self.assertIn('section_owner',u['1'])
    def test_permutation(self):
        u=sample();clause_links.index(u)
        v=[dict(spans=[dict(id=k,quote=u[k]['text'])],text='공방'if k=='2'else '문장')for k in ['6','2','5','8','1']]
        out=scope.arrange(dict(passages={x['source']:{}for x in u.values()}),u,list(u),v,rm)
        self.assertCountEqual(out,v)
        self.assertEqual([x.get('subject_title') for x in out],['공방 이용 안내']*2+['시민 연구공모 신청']*2+[None])
        self.assertNotIn('문의',str(out[0]))
    def test_cover(self):
        u=document(['책 나눔 행사 안전수칙\n참가자와 지킴이'])
        u['0']['layout_evidence']=[dict(text=t,bbox=b)for t,b in [('신청자 모집 안내',[4,1,10,50]),('책 나눔 행사 안전수칙',[5,10,235,53]),('참가자와 지킴이',[2,85,65,94]),('참가자와',[2,85,24,94])]]
        # Unanchored text is physically taller but cannot supply a title.
        self.assertEqual(heading_scope.improve(None,[],list(u),u,rm)['text'],'책 나눔 행사 안전수칙')
        u['0']['layout_evidence'].append(dict(text='지킴이',bbox=[32,85,65,94]))
        u['0']['layout_evidence'].append(dict(text='참가자',bbox=[2,86,24,94]))
        title=heading_scope.improve(None,[],list(u),u,rm)
        self.assertEqual(title['text'],'책 나눔 행사 안전수칙')
        u['0']['unresolved_columns']=True
        self.assertIsNone(heading_scope.improve(None,[],list(u),u,rm))
    def test_exhaustion(self):
        for a,b in [('예산 소진 시까지 진행해요.','예산이 다 떨어질 때까지 진행해요.'),('약품 소진 시 중단돼요.','약품이 다 떨어지면 중단돼요.')]:
            self.assertEqual(sentence_editor.spoken(a,'예산소진',[]),b)

class ScopeNotes(unittest.TestCase):
    def test_anchored_warning(self):
        import schedule_evidence as se
        u=sample();u['2']['text']='※ 앞으로 월요일 개방 확대 예정'
        u['b']=dict(page=4,source='annex',text='월요일 07:00~10:00',section_owner='0')
        line=dict(spans=[dict(id='b',quote='월요일 07:00~10:00')],text='월요일에 운영해요.')
        self.assertFalse(se.mismatches(u,list(u)))
        u['2']['section_owner']='0'
        se.attach(list(u),u,[line],rm)
        self.assertIn('1쪽',line['schedule_note']);self.assertIn('4쪽',line['schedule_note'])
        self.assertEqual(len(line['spans']),2)
        u['2']['section_owner']='4'
        self.assertFalse(se.mismatches(u,list(u)))
        u['2'].update(section_owner='0',text='※ 월요일 개방 예정 없음')
        self.assertFalse(se.mismatches(u,list(u)))
    def test_not_unconditional(self):
        import decision_scope as d
        for t in ['공연장에 출입을 막아요.','출입을 통제해야 해요.','출입을 차단하세요.']:
            self.assertTrue(d.enforced_barrier('출입금지 조치',t),t)
        for t in ['감염을 막아요.','출입을 막지 않아요.','출입을 막아도 돼요.','통행을 막아요.','출입을 막아요. 출입이 가능해요.']:
            self.assertFalse(d.enforced_barrier('출입금지 조치',t),t)
        self.assertFalse(d.enforced_barrier('출입금지 및 주차금지','출입을 막아요.'))
    def test_actor(self):
        import sentence_editor as ed
        self.assertEqual(ed.roles_in_context('임차인은 신청하세요.','주택주소',{'임차인'}),'집을 빌린 사람은 신청하세요.')
        for context in ['상가와 주택','자동차','상품 대금','거래처']:
            self.assertEqual(ed.roles_in_context('임차인의 서류',context,{'임차인'}),'임차인의 서류')
        self.assertEqual(ed.roles_in_context('접수번호나 본인 인증이 필요해요.','로그인',{'본인인증'}),'접수번호를 쓰거나 본인이 맞는지 확인해야 해요.')
        for s in ['이메일 또는 본인 인증이 필요해요.','비대면 조사 버튼을 누르세요.','본인인증 메뉴를 선택하세요.','비대면적 공장입니다.']:
            self.assertEqual(ed.roles_in_context(s,'로그인',{'본인인증','비대면'}),s)
    def test_actor_choice(self):
        import everyday
        self.assertEqual(everyday.rewrite('강의비 전액 면제 신청서라고 쓰세요.','강의비 전액 면제 신청서 작성'), '강의비 전액 면제 신청서라고 쓰세요.')
        self.assertEqual(everyday.rewrite('기한은 예산 소진 시까지예요.','예산 소진 시까지'), '기한은 예산이 다 떨어질 때까지예요.')

class BaselineProof(unittest.TestCase):
    def test_unique_line(self):
        from layout_evidence import printed_line
        line=lambda x,y,w,t:dict(text=t,bbox=[x,y,x+w,y+10])
        seq=[line(4,20,52,'담당자'),line(64,50,100,'(서명이나 도장)'),line(72,610,52,'담당자'),line(340,611,72,'(서명이나 도장)')]
        self.assertEqual(printed_line('담당자  (서명이나 도장)',seq+seq),seq[2:])
        self.assertFalse(printed_line('담당자  (서명이나 도장)',seq+[line(202,610,14,'표시')]))
        self.assertFalse(printed_line('담당자  (서명이나 도장)',seq+[line(270,22,78,'(서명이나 도장)')]))
    def test_numbered_wrap(self):
        from layout_evidence import wrap_notes
        a='2. 신청에 필요한 첨부 자료 중 준비한 서류가 없는 사람만 전화 또는 방문으로 안내를 받고 해당 서류를 다시 보내야 하는 경'
        b='우에는 먼저 담당자에게 알려 주세요.'
        v=lambda x,y,r,t:dict(text=t,page_geometry={'width':550},page=4,layout_evidence=[dict(text=t,bbox=[x,y,r,y+12])])
        A,B=v(50,50,489,a),v(70,72,312,b)
        self.assertEqual(wrap_notes({'a':A,'b':B})['a']['text'],a+'\n'+b)
        for frag in [dict(B,page=5),dict(B,ocr=True),v(70,125,312,b),v(70,72,330,'4. '+b)]:
            self.assertEqual(len(wrap_notes({'a':A,'b':frag})),2)
    def test_protected_clock(self):
        from reading_contract import restore_boundaries as fix,clock_errors
        one='접수 당일 20시 05분 이전까지 요금을 내세요.'
        other='통지 당일 20:05까지 안내를 확인하세요.'
        text='신청한 날 오후 8시 5분까지 요금을 내세요.'
        self.assertEqual(fix(one+'\n'+other,text),text.replace('까지',' 이전까지'))
        self.assertEqual(fix(one,other),other)
        self.assertEqual(fix(one+'\n'+other,'20:05까지 오세요.'),'20:05까지 오세요.')
        self.assertEqual(fix(one+'\n접수 당일 20시 5분까지',text),text)
        self.assertTrue(clock_errors(one,'오후 8시 5분부터 내세요.'))
        self.assertFalse(clock_errors(one,'오전 8시 5분부터 내세요.'))
        self.assertEqual(fix('참석 두 시간 전까지','2시까지'),'2시까지')
    def test_dual_reader(self):
        import panel_flow as pf
        from unittest.mock import patch,Mock
        def choose(works,split,records,obstacle):
            base=dict(panels=[[],[]],split=200)
            item=dict(page=1,kind='layout_lines',width=400,height=570,lines=[{}]*16,column_plan=base)
            row=[dict(bbox=obstacle)]
            proof=dict(panels=[[],[]],split=split,fold_count=2)
            with patch('layout_evidence.column_text',return_value=works),patch.object(pf,'lines_from_tsv',return_value=[(1,400,570,row)]),patch.object(pf,'recover',return_value=proof),patch.object(pf.subprocess,'run',return_value=Mock(stdout=b'page')):
                pf.enrich('abc',['original'],[item]+records,{})
            return bool(item['column_plan'].get('verified_alternate'))
        box=[10,20,140,40]
        self.assertTrue(choose(None,207,[],box))
        self.assertFalse(choose(['existing'],207,[],box))
        self.assertFalse(choose(None,207,[dict(page=1,bbox=[196,100,213,380],cells=[1])],box))
        self.assertFalse(choose(None,207,[],[33,25,201,45]))
        self.assertFalse(choose(None,246,[],box))
    def test_verified_stacked_groups(self):
        import form_columns
        from types import SimpleNamespace as O
        borders=[(8,9,303,62),(8,64,303,120)]
        M={(8,9,65,63):'신청인',(65,9,303,32):'주소   생년월일',(65,32,303,63):'이름 전화번호',
           (8,63,65,120):'대리인',(65,63,303,89):'주소 전화번호',(65,89,303,120):'이름(서명 또는 인)'}
        box=(8,9,303,120);cc=list(M)
        t=O(bbox=box,rows=[O(cells=cc[:2]),O(cells=cc[2:3]),O(cells=cc[3:5]),O(cells=cc[5:])])
        alltext=' '.join(M.values())
        page=O(crop=lambda p:O(extract_text=lambda:alltext if p==box else M[p]))
        self.assertEqual(form_columns.aligned_form(page,t,borders,[]),[])
        self.assertIsNone(form_columns.aligned_form(page,t,[borders[0]],[]))
        alltext+=' 반드시'
        self.assertIsNone(form_columns.aligned_form(page,t,borders,[]))
    def test_retention_isnt_deadline(self):
        txt='제공받은 자료는 업무가 끝날 때까지만 보관해요.'
        v,err=rm.inspect(dict(t=txt,role='제출 기한',support=[dict(i=1,q=txt)]),['0'],document([txt]))
        self.assertFalse(err)
        self.assertEqual(v['role'],'기간')
