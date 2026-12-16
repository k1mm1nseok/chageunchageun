import unittest
import printed_zones as p
from line_labels import consistent

class Page:
    def __init__(self):
        self.width=340;self.height=570;self.rects=[];self.rotation=0
    def square(self,l,t,r,b,tone=.8):
        self.rects.append(dict(fill=True,non_stroking_color=tone,x0=l,top=t,x1=r,bottom=b))

class FormInk(unittest.TestCase):
    def setUp(self):
        self.page=Page();self.terms=[dict(x0=57,x1=77,top=11,bottom=21,text='란은')]
        self.mark=dict(text='1. 란은 접수기관에서 적는 사항이므로 민원인은 적지 않습니다.',bbox=[5,11,313,21])
    def test_only_a_printed_sample_is_a_key(self):
        for tone in [0,1,(1,1,1),(.01,.5,.7),None,(.2,.4,.3,1)]:
            self.page.square(20,11,53,21,tone)
        self.assertFalse(p.observe(self.page,self.terms,[self.mark]))
        self.page.square(20,11,53,21,.6)
        zones=p.observe(self.page,self.terms,[self.mark])
        self.assertEqual(zones[0]['actor'],'접수기관')
        self.assertEqual(zones[0]['applicant'],'민원인')
        self.assertIn('회색으로 칠한 칸',p.rewrite([dict(text=self.mark['text'],form_zones=zones)],'칸을 비우세요.'))
        self.assertFalse(p.observe(self.page,self.terms,[dict(self.mark,text='1. 란을 작성하십시오.')]))
        self.assertFalse(p.observe(self.page,[*self.terms,dict(text='작성',x0=21,x1=44,top=11,bottom=21)],[self.mark]))
        self.assertFalse(p.observe(self.page,[],[self.mark]))
    def test_blank_box_after_official_is_not_an_assignment(self):
        self.page.square(10,300,325,316)
        self.page.square(10,387,325,404)
        a=dict(text='공용란 (For Official Use Only)',bbox=[50,302,220,315])
        b=dict(text='사용료 감면 [ ] 사유',bbox=[15,389,220,402])
        zones=p.observe(self.page,[],[a,b])
        self.assertEqual([x['kind']for x in zones],['official_label','fee_box_unknown'])
        s=[dict(text=b['text'],form_zones=zones[1:])]
        t='사용료 감면 칸에 표시하고 사유를 적으세요.'
        self.assertTrue(p.issues(s,t))
        self.assertEqual(p.rewrite(s,t),'사용료 감면 여부와 그 이유를 적는 칸이 있어요.')
        self.assertFalse(p.issues(s,p.rewrite(s,t)))
        self.assertEqual(p.rewrite(s,'사용료 감면 칸에 표시하고 사유를 2일 안에 적으세요.'),'사용료 감면 칸에 표시하고 사유를 2일 안에 적으세요.')
        self.assertFalse(p.observe(self.page,[],[b]))
        self.assertEqual(len(p.observe(self.page,[],[a,dict(b,text=b['text']+' 신청인이 표시하세요')])),1)
    def test_shaded_field_without_a_rule_is_only_a_field(self):
        for a,b in [(10,130),(130,243)]:self.page.square(a,20,b,36)
        fields=p.observe(self.page,[],[dict(text='접수번호',bbox=[13,22,81,34]),dict(text='접수 일자',bbox=[144,22,209,34])])
        self.assertEqual(len(fields),2)
        t='신청일을 적고 도장을 찍으세요.'
        self.assertEqual(p.rewrite([dict(form_zones=fields)],t),t)
        self.assertEqual(consistent(dict(text=t,role='제출 기한')),'작성할 칸')
        for z in ['마감은 내일입니다.','접수는 당일만 돼요.','작성일부터 7일 안에 내세요.']:
            self.assertEqual(consistent(dict(text=t+z,role='제출 기한')),'제출 기한')
