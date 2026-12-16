"""Phrase-agnostic checks for transparent evidence, cross-reading and disjoint columns."""
import unittest
from collections import Counter
from types import SimpleNamespace
import panel_flow as p,photo_integrity as image,decision_reconcile as review
class Columns(unittest.TestCase):
    def setUp(self):
        self.rows=[];ss=[]
        for i in range(8):
            line=[]
            for j in range(2):
                t=['교육 신청은 복지관에서 받아요.','공원에서는 자전거를 끌고 걸어요.'][j]
                t=str(i+1)+' '+t
                self.rows.append(dict(text=t,bbox=[20+300*j,50+26*i,250+300*j,64+26*i]))
                line.append(t)
            ss.append('     '.join(line))
        self.text='\n'.join(ss)
    def test_split_when_every_word_matches(self):
        result=p.recover(self.rows,600,700,self.text,[])
        self.assertIsNotNone(result)
        self.assertEqual(result['fold_count'],2)
        parts=p.blocks(result)
        self.assertTrue(all(('공원' not in t if m['column']==1 else '교육' not in t)for t,m in parts))
        self.assertEqual(Counter(p.compact(''.join(t for t,m in parts))),Counter(p.compact(self.text)))
    def test_digit_mismatch(self):
        self.assertFalse(p.recover(self.rows,600,700,self.text.replace('4 ','9 ',1),[]))
    def test_no_rereading_across_table(self):
        self.assertIsNone(p.recover(self.rows,600,700,self.text,[[40,100,530,210]]))
    def test_unassigned_column(self):
        plan={'cuts':[200,400]}
        self.assertIsNone(p.column_of([100,50,300,60],plan))
        self.assertEqual(p.column_of([245,150,360,160],plan),2)
    def test_time_grid(self):
        for i,row in enumerate(self.rows):row['text']=f'{i:02}:40'
        self.assertIsNone(p.recover(self.rows,600,700,'\n'.join(v['text']for v in self.rows),[]))
    def test_wrong_coordinates(self):
        old=self.rows[0]['bbox'];self.rows[0]['bbox']=[old[0],101,old[2],115]
        self.assertFalse(p.match(self.rows,self.text))
    def test_multiple_uses_of_word(self):
        a=[dict(text='방문',bbox=[15+j*45,15,40+j*45,33])for j in range(2)]
        self.assertTrue(p.match(a,'방문    방문'))
        self.assertFalse(p.match(a,'방문'))
    def test_title_separate(self):
        q={'text':'강의 신청 안내','bbox':[160,10,440,28]}
        result=p.recover([q]+self.rows,600,700,q['text']+'\n'+self.text,[])
        self.assertEqual(p.blocks(result)[0][1]['panel_heading'],'강의 신청 안내')
class ReadAgain(unittest.TestCase):
    def line(self,t,conf=.3,y=.14):return dict(text=t,box=[.03,y,.27,.006],confidence=conf)
    def test_number_conflict(self):
        a=self.line('방문은 4일 전에 예약해야 합니다.')
        b=self.line('방문은 당일 전에 예약해야 합니다.',.35,.1401)
        ok,errors=image.compare([a],[b])
        self.assertFalse(ok);self.assertEqual(errors[0]['reason'],'number_disagreement')
        self.assertEqual(errors[0]['box'],a['box'])
        self.assertEqual(a['text'],'방문은 4일 전에 예약해야 합니다.')
    def test_confidence_is_not_agreement(self):
        a=self.line('차량 출입은 불가합니다.')
        b=self.line('차량 출입은 가능합니다.',1)
        self.assertEqual(image.compare([a],[b])[1][0]['reason'],'condition_disagreement')
    def test_repeat_preserves_printed_text(self):
        a=self.line('신청하실 때 5,000원을 납부하세요.')
        b=self.line('신청하실 때 5000원을 납부하세요.')
        self.assertEqual(image.compare([a],[b]),([a],[]))
    def test_other_row_with_different_amount(self):
        a=self.line('준비물은 2개입니다.',.5)
        b=self.line('준비물은 4개입니다.',.5,.20)
        self.assertIsNone(image.colleague(a,[b]))
    def test_unclear_digit_without_recheck_is_not_a_fact(self):
        a=self.line('현재는 23건이에요.')
        self.assertEqual(image.compare([a],[])[1][0]['reason'],'weak_unmatched')
    def test_prevent_multiple_sources_same_place(self):
        a=self.line('현재는 10개만 대여합니다.')
        self.assertIsNone(image.colleague(a,[dict(a),dict(a)]))
    def test_no_matching_by_inf_or_too_tall(self):
        a=self.line('총 50개를 판매해요.')
        self.assertIsNone(image.rect(dict(a,box=[0,0,float('inf'),.02])))
        self.assertFalse(image.risk(dict(a,confidence=.8)))
    def test_do_not_cross_comma_and_decimal(self):
        self.assertNotEqual(image.signatures('5,000원'),image.signatures('5.000원'))
class Plan(unittest.TestCase):
    t=[{'n':3}]
    def apply(self,decision,into=[],fixes=()):
        v=dict(decisions={'1':'keep','2':'polish'},corrections=[dict(n=i) for i in fixes],
               reconciliation={'3':dict(disposition=decision,into=into)})
        return review.votes(v,self.t,2)['decisions']['3']
    def test_new_proposal_must_be_written_and_rechecked(self):
        self.assertEqual(self.apply('add'),'unsure')
        self.assertEqual(self.apply('add',[],[3,3]),'unsure')
        self.assertEqual(self.apply('add',[],[3]),'correct')
    def test_require_reference_to_existing_decision(self):
        self.assertEqual(self.apply('same'),'unsure')
        self.assertEqual(self.apply('join',[3]),'unsure')
        self.assertEqual(self.apply('same',[1,2]),'duplicate')
    def test_unproven_alternative(self):
        self.assertEqual(self.apply('inaccurate'),'duplicate')
        self.assertEqual(self.apply('unknown'),'unsure')
    def test_row_conditional(self):
        row=dict(kind='table_row',table_cells=[1],text='목록: 재직 확인서 사본 1부\n구분: 해당자')
        self.assertTrue(review.row_errors([row],'신청자 모두 재직 확인서 사본을 내세요.'))
        self.assertFalse(review.row_errors([row],'해당자만 재직 확인서 사본을 내세요.'))
        self.assertFalse(review.row_errors([dict(row,table_cells=[])],'모두 재직 확인서 사본을 내세요.'))
    def test_unrelated_common_item(self):
        row=dict(kind='table_row',table_cells=[1],text='절차: 출입증 신청\n조건: 해당자')
        self.assertFalse(review.row_errors([row],'모두 입장해요. 사원은 출입증 신청을 해요.'))
