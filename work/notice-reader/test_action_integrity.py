import unittest
from types import SimpleNamespace
import action_integrity as ai

def table(name,dates,price,source='p1'):
    return dict(source=source,table_cells=dict(columns=['구분','접수 기간','비용'],cells=[name,dates,price]))
class Integrity(unittest.TestCase):
    def setUp(self):
        self.a=table('1차 접수','4월 2일부터 5일까지','1만 원')
        self.b=table('2차 접수','5월 8일부터 10일까지','12,000원')
        self.records=[(self.a,'1차 접수 4월 2일부터 5일까지 1만 원'),(self.b,'2차 접수 5월 8일부터 10일까지 12,000원')]
    def test_shifted_date(self):
        self.assertTrue(ai.issues('1차 접수는 5월 10일에 끝나요.',self.records))
    def test_shifted_price(self):
        self.assertTrue(ai.issues('2차 접수는 10,000원이에요.',self.records))
    def test_right_date_and_amount(self):
        self.assertFalse(ai.issues('1차 접수는 4월 5일까지 10,000원이에요. 2차 접수는 5월 10일까지 12,000원이에요.',self.records))
    def test_unrelated_rows(self):
        self.b['source']='p2'
        self.assertFalse(ai.issues('1차 접수는 5월 8일에 해요.',self.records))
    def test_fraction(self):
        self.assertFalse(ai.dates('적용률 1.2%와 3.5만 원'))
    def test_blank_fields(self):
        self.assertTrue(ai.issues('신청인이 동의했어요.',[({},'□ 동의 □ 거부')]))
        self.assertFalse(ai.issues('신청인이 동의했다면 서명해요.',[({},'□ 동의 □ 거부')]))
        self.assertFalse(ai.issues('방문을 선택했어요.',[({},'☑ 방문 □ 전화 □ 인터넷')]))
    def test_recheck_same_topic_other_actor(self):
        b=SimpleNamespace(raw={1:{'i':1},2:{'i':2}},labels={1:'방문은 4월 2일까지 신분증 제출 필수',2:'우편은 신분증 제출 필수'})
        a=ai.review_points([dict(line=dict(ids=[1],t='방문할 수 있어요.'),n=1),dict(line=dict(ids=[2],t='우편은 신분증을 보내세요.'),n=2)],b,['a','b'],{'a':{},'b':{}})
        self.assertEqual(a,[dict(n=1,점검=[],원문단서=['신분증'],기한금액재확인=[1])])
    def test_bad_ids(self):
        self.assertEqual(ai.review_points([dict(line=dict(ids=[99],t='신청하세요.'),n=2)],SimpleNamespace(raw={}),[],{}),[])
    def test_keep_proof_and_note(self):
        row={'text':'1차 접수는 12,000원이에요.','spans':[dict(id=k,quote=t)for k,(_,t)in zip('ab',self.records)],'source_note':'단위는 원이에요.'}
        result={}
        for _ in range(2):
            self.assertTrue(ai.crosscheck(result,[row],dict(a=self.a,b=self.b)))
        self.assertEqual(result['state'],'needs_review')
        self.assertEqual(len(row['spans']),2)
        self.assertTrue(row['source_note'].startswith('단위는'))
        self.assertEqual(row['source_note'].count('다른 줄'),1)
    def test_repeat_protection(self):
        t='기간이 끝난 뒤의 비용은 본인이 부담해요.'
        self.assertTrue(ai.repeated_tail(t,[dict(text=t)]))
        self.assertFalse(ai.repeated_tail(t,[dict(text='대리인만 '+t)]))
        self.assertFalse(ai.repeated_tail(t,[dict(text='기간이 끝난 뒤의 비용은 기관이 부담해요.')]))
    def test_not_any_review(self):
        self.assertIn('연장 조건',ai.delta('심사를거쳐연장할수있어요.','심사에따라연장','신청을심사해요.연장하면비용이들어요.'))
    def test_duplicate_deadline(self):
        self.assertFalse(ai.delta('사용기한은8월5일까지','사용기한8월5일','8월5일까지사용하세요.'))

    def test_review_payload_is_sent_in_existing_stage(self):
        import guide_protocol,reading_map,tempfile
        from pathlib import Path
        source='방문 신청자는 4월 2일까지 신분증을 반드시 제출해야 합니다.'
        units={'p:u1':dict(source='p',page=1,text=source,kind='text')}
        keys,body=reading_map.sources(units)
        calls=[]
        class ReachedCheck(Exception):pass
        def send(stage,idx,prompt,data,schema,*args):
            calls.append(stage)
            if stage=='guide_plan':
                return dict(title=[],purpose=reading_map.PURPOSE[0],lines=[dict(ids=[1],t='직접 찾아가서 신청할 수 있어요.',role='신청 방법')])
            if stage=='guide_check':
                self.assertIn('기한금액재확인',prompt)
                self.assertEqual(data['행별대조'][0]['기한금액재확인'],[1])
                self.assertIn('신분증',data['행별대조'][0]['원문단서'])
                raise ReachedCheck
            self.fail(stage)
        with tempfile.TemporaryDirectory() as d,self.assertRaises(ReachedCheck):
            guide_protocol.generate(units,Path(d),{},reading_map,send,[],body,keys,[])
        self.assertEqual(calls,['guide_plan','guide_check'])

    def test_same_obligation_with_topic(self):
        related=[dict(text='계약을 갱신하더라도 갱신 뒤의 비용은 본인이 부담해요.')]
        self.assertTrue(ai.repeated_tail('갱신 뒤의 계약 비용은 본인이 부담해요.',related))
        self.assertFalse(ai.repeated_tail('갱신 뒤의 수리 비용은 본인이 부담해요.',related))

class PlainActions(unittest.TestCase):
    def test_links_and_polarity(self):
        from everyday import rewrite
        for old,new in [('조건 중 하나를 충족하면','조건 중 하나를 갖추면'),('조건을 모두 충족해야','조건을 모두 갖춰야'),('요건을 충족하지 못해도','조건을 갖추지 못해도'),('기준을 모두 충족해야','기준에 모두 맞아야')]:
            self.assertEqual(rewrite(old,old),new)
    def test_keep_action(self):
        from everyday import rewrite
        for x,y in [('사본을 따로 제출해야 해요.','사본을 따로 내야 해요.'),('수수료는 본인이 부담해야 해요.','수수료는 본인이 내야 해요.')]:
            self.assertEqual(rewrite(x,x),y)
        for t in ['책임은 본인이 부담해요.','조건을 모두 충족해야 하는지 버튼을 눌러요.','기준을 초과해서는 안 돼요.','수수료는 본인이 부담하지 않아도 돼요.']:
            self.assertEqual(rewrite(t,t),t)
