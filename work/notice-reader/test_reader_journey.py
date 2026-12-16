import unittest
from types import SimpleNamespace
import reader_journey as journey,second_read,guide_protocol as gp,reading_map as core

class Path(unittest.TestCase):
    def test_no_fictional_candidates(self):
        for s in ['홍보담당자 연락처','정책의 의의 및 기자 간담회 말씀','보도자료 배포일 2050년 4월 3일']:
            self.assertFalse(journey.routes({7:s}))
    def test_independent(self):
        labels={
          1:'참여 대상은 만 23세 이상으로 정한다.',
          2:'등록방법은 홈페이지를 통한 사전 신청 후 확인서 제출',
          3:'우편은 4월 30일 도착분까지 받습니다.',
          4:'접수처 방문 시 신청서 원본을 지참하세요.',
          5:'결제 방법은 카드가 어려운 경우 계좌 입금',
          6:'1인당 요금은 5천 원이고 대상자에 따라 20% 감면합니다.',
          7:'등록 완료 후에도 변경 시에는 7일 이내에 직접 신고합니다.'}
        q=journey.routes(labels)
        self.assertIn('방법과마감',q);self.assertIn('비용과환불',q)
        self.assertIn(3,q['방법과마감']['원문위치'])
        self.assertIn(7,q['그다음행동']['원문위치'])
        self.assertIn(6,q['비용과환불']['원문위치'])
        self.assertIn(1,q['대상과범위']['원문위치'])
        self.assertTrue(all(all(k in labels for k in z['원문위치'])for z in q.values()))
        self.assertTrue(all(len(set(row['원문위치']))==len(row['원문위치'])<=4 for row in q.values()))
        book=SimpleNamespace(labels=labels,payload=dict(sources=labels))
        line=gp.line(core.ROLE)
        data,schema,keys=journey.payload(book,line)
        self.assertNotIn('행동순서',book.payload)
        self.assertEqual(schema['$defs']['line'],line)
        self.assertEqual(list(schema['properties']),keys)
        self.assertEqual(keys[-1],'남은판단')
        called=[]
        def reply(phase,idx,prompt,data,form,folder,timeout):
            called.append(phase)
            out={k:[]for k in keys}
            out['대상과범위']=[dict(role='대상',t='가',ids=[1]),dict(role='대상',t='나',ids=[1])]
            out['남은판단']=[dict(role='주의할 점',t='다',ids=[7])]
            return out
        lines=second_read.proposals(book,core.ROLE,gp.line,reply,'',None)
        self.assertEqual(called,['guide_branches'])
        self.assertEqual([q['t']for q in lines],['가','다','나'])
    def test_constrained(self):
        result=journey.collect({'없음':[{'bad':1}],'추가':[1,{},'2']},['추가'])
        self.assertEqual(result,[{}])
