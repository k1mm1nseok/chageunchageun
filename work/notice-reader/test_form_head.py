import unittest,copy
import reading_map as rm,form_head,fold_head as im
class FormTitles(unittest.TestCase):
    def first(self,gap=12,x=190,other='동의서',multiple=False,additional=''):
        topic='청소년 장학금 지원사업'
        form='참여 신청서'
        ev=[dict(text=topic,bbox=[139,55,461,70]),dict(text=form,bbox=[x,70+gap,x+220,92+gap])]
        text='\n'.join([topic,additional,form])
        p=dict(page=1,text=text,page_geometry=dict(width=600,height=820,coordinate_system='original_pdf_points_top_left'),layout_evidence=ev)
        title=dict(text=other,spans=[dict(page=2)],multiple=multiple)
        a=dict(source='x',page=1,kind='text',text=text)
        return form_head.select(dict(x=p),['a'],dict(a=a),rm,title)
    def test_primary(self):
        self.assertEqual(self.first()['text'],'청소년 장학금 지원사업 참여 신청서')
    def test_separate(self):
        for kwargs in [dict(gap=70),dict(x=0),dict(other='지원 설명회'),dict(multiple=True),dict(additional='신청 유의사항')]:
            self.assertIsNone(self.first(**kwargs))
    def test_blank_year(self):
        def check(q,other):
            us={'k':dict(text=q,source='x',page=1,kind='text')}
            title=dict(multiple=True,spans=[dict(id='k',page=1,quote=q),dict(page=2,quote=other)])
            return form_head.empty_period(['k'],us,rm,title)
        a='간편\n     년 귀속 기타소득 신고 안내'
        self.assertEqual(check(a,'기타소득 신고 안내')['text'],'간편 기타소득 신고 안내')
        self.assertIsNone(check(a.replace('년','2021년'),'기타소득 신고 안내'))
        self.assertIsNone(check(a,'연금소득 신고 안내'))
class Illustrations(unittest.TestCase):
    def setUp(self):
        self.lines=[dict(text=t,box=[.64,.17+.085*i,.32,.076],confidence=1)for i,t in enumerate(['청년','생활서비스','신청하세요!'])]
        self.ref={'a':dict(page=1,text='청년생활서비스에 대한 안내')}
    def test_backing(self):
        got=im.pick(self.lines,self.lines,self.ref)
        self.assertEqual(got['text'],'청년생활서비스 신청하세요!')
        self.assertEqual(got['native_refs'],['a'])
        self.assertIsNone(im.pick(self.lines,self.lines,{'a':dict(page=1,text='청년 주거 안내')}))
        self.assertIsNone(im.pick(self.lines,self.lines,{'a':dict(page=2,text=self.ref['a']['text'])}))
    def test_conflict(self):
        for value in ['무료서비스','생활','새로운서비스','월 120만원','']:
            copy_=copy.deepcopy(self.lines);copy_[1]['text']=value
            self.assertIsNone(im.pick(self.lines,copy_,self.ref))
        self.assertIsNone(im.pick(self.lines,[],self.ref))
    def test_slide_break(self):
        ls=copy.deepcopy(self.lines)
        ls[1]['box'][0]=.15
        self.assertIsNone(im.pick(ls,ls,self.ref))
    def test_risk_not_headline(self):
        ls=copy.deepcopy(self.lines)
        ls[2]['text']='접수일이 지났어요'
        self.assertIsNone(im.pick(ls,ls,self.ref))
    def test_intact_heading(self):
        ref=dict(self.ref);ref['a']['page_geometry']=dict(width=900,height=640)
        self.assertFalse(im.worth_reading(dict(passages=ref,printed_title=dict(text='가정의 달 이용 안내'))))
    def test_left_page_literal(self):
        lines=[dict(text=t,box=[.1,.11+j*.045,.3,.035],confidence=1)for j,t in enumerate(['시민청소년회관','휴관 안내'])]
        p={'p':dict(page=1,text='시민청소년회관\n휴관 안내')}
        self.assertEqual(im.choose(lines,lines,p)['text'],'시민청소년회관 휴관 안내')
        self.assertIsNone(im.choose(lines,lines,{'q':dict(page=1,text='휴관 안내')}))
        self.assertIsNone(im.choose(lines,[],p))
    def test_native_qa(self):
        p={'x':dict(page=1,text='시민건강강좌 Q&A           인터넷 홈페이지'),'b':dict(page=1,text='시민건강강좌 참가 방법')}
        ls=[dict(text=s,box=[.70,y,.24,h],confidence=1)for s,y,h in [('시민건강강좌에 참여해요!',.11,.04),('시민건',.26,.11),('강강조',.38,.11)]]
        self.assertEqual(im.topic(ls,ls,p)['text'],'시민건강강좌')
        self.assertIsNone(im.topic(ls,ls,{'x':p['x']}))
        self.assertIsNone(im.topic(ls,ls[1:],p))
