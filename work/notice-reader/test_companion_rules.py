import re,unittest
import companion_rules as cr
import binding_facts as bf
import reading_map as rm
import progressive as pg
class Qualified(unittest.TestCase):
    def setUp(self):
        p='공사구역은 최대 40%까지 이용료를 지원합니다.'
        q='4월 큰 눈피해로 인해 공사구역으로 지정된 지역에서 이용료가 7%p 추가됩니다. 공사구역으로 지정된 농촌지역은 최대 40% 혜택을 받습니다.'
        r='이용료 공사구역은 기본 비율에 7%p를 더합니다.'
        self.u={k:dict(text=v,source='p'+str(j),page=1 if j==1 else 2,kind='text')for j,(k,v)in enumerate(zip('ABC',[p,q,r]),1)}
        self.p={v['source']:dict(text=v['text'],page=v['page']) for v in self.u.values()}
    def test_same_effect_with_unique_number(self):
        cr.link(self.u,self.p)
        self.assertIn('effect_source',self.u['A'])
        self.assertIn('effect_source',self.u['C'])
        z=cr.constrain(self.u['A'],'공사구역은 최대 40%를 지원해요.')
        self.assertIn('농촌지역',z)
        self.assertIn('4월',z)
        self.assertEqual(cr.constrain(self.u['A'],z),z)
        self.assertIn('4월',cr.constrain(self.u['C'],'공사구역은 7%포인트가 더해져요.'))
    def test_wrong_numbers_or_scope(self):
        for k,v in [('text','공사구역은 최대 35%까지 이용료를 지원합니다.'),('text','공사구역은 최대 40%까지 수수료를 지원합니다.'),('page',6),('article','다른 사업'),('source_quality','low')]:
            a=dict(self.u['A']);a[k]=v
            cr.link(dict(A=a,B=self.u['B']),self.p)
            self.assertNotIn('effect_source',a)
    def test_no_ambiguous_anchor(self):
        self.u['D']=dict(self.u['B'],text=self.u['B']['text'].replace('4월','3월'))
        cr.link(self.u,self.p)
        self.assertNotIn('effect_source',self.u['A'])
    def test_payment_scopes(self):
        a=dict(text='정기 점검일에 자유연습은 이용 불가',source='ref',kind='text',page=1)
        b=dict(a,text='※ 정기 점검일 자유연습을 원하면 별도 이용료 결제 후 이용')
        bf.link_exceptions({'f':a,'s':b})
        self.assertEqual(a['paid_proviso']['activity'],'자유연습')
        s='정기 점검일에는 자유연습을 이용할 수 없어요.'
        change=cr.paired_payment(s,a,b)
        self.assertIn('요금을 따로',change)
        self.assertEqual(cr.paired_payment(change,a,b),change)
        for token in ['다른 요일','대회일','다음 달']:
            self.assertEqual(cr.paired_payment(s,a,dict(b,text=b['text'].replace('정기 점검일',token))),s)
        self.assertEqual(cr.paired_payment(s,a,dict(b,source='other')),s)
if __name__=='__main__':unittest.main()
