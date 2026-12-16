import unittest, tempfile
from pathlib import Path
import reading_sources as rs,reading_map as rm,guide_protocol as transport,decision_scope as ds,second_read
from fact_checks import normalize,dates,check_facts
from test_physical_reading import unit
from unittest.mock import patch
import service
def check(src,text):
    return rm.inspect(dict(role='할 일',t=text,support=[dict(i=1,q=src)]),['u'],dict(u=unit(src)))
class DecisionTests(unittest.TestCase):
    def test_alternative_by_agency(self):
        src='(신청센터 – 온라인/방문 신청) (상담기관 - 방문 신청)'
        self.assertTrue(ds.errors(src,'신청센터와 상담기관은 방문 신청이에요.'))
        self.assertFalse(ds.errors(src,'신청센터는 온라인이나 방문 신청이 되고, 상담기관은 방문 신청이에요.'))
        self.assertFalse(ds.errors(src,'상담기관은 방문 신청이에요.'))
    def test_topic_vs_obligation(self):
        src='준수사항 (별도 지침 참고)\n가. 보험 가입\n나. 자료의 제작 및 배포'
        self.assertTrue(ds.errors(src,'자료를 만들고 배포해야 해요.'))
        self.assertFalse(ds.errors(src,'자료를 배포할 때는 지침을 따라야 해요.'))
        self.assertFalse(ds.errors(src+'\n반드시 배포해야 한다.','배포해야 해요.'))
    def test_address(self):
        self.assertTrue(ds.errors('관리자 귀하','받는 사람에는 관리자를 적으세요.'))
        self.assertFalse(ds.errors('관리자 귀하','관리자에게 신청서를 내요.'))
    def test_qualifier_scope(self):
        s='성명 / 영문 성명 (영문신청서 신청 시에만 적습니다)'
        self.assertTrue(ds.errors(s,'영문 신청서를 쓸 때만 영문 성명과 성명을 적으세요.'))
        self.assertFalse(ds.errors(s,'영문 신청서를 쓸 때만 영문 성명을 적으세요.'))
    def test_arrival_proof(self):
        src='기한까지 도착한 자료에 한하여 접수합니다.'
        self.assertEqual(check(src,'기한까지 자료가 도착해야 접수돼요.')[1],[])
        self.assertIn('scope',check(src,'기한까지 보내야 접수돼요.')[1])
        self.assertIn('scope',check(src,'도착해야 접수돼요.')[1])
    def test_pay_is_not_a_ban(self):
        self.assertEqual(check('매주 임금지급','매주 임금을 줘요.')[1],[])
        self.assertIn('polarity',check('임금지급 지연 금지','늦게 임금을 줘도 돼요.')[1])
    def test_negation(self):
        self.assertEqual(check('통로로 진입 금지','통로로 들어가지 말고 돌아가세요.')[1],[])
        self.assertIn('polarity',check('통로로 진입 금지','통로로 들어가세요.')[1])
    def test_multi_calendar(self):
        self.assertEqual(dates(normalize('지급일(03.16, 09.24.) 기준')),{(None,3,16),(None,9,24)})
        self.assertFalse(dates(normalize('그 값(03.16, 09.24)으로 정함')))
        self.assertFalse(dates(normalize('지급일(02.30,09.14)')))
    def test_broken_calendar_needs_clock(self):
        self.assertFalse(dates(normalize('연 8.12(  )%')))
        self.assertEqual(dates(normalize('접수 8.12(  ) 12:30')),{(None,8,12)})
        self.assertEqual(dates(normalize('접수 9.30( 목 ) 14:00')),{(None,9,30)})
        self.assertTrue(check_facts('9월 30일 오후 3시','9.30( 목 ) 14:00'))
    def test_head_after_a_carve_out(self):
        raw='단, 참여 학생은 한 가지만 골라야 합니다.\n ○ 참가 제외 대상'
        vs=rs.spans(raw)
        self.assertEqual(''.join(map(ds.flat,vs)),ds.flat(raw))
        self.assertEqual(len(vs),2)
        self.assertEqual(rs.spans(raw,table=True),[raw])
    def test_headcount(self):
        self.assertFalse(check_facts('4~7명 정도','4~7인 내외'))
        self.assertTrue(check_facts('4~8명 정도','4~7인 내외'))
    def test_price_denom(self):
        self.assertFalse(check_facts('계약 1건당 10만원','개별 계약별 10만원'))
        self.assertTrue(check_facts('계약 1건당 10만원','계약 합계 10만원'))
    def test_second_reader_gated(self):
        self.assertFalse(second_read.worth({1:'신청 방법',2:'별지로 냅니다.'}))
        self.assertTrue(second_read.worth({j:'신청과 방문.'*15 for j in range(8)}))
        b=rs.AddressBook({'a':unit('제출 대상')},['a'],{'sources':{1:'제출 대상'}},[])
        a=dict(role='조건',t='조합원만 내요.',ids=[1])
        x=dict(a,ids=[678]); y=dict(a,t='서명도 필요해요.')
        self.assertEqual(second_read.propose([a],[x,a,y],b,rm.ROLE),[a,y])
        self.assertTrue(rm.inspect(b.convert(x),['a'],{'a':unit('제출 대상')})[1])
    def test_no_remux_encrypted(self):
        with patch('service.subprocess.run') as run:
            with self.assertRaises(ValueError):service.matching_layout_copy(Path('input.pdf'),'Encrypted: yes',2,b'')
            run.assert_not_called()
    def test_not_release_alternate_without_confirmation(self):
        u={'x':unit('신청일은 2월 1일')}
        x={'purpose':'신청','title':[],'lines':[dict(t='신청일은 2월 1일이에요.',role='기간',support=[dict(i=1,q='*')])]}
        v=dict(title_ok=False,title_fix=[],ok=[],fix=[],doubt=[],missing=[])
        self.assertFalse(rm.resolve(x,v,u,['x'])['lines'])
