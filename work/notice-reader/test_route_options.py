import unittest
import route_options as choices
from decision_guard import polarity_errors
import reading_map as core

class Methods(unittest.TestCase):
    def test_distinguish_wire_and_cash(self):
        src='납부방법: 계좌이체 또는 무지개은행 본점 창구 납부(현금 납부불가)'
        yes='계좌이체로 내거나 무지개은행 본점 창구에서 낼 수 있어요. 현금으로는 낼 수 없어요.'
        self.assertTrue(choices.verdict(choices.parse(src),yes))
        self.assertEqual(polarity_errors(src,yes),[])
        wrong='현금으로 낼 수 있어요. 계좌이체로 내거나 무지개은행 본점 창구에서 낼 수 없어요.'
        self.assertFalse(choices.verdict(choices.parse(src),wrong))
        self.assertTrue(polarity_errors(src,wrong))
        self.assertTrue(polarity_errors(src,yes.replace('계좌이체','다른 은행 이체')))
        self.assertTrue(polarity_errors(src,yes.replace('납부','')+' 인터넷에서도 낼 수 있어요.'))
        self.assertTrue(polarity_errors(src,yes.replace('현금으로는','현금이나 카드로는')))
    def test_positive_and_negative_reach(self):
        src='신청 방법: 온라인 신청(방문, 우편 신청 불가)'
        self.assertTrue(choices.verdict(choices.parse(src),'온라인으로 신청하세요. 방문이나 우편으로 신청할 수 없어요.'))
        self.assertFalse(choices.verdict(choices.parse(src),'방문이나 우편으로 신청하세요. 온라인으로 신청할 수 없어요.'))
        self.assertTrue(polarity_errors(src,'방문이나 우편으로 신청하세요. 온라인으로 신청할 수 없어요.'))
        for s in ('방문 접수(온라인 접수 가능)','전자우편 또는 팩스 제출(등기우편 불가, 단 일부 예외)',
                  '예외: 인터넷 접수(카드 불가)','환불(카드 결제 금지)','현장 접수(현장 발급 불가)',
                  '일반인 현장 신청(본인 신청 불가)','온라인 접수(온라인 접수 불가)'):
            self.assertIsNone(choices.parse(s),s)
    def test_requires_clear_scoping_and_generated_clause(self):
        label='■ 추가 신청 안내';source='1. 신청 방법: 이메일 신청(우편 신청불가)'
        units={k:dict(source='p1',page=1,text=s,kind=z)for k,s,z in [('t',label,'section_heading'),('v',source,'text')]}
        c=dict(state='generated',sources=['p1'],fact_ids=['v'],context_ids=[],text='추가 신청은 이메일로 신청하세요. 우편으로는 신청할 수 없어요.')
        result=dict(items=[dict(clauses=[c])],passages={'p1':dict(page=1,text=label+'\n'+source)})
        valid=[dict(text='우편으로도 처음 신청할 수 있어요.',spans=[])]
        data={};choices.guidance(data,units,{'t':[1],'v':[2]},set(units))
        self.assertIn('방법별허용여부',data)
        c['state']='needs_review'
        self.assertFalse(choices.attach(result,valid,list(units),units,core))
        c['state']='generated'
        self.assertTrue(choices.attach(result,valid,list(units),units,core))
        self.assertEqual({a['id']for a in valid[0]['spans']},set(units))
        self.assertFalse(choices.attach(result,valid,list(units),units,core))
        result['passages']['p1']['text']=source
        self.assertFalse(choices.attach(result,valid[1:],list(units),units,core))
