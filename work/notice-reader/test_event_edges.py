import unittest,copy
import event_edges as e,reading_map as rm

class Endpoints(unittest.TestCase):
    def test_submission_vs_completion(self):
        for event,t,request in [
            ('교체','장비를 교체받을 때까지','교체해 달라고'),
            ('재발급','카드를 다시 발급받아 신청할 때까지','다시 발급해 달라고'),
            ('발급','허가증을 발급받을 때까지','발급해 달라고'),
            ('연장','기간을 연장하기 전까지','연장해 달라고'),
            ('교환','물건을 교환한 후','바꿔 달라고'),
            ('환급','세금을 환급받을 때까지','돌려 달라고')]:
            suffix='신청시까지' if '때까지'in t else '신청한 후'if '후'in t else'신청 전까지'
            s=e.application(event+' '+suffix,t)
            self.assertIn(request,s)
            self.assertEqual(e.application(event+' '+suffix,s),s)
            self.assertIn('신청',s)
    def test_related_operations_are_not_interchangeable(self):
        t='카드를 다시 발급받을 때까지 유효해요.'
        for s in ['신청서 제출시까지','발급 신청 시까지','재발급 신청 후','재발급 신청일 또는 발급일','재발급 신청시까지, 연장 신청시까지','재발급 받을 때까지','갱신 신청 시까지','발급일 이후 재발급 신청시까지']:
            self.assertEqual(e.application(s,t),t,s)
    def test_reference_not_payment_year(self):
        t='2023년에 신고한 사업자는 소득을 확인하세요.'
        src='사업자가 2023년 중 사업소득이 발생한 경우 신고'
        self.assertIn('2023년에 생긴 소득에 대해 신고를 한',e.fiscal(src,t))
        for s in [src+' 2023년에 신고했을 때',src+' 2026년 신고',src.replace('사업소득','비용'),src.replace('신고','납부')]:
            self.assertEqual(t,e.fiscal(s,t))
    def test_periods(self):
        def period(s):return dict(text='2024년 4월 3일에서 4월 10일까지 입장해요.',spans=[dict(id='A',quote=s)])
        s='행사 기간 종료 후에는 입장할 수 없음'
        t='2024년 4월 10일 이후 입장할 수 없어요.'
        ends=e.end_dates([period('4.3.~4.10. 입장')])
        self.assertIn('10일이 지난 뒤',e.expired(s,t,ends,{'B'}))
        for src,msg,group,used in [(s,t,ends,{'A'}),(s,t,{},set()),(s+' 10일 이후',t,ends,set()),(s,t.replace('2024','2023'),ends,set()),
            (s,t.replace('입장','환불'),ends,set()),(s,t.replace('10일','11일'),ends,set()),(s,t,e.end_dates([period('4월 10일 입장')]),{'B'})]:
            self.assertEqual(e.expired(src,msg,group,used),msg)
    def test_no_collapse_without_second_record(self):
        s='새 증명서 발급 신청시까지 기존 증명서를 사용할 수 있습니다.'
        t=''.join(c*2 for c in s)
        a=dict(text=t,kind='layout_cell',page=1,source='p1.1')
        b=dict(text=s,kind='text',page=1,source='p1.2')
        c=dict(fact_ids=['cell'],unit_evidence=t)
        for one,expected in [(b,['copy']),(dict(b,page=2),None),(dict(b,text=s[:-1]),None)]:
            self.assertEqual(e.context_units(c,{'cell':a,'copy':one},['cell','copy'],{'cell':0,'copy':1}),expected)
    def test_join_only_same_page(self):
        left='증명서 발급 신청 시';right='까지 기존 확인서를 사용할 수 있습니다.'
        x=dict(text=left,kind='text',page=1,source='p1.1');y=dict(text=right,kind='text',page=1,source='p1.2')
        t='증명서를 발급받을 때까지 기존 확인서를 쓸 수 있어요.'
        c=dict(fact_ids=['b'],unit_evidence=right,state='generated',text=t)
        for page in (1,2):
            u={'a':x,'b':dict(y,page=page)}
            d=dict(items=[dict(clauses=[c.copy()])],passages={'p1.1':x,'p1.2':y})
            marks=e.apply(d,[],u,list(u),rm)
            r=d['items'][0]['clauses'][0]
            self.assertEqual(bool(marks),page==1)
            if page==1:
                self.assertTrue(r['sources']==['p1.1','p1.2'])
                self.assertEqual(r['fact_ids'],['b'])
                self.assertEqual(r['context_ids'],['a'])
            else:self.assertEqual(r,c)
