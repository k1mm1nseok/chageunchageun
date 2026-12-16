import unittest
import reader_intent as ri
import document_body as db
def press(*texts):
    return {str(i):dict(page=1,text=t)for i,t in enumerate(texts,1)}
class Intent(unittest.TestCase):
    def test_preserve_submission_dates(self):
        x=press('보도 자료','배포 2026. 8. 28.(토) 09:10 보도 시점 11:00','복지 신청 기간은 2026년 8월 28일 11:00에 시작합니다.','신청 방법은 다음과 같습니다.')
        keep,d=db.separate(x)
        self.assertEqual(set(d),{'1','2'})
        self.assertIn('3',keep)
        self.assertIn('2',db.separate(x,['2'])[0])
        for extra in [' 응모자 발표 11:10',' 11시까지 제출',' 단, 초등학생은 제외',' 보도 자료는 12일까지 제출해야 함']:
            x['2']['text']='배포 09:10 보도 시점 11:00'+extra
            self.assertIn('2',db.separate(x)[0])
    def test_staff_not_a_reader_action(self):
        h='축제 참가 방법 안내'
        self.assertTrue(ri.event_staff('안내',h,'','안전요원 15명을 배치해 구호를 지원합니다.'))
        for c in ['안전요원을 배치해야 합니다.','안전요원을 배치하지 않으면 참가가 취소됩니다.','안전요원을 배치한 부스에 연락하세요.','안전요원을 배치해 지시에 따라 대피를 돕습니다.']:
            self.assertFalse(ri.event_staff('안내',h,'',c))
        for name in ['축제 행사 안전관리 계획','공연장 운영 지침과 준수사항','행사 운영 계획','공연 용역 과업지시서','경기장 안전지침']:
            self.assertFalse(ri.event_staff('안내',name,'','안전요원을 배치합니다.'))
        self.assertFalse(ri.event_staff('안전',h,'','안전요원을 배치합니다.'))
    def test_only_identical_heading_and_same_month(self):
        s='추가 신청기간 3월 말까지 연장'
        h=dict(title=dict(text=s,spans=[dict(id='a')]))
        self.assertTrue(ri.headline(h,'a',s,'기간','신청 마감일은 3월 27일이에요.'))
        self.assertFalse(ri.headline(h,'a',s,'기간','신청 마감일은 2월 27일이에요.'))
        self.assertFalse(ri.headline(h,'a',s+' 별도 접수','기간','접수 마감일은 3월 28일이에요.'))
        self.assertFalse(ri.headline(h,'b',s,'기간','접수 마감일은 3월 28일이에요.'))
