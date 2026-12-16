import unittest
import referenced_lists as r
class Pairs(unittest.TestCase):
    def setUp(self):
        self.rules=dict(matrix=[dict(name='상시 회원',nums='①②③'),dict(name='임시 회원',nums='①③')])
    def test_parse(self):
        self.assertEqual(r.parse('①~③ 모두 충족'),'①②③')
        self.assertEqual(r.parse('①, ③ 준비\n학생의 경우'),'')
        self.assertEqual(r.parse('①, ③ 제출\n학생의 경우'),'①③')
        self.assertEqual(r.parse('① 또는 ③'),'')
        self.assertEqual(r.parse('②~①'),'')
        self.assertEqual(r.parse('①~③,②'),'')
        self.assertEqual(r.unpack('① 신분증 ③ 사진'),{})
        self.assertEqual(r.unpack('① 신분증 ② 사진'),{'①':'신분증','②':'사진'})
    def test_qualified(self):
        self.assertTrue(r.warning(self.rules,'세 가지 서류를 모두 제출해야 해요.'))
        self.assertFalse(r.warning(self.rules,'상시 회원은 세 가지 서류를 모두 제출해야 해요.'))
        self.assertTrue(r.warning(self.rules,'임시 회원은 ①, ②를 제출해요.'))
        self.assertTrue(r.warning(self.rules,'상시 회원은 ①~③을 제출하고 임시 회원은 ②, ③을 제출해요.'))
        self.assertFalse(r.warning(self.rules,'상시 회원은 ①~③을 제출하고 임시 회원은 ①, ③을 제출해요.'))
        self.assertFalse(r.warning(self.rules,'조건을 모두 갖출 필요는 없어요.'))
    def test_ambiguous(self):
        d=dict(table=[2,4,105,55],subject='주거급여',header='신청요건',items={'①':'기본서류','②':'추가양식','③':'통장사본'})
        u=dict(table=[2,58,105,170],header='신청요건',shared='주거급여',rows=self.rules['matrix'])
        self.assertEqual(r.align([d],[u]),[(d,u)])
        self.assertEqual(r.align([d,d],[u]),[])
        self.assertEqual(r.align([d],[dict(u,shared='동일조건')]),[])
        self.assertEqual(r.align([d],[dict(u,table=[122,60,220,160])]),[])
        self.assertEqual(r.align([d],[dict(u,header='신청서류')]),[])
