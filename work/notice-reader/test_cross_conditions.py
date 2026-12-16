import unittest
import measure_proof as measure,document_waivers as dw,reading_map as rm
def forms(extra='이 서류 제출 시 보험증명서 제출 생략 가능',same=True):
    def part(n,kind,name,note='기준일',code='0'):
        c=dict(columns=['구분','제출 서류','비고'],cells=[kind,name,note])
        t='\n'.join(a+': '+v for a,v in zip(c['columns'],c['cells']))
        return 'p2.3:t'+code+'r'+str(n),dict(page=2,source='p2.3',text=t,table_cells=c,kind='table_row')
    return dict([part(0,'공통','① 보험증명서'),part(1,'공통','② 이용 신청서'),
                 part(2,'해당자','③ 가입 확인서',extra,'0'if same else '1')])
def row(u,ids,t):
    return dict(role='준비물',text=t,spans=[dict(id=k,quote=u[k]['text'],page=2,ref='p2.3')for i,k in enumerate(u)if i in ids])
class Across(unittest.TestCase):
    def test_do_not_turn_upper_limit_into_single_cohort(self):
        for a,i,y in [('이상','72','1955'),('이하','14','2013'),('미만','39','1988')]:
            src=i+'세('+y+'년생) '+a+' 주민'
            msg=i+'세 '+a+'인 '+y+'년생 주민을 모집해요.'
            self.assertTrue(measure.closed_issues(src,msg))
            clean=measure.age_note(src,msg)
            self.assertIn(src[:-3],clean)
            self.assertFalse(measure.closed_issues(src,clean))
            self.assertEqual(measure.age_note(src,clean),clean)
    def test_keep_birthday_and_explicit_after(self):
        a='21세(2009년 생일이 지나지 않은 자) 이하'
        b='21세 이하인 2009년생 중 생일이 지나지 않은 사람이에요.'
        self.assertEqual(measure.age_note(a,b),b)
        self.assertEqual(measure.age_note('21세(2009년생) 이하',b),b)
        s='55세(1977년생) 이상 주민'
        self.assertTrue(measure.wrong_age_scope(s,'1977년생 이후 주민'))
        self.assertFalse(measure.wrong_age_scope(s,'1977년생 이전 주민'))
    def test_forward_reference(self):
        u=forms()
        rel=list(dw.extract(u))
        self.assertEqual(rel,[('p2.3:t0r2','가입 확인서',[('p2.3:t0r0','보험증명서')])])
        data={};dw.prompt(data,u,{k:[i+2]for i,k in enumerate(u)},set(u))
        self.assertEqual(data['공통서류의예외']['근거'],[{'대신내는서류':[4],'내지않는서류':[[2]]}])
        lines=[row(u,[0,1],'모든 신청자는 보험증명서와 이용 신청서를 준비해야 해요.')]
        dw.reconcile(lines,u,list(u),rm)
        self.assertIn('가입 확인서를 내면 보험증명서는 내지 않아도 돼요.',lines[0]['text'])
        self.assertEqual([s['id']for s in lines[0]['spans']],list(u))
        self.assertNotIn('모든 신청자',lines[0]['text'])
    def test_no_copy_of_an_existing_waiver(self):
        u=forms()
        msgs=[row(u,[0,1],'모든 신청자는 보험증명서와 이용 신청서를 준비해야 해요.'),row(u,[2],'가입 확인서를 내면 보험증명서는 내지 않아도 돼요.')]
        dw.reconcile(msgs,u,list(u),rm)
        self.assertNotIn('모든 신청자',msgs[0]['text'])
        self.assertIn('경우에 따라',msgs[0]['text'])
        self.assertEqual(sum('가입 확인서' in z['text']for z in msgs),1)
    def test_do_not_assume_waiver(self):
        for src in ('서류를 제출하세요.','추가 서류 제출 시 보험증명서 제출 면제',
                    '이 서류 제출 시 보험증명서 또는 이용 신청서 제출 면제',
                    '이 서류 제출 시 보험증명서 제출 면제. 단, 초등학생에 한함',
                    '이 서류 제출 시 은행 증명서 제출 면제'):
            self.assertFalse(list(dw.extract(forms(src))),src)
        self.assertFalse(list(dw.extract(forms(same=False))))
        u=forms();u['p2.3:t0r2']['source_quality']=['OCR']
        self.assertFalse(list(dw.extract(u)))

