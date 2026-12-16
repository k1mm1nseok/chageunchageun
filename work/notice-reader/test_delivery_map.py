"""Offline public-service invariants. All examples are synthetic."""
import os, unittest, tempfile, json
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor
from test_fresh_rules import inspect as verify
from test_progressive import passages
import service, reading_map as rm, progressive as pg, ruled_tables as grid
import source_matrix as matrix, action_phrases as phrases, reading_contract as rc
import everyday, run_spend, term_matching as tm
from fact_checks import check_facts,normalize,thresholds

class Guard(unittest.TestCase):
    def test_natural_threshold(self):
        for t in ('18일 초과','18일을 초과','18일을 넘으면','18일을 넘는 경우'):
            self.assertEqual(thresholds(normalize(t)),{('18','일','초과')})
            self.assertFalse(verify('18일 초과 시 신고',t+'에 신고해요.'))
        for t in ('18일 이상','18일 이하','18일을 넘지 않으면','18일을 초과하지 않는 경우'):
            self.assertTrue(verify('18일 초과 시 신고',t+'에 신고해요.'))
    def test_durations(self):
        self.assertFalse(verify('등록 후 2개월 이내', '등록 후 2개월 안에 하세요.'))
        self.assertTrue(verify('등록 후 2개월 이내', '등록 후 2개월 이후에 하세요.'))
        self.assertFalse(verify('행사 기간 8일간','행사 기간은 8일이에요.'))
        self.assertTrue(verify('행사 기간 8일간','접수 마감일은 8일이에요.'))
        self.assertIn('개월',normalize('근무 기간이 3월 이상'))
        self.assertNotIn('개월',normalize('3월 이상 기온'))
    def test_clock(self):
        self.assertFalse(check_facts('오후 2시부터 7시까지','14~19시'))
        self.assertTrue(check_facts('오전 2시부터 7시까지','14~19시'))
        self.assertTrue(check_facts('오후 10시부터 3시까지','22시부터 15시까지'))
        self.assertTrue(check_facts('오후 2시부터 7시까지','14시~07시'))
    def test_matches(self):
        for t in ('입사(전)일까지','입사일 전날까지','입사일 하루 전까지'):
            self.assertTrue(rc.boundaries(t,'입사일 당일까지'))
            self.assertFalse(rc.boundaries(t,'입사 전날까지'))
            self.assertEqual(rc.restore_boundaries(t,'입사일까지 신청해요.'),'입사 전날까지 신청해요.')
        self.assertEqual(rc.restore_boundaries('발급일 전날까지','개강일까지'), '개강일까지')
        self.assertEqual(rc.restore_boundaries('발급 전날까지 또는 발급일까지','발급일까지'), '발급일까지')
        self.assertFalse(rc.relative('하루 전일 이용권'))
    def test_mandate(self):
        self.assertTrue(rc.boundaries('마감 전 제출 요망','반드시 내야 해요.'))
        self.assertFalse(rc.boundaries('마감 전 제출 요망','마감 전에 내 주세요.'))
        self.assertTrue(rc.boundaries('우편은 기한 내 도착분만 유효','우편으로 보내세요.'))
        self.assertTrue(rc.boundaries('우편은 소인 기준','우편물이 도착한 날이 기준이에요.'))
        self.assertTrue(rc.boundaries('추첨','선착순으로 뽑아요.'))
    def test_table_roles(self):
        row=dict(table_cells=dict(columns=['구간','미정차'],cells=['가 구간 12-345','나 구간 12-678']))
        self.assertTrue(rc.negative_columns([row],'12-345는 서지 않아요.'))
        self.assertFalse(rc.negative_columns([row],'12-678은 서지 않아요.'))
        self.assertTrue(rc.negative_columns([row],'12-678에 정차해요.'))
    def test_receipt(self):
        self.assertFalse(check_facts('한 사람당 2과목까지 들어요.','1인 2과목'))
        self.assertTrue(check_facts('3만 원이에요.','3명'))
        self.assertTrue(check_facts('3명 이상','3명 초과'))
    def test_nosilent_reversion(self):
        src=passages('신청 대상은 72세 이상입니다.')
        draft=dict(rows=[dict(ids=[1],h='신청 대상',t='신청 대상은 72세 이상이에요.')])
        for proof,passed in [([],False),([1,1],False),([1],True),([True],False)]:
            review=dict(ok=[],fix=[dict(i=1,t='신청 대상은 88세 이상이에요.')],unclear=[],faithful=proof)
            with tempfile.TemporaryDirectory() as tmp,patch.object(pg,'send',side_effect=[draft,review]),patch.object(pg,'hints',return_value=[]):
                result=service.connect_evidence(pg.generate(src,Path(tmp),{'references':[]}),src)
                self.assertEqual(result['delivery']['status']=='generated',passed)
                self.assertNotIn('88세',str(result['items']))

