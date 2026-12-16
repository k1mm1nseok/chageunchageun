from unittest import TestCase
import copy
import in_sentence as ins,reading_map as rm
class Term(TestCase):
    def test_source_local(self):
        s='변동금리로 대출을 받는 경우에 해당해요.'
        self.assertFalse(ins.proposal(s,'희망하는 방식으로 신청합니다.'))
        self.assertEqual(ins.proposal(s,s)[1],'이자율이 바뀔 수 있는 '+s)
        self.assertFalse(ins.proposal(s,s,{'변동금리'}))
        self.assertFalse(ins.proposal('이자율이 바뀔 수 있는 '+s,s))
        t='임차인은 월세를 낸 내역을 확인하세요.'
        self.assertEqual(ins.proposal(t,t)[1],'집을 빌린 '+t)
        self.assertFalse(ins.proposal(t,'상가 임차인은 월세를 입금한 기록을 제시하세요.'))
    def test_protect(self):
        for text in ['공장 임차인은 전세보증금을 본인이 내야 해요.','주택을 빌린 임차인이 세대주가 돼요.','근린생활시설의 임차인에게 지급됩니다.','사업장 주택 임차인에게 보증금을 지급합니다.','보험금을 청구할 피보험자의 정보란을 확인하세요.', '가접수 버튼을 눌러 등록을 신청하세요.', '의료비 세액공제를 계산할 때 세금을 확인하세요.','갚은 원리금에 따라 대출 조건이 결정돼요.','지난번에 빌린 기계의 임차인이 맞는지 확인해요.']:
            self.assertFalse(ins.proposal(text,text),text)
    def test_untouched_reference(self):
        x='가접수를 마치면 추첨 결과를 확인하세요.'
        u={'t':dict(page=3,text=x,kind='text',source='p3')}
        line,errors=rm.inspect(dict(role='할 일',t=x,support=[dict(i=1,q=x)]),['t'],u)
        self.assertFalse(errors)
        rows=[line,copy.deepcopy(line)]
        notes=ins.displayed(rows,['t'],u,rm)
        self.assertEqual(len(notes),1)
        self.assertIn('임시로',rows[0]['text'])
        self.assertEqual(rows[1]['text'],x)
        self.assertEqual(rows[0]['spans'],rows[1]['spans'])
        self.assertEqual(rows[0]['spans'][0]['quote'],x)
    def test_sensitive_units(self):
        text='피보험자가 사고를 당하면 보험금을 청구할 수 있어요.'
        u={'t':dict(page=3,text=text,kind='text',source='p3',ocr=True)}
        row=dict(role='할 일',text=text,spans=[dict(id='t',quote=text,page=3,ref='p3')])
        self.assertFalse(ins.displayed([row],['t'],u,rm))
