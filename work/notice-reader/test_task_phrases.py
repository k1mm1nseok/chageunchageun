import unittest
import action_phrases as ap,reader_language as lang
class TaskPhrases(unittest.TestCase):
    def test_source_must_support_the_sense(self):
        for term,good,bad in [
            ('공동이용','민원서류 공동이용 동의','도서관 시설 공동이용 동의'),
            ('상호대차','도서관 상호대차 안내','금융기관 상호대차 현황'),
            ('제적','학생 미등록 시 제적 처리','가족관계 제적 등본 발급'),
            ('명의도용','명의도용 피해 신고','민원서류에 서명하기'),
            ('관리주체','공동주택 관리주체 연락처','차량 관리주체 현황'),
            ('전용면적','아파트 전용면적 확인','점포 전용면적 안내'),
            ('사례관리','의료비 지원 중 사례관리 업무','보험사기 사례관리 회의'),
            ('취업알선','청년 취업 알선 및 교육','불법 취업알선 적발'),
            ('부대시설','체육관 부대시설 사용료','국군 부대시설 점검'),
        ]:
            self.assertTrue(ap.applicable(term,good),term)
            self.assertFalse(ap.applicable(term,bad),term)
    def test_no_match_inside_unrelated_word(self):
        for t in ['국제적 협력으로 진행해요.','경제적 어려움을 겪는 분을 도와요.','금융기관의 담배점포를 이용하세요.','재배점검을 해요.']:
            self.assertFalse(lang.difficult(t,['제적','배점']),t)
    def test_cue_does_not_replace_named_service(self):
        self.assertFalse(ap.applicable('명의도용','화면에서 “명의도용” 글자를 누르면 신청할 수 있어요.'))
        self.assertNotIn('제적',ap.harder('학교에서 제적돼 학생 자격을 잃어요.'))
