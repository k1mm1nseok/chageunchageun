"""Invariants from independent synthetic layouts, without public evaluation data."""
import unittest
from types import SimpleNamespace as NS
import form_columns as form, guide_coverage as focus, fact_checks
import source_matrix as matrix, source_context as sc, review_votes as rv
from test_physical_reading import unit
import reading_map as rm, guide_protocol as gp, typed_cells as tc, everyday

class SourceProof(unittest.TestCase):
    def test_side_fields(self):
        tbl=NS(bbox=(0,0,150,50),rows=list(range(4)))
        parts={(0,0,45,25):'보내는 사람',(45,0,150,13):'성명',(45,13,150,25):'전화번호',
               (0,25,45,50):'받는 사람',(45,25,150,38):'주소',(45,38,150,50):'성명'}
        a=form.form_blocks(tbl,parts)
        self.assertEqual(a['rows'],[['보내는 사람','성명\n전화번호'],['받는 사람','주소\n성명']])
        self.assertFalse(form.form_blocks(tbl,{**parts,(55,10,65,40):'계좌번호'}))
        self.assertFalse(form.form_blocks(tbl,{**parts,(0,25,45,50):'보내는 사람'}))
        self.assertFalse(form.form_blocks(tbl,{k:'역사관' if k[0] else v for k,v in parts.items()}))
    def test_url(self):
        url='www.demo .go.kr'
        parts=[dict(text='www.demo',bbox=[0,0,64,12]),dict(text='.go.kr',bbox=[65,0,94,12])]
        self.assertEqual(form.layout_safe_urls(url,parts),'www.demo.go.kr')
        for b in ([75,0,94,12],[65,14,94,26],[52,0,94,12]):
            self.assertEqual(form.layout_safe_urls(url,[parts[0],dict(parts[1],bbox=b)]),url)
        self.assertEqual(form.layout_safe_urls('www.other .go.kr',parts),'www.other .go.kr')
    def test_digit_placement(self):
        a='방문은 월 회에 명까지\n2 20';b='방문은 월 2회에 20명까지'
        u=unit(a,coordinate_reading_lines=[b])
        self.assertEqual(matrix.proof_text(u),b)
        for other in (dict(ocr=True),dict(source_quality='low'),dict(ambiguous_panel=True),
                dict(coordinate_reading_lines=[b,b]),dict(coordinate_reading_lines=['방문은 월 20회에 2명까지']),
                dict(coordinate_reading_lines=['방문은 월 2회에 30명까지'])):
            self.assertEqual(matrix.proof_text(dict(u,**other)),a)
    def test_dow_end(self):
        for x in ('2026. 2. 5.(목)~2. 7.(금)','2026년 2월 5일 (목)부터 7일(금)'):
            self.assertIn('2월 7일',sc.date_note(x,'2월 5일~7일'))
            self.assertFalse(sc.date_note(x,'5일에 만나요.'))
            self.assertFalse(sc.date_note(x,'2027년 2월 7일에 만나요.'))
            self.assertFalse(sc.date_note(x.replace('금','토'),x))
        self.assertFalse(sc.date_conflicts('2026. 12. 30.~1. 3.(수)'))
        self.assertFalse(sc.date_conflicts('2026년 1월 5일~12일. 다음 달 21일(월).'))
    def test_prime(self):
        self.assertEqual(fact_checks.normalize('′26. 9. 5.(토)'),fact_checks.normalize('’26. 9. 5.(토)'))
        self.assertIn('세 이상',fact_checks.normalize('18세(2008년생) 이상'))
    def test_ownership(self):
        a=unit('시설명 : 동쪽 독서관')
        b=unit('시설명 : 서쪽 독서관',source='p2.5')
        c=unit('이름: 아침반\n시각: 08:15',table_cells=dict(columns=['이름','시각'],cells=['아침반','08:15']))
        units={'a':a,'b':b,'c':c};ids=list(units)
        own=focus.owner_units(units);self.assertEqual(len(own),2)
        o=focus.table_subjects([dict(id='c',ref=a['source'],quote='08:15')],units,ids,rm)
        self.assertEqual([s['id'] for s in o],['c','a'])
        self.assertFalse(focus.owner_units(dict(a=a,b=dict(b,source=a['source']))))
    def test_blank(self):
        u={'a':unit('※ 납부 기한 :     년   월  일까지')}
        self.assertEqual(len(focus.blank_deadlines(u,['a'])),1)
        for s in ('기한: 2027년 1월 2일','기한: 2027년 1월  일','기한:    년  월  일 이후 3일 이내','주소:   '):
            self.assertFalse(focus.blank_deadlines({'a':unit(s)},['a']))
        self.assertFalse(focus.blank_deadlines({'a':dict(u['a'],ocr=True)},['a']))
    def test_prompt_required(self):
        book=NS(labels={1:'예약은 10월 7일 13:00부터 가능합니다.'},payload={})
        for v in ['10월 7일부터 예약하세요.','10월 7일 11:00부터 예약하세요.']:
            self.assertIn('1',focus.obligations(book,[dict(ids=[1],t=v)]))
        self.assertFalse(focus.obligations(book,[dict(ids=[1],t='10월 7일 13:00부터 예약하세요.')]))
        schema=gp.decisions(rm.ROLE,2,{'9':'시각'})
        self.assertIn('9',schema['properties']['key_checks']['required'])
    def test_schema(self):
        sc=rv.schema([1,2,3],{1:['numeric']},[2])
        v=dict(votes={'1':'ok','2':'wording','3':'ok'},fix=[dict(i=2,t='문장')])
        self.assertEqual(rv.decode(v,[1,2,3],sc),dict(ok=[3],faithful=[2],fix=v['fix'],unclear=[]))
        v['fix']*=2
        self.assertEqual(rv.decode(v,[1,2,3],sc)['fix'],[])
        self.assertEqual(rv.decode(dict(v,votes={'2':'ok'}),[1,2,3],sc)['ok'],[])
    def test_paired(self):
        h=['등교/정류장','등교/시간','하교/정류장','하교/시간']
        d=['기점','07:15','종점','17:35']
        x=tc.paired_times(h,d)
        self.assertEqual(dict(x['fields'])['등교 / 시간'],'07:15')
        for target in (['종점','출발 미정'],['중간역 제외','17:15'],['A','27:00']):
            self.assertFalse(tc.paired_times(h,d[:2]+target))
        self.assertFalse(tc.paired_times(h[:2]*2,d))
    def test_sessions(self):
        s='회차 교육 시간\n1회 5.2(토) 14:00~16:00\n2회 6.6(토) 15:15~16:45\n3회 7.4(토) 14:00~16:00'
        self.assertIn('15:15',dict(tc.timetable(unit(s))['fields'])['2회'])
        for bad in [s+' (단, 휴일 제외)',s.replace('3회','4회'),s.replace('6.6','2.30'),s.replace('16:45','15:10'),s.replace('회차','시각')]:
            self.assertFalse(tc.timetable(unit(bad)))
    def test_rephrase(self):
        self.assertEqual(everyday.rewrite('신청은 8. 5.(월)부터예요.','신청일'),'신청은 8월 5일(월)부터예요.')
        self.assertEqual(everyday.rewrite('교육비는 면제돼요.','교육비 면제'),'교육비는 내지 않아도 돼요.')
        for x in ['「교육비는 면제돼요」','교육비는 일부 면제돼요.','동아리 이름은 선착순이에요.','신청 버튼을 누르세요.','수강료는 50% 면제돼요.']:
            self.assertEqual(everyday.rewrite(x,'신청 교육비 면제 선착순'),x)
