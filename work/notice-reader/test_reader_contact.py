import unittest
from types import SimpleNamespace
import reader_contact as c,retained_actions as a
class Channels(unittest.TestCase):
 def test_literal(self):
  with_number={1:'등록은 신청 후에 가능합니다.',2:'문의처 ☏ 02-321-1234'}
  self.assertEqual(c.standalone(with_number),(2,'문의 전화는 02-321-1234예요.','02-321-1234'))
  self.assertTrue(c.standalone({1:'안내',2:'□ 문의처 : 02-321-1234/1239/1246'}))
  self.assertTrue(c.standalone({1:'안내',2:'□ 관련문의: 학습센터 (☎ 031-341-3103)'}))
  self.assertIn('이에요.',c.standalone({1:'☏ 031-341-3103'})[1])
  for t in ('※ 010-1234-5678','비상 연락망','담당 부서장 ☏ 02-321-1234','문의 전화 031-234-5678 (오전만)','팩스 ☎ 02-321-1234','문의처 02-123-456'):
   self.assertFalse(c.standalone({1:t}))
  for t in ('보도자료','상담시간 9~18시','신청 방법은 전화접수','팩스 전용','☏ 031-234-5678'):
   self.assertFalse(c.standalone(dict(with_number,**{'3':t})))
 def test_exact_cite(self):
  b=SimpleNamespace(labels={1:'문의 02-321-1234'})
  p=dict(role='문의',ids=[1],anchor='02-321-1234',t='문의 전화는 02-321-1234예요.')
  self.assertTrue(c.direct(b,[b.labels[1]],p))
  self.assertFalse(c.direct(b,[b.labels[1]],dict(p,role='신청 방법')))
  self.assertFalse(c.direct(b,[b.labels[1]],dict(p,t='02-321-1234로 전화해 신청하세요.')))
 def test_no_directory_or_unrelated_topic(self):
  info=dict(columns=['문의 사항','연락처','담당 부서'],cells=['입학','(031)123-4567~9, 4500','교무처'])
  self.assertTrue(c.row_value(info,'대학 입학 전형 안내'))
  self.assertFalse(c.row_value(info,'장학금 지급 안내'))
  self.assertFalse(c.row_value(dict(info,columns=['과목','강의실','담당자']),'입학'))
  self.assertFalse(c.row_value(dict(info,cells=['입학','(031)123-4567','이름']),'입학'))
 def test_proof_and_routing(self):
  self.assertNotEqual(a.entry_id('h2'),a.entry_id('a2'))
  b=SimpleNamespace(labels={1:'문의 02-321-1234'},raw={1:{'i':1}})
  ini=dict(기존안내=[dict(t='방문해 신청하세요.',role='할 일')],제목='서류 접수 안내')
  units={'s':dict(text=b.labels[1])}
  choices={};history=[]
  c.include(choices,history,ini,b,['s'],units,lambda p:(None,'unsafe'))
  self.assertEqual(choices,{})
  c.include(choices,history,ini,b,['s'],units,lambda p:({'text':p['t']},None))
  self.assertIn('h1',choices)
  self.assertEqual(a.merge(dict(coverage={'h1':'상세'},changes=[]),choices,history)['changes'],[])
  self.assertFalse(c.propose(dict(ini,기존안내=ini['기존안내']+[dict(role='문의',t='다른 안내')]),b,['s'],units))
  units['s']['source_quality']='bad'
  self.assertFalse(c.propose(ini,b,['s'],units))
