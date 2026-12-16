from unittest import TestCase
import reading_map as rm
import headline_shape as h
from line_labels import consistent
def group(rows):
    keys=[];units={}
    for i,lines in enumerate(rows):
        v='p1.'+str(i+1);key=v+':u1'
        units[key]=dict(text='\n'.join(row[0] for row in lines),source=v,page=1,kind='text',
               layout_evidence=[dict(text=x[0],bbox=x[1:])for x in lines])
        keys.append(key)
    return keys,units
class Cover(TestCase):
    def setUp(self):
        self.keys,self.u=group([[('2028',110,10,202,34)],[('농어촌 주민',20,40,290,78),('이동 지원사업',32,90,300,128)]])
        self.k=self.keys[1]
        self.before=rm.title_from([dict(i=2,q=self.u[self.k]['text'])],self.keys,self.u)
    def test_preserve_physical_year(self):
        p=h.restore(self.before,self.keys,self.u,rm)
        self.assertEqual(p['text'],'2028 농어촌 주민 이동 지원사업')
        self.assertEqual(len(p['spans']),2)
        for s in p['spans']:self.assertIn(s['quote'],self.u[s['id']]['text'])
    def test_no_borrowing(self):
        x=self.u[self.keys[0]]
        for key in ['ocr','column','source_quality','unresolved_columns']:
            x[key]=True
            self.assertFalse(h.restore(self.before,self.keys,self.u,rm));x.pop(key)
        x['layout_evidence'][0]['bbox']=[360,20,432,52]
        self.assertFalse(h.restore(self.before,self.keys,self.u,rm))
    def test_press_release(self):
        keys,u=group([[('보도자료',30,40,87,50),('배포',30,54,80,64)],
            [('국민을 위해 새로운',40,100,240,120),('이용 제도를 시행합니다.',30,125,250,145)],
            [('이 안내에서 이름을 적어요.',25,180,100,190)]])
        t=rm.title_from([dict(i=2,q='새로운 이용 제도')],keys,u)
        p=h.restore(t,keys,u,rm)
        self.assertEqual(p['text'],'국민을 위해 새로운 이용 제도를 시행합니다.')
        u[keys[1]]['layout_evidence'][0]['bbox']=[300,20,390,45]
        self.assertFalse(h.restore(t,keys,u,rm))
    def test_prominent(self):
        k,u=group([[('소개',5,4,120,14)],[('어린이 관람 안내문',40,35,340,57),('참여 방법이에요.',22,64,130,74)]])
        self.assertEqual(h.restore(None,k,u,rm)['text'],'어린이 관람 안내문')
        u[k[1]]['layout_evidence'][0]['text']='없는 제목'
        self.assertFalse(h.restore(None,k,u,rm))
    def test_labels(self):
        for role,s,t in [('신청 기간','이용자에 따라 신청 자격이 달라요. 3개월 이상 이용해야 해요.','조건'),
          ('신청 기간','결과 통보일부터 1개월 이내에 신청하세요.','신청 기간'),
          ('제출 기한','보험료를 다음 주까지 내야 해요.','돈을 낼 때'),
          ('제출 기한','보험료를 낸 영수증을 3월 안에 제출하세요.','제출 기한'),
          ('문의','온라인으로도 신청할 수 있어요.','신청 방법'),('문의','온라인 신청은 연락 후 문의하세요.','문의')]:
            self.assertEqual(consistent(dict(role=role,text=s)),t)

class NativeFront(TestCase):
    def part(self,at,col,page=1):
        k=self.k[at];u=self.u[k];u.update(column=col,page=page)
        for v in u['layout_evidence']:v['panel_number']=col
    def cover(self,lines,prior=None):
        self.k,self.u=group([[x]for x in lines]+[[('본문',12,i,100,i+10)] for i in range(127,220,15)])
        self.before=rm.title_from([dict(i=prior[0]+1,q=prior[1])],self.k,self.u) if prior else None
    def draft(self):
        v=h.front(self.before,self.k,self.u,rm)
        if not v:return
        for s in v['spans']:
            a,b=s['offset'];self.assertEqual(s['quote'],self.u[s['id']]['text'][a:b]);self.assertEqual(s['page'],1)
        return v['text']
    def test_subtitle(self):
        self.cover([('청년 공방 이용 수칙',65,30,195,50),('- 현수막 배포 협조 -',30,55,230,71)],(0,'청년 공방 이용 수칙'))
        self.assertEqual(self.draft(),'청년 공방 이용 수칙 현수막 배포 협조')
        self.part(1,2);self.assertFalse(self.draft())
    def test_quotation(self):
        self.cover([('「마을 공유 주방」 참여자 모집 공고',50,32,300,52)],(0,'마을 공유 주방'))
        self.assertEqual(self.draft(),'마을 공유 주방 참여자 모집 공고')
        self.u[self.k[0]]['unresolved_columns']=True;self.assertFalse(self.draft())
    def test_owner(self):
        self.cover([('서부 교육회관 공고 제2027-11호',25,3,300,15),('서부 교육회관',67,24,267,42),('운영일 조정 공고',70,48,265,66)])
        for i in range(3):self.part(i,1)
        self.assertEqual(self.draft(),'서부 교육회관 운영일 조정 공고')
        self.part(2,2);self.assertFalse(self.draft())
    def test_period(self):
        self.cover([('동부문화원 이용안내',21,30,200,44),('2028년 3월 동부문화원 강좌 안내',363,63,753,84)],(0,'동부문화원 이용안내'))
        self.part(0,1);self.part(1,2)
        self.assertEqual(self.draft(),'2028년 3월 동부문화원 강좌 안내')
        self.u[self.k[1]]['layout_evidence'][0]['panel_number']=1;self.assertFalse(self.draft())
        self.part(1,1);self.assertFalse(self.draft())
    def test_repeated(self):
        self.cover([('참여자용 안내자료',450,10,601,26),('지역문화이용권 Q&A',30,10,185,29),
            ('지역문화이용권을 소개합니다.',451,61,670,73),('지역문화이용권이란?',59,46,264,66)])
        self.part(0,3);self.part(1,1);self.part(2,3);self.part(3,1,2)
        self.assertEqual(self.draft(),'지역문화이용권 참여자용 안내자료')
        self.u[self.k[3]]['source_quality']=True;self.assertFalse(self.draft())
