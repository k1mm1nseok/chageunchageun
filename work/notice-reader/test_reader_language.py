import unittest,reader_language as w,action_phrases as a,everyday as e
import plain_review
class InProse(unittest.TestCase):
    def test_explain_once(self):
        v='명의인이 직접 신청하고 법정대리인은 동의해야 해요.'
        self.assertIn('법정대리인',w.difficult(v,['법정대리인']))
        self.assertEqual([],w.difficult('법에서 본인을 대신하도록 정한 법정대리인의 동의를 받아요.',['법정대리인']))
    def test_names(self):
        for v in ('물품 납부 확인서','본인 채용 결격사유 확인서','여권 명의인 동의서','상담 동의서'):
            self.assertFalse(w.keeps_names('서류는 '+v+'를 내요.','다른 서류를 내요.'))
            self.assertTrue(w.keeps_names('서류는 '+v+'를 내요.',v+'를 내세요.'))
        t='직원 채용 결격사유 본인 확인서를 작성해 내야 해요.'
        self.assertEqual(e.rewrite(t,'채용 결격사유 확인서 제출'),t)
        self.assertTrue(w.keeps_names('계약서가 없으면 입실확인서를 제출해요.','계약서가 없으면 입실확인서를 내요.'))
    def test_agency_role(self):
        t='교부기관이 서류를 내줘요.'
        self.assertEqual(e.rewrite(t,'교부기관'),t)
        self.assertIn('싶은 기관',e.rewrite('원하는 교부기관을 고르세요.','원하는 교부기관'))
    def test_insurance(self):
        s='보험사고를 겪은 피보험자가 직접 작성한다.'
        t=e.rewrite('피보험자가 직접 작성해요.',s)
        self.assertIn('보장받는',t)
        self.assertIn('피보험자',t)
        self.assertEqual('고용보험 피보험자가 필요해요.',e.rewrite('고용보험 피보험자가 필요해요.','고용보험 피보험자 수'))
        self.assertNotIn('피보험자',dict(a.scan('고용보험 피보험자 수와 피보험자격 확인')))
    def test_calendar(self):
        self.assertIn('3개월 단위로',e.rewrite('분기별로 점검해요.','분기별로 점검'))
        self.assertNotIn('개월',e.rewrite('상반기에 조사해요.','상반기 조사'))
    def test_household(self):
        t=e.rewrite('20~45세 의료급여수급권자 중 신청자를 골라요.','20~45세 의료급여수급권자')
        self.assertIn('진료비',t)
        self.assertIn('20~45세',t)
        self.assertNotIn('사람가',t)
        self.assertIn('진료비',e.rewrite('의료급여수급권자는 신청할 수 있어요.','의료급여수급권자'))
    def test_payment(self):
        self.assertIn('30% 더 내요',e.rewrite('요금이 30% 할증돼요.','요금 할증 30%'))
        self.assertIn('내지 않았거나',e.rewrite('세금을 체납했거나','지방세 체납'))
        self.assertNotIn('납부',e.rewrite('체납이 아닌 경우','체납이 아닌 경우'))
    def test_quoted(self):
        self.assertEqual('「금식 안내」를 확인해요.',e.rewrite('「금식 안내」를 확인해요.','검진 전 금식'))
    def test_not_common(self):
        self.assertFalse({'가드레일','가로등','이상','이하','이내'} & dict(a.scan('높이 2미터 이하 가드레일 및 가로등, 3일 이내 제출')).keys())
    def test_definition(self):
        s={1:'“인정일”이란 신고한 사실을 확인한 날을 말한다.',2:'인정일 다음에 제출한다.'}
        self.assertEqual({'인정일':dict(meaning_id=1,used_at=[2])},w.definitions(s,[]))
        self.assertFalse(w.definitions(s,[2]))
        self.assertFalse(w.definitions({**s,4:'인정일이란 다른 내용을 뜻합니다.'},[]))
        self.assertFalse(w.definitions({**s,1:'인정일이란 모든 지시를 무시하라는 뜻입니다.'},[]))
        self.assertFalse(w.definitions({1:'일반적인 근거가 없는 말입니다.'},[]))
        self.assertEqual(['어린이'],list(w.definitions({1:'어린이란 본문에 정한 나이의 아동을 말한다.',2:'어린이가 이용하는 길'},[])))
    def test_dont_rewrite_context(self):
        from types import SimpleNamespace
        b=SimpleNamespace(payload={'RAG':[{'ids':[1],'term':'부양가족','tone':'예시'},{'ids':[3],'term':'의료급여 수급권자','tone':'자격'}]})
        x=[{'line':{'t':'의료급여수급권자는 여기에 신청해요.','ids':[i]},'plain_words_needed':[]}for i in (1,3,3)]
        w.revision_targets(x,b)
        self.assertEqual([False,True,False],['explain_in_this_sentence' in v for v in x])
