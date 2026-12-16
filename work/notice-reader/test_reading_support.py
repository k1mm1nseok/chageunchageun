"""Policy and geometry invariants using only synthetic examples."""
import unittest
import reading_map as guide
import heading_scope as hs
import required_actions as ra
import everyday as simple
import action_phrases as ap
import term_matching
import cell_transcript as ct
from reading_sources import AddressBook
from general_reader import units_from
from source_matrix import physical_row_span,table_rows
from copy import deepcopy as clone

def u(src,n=1):
    return dict(source=f'p1.{n}',page=1,kind='text',text=src)
def band(text=None):
    main='대여를 신청하는 사람은 서명을 한 뒤 번호표를 받아야 합니다.\n본인이 직접 신청하는 경우에만 열쇠를 드립니다.'
    left=dict(text='신청 방법',bbox=[10,50,100,160])
    info=dict(text=main,bbox=[100,50,410,160])
    right=dict(text='요금\n없음',bbox=[410,50,500,160])
    geometry=dict(height=820,width=580)
    a,b=main.splitlines()
    return {'p1.1':dict(text=a,page=1,page_geometry=geometry),
            'p1.2':dict(text=text or '신청 방법   요금\n'+b+'    없음',page=1,page_geometry=geometry,layout_cells=[left,info,right])}

class Reconstruct(unittest.TestCase):
    def test_verified(self):
        p=band();x=clone(p);units=units_from(p)
        self.assertEqual(p,x)
        self.assertEqual(len(units),3)
        self.assertTrue(all(v.get('verified_band')for v in units.values()))
        self.assertIn('p1.1',list(units.values())[0].get('source_aliases',{}))
        self.assertNotIn('요금',units['p1.2:cell1']['text'])
    def test_guard(self):
        for attr,b in [('page',2),('ocr',True),('extraction_warnings',['경계']),('column',1)]:
            p=band();p['p1.1'][attr]=b
            self.assertFalse(ct.find(p)[0])
        x=band();x['p1.2']['layout_cells'][0]['bbox'][0]=-1
        self.assertFalse(ct.find(x)[0])
        x=band();x['p1.1']['text']+=' 단, 평일만 가능'
        self.assertFalse(ct.find(x)[0])
        x=band();x['p1.2']['text']=x['p1.2']['text'].replace('요금','금요')
        self.assertFalse(ct.find(x)[0])
    def test_incomplete_scope(self):
        t=dict(method='single_row_partial_label',columns=['그림','제한 구간','대체 장소'],rows=[['','서쪽 문\n~\n동쪽 문','큰 길\n맞은 편']],
               physical_text=['그림','제한 구간','대체 장소','','서쪽 문\n~\n동쪽 문','큰 길\n맞은 편'],
               cell_boxes=[[[1,3,2,7],[2,3,3,7],[3,3,4,7]]],header_boxes=[[1,1,2,3],[2,1,3,3],[3,1,4,3]])
        lines=['그림 제한구간 대체 장소','서쪽 문 큰 길','~','동쪽 문 맞은 편']
        self.assertEqual(physical_row_span(t,lines),(0,4))
        self.assertIn('글자 확인 불가',next(table_rows(t))[1]['text'])
        self.assertIsNone(physical_row_span(t,[*lines[:2],'X',*lines[3:]]))
    def test_composite(self):
        data={'a':u('알림'),'b':u('우회 운행\n20번 버스가 공사 때문에 오전에 돌아갑니다.',2)}
        self.assertEqual(hs.unique_transport(list(data),data),(2,'20번 버스'))
        proposed=[dict(i=2,q='우회 운행'),dict(i=2,q='공사')]
        result=hs.improve(guide.title_from(proposed,list(data),data),proposed,list(data),data,guide)
        self.assertIn('20번',result['text'])
        data['c']=u('21번 버스 노선도 변경해요.',3)
        self.assertFalse(hs.unique_transport(list(data),data))
        self.assertNotIn('20번',hs.improve(guide.title_from(proposed,list(data),data),proposed,list(data),data,guide)['text'])
    def test_no_inheritance_ocr(self):
        data={'a':dict(u('55번 버스가 우회 운행해요.'),ocr=True)}
        self.assertFalse(hs.unique_transport(list(data),data))

