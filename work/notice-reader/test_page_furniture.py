import document_body as db
import unittest,copy
def page(*texts):
    return {str(i):dict(text=t,page=i+1)for i,t in enumerate(texts)}
class Print(unittest.TestCase):
    def test_margins(self):
        for imprint in ['190mm×250mm(일반용지 60g/㎡)', '210㎜×297㎜[백상지(80g/㎡) 또는 중질지(80g/㎡)]', '210mm×297mm(Woodfree Paper 80g/㎡)']:
            p=page('이용신청서','수강 신청서를 등록하세요.\n'+imprint)
            b,e=db.separate(p)
            self.assertEqual(b['1']['text'],'수강 신청서를 등록하세요.')
            self.assertEqual(db.source_info(p,e,b)[0]['role'],'paper_spec')
            self.assertIn(imprint,p['1']['text'])
    def test_submission_instruction(self):
        for t in ['210mm×297mm 일반용지 60g/㎡에 인쇄해 내세요.', '210mm×297mm(일반용지 60g/㎡) 2장 필요']:
            p=page('신청서','작성한 신청서 '+t)
            self.assertEqual(db.separate(p)[0],p)
    def test_ambiguous_cell(self):
        p=page('신청서','이름\n210mm×297mm(일반용지 60g/㎡)')
        p['1']['layout_cells']=[dict(text='이름\n전화번호 또는 휴대전화')]
        self.assertEqual(db.separate(p)[0],p)
        p['1']['layout_cells']=[dict(text='이름')]
        self.assertEqual(db.separate(p,['1'])[0],p)
    def test_wrapper(self):
        p=page('공연 안내\n2030.04.05\n조회수 28\n등록자 담당자','4월 20일 오전에 공연합니다.','다음글 새 공연 발표\n이전글 신청 기한 연장','COPYRIGHT CLUB. ALL RIGHTS RESERVED.')
        b,e=db.separate(p)
        self.assertEqual(set(b),{'0','1'})
        self.assertNotIn('조회수',b['0']['text'])
        self.assertIn('4월 20일',b['1']['text'])
        self.assertIn('2030.04.05',b['0']['text'])
        self.assertEqual(db.separate(p,trim=False)[0]['0'],p['0'])
        p['3']['text']='공모전 작품의 저작권은 신청인에게 있습니다.'
        self.assertEqual(p,db.separate(p)[0])
    def test_second_article_and_submission_saved(self):
        p=page('메뉴 설명\n2030.04.05\n조회수 11\n등록자 담당자','신청서 내려받기\n지도.png','참가 안내\n2030.04.07\n조회수 3\n등록자 담당자','이전글 그림\n다음글 신청','COPYRIGHT GROUP ALL RIGHTS RESERVED.')
        self.assertEqual(db.separate(p)[0],p)
        p['2']['text']='신청은 여기에서 하세요.\n(https://www.example.org/form)'
        self.assertEqual(db.separate(p)[0]['2']['text'],p['2']['text'])
    def test_permissions_survive(self):
        p=page('음원 공모\n2030.01.02\n조회수 15\n작성자 담당자','저작권 양도에 동의해야 합니다.','이전글 목록\n다음글 서식','COPYRIGHT CLUB. All rights reserved.')
        self.assertEqual(db.separate(p)[0]['1']['text'],p['1']['text'])
if __name__=='__main__':unittest.main()
