import unittest
import heading_band as h,reading_map as rm
class Band(unittest.TestCase):
    def solve(self,lines,prev='',alt=None,flag='',text=''):
        keys=['a']
        ev=[dict(text=name,bbox=[x,y,x2,y+size])for name,y,x,x2,size in lines]
        pg=dict(width=600,height=860,coordinate_system='original_pdf_points_top_left')
        s=text or '\n'.join(l['text'] for l in ev)
        p=dict(page=1,text=s,page_geometry=pg,layout_evidence=ev)
        a=dict(source='x',page=1,kind='text',text=s,layout_evidence=ev)
        if flag:a[flag]=True
        us={'a':a};ps={'x':p}
        if alt:
            b=dict(text=alt,bbox=[196,52,404,62])
            ps['y']=dict(p,text=alt,layout_evidence=[b])
            us['b']=dict(a,text=alt,source='y',layout_evidence=[b]);keys.insert(0,'b')
        result=dict(title=prev,passages=ps)
        if prev:result['printed_title']=dict(text=prev,spans=[dict(id=keys[0],page=1)])
        choice=h.choose(result,keys,us,rm)
        return choice and choice['text']
    def test_under_heading(self):
        lines=[('지역 상점',70,170,430,22),('구매 지원',103,150,450,22)]
        self.assertEqual(self.solve(lines,'지역 소식 ⑦','[지역 소식 ⑦]'),'지역 상점 구매 지원')
        self.assertIsNone(self.solve(lines,'지원 사업','[지원 사업]'))
        self.assertIsNone(self.solve(lines,'지역 소식 ⑦','[지역 소식 ⑦]','unresolved_columns'))
    def test_form(self):
        m=[('[별지 제2호 서식]',50,46,162,10),('시 설 변 경 신 청 서',70,58,214,14)]
        self.assertEqual(self.solve(m),'시설변경신청서')
        self.assertIsNone(self.solve(m[:1]+[('제 출 방 법',70,58,214,14)]))
    def test_completion_and_noise(self):
        m=[('문화 교실 참여자',91,116,484,15),('선발 공고',111,152,448,15)]
        self.assertEqual(self.solve(m,'문화 교실 참여자'),'문화 교실 참여자 선발 공고')
        self.assertIsNone(self.solve(m[:1]+[('신청 기간 안내',121,90,180,11)],'문화 교실 참여자'))
        m=[('시민 교통 이용 안내',80,191,409,24),('어린이 이용 안내',135,53,183,12)]
        self.assertEqual(self.solve(m,'시민 교통 이용 안내 어린이 이용 안내'),'시민 교통 이용 안내')
        self.assertIsNone(self.solve(m[:1]+[('어린이 이용 안내',109,213,392,24)],'시민 교통 이용 안내 어린이 이용 안내'))
    def test_side_date(self):
        m=[('2020.05',694,420,560,30),('온가족',702,25,211,31),('여행 신청 안내',744,25,328,30)]
        self.assertEqual(self.solve(m,text='온가족 2020.05\n여행 신청 안내'),'온가족 여행 신청 안내')
        self.assertIsNone(self.solve(m,text='온가족 여행 신청 안내 2020.05'))
