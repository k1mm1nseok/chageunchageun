from unittest import TestCase
from question_owner import bind,advice,attach
import reading_map as rm

def make(*text):
    return {str(i):dict(source='p1.'+str(i),page=1,text=t,kind='text')for i,t in enumerate(text,1)}
class Context(TestCase):
    def setUp(self):
        self.u=make('Q. 재학 중에 주소를 옮겼는데 어디에서 증명을 발급받나요?',
              'A. 옮긴 뒤에는 새 주소의 행정기관에 신청해요.',
              'Q. 수수료는 얼마인가요?', 'A. 3천원입니다.')
    def test_disjoint(self):
        bind(self.u)
        self.assertEqual(self.u['2']['question_origin'],dict(ids=['1'],case=True))
        self.assertEqual(self.u['4']['question_origin'],dict(ids=['3'],case=False))
        refs={};advice(refs,self.u,{k:[int(k)]for k in self.u},{'1'})
        self.assertEqual(refs['상황별답변']['짝'],[dict(상황=[1],답=[2],전제가있음=True)])
    def test_no_number_inheritance(self):
        self.u['1']['text']='Q. 지난달에는 3천원이었는데 올해는 어디에서 내나요?'
        bind(self.u)
        line=dict(role='내용',t='3천원이에요.',support=[dict(i=2,q=self.u['2']['text'])])
        self.assertTrue(rm.inspect(line,list(self.u),self.u)[1])
        rows=[dict(spans=[dict(id='2')])]
        attach(rows,self.u,list(self.u),rm)
        self.assertEqual(rows[0]['spans'],[dict(id='2')])
        self.assertEqual(rows[0]['situation_context'][0]['quote'],self.u['1']['text'])
    def test_midcell(self):
        z=make('신청하다가 등록이 되지 않습니다.','질문1 어떻게 해야 하나요?',
               '먼저 회원 등록을 하세요.','답변1 이어서 확인을 누르세요.')
        z['1']['source']=z['2']['source'];z['3']['source']=z['4']['source']
        for k in '24':z[k]['layout_boxes']=[[100,50,110,100]]
        bind(z)
        self.assertEqual(z['3']['question_origin']['ids'],['1','2'])
        self.assertEqual(z['4']['question_origin']['ids'],['1','2'])
    def test_grid_and_wrong_numbers(self):
        for extra in [dict(page=2),dict(column=2),dict(kind='table_row'),dict(source_quality='weak'),dict(unresolved_columns=True)]:
            z=make('질문2 어떤 때 신청하나요?','답변2 다음 날에 신청해요.')
            z['2'].update(extra)
            bind(z)
            self.assertNotIn('question_origin',z['2'])
        z=make('질문2 어떤 때 신청하나요?','답변3 다음 날에 신청해요.')
        bind(z)
        self.assertNotIn('answer_for',z['1'])
    def test_unknown_context_stays_separate(self):
        self.u['2']['text']='A. 신청할 수 있어요.\nQ. 다음은 어떻게 하나요?'
        bind(self.u)
        self.assertNotIn('question_origin', self.u['2'])
    def test_reread(self):
        bind(self.u)
        self.u['1']['text']='여기는 문답이 아닙니다.'
        bind(self.u)
        self.assertNotIn('question_origin', self.u['2'])
