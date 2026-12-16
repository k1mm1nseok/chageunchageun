import unittest
import common_leads as m
def rec(s,ids='123',**kw):
    return dict(role='조건',text=s,spans=[dict(id=c,page=1,ref='p1',quote=c+' 기간')for c in ids],**kw)
class Checked:
    @staticmethod
    def inspect(row,keys,units):return rec(row['t'],[keys[k['i']-1]for k in row['support']]),[]
class Reject:
    @staticmethod
    def inspect(*a):return None,['unknown']
class Leads(unittest.TestCase):
    lead='한부모 가정은 납입 요건을 갖추지 않아도 돼요. 다른 가정은 신청일 기준으로 납입 요건을 갖춰야 해요. '
    second='한부모 가정은 납입 요건에서 제외돼요. 다른 가정은 신청일 기준으로 납입 요건을 갖춰야 해요. '
    def test_lead_union_and_recheck(self):
        a=rec(self.lead+'한 달에 한 번씩 내세요.')
        b=rec(self.second+'납입 금액은 2만 원이에요.','1234')
        out,repeats=m.join([a,b],list('1234'),{},Checked)
        self.assertEqual(len(out),1)
        self.assertEqual(out[0]['text'].count('한부모'),1)
        self.assertIn('한 달',out[0]['text']);self.assertIn('2만 원',out[0]['text'])
        self.assertEqual(len(out[0]['spans']),4)
        self.assertEqual(m.join([a,b],list('1234'),{},Reject)[0],[a,b])
    def test_cost_names_do_not_transfer_eligibility(self):
        a=rec('실습 과정에서는 도구를 살 수 있어요. 하지만 시설을 수리하는 데 직접 들지 않는 돈은 지원하지 않아요.')
        b=rec('실습 과정에서는 시설 수리에 직접 들지 않는 돈은 지원하지 않아요. 온라인 과정에서는 책값을 지원해요.')
        self.assertIn('온라인',m.candidate(a,b)[1]['text'])
        for t in [b['text'].replace('실습','직무'),b['text'].replace('않아요','않을 수도 있어요'),b['text'].replace('온라인 과정에서는','이때')]:
            self.assertFalse(m.candidate(a,rec(t)))
    def test_branch_and_dependency_boundaries(self):
        a=rec(self.lead+'수업 비용은 1만 원이에요.')
        for b in [rec(self.lead+'다만 할인은 안 돼요.'),rec(self.second+'3개월 전에 내세요.',subject='신입생'),rec(a['text'],'45'), rec(a['text'].replace('1만','3만'),source_note='불일치')]:
            self.assertFalse(m.candidate(a,b))
        for x in ('대상','지원금','대출','지원','제출 서류'):
            self.assertNotEqual(m.norm(x+'에서 제외돼요.'),m.norm(x+'을 갖추지 않아도 돼요.'))
    def test_same_sentence_under_two_different_programmes_is_not_a_repeat(self):
        t='동반자 1명은 무료로 이용할 수 있어요.'
        self.assertFalse(m.candidate(rec('강의는 평일에 열려요. '+t,'123'),rec('훈련은 주말에 열려요. '+t,'124')))
        self.assertFalse(m.candidate(rec(t,subject_key='t'),rec(t,subject_key='c')))
    def test_do_not_drop_stronger_restriction(self):
        a=rec('이미 등록된 사람은 방문하세요. 등록 내용을 바꾸려면 사무실에서 신청할 수 있어요.')
        b=rec(a['text'][:-len('있어요.')]+'있지만, 학생은 바꿀 수 없어요.','1234')
        self.assertEqual(m.candidate(a,b)[1],b)
        self.assertFalse(m.candidate(a,rec(b['text'],'4')))