class Detail(unittest.TestCase):
    def setUp(self):
        self.data=forms()
        self.r=dict(ids=[next(iter(self.data))],heading='모든 이용자가 내는 서류',context=[],
            body='모든 이용자는 한 달 이내에 받은 보험증명서를 내야 해요. 원본을 준비하세요.')
    def test_same_source_exception_does_not_change_ownership(self):
        other=dict(self.r,ids=[list(self.data)[1]],body='모든 이용자는 이용 신청서를 내세요.')
        self.assertEqual(len(dw.detail([self.r,other],self.data)),1)
        self.assertEqual(self.r['ids'],[next(iter(self.data))])
        self.assertEqual(self.r['context'],[list(self.data)[2]])
        self.assertTrue(self.r['body'].endswith('다만 가입 확인서를 내면 이 서류는 내지 않아도 돼요. 원본을 준비하세요.'))
        self.assertIn('한 달',self.r['body'])
        self.assertNotIn('모든',self.r['heading']+self.r['body'])
        self.assertEqual(other['heading'],self.r['heading'])
        self.assertIn('모든',other['body'])
        self.assertFalse(dw.detail([self.r],self.data))
    def test_no_general_waiver(self):
        for kw in [dict(details=['모두 내요']),dict(scope='시민 법인'),dict(body='가입 확인서를 준비하세요.'),
                dict(body='직원은 보험증명서를 내지 않아도 돼요.'),dict(body='대리인은 보험증명서를 내야 해요.')]:
            self.assertFalse(dw.detail([dict(self.r,**kw)],self.data))
        self.assertFalse(dw.detail([self.r],forms(same=False)))

class AgeRestatement(unittest.TestCase):
    def test_same_year_on_two_lines(self):
        s='2027년 기준\n52세(1975년생) 이상인 분을 지원합니다.\n52세(1975년생) 이상, 시내 거주자.'
        bad='52세 이상인 분이 신청할 수 있어요. 2027년 기준으로 원문은 52세 이상을 1975년생 이상으로 표시해요. 주소도 확인해요.'
        self.assertTrue(measure.closed_issues(s,bad))
        fixed=measure.direct(s,bad)
        self.assertEqual(fixed,'52세(1975년생) 이상인 분이 신청할 수 있어요. 2027년 기준이에요. 주소도 확인해요.')
        self.assertFalse(measure.closed_issues(s,fixed))
        self.assertEqual(fixed,measure.age_note(s,fixed))
        self.assertEqual(measure.age_note(s.replace('2027','2026'),bad),bad)
    def test_no_single_cohort_and_no_direction_given_to_year(self):
        src='대상 14세(2014년생) 이하 자녀'
        phrase='14세 이하 자녀를 키워요. 문서에는 2014년생 이하로 적혀 있어요.'
        self.assertEqual(measure.direct(src,phrase),'14세(2014년생) 이하 자녀를 키워요.')
        self.assertEqual(measure.age_note(src,'14세 이하(2014년생 이하) 어린이'),'14세(2014년생) 이하 어린이')
        self.assertTrue(measure.closed_issues(src,'2014년생 이상'))
        self.assertEqual(measure.age_note(src+' 14세(2013년생) 이상',phrase),phrase)
        self.assertEqual(measure.age_note(src,phrase+' 2014년생에게 추가 지원.'),phrase+' 2014년생에게 추가 지원.')
        for body in ('지원하지 않아요.', '표시하고 별도로 지원해요.'):
            phrase='14세 이하. 원문에는 2014년생 이하로 '+body
            self.assertEqual(measure.age_note(src,phrase),phrase)
