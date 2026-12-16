import unittest
from condition_links import compare,matched_subject_date,period_conflict,group_lists
from clause_links import *
import review_votes as rv
from fact_checks import check_facts,normalize
import progressive,reading_map as rm

def units(*sentences):
    return {str(i):dict(text=s,kind='text',page=1,source='p1.1')for i,s in enumerate(sentences,1)}

class Cadence(unittest.TestCase):
    source='정기 검사는 2031.5.1~2032.4.30일은 반기별, 2032.5.1일부터는 분기별로 실시해야 한다.'
    text='정기 검사는 2031년 5월 1일부터 2032년 4월 30일까지는 6개월 단위로, 2032년 5월 1일부터는 3개월 단위로 해야 해요.'
    def test_full(self):
        self.assertFalse(check_facts(self.text,self.source))
        self.assertFalse(compare(self.source,self.text))
        self.assertFalse(progressive.verify({'ids':['1'],'body':self.text},units(self.source),''))
    def test_swapped(self):
        self.assertTrue(compare(self.source,self.text.replace('6개월','2개월').replace('3개월','6개월').replace('2개월','3개월')))
    def test_bare_time(self):
        self.assertTrue(check_facts('기간은 6개월이에요.', '반기별로 확인'))
        self.assertTrue(check_facts('6개월마다 확인해요.', '6개월 이내 확인'))
        self.assertTrue(period_conflict('반기별 검사','6개월마다 6번 검사'))
        self.assertFalse(period_conflict('하반기 시험','하반기 시험'))
    def test_hangul_day(self):
        self.assertNotIn('일일',normalize('기간(’31.5.2~’31.8.7일)'))
        self.assertIn('일(일)',normalize('2030.2.3일(일)'))
        self.assertTrue(progressive.verify({'ids':['1'],'body':'학교 방문은 2030년 2월 3일(수)이에요.'},units('방문 2030.2.3일(일)'),''))

    def test_anchored_start(self):
        a='다만, 우편 신청 관련 사항은 준비를 위해 2035.2.1일부터 적용한다.'
        self.assertTrue(matched_subject_date(a,'우편 신청 규정은 2035년 2월 1일부터 적용해요.'))
        self.assertFalse(matched_subject_date(a,'인터넷 신청 규정은 2035년 2월 1일부터 적용해요.'))
        self.assertFalse(matched_subject_date(a,'우편 신청 규정은 2035년 2월 2일부터 적용해요.'))
        self.assertFalse(matched_subject_date(a,'우편 신청 규정은 2035년 2월 1일부터 적용하지 않아요.'))
    def test_all_exemptions(self):
        s='확인서 필수(유아, 학생, 노인 제외)'
        self.assertTrue(compare(s,'유아와 학생은 확인서가 필요 없어요. 나머지는 내야 해요.'))
        self.assertFalse(compare(s,'유아와 학생, 노인은 확인서가 필요 없어요.'))
        self.assertEqual([],list(group_lists('학생, 유아를 제외한 주민에 적용 (성인 개인)')))
    def test_conflicting_age_anchors(self):
        s='공고일 기준 19세 이상\n※응시연령의 기준은 면접일 기준'
        self.assertTrue(compare(s,'나이는 면접일 기준 19세 이상이어야 해요.'))
        self.assertFalse(compare(s,'공고일 기준 19세 이상과 면접일 기준이 함께 적혀 있으니 확인하세요.'))
        self.assertFalse(compare('신청일 기준 만 17세 이상','신청일 기준 만 17세 이상이에요.'))

