"""Source and counterfactual pairs. Self-contained synthetic examples only."""
import unittest
import binding_facts as bf
import heading_anchors as titles
import visual_join as visual
from fact_checks import normalize,check_facts

def sequence(*texts):
    return {str(i):dict(page=1,source='p1',kind='text',text=t)for i,t in enumerate(texts)}

class Fields(unittest.TestCase):
    def test_space_in_valid_full_date(self):
        raw='2024 년 2 월 29 일 (목) 오후 5시'
        self.assertFalse(check_facts('2024년 2월 29일에 끝나요.',raw))
        self.assertTrue(check_facts('2023년 2월 28일에 끝나요.',raw))
        self.assertTrue(check_facts('2025년 2월 29일에 끝나요.',raw))
        self.assertIn('(목)',normalize(raw))
        self.assertIn('2 월',normalize('2023 년 2 월 29 일'))
        self.assertNotIn('2024년 2월',normalize('2024 년\n2 월 4 일'))

    def test_badge_ticket_keeps_example_off_result(self):
        u=sequence('2027\n마을\n문화\n0456-0000-1234\n이용증','마을문화이용증은 지역 주민만 신청','마을문화이용증을 지참')
        keys=list(u);z=titles.find_banner(keys,u)
        self.assertEqual(z[1],'2027 마을문화이용증')
        self.assertNotIn('1234',str(z))
        s=[dict(id='1',quote=u['1']['text'],page=1)]
        yes=titles.printed_programme_year('2027년 마을문화이용증은 지역 주민만 신청해요.',s,keys,u)
        self.assertEqual(len(yes),2)
        for no in ['2027년 1월에 마을문화이용증을 사요.','2026년 마을문화이용증은 지역 주민만 신청해요.','2027년 마을문화이용증을 2027년 6월에 사요.']:
            self.assertFalse(titles.printed_programme_year(no,s,keys,u))
        self.assertIsNone(titles.find_banner(keys[:2],u))

    def test_printed_page_title_with_date(self):
        u=sequence('목 차\n교직원 연락처 변경 안내   4','교직원 연락처 변경 안내\n작성자 홍길동 등록일 2026.01.12')
        u['1']['page']=4
        self.assertEqual(titles.post_index(list(u),u),[(1,'교직원 연락처 변경 안내')])
        u['1']['page']=3
        self.assertIsNone(titles.post_index(list(u),u))
        u['1'].update(page=4,text='교직원 연락처 변경 안내\n작성자 홍길동')
        self.assertIsNone(titles.post_index(list(u),u))

    def test_route_parenthesis_only_where_printed(self):
        u=sequence('주말 순환선 운행표\n(터미널→시장)')
        z=dict(text='주말 순환선 운행표',spans=[dict(id='0',page=1)])
        def result():return titles.full_title(list(u.items()),z,lambda r:r,list(u),u)
        self.assertEqual(result()[0][1],'주말 순환선 운행표 (터미널→시장)')
        u['0']['text']='주말 순환선 운행표\n(예시)'
        self.assertIsNone(result())

    def test_printed_proof_for_footnote(self):
        a,b='○ 운동 기구(실내 자전거)','※ 최대 40만 원 지원'
        u=sequence(a,b);p=dict(text=a+'   '+b,coordinate_reading_lines=[a,b])
        self.assertEqual(len(bf.prepare(u,{'p1':p})),2)
        p.update(coordinate_reading_lines=[a+'   '+b])
        v=bf.prepare(u,{'p1':p})
        self.assertEqual(len(v),1)
        self.assertIn('실내자전거',v['0']['inline_amount']['target'])
        broad='건강 교실은 최대 40만 원이에요.'
        self.assertTrue(bf.subject_issues(['0'],v,broad,True))
        a1=bf.adjust(broad,v['0']['text'],list(v.values()))
        self.assertIn('실내 자전거',a1)
        self.assertFalse(bf.subject_issues(['0'],v,a1,True))
        self.assertEqual(bf.adjust(broad,a,list(v.values())),broad)
        self.assertEqual(bf.adjust(broad,v['0']['text']+'\n40만 원',list(v.values())),broad)
        self.assertEqual(bf.adjust('최대 41만 원이에요.',v['0']['text'],list(v.values())),'최대 41만 원이에요.')

    def test_joint_dates_need_common_geometry(self):
        l='잔여석 추가 접수';r='2027.1.14. 09:00\n2027.1.16. 09:00'
        u=sequence(l,r)
        p=dict(layout_cells=[dict(bbox=[1,1,2,5],text=l),dict(bbox=[2,1,6,5],text=r)])
        bf.mark(u,{'p1':p})
        ids=list(u)
        self.assertTrue(bf.subject_issues(ids,u,'전체 모집은 1월 16일에 시작해요.',True))
        self.assertFalse(bf.subject_issues(ids,u,'잔여석을 1월 14일과 1월 16일에 신청해요.',True))
        p['layout_cells'][0]['bbox'][-1]=2
        self.assertFalse(list(bf.printed_windows(p)))

    def test_separate_payment(self):
        u=sequence('접수한 날 이외에는 자율 연습은 불가','※ 자율 연습 시간에 별도 이용료 납부 후 참여 가능')
        bf.link_exceptions(u)
        self.assertTrue(bf.subject_issues(['0'],u,'자율 연습은 할 수 없어요.',True))
        self.assertFalse(bf.subject_issues(list(u),u,'자율 연습은 할 수 없지만 자율 연습 시간에 이용료를 따로 내면 참여할 수 있어요.',True))
        v=sequence(u['0']['text'],'※ 수영장은 별도 이용료 납부 후 참여 가능')
        bf.link_exceptions(v)
        self.assertNotIn('paid_proviso',v['0'])

    def test_early_permission(self):
        u=sequence('가입한 뒤 3개월 이상 경과 시 무료 대여 가능','다만 우수 회원은 3개월 전에도 대여 가능')
        bf.link_exceptions(u)
        self.assertTrue(bf.subject_issues(['0'],u,'3개월이 지나야 해요.',True))
        self.assertFalse(bf.subject_issues(list(u),u,'3개월이 지나야 해요. 우수 회원은 3개월 전에도 빌릴 수 있어요.',True))
        v=sequence(u['0']['text'],'다만 우수 회원은 3일 전에도 대여 가능')
        bf.link_exceptions(v)
        self.assertNotIn('time_proviso',v['0'])

    def test_no_renaming_alternative(self):
        self.assertTrue(bf.sign_issues('이름과 서명 날인 또는 회사명과 회사 인감','이름을 적고 서명 또는 도장을 찍어요.'))
        self.assertFalse(bf.sign_issues('이름과 서명 또는 날인','서명하거나 도장을 찍어요.'))
        self.assertFalse(bf.sign_issues('이름과 서명 날인 또는 회사명과 회사 인감','이름과 서명 날인, 회사명과 회사 도장 중 하나를 골라요.'))

    def test_share_with_parentheses(self):
        x='근로자 부담금(35%)에 한하여 지원'
        y='본인이 낸 교육비의 35%만 지원받아요.'
        self.assertTrue(bf.scalar_errors(x,y))
        self.assertEqual(bf.fix_base(x,y),'교육비 가운데 본인이 내는 몫인 35%만 지원받아요.')
        for s in ('근로자가 부담한 금액의 35% 지원','근로자 부담금(35%)은 제외','회사 부담금(35%) 지원','근로자 부담액(35%) 중 35% 지원'):
            self.assertEqual(bf.fix_base(s,y),y)
        self.assertFalse(bf.scalar_errors('본인이 낸 교육비의 35% 지원',y))

    def test_cause(self):
        x='1월 지진 피해로 인해 대피지역으로 지정된 곳'
        mark=bf.cause(x)
        narrowed=bf.narrow(mark,'대피지역은 10%를 더 지원받아요.')
        self.assertIn('1월',narrowed)
        self.assertFalse(bf.cause_missing(mark,narrowed))
        self.assertTrue(bf.cause_missing(mark,'11월 지진으로 대피지역에 10%를 더 지원해요.'))
        self.assertFalse(bf.cause_missing(mark,'일반 접수는 15일이에요.'))
        self.assertTrue(bf.cause_missing(mark,'1월 대피지역은 10%를 지원해요.'))

