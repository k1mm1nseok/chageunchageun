import unittest
import task_links as a
from line_labels import consistent
class Operands(unittest.TestCase):
    def test_login(self):
        txt='온라인으로 로그인한 뒤 신청하세요.'
        base='학번으로 로그인한 뒤 강의를 선택해요.'
        self.assertIn('학번으로 로그인',a.login(txt,'포털 → 로그인 (학번) → 신청',base,''))
        for src in ['학번 또는 접수번호로 로그인','로그인(학번) 또는 비회원','신청서의 학번을 확인. 로그인','로그인 (학번)과 로그인(사번)','스미싱 로그인 (학번)']:
            self.assertFalse(a.login(txt,src,base,''))
        self.assertFalse(a.login(txt,'학번으로 로그인','접수번호로 로그인하세요.',''))
    def test_exact_site(self):
        body='홈페이지(www.example.org/submit)에서 온라인으로 접수해요.'
        t='홈페이지에서 접수해요.'
        self.assertIn('www.example.org/submit',a.portal(t,body,body,''))
        for v in [body+' www.example.com',body.replace('/submit','/apply'),body.replace('/submit','/submit?token=1'),'피싱 주의 '+body,body+' 예시']:
            self.assertFalse(a.portal(t,v,body,''))
        self.assertFalse(a.portal(t,body,body,body))
        self.assertFalse(a.portal('자료실 사이트를 확인하세요.',body,body,''))
    def test_first_enrolment(self):
        src='접수시스템(다락) 회원가입 및 교육 신청 필요'
        msg='접수시스템(다락)에 회원가입하고 교육을 신청해야 해요.'
        self.assertIn('회원가입',a.enrol('다락에서 온라인 신청을 하세요.',src,msg,''))
        for s in ['다른 곳에서 신청해요.','나무에서 신청하세요.']:
            self.assertFalse(a.enrol(s,src,msg,''))
        self.assertFalse(a.enrol('다락에 신청해야 해요.',src+' 비회원은 제외',msg,''))
    def test_received(self):
        self.assertEqual(consistent(dict(role='내는 곳',text='여기서 받아 가세요.',spans=[dict(quote='방문 수령 장소')])),'어디서')
        self.assertEqual(consistent(dict(role='내는 곳',text='접수하고 받아 가세요.',spans=[dict(quote='방문 수령 장소')])),'내는 곳')
