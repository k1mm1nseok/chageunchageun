import unittest
import decision_guard as dg,decision_scope as scope,source_context as sc
import member_limits as ml, fact_checks as fc, everyday

class Counts(unittest.TestCase):
    before=('모둠은 최소 4인에서 최대 7인까지 참가 가능. 성인 연령: 만 20세 이상(최소 2명 ~ 최대 3명).\n'
         '학생 연령: 2009~2015년생(최소 2명 ~ 최대 4명). 학생 또는 성인만 단독으로 참가할 수 없습니다.')
    text='모둠은 4~7명이고, 학생 2~4명과 성인 2~3명이 함께 참가해야 해요. 성인만 또는 학생만 따로 참가할 수는 없어요.'
    def test_exact(self):
        self.assertEqual(ml.joint(self.before,self.text),{'참가'})
        self.assertFalse(dg.polarity_errors(self.before,self.text))
        self.assertEqual(ml.reconcile(self.before,self.text,{('7','명')}),(set(),False))
    def test_wrong_member(self):
        bad=self.text.replace('성인 2~3','성인 2~4').replace('학생 2~4','학생 2~3')
        self.assertTrue(ml.reconcile(self.before,bad,set())[1])
        self.assertTrue(dg.polarity_errors(self.before,bad))
    def test_extra(self):
        missing={('7','명')}
        self.assertEqual(ml.reconcile(self.before,self.text+' 학생 7명을 뽑아요.',missing)[0],missing)
        self.assertEqual(ml.reconcile(self.before,self.text.replace('모둠은','동아리는'),missing)[0],missing)
        self.assertNotIn('팀',ml.read('팀 4인에서 7인용 참가 버스'))
    def test_decision(self):
        self.assertTrue(dg.polarity_errors(self.before,self.text.replace('학생만 따로','교사만 따로')))
        self.assertFalse(ml.joint(self.before,self.text.replace('함께 참가해야','함께 참가하면 안 돼')))
    def test_barrier(self):
        s='금지 또는 제한의 대상 푸른 고개 구간 푸른 고개. 집중호우 시 차량 통행 제한 및 우회로 지정'
        self.assertTrue(scope.restricted_heading(s,'푸른 고개는 통행이 제한돼요.'))
        for text in ['푸른 고개는 통행할 수 있어요.', '푸른 고개 통행 제한이 풀려요.', '다른 길 통행이 제한돼요.', '푸른 고개 출입이 제한돼요.', '푸른 고개 통행이 전면 제한돼요.']:
            self.assertFalse(scope.restricted_heading(s,text))
        self.assertFalse(scope.restricted_heading(s+' 예외 있음','푸른 고개는 통행이 제한돼요.'))
        self.assertFalse(scope.restricted_heading(s.replace('차량 통행 제한','주차 금지'),'푸른 고개는 통행이 제한돼요.'))
    def test_diagram(self):
        a={'u':dict(text='첨부서류: 대피소 안내도',page=1,kind='text'),
           'v':dict(text='우회 경로도',page=2,kind='text'),
           'w':dict(text='제2 교차로',page=2,kind='text')}
        sc.map_labels(a)
        self.assertNotIn('diagram_context',a['u'])
        for k in 'vw':self.assertTrue(a[k]['diagram_context'])
        self.assertIsNone(sc.map_reference(dict(a['u'],ocr=True)))
        self.assertIsNone(sc.map_reference(dict(a['u'],text='시청 안내도')))
    def test_wording(self):
        self.assertIn('물에 잠기는 곳',everyday.rewrite('공원은 상습 침수 구역이에요.','상습 침수 지역'))
        self.assertEqual(everyday.rewrite('기관에서 집중호우 시기를 조사해요.','호우 예보'),'기관에서 집중호우 시기를 조사해요.')
