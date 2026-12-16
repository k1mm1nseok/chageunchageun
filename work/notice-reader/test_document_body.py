"""Offline cases for whole-block separation and conservative cached projection."""
import unittest
from document_body import separate, project_cached


def page(*texts):
    return {f'p1.{i}':dict(page=1,text=s) for i,s in enumerate(texts,1)}


class BodyTests(unittest.TestCase):
    def test_printed_site(self):
        raw=page('25. 5. 1. 오후 2:30   시청 > 알림 > 지원 안내',
                 '이 누리집은 대한민국 공식 전자정부 누리집입니다.',
                 '신청 방법은 시청 홈페이지를 이용하세요. 전담 전화 1234-5678',
                 '개인정보처리방침 | 저작권정책 | 사이트맵',
                 'https://example.org/notices    1/1')
        raw['p1.1']['extraction_warnings']=['표의 합쳐진 제목 칸을 읽지 못했어요.']
        body,history=separate(raw)
        self.assertEqual(list(body),['p1.3'])
        self.assertEqual(set(history.values()),{'print_header','site_banner','site_menu','print_url'})
        self.assertEqual(body['p1.3']['extraction_warnings'],raw['p1.1']['extraction_warnings'])
        self.assertNotIn('extraction_warnings',raw['p1.3'])

    def test_no_keyword_filter(self):
        for text in ['개인정보처리방침 저작권정책 신청서 제출 후 확인',
                     '개인정보처리방침 변경 안내 및 동의 철회 방법',
                     '소속기관 누리집에서 5월 1일까지 신청하세요.',
                     '제출처 https://example.org/submit',
                     '소속기관 누리집 산하기관 누리집\n단, 마감일 이후 신청 불가',
                     '본관 : 신청 전담 창구 1234-5678\n© Agency. All rights reserved.',
                     '정부민원안내콜센터 국번없이 110','온라인 신청은 홈페이지에서만 가능']:
            with self.subTest(text=text):
                raw=page('지원 안내',text,'https://example.org/notices    1/1')
                self.assertIn('p1.2',separate(raw)[0])
        self.assertEqual(separate(page('소속기관 누리집 산하기관 누리집'))[1],{})

    def test_address_page(self):
        raw=page('수신자 참조 (경유) 제목 공문 발송 안내 붙임 양식')
        raw['p2.1']=dict(page=2,text='수신자 '+('경제협회, '*10)+'전결 주무관 시행 접수 전화 02-000-0000')
        raw['p3.1']=dict(page=3,text='붙임 신청서 작성 예시')
        self.assertEqual(list(separate(raw)[0]),['p1.1','p3.1'])
        raw['p2.1']['text']+='\n접수 기한은 12월 1일까지'
        self.assertEqual(separate(raw)[1],{})

    def test_mixed_references_and_unreadable_pages(self):
        raw=page('이 누리집은 대한민국 공식 전자정부 누리집입니다.', '본인 확인 필요')
        d={'items':[{'clauses':[{'sources':list(raw)}]}]}
        self.assertEqual(project_cached(d,raw,{})[2],{})
        raw['p1.1']['incomplete_extraction']=True
        self.assertEqual(separate(raw)[1],{})

    def test_keep_original_flags_for_missing_body(self):
        raw=page('이 누리집은 대한민국 공식 전자정부 누리집입니다.', '신청 기한은 5월 15일')
        units={'m':dict(source='p1.1'),'a':dict(source='p1.2')}
        draft={'items':[dict(group='main',clauses=[dict(sources=['p1.2'],fact_ids=['a'],missing_explanation=True)])],
               'sections':[dict(id='main')],'source_review':[],
               'unit_issues':[dict(sources=['p1.2'],code='unit_coverage')],
               'semantic_review':dict(status='incomplete',unresolved=1)}
        clean,_,_=project_cached(draft,raw,units)
        self.assertEqual(clean['coverage']['flagged_count'],1)
        self.assertEqual(clean['semantic_review']['status'],'incomplete')
        self.assertEqual(clean['unit_issues'],draft['unit_issues'])


if __name__=='__main__':
    unittest.main()