class Guide(unittest.TestCase):
    def setUp(self):
        self.u={'a':dict(source='s',page=2,kind='text',text='체험마당 참가 안내\n준비물은 신분증이에요.'),
                'b':dict(source='d',page=3,kind='text',text='준비 모임은 10월 12일 14:20입니다.')}
        self.k=list(self.u)
        self.t=[dict(i=1,q='체험마당  참가 안내')]
        self.a=dict(role='준비물',t='신분증을 챙겨 오세요.',support=[dict(i=1,q='준비물은 신분증이에요.')])
        self.b=dict(role='일정',t='준비 모임은 10월 12일 오후 2시 20분이에요.',support=[dict(i=2,q='*')])
    def test_raw_evidence(self):
        v,err=rm.inspect(self.b,self.k,self.u);self.assertFalse(err)
        self.assertEqual(v['spans'][0]['quote'],self.u['b']['text'])
        self.assertEqual(v['spans'][0]['page'],3)
        self.assertFalse(rm.title_from([dict(i=1,q='*')],self.k,self.u))
        for q in ['준비 모임 시간은 10월 12일','', '모임은 … 14:20',None]:
            self.assertTrue(rm.inspect(dict(self.b,support=[dict(i=2,q=q)]),self.k,self.u)[1])
        self.u['b']['source_quality']={'ocr':1}
        self.assertTrue(rm.inspect(self.b,self.k,self.u)[1])
    def test_anchor_checks(self):
        for t in ['시작은 10월 12일 오후 2시 21분이에요.','10월 11일이에요.','전화는 1588-1333이에요.','비용은 72,000원이에요.']:
            self.assertTrue(rm.inspect(dict(self.b,t=t),self.k,self.u)[1])
    def test_reopen(self):
        res=dict(passages={'s':{'page':2},'d':{'page':3}})
        voted=rm.resolve(dict(lines=[self.a,self.b],title=self.t),dict(ok=[1,2],fix=[],missing=[],doubt=[],title_ok=True),self.u,self.k)
        self.assertEqual(len(rm.attach(res,self.u,voted)),2)
        self.assertEqual(res['title'],'체험마당 참가 안내')
        self.u['b']['text']='다른 본문'
        saved=dict(passages=res['passages'])
        self.assertEqual(len(rm.attach(saved,self.u,voted)),1)
        self.assertEqual(saved['reading_guide']['lines'][0]['role'],'준비물')
    def test_meaning_over_edit(self):
        raw=dict(lines=[self.a,self.b],title=self.t)
        vote=dict(ok=[1],fix=[dict(n=2,line=dict(self.b,t='준비 모임은 2일이에요.'))],missing=[],doubt=[],title_ok=True)
        v=rm.resolve(raw,vote,self.u,self.k)
        self.assertEqual(len(v['lines']),1)
        v=rm.resolve(raw,dict(vote,faithful=[2]),self.u,self.k)
        self.assertEqual(len(v['lines']),2)
        self.assertEqual(v['lines'][-1]['text'],self.b['t'])
        self.assertEqual(len(rm.resolve(raw,dict(vote,doubt=[1,2],faithful=[2]),self.u,self.k)['lines']),0)
    def test_single_owner(self):
        u={'s':dict(kind='text',source='s',page=1,text='결정 사유\n(※ 처리 담당자 작성란)')}
        result=dict(lines=[],counts={})
        for _ in range(2):rm.field_lines(result,['s'],u)
        self.assertEqual([x['text'] for x in result['lines']],['결정 사유 칸은 처리 담당자가 작성해요.'])
        self.assertFalse(matrix.field_owner('주의사항\n예시 (작성란)'))
        self.assertTrue(matrix.writer_errors('안건 (※ 담당자 작성란)','담당자 칸에 적으세요.'))
    def test_splits(self):
        raw='허가결과      신청인       접수처\n(※ 관리부서        소속     전화번호\n 담당자 작성란)     확인'
        self.assertEqual(matrix.field_owner(raw)[:2],('허가결과','관리부서 담당자'))
    def test_headers(self):
        v=dict(columns=['전','전','후','후'],rows=[['일자','금액','일자','금액'],['월','가','화','나'],['수','다','목','라']],cell_boxes=[[]])
        self.assertEqual(matrix.paths(v),['전 / 일자','전 / 금액','후 / 일자','후 / 금액'])
        self.assertFalse(matrix.paths(dict(v,cell_boxes=[])))
        self.assertFalse(matrix.paths(dict(v,rows=[v['rows'][1]]*3)))
    def test_lines(self):
        h=[dict(orientation='h',top=y,x0=10,x1=210) for y in (11,35,64)]
        v=dict(orientation='v',x0=99,top=11,bottom=64)
        self.assertEqual(grid.rectangles(SimpleNamespace(edges=h+[v]),[]),[(10,11,210,64)])
        self.assertFalse(grid.rectangles(SimpleNamespace(edges=h[:2]+[v]),[]))
        self.assertFalse(grid.rectangles(SimpleNamespace(edges=h),[]))
        self.assertFalse(grid.rectangles(SimpleNamespace(edges=h+[dict(v,bottom=34)]),[]))