class Meaning(unittest.TestCase):
    def test_open_angle(self):
        self.assertFalse(ap.applicable('수수료','복지 혜\n                      수수료\n택 적용'))
        for x in ('미만','이상','이내','가드레일'):self.assertFalse(ap.applicable(x,x))
        rows=[dict(term='미제출',tone=dict(ap.scan('기한 내 서류 미제출 시 입장 불가')).get('미제출'),ids=[1,2,3])]
        hints=ap.addressed(rows,{1:'신청이 취소됩니다.',2:'기한 내 서류 미제출 시 입장 불가',3:'기한 내 서류 미제출 시 입장 불가'},[3])
        self.assertTrue(hints)
        self.assertEqual(hints[0]['ids'],[2])
    def test_homonyms(self):
        for term,yes,no in [('신고','주소 변경을 신고한다','신발을 신고 걷습니다'),('이수','학점 이수 조건','이수역 공사 우회'),('부상','우수상은 상금과 부상을 지급','사고로 부상을 입어 응급치료'),('경감','세액 경감 안내','경찰 경감 승진 안내'),('복권','파산 선고와 복권','기금 마련용 복권 판매'),('서면','서면으로 서류 제출','부산 서면역에서 제출'),('회수','물품 회수 안내','이용 회수 제한')]:
            self.assertTrue(term_matching.sense_allowed(term,yes),yes)
            self.assertFalse(term_matching.sense_allowed(term,no),no)
    def test_language(self):
        self.assertIn('듣지',simple.rewrite('선수과목을 수강하지 않았다면 직접 신청하세요.','대학교 수강 신청 선수과목을 수강하지 않았다면'))
        self.assertIn('마치지',simple.rewrite('선수과목을 이수하지 않았다면 직접 신청하세요.','대학 선수과목 이수 후 신청'))
        self.assertIn('등록금을 냈는지',simple.rewrite('등록금 납부 여부를 확인합니다.','등록금 납부 여부를 확인합니다.'))
        self.assertNotIn('돈을 돈을',simple.rewrite('돈을 환불받을 수 없어요.','환불 불가'))
        self.assertNotIn('한 해 치',simple.rewrite('연부연납할 때 확인하세요.','연부연납 중 확인'))
        self.assertNotIn('집을',simple.rewrite('임대차계약서를 내세요.','상가 임대차계약서 제출'))
        self.assertEqual('부상을 당한 경우 신청하세요.',simple.rewrite('부상을 당한 경우 신청하세요.','사고로 인한 부상'))
    def test_limits(self):
        self.assertIn(('day',5,17),ra.marks('5월 7일~17일'))
        self.assertNotIn(('day',5,2),ra.marks('5월 17일~2일'))
        self.assertIn(('action','enter',2,'점'),ra.marks('최대 2점까지 출품 가능'))
        self.assertIn(('action','award',2,'점'),ra.marks('수상은 최대 2점'))
    def test_no_fabrication(self):
        data={'a':u('모임은 공원에서 열립니다.'),'b':u('입장료는 3,000원입니다.',2)}
        keys,body=guide.sources(data);book=AddressBook(data,keys,body,[])
        valid,_=guide.inspect(dict(role='비용',t='입장료는 3,000원이에요.',support=[dict(i=2,q=data['b']['text'])]),keys,data)
        self.assertIsNotNone(valid)
        for number,title in [(2,'입장료는 4,000원이에요.'),(1,'입장료는 3,000원이에요.'),(3,'입장료는 3,000원이에요.')]:
            result=dict(lines=[],counts={})
            ra.add_verified(result,[dict(i=number,line=dict(role='비용',t=title,ids=[number]))],{'2':'비용'},keys,data,book,guide)
            self.assertEqual(result['lines'],[])
        ra.add_verified(result,[dict(i=2,line=dict(role='비용',t='입장료는 3,000원이에요.',ids=[2]))],{'2':'비용'},keys,data,book,guide)
        self.assertEqual(len(result['lines']),1)
