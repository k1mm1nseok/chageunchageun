import unittest
from document_body import separate, attachment_only, project_cached

def website(*entries):
    a={}
    for n,items in enumerate([['본문 바로가기','메뉴 바로가기','개인정보처리방침','소식','공유하기','인쇄하기',*entries],
                               ['이전글 다른 공고 다음글 비슷한 제목','이용약관','전담 문의 02-1234-5678','단, 방문 신청은 불가합니다.']],1):
        for j,t in enumerate(['26. 1. 2. 오전 9:00  새 소식',*items,f'https://example.org/view {n}/2'],1):
            a[f'p{n}.{j}']=dict(page=n,text=t)
    return a

class ReadingPriorities(unittest.TestCase):
    def test_boundaries(self):
        a=website('신청은 5월 1일까지','문의 055-123-1234','개인정보처리방침에 동의하지 않아도 방문 접수 가능')
        b,e=separate(a)
        self.assertIn('adjacent_posts',e.values())
        self.assertNotIn('p1.2',b)
        self.assertTrue({'p1.8','p1.9','p1.10','p2.4','p2.5'}<=b.keys())
        self.assertFalse(attachment_only(b,e))
        a['p2.2']['text']+='\n문의처 02-0000-1111'
        self.assertIn('p2.2',separate(a)[0])
        a['p1.3']['text']='신분증 지참'
        self.assertIn('p1.3',separate(a)[0])
    def test_attachments_are_not_body(self):
        a=website('공유하기 페이스북 담당부서 등록일 조회 작성자 첨부파일 내용','첨부파일 안내.pdf 내려받기')
        self.assertFalse(attachment_only(*separate(a)))  # real instructions following the links
        del a["p2.4"],a["p2.5"]
        self.assertTrue(attachment_only(*separate(a)))
        a['p1.8']['text']+='\n회신 기한은 금요일입니다.'
        self.assertFalse(attachment_only(*separate(a)))
    def test_paper_imprint(self):
        text='첨부 서류는 증명서 1부\n210mm×297mm [백상지 80g/㎡]'
        a={'p1.1':dict(page=1,text=text,coordinate_reading_lines=text.splitlines())}
        b,e=separate(a)
        self.assertEqual(a['p1.1']['text'],text)
        self.assertEqual(b['p1.1']['text'],text.splitlines()[0])
        self.assertEqual(b['p1.1']['coordinate_reading_lines'],text.splitlines()[:1])
        self.assertEqual(separate(a,trim=False)[0],a)
        self.assertEqual(separate(a,protected=a)[0],a)
        for suffix in ['에만 작성','를 사용하세요',' 기한 엄수']:
            a['p1.1']['text']=text+suffix
            self.assertEqual(separate(a)[0],a)
    def test_labels(self):
        for s in ['【붙임】 양식은 반드시 작성','[첨부] 주민등록등본 1부','[붙임 1] 본문','붙임 서류 미제출 시 불가']:
            a={'p1.1':dict(page=1,text=s),'p1.2':dict(page=1,text='안내')}
            self.assertEqual(separate(a)[0],a)
    def test_dates_without_repeated_print_frame(self):
        a=website('등록 기간은 다음과 같습니다.')
        a['p1.1']['text']='26. 1. 1. 오전 9:00  신청 마감일'
        a['p2.1']['text']=a['p1.1']['text']
        self.assertIn('p1.1',separate(a)[0])