class Words(unittest.TestCase):
    def test_senses(self):
        for term,t in [('공부','도서관에서 열심히 공부를 해요.'),('공포','공포 영화 상영'),('배치하다','경비원을 배치하다'),('수수','수  수  료'),('가출','가출 신고'),('공모','투자자 대상 주식 공모'),('하기','하기 위하여')]:
            self.assertFalse(tm.sense_allowed(term,t))
        for term,t in [('공부','토지의 지목을 공부에 등록'),('공포','부칙 공포한 날부터 시행'),('공모','우수작 공모 참여 신청')]:
            self.assertTrue(tm.sense_allowed(term,t))
    def test_familiar(self):
        units={'a':dict(text='공고 신청은 오늘부터 6일 이내입니다.')}
        self.assertFalse(phrases.retrieve(units,list(units),[(['a'],'이내','안에'),(['a'],'공고','알림')]))
    def test_homonyms(self):
        for term,pos,neg in [('대관','시설 대관 신청','대관령 문화 행사'),('수기','수기로 신청서를 작성','체험 수기 공모전 신청서'),
            ('경유','버스 정류장 경유','버스 운행용 경유 구입 연료비'),('우회','교통 통제로 우회 운행','규제 우회 조치'),('이수','안전 교육 이수','이수역에서 수강 안내')]:
            self.assertIn(term,dict(phrases.scan(pos)))
            self.assertNotIn(term,dict(phrases.scan(neg)))
    def test_safe_verb(self):
        for t in ['「수기 작성 안내」를 읽으세요.','장학금은 6학점 이상 이수해야 해요.','수기 공모전은 수기로 작성하세요.','오전에는 수학여행이 있어요.','온라인 신청 버튼을 누르세요.']:
            self.assertEqual(everyday.rewrite(t,t),t)
        self.assertEqual(everyday.rewrite('개강 전 교육을 이수하세요.','교육 과정 이수'),'개강 전 교육을 마치세요.')
        self.assertIn('챙겨 가세요',everyday.rewrite('서류를 지참하세요.','방문할 때 서류 지참'))
    def test_nominal(self):
        self.assertIn('6개월 이상',everyday.rewrite('지원받은 기간이 6월 이상이어야 해요.','급여 기간이 6월 이상'))
        self.assertNotIn('개월',everyday.rewrite('6월이 지나면 신청하세요.','급여 변경 6월부터'))

class Meter(unittest.TestCase):
    def test_budget(self):
        req=dict(model='gpt-6-luna',input='test',store=False,max_output_tokens=3000)
        with tempfile.TemporaryDirectory() as t,patch.dict(os.environ,NOTICE_CAP_MICRO='250000'):
            def try_once(i):
                try:return run_spend.reserve(req,str(i),t)
                except run_spend.Denied:return
            with ThreadPoolExecutor(5) as ex:held=list(filter(bool,ex.map(try_once,range(9))))
            self.assertEqual(len(held),2)
            self.assertEqual(run_spend.report(t)[0]['unconfirmed'],2)
            run_spend.settle(held[0],dict(model='gpt-6-luna',usage=dict(input_tokens=100,output_tokens=100)))
            self.assertEqual(run_spend.report(t)[0]['unconfirmed'],1)
            self.assertTrue(try_once(11))
            with self.assertRaises(run_spend.Denied):run_spend.reserve(dict(req,model='other'),'x',t)
    def test_rates(self):
        cost,cap=run_spend.rate(dict(input_tokens=200,output_tokens=80,input_tokens_details=dict(
          cached_tokens=100,cache_write_tokens=60,cache_write_tokens_details=dict(ttl_30m_tokens=40))))
        self.assertAlmostEqual(cost,55)
        self.assertGreater(cap,cost)