class LinePlacement(unittest.TestCase):
    def test_canvas_agreement(self):
        src='  지역 회원에 한함\n    ,      ,   \n  교육 제공'
        words=[dict(box=[.08,.1,.21,.119],text='지역'),dict(box=[.24,.13,.26,.15],text=','),dict(box=[.48,.13,.50,.15],text=',')]
        line=dict(box=[.08,.13,.58,.02],text='조합원, 보호자, 자원봉사자',confidence=.98)
        alt=dict(line,box=[.081,.129,.58,.021])
        def check(a,b):
            return visual.fill_inline(src,words,[a],[b])[0]
        self.assertIn('보호자',check(line,alt))
        for c in [dict(text='조합원, 청소년, 자원봉사자'),dict(confidence=.79),dict(box=[.1,.4,.58,.02])]:
            self.assertEqual(check(line,dict(alt,**c)),src)
        self.assertEqual(visual.fill_inline(src,words[1:],[line],[alt])[0],src)
        self.assertEqual(visual.fill_inline(src,words+[dict(words[-1],text='아님')],[line],[alt])[0],src)

    def test_geometry(self):
        def unit(text,box):
            return dict(text=text,page=1,page_geometry=dict(width=590),layout_evidence=[dict(text=text,bbox=box)])
        a=unit('○ 공사를 진행하는 곳에서는 안전 점검 대상에 해당하',[40,40,519,56])
        b=unit('는 시설만 신고하면 됩니다.',[67,61,318,77])
        def join(**kw):return visual.connect_paragraphs({'p':a,'q':dict(b,**kw)})
        self.assertEqual(len(join()),1)
        self.assertEqual(join()['p']['joined_lines'],2)
        for changed in [dict(page=2),dict(ocr={'stage':'mixed'}),dict(layout_cells=[dict(bbox=[58,59,365,90])]),dict(column=1)]:
            self.assertEqual(len(join(**changed)),2)