class Structure(unittest.TestCase):
    def test_outlines(self):
        x=['자료 제출\n가.','교통 카드\n나.','주민증','③ 사용 확인서 1부\n  ￭ 나머지 내용']
        y=outlines(x)
        self.assertEqual('가.\n교통 카드',y[1])
        self.assertEqual('￭ 나머지 내용',y[-1])
        self.assertEqual(compact(''.join(x)),compact(''.join(y)))
    def test_boundaries(self):
        u=units('<공통>','① 신청서','[해당자만]','① 면허증 사본','② 확인서 1부','① 외부 서류','③ 기관 증명서')
        index(u)
        self.assertEqual(captions(u),{'2':('common','1'),'4':('conditional','3'),'5':('conditional','3')})
        self.assertTrue(caption_errors([u['4']],'모든 신청자는 면허증 사본이 필요해요.'))
        self.assertEqual('해당하는 사람만 면허증 사본을 내세요.',qualify('면허증 사본을 내세요.',[u['4']]))
        self.assertEqual('면허증 사본을 내세요.',qualify('면허증 사본을 내세요.',[u['2'],u['4']]))
        self.assertEqual('해당하는 사람만 면허증 사본을 내세요.',qualify('해당하는 사람만 면허증 사본을 내세요.',[u['4']]))
    def test_no_carry(self):
        u=units('[선택]','① 동의서 1부','② 도장')
        u['2']['page']=2
        self.assertFalse(captions(u))
        u['2']['page']=1;u['2']['column']='right';self.assertFalse(captions(u))
    def test_programmes(self):
        u=units('① 여름 체험 교육','1. 강좌 대상','주민','2. 이용 기간','5일','② 겨울 체험 교육','1. 강좌 대상','대학생','2. 이용 기간','2일','붙임 1','사전 안내')
        index(u)
        self.assertEqual('1',u['5'].get('section_owner'))
        self.assertEqual('6',u['8'].get('section_owner'))
        self.assertNotIn('section_owner',u['12'])
        u=units('① 체험 교육 신청','② 자율 활동 지원','1. 시작','2. 끝')
        index(u)
        self.assertNotIn('section_owner',u['3'])
    def test_recipient(self):
        self.assertTrue(direction('신청을 마칩니다.\n기관장 귀하','기관장에게 내세요.'))
        self.assertFalse(direction('접수처에 제출\n기관장 귀하','접수처에 내세요.'))
    def test_age_does_not_equal(self):
        self.assertTrue(direction('연령제한을 초과한 경우(만 67세)','만 67세인 사람은 지원할 수 없어요.'))
        self.assertFalse(direction('연령제한을 초과한 경우(만 67세)','만 67세를 넘으면 지원할 수 없어요.'))
    def test_requires_all(self):
        a='서약서 및 확인서를 제출'
        self.assertTrue(logic_issues(a,'서약서나 확인서를 내세요.'))
        self.assertFalse(logic_issues(a,'서약서와 확인서를 내세요.'))
    def test_controller(self):
        a='단, 이용 유형 및 심의 결과에 따라 행사 시간 조정될 수 있음'
        self.assertTrue(guards_variable(a,'이용 유형과 심의 결과에 따라 행사 시간이 조정될 수 있어요.'))
        self.assertFalse(guards_variable(a,'이용 유형이나 심의 결과에 따라 행사 시간이 조정될 수 있어요.'))
        self.assertFalse(guards_variable(a,'이용 유형과 심의 결과에 따라 행사 시간이 조정돼요.'))
    def test_remove_prior_on_semantic_error(self):
        out=repair_context({'n':2,'errors':['예외 누락']},{'role':'조건','t':'불확실한 설명','ids':[9]},None)
        self.assertNotIn('불확실',str(out))
        self.assertEqual([9],out['read_again']['ids'])
    def test_inline_schema(self):
        old=rv.schema([1,2,3],{1:['mismatch']},{3})
        new=rv.attached(old)
        self.assertEqual({'ordinary','language','correct'},set(new['$defs']))
        self.assertNotIn('ok',str(new['$defs']['correct']))
        raw=rv.unpack({'votes':{'1':{'fix':'수정'},'2':'ok','3':{'wording':'표현'}}})
        self.assertEqual(rv.decode(raw,[1,2,3],old),dict(ok=[2],faithful=[3],unclear=[],fix=[dict(i=1,t='수정'),dict(i=3,t='표현')]))
    def test_no_elevation_of_unverified_draft(self):
        prior=rv.schema([1,2,3],{1:['조건']},{3})
        raw=rv.unpack({'votes':{'1':{'wording':'아직'},'2':{'fix':'x','wording':'y'},'3':'ok'}})
        self.assertEqual(rv.decode(raw,[1,2,3],prior),dict(ok=[],faithful=[],unclear=[],fix=[]))

class CrossReference(unittest.TestCase):
    source='수강료 면제 대상은 중학생, 고등학생'
    extra='수강료 납부 의무(중학생, 고등학생, 대학생 제외)'
    claim='중학생과 고등학생은 수강료를 내지 않아요. 그 밖의 사람은 수강료를 내세요.'
    def audit(self,extra=None,claim=None,**overrides):
        from condition_links import wider_checks
        texts=units(self.source,extra or self.extra)
        texts['2'].update(overrides)
        return wider_checks(texts,['1'],claim or self.claim)
    def test_broad_claim(self):
        self.assertTrue(self.audit())
    def test_separate_owners_and_pages(self):
        self.assertFalse(self.audit(section_owner='courseB'))
        self.assertFalse(self.audit(page=5))
    def test_incomplete_cells_do_not_assert_a_rule(self):
        self.assertFalse(self.audit(unresolved_columns=True))
        self.assertFalse(self.audit(source_quality='poor'))
    def test_unrelated_duty(self):
        self.assertFalse(self.audit('출석 확인서 제출 의무(중학생, 고등학생, 대학생 제외)'))
    def test_scope_of_statement(self):
        self.assertFalse(self.audit(claim='표에는 중학생과 고등학생이 수강료를 내지 않는다고 적혀 있어요.'))
        self.assertFalse(self.audit(claim='중학생과 고등학생, 대학생 모두 수강료를 내지 않아요.'))
    def test_evidence_only(self):
        from condition_links import extra_context
        from types import SimpleNamespace
        b=SimpleNamespace(payload={'compare_related_source_ids':{1:[2,4],3:[5]}})
        self.assertEqual([1,4],extra_context([2],b))
        self.assertEqual([],extra_context([7],b))

class FrequencyAndThreshold(unittest.TestCase):
    def test_recurrence(self):
        a='정기 모임일에 각종 프로그램에 8회 이상 참여한 자'
        self.assertTrue(compare(a,'모임일마다 8번 이상 참여해야 해요.'))
        self.assertFalse(compare(a,'정기 모임에서 프로그램에 모두 8번 이상 참여한 사람이에요.'))
        self.assertTrue(compare('매주 3회 진행','총 3번 진행해요.'))
    def test_preserve_scope(self):
        self.assertFalse(compare('매달 4회 이상 방문한 사람','달마다 4번 이상 방문했어야 해요.'))
        self.assertFalse(compare('정규 교육 제3회 운영','총 3회예요.'))
        self.assertFalse(compare('선택 과정은 2회 이상 이수한 자','수업일에 2번 이상 수업을 들은 사람이에요.'))
