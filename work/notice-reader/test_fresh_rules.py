import unittest
import progressive as pg
from fact_checks import normalize,check_facts
from general_reader import missing_anchors,units_from

def inspect(src,answer):
    units={'x':{'text':src,'kind':'text','source':'p','page':1}}
    return pg.verify(pg.row(['x'],'안내',answer),units,src)

class TestNewNotices(unittest.TestCase):
    def test_currency(self):
        self.assertFalse(inspect('연간 7백만 원 한도','연간 700만 원 한도예요.'))
        self.assertTrue(inspect('연간 7백만 원 한도','연간 70만 원 한도예요.'))
        self.assertNotEqual(normalize('1.2백만원'),normalize('1.200만원'))
        self.assertNotEqual(normalize('2억 3백만원'),normalize('2억 300만원'))
        self.assertFalse(check_facts('320천 원','320천원'))
    def test_space(self):
        self.assertFalse(inspect('정원 30%\x01이하','정원 30% 이하예요.'))
        self.assertTrue(inspect('정원 30%\x01미만','정원 30% 이하예요.'))
    def test_weekdays(self):
        src='2028. 2. 1.(화) ~ 2. 3.(목)'
        a='2028년 2월 1일부터 2월 3일까지예요.'
        self.assertFalse(inspect(src,pg.supply_weekday(src,a)))
        self.assertTrue(inspect(src,pg.supply_weekday(src,a.replace('1일','1일(수)'))))
        self.assertEqual(pg.supply_weekday(src+' ~ 2. 3.(금)','2월 3일'),'2월 3일')
        self.assertFalse(inspect(chr(96)+'28. 2. 1.(화)','’28년 2월 1일(화)'))
    def test_clock(self):
        self.assertFalse(inspect('평일 8~11시','평일 8시~11시예요.'))
        self.assertTrue(inspect('평일 8~11시','평일 9시~11시예요.'))
        self.assertEqual(normalize('8~11시간'),'8~11시간')
    def test_url(self):
        url='https://example.org/path/'
        self.assertFalse(missing_anchors(url,url+'에서 확인',''))
        self.assertTrue(missing_anchors(url,url+'에서/다른주소 확인',''))
    def test_copy_counter(self):
        self.assertFalse(inspect('510-1234\n 부서 안내','부서 안내 510-1234'))
        self.assertTrue(inspect('계약서 2부 제출','계약서 제출'))
    def test_role(self):
        self.assertTrue(inspect('운영시간 10시','매표소는 10시에 운영해요.'))
        self.assertFalse(inspect('매표소 운영시간 10시','매표소는 10시에 운영해요.'))
        self.assertTrue(inspect('문화관 교육팀','문의처는 문화관 교육팀이에요.'))
    def test_list(self):
        src='일정\n1. 일정 변경\n2. 안내 사항\n❍ 요금\n-신청 조건\n-20원'
        data=units_from({'a':dict(page=1,text=src)})
        self.assertEqual(len(data),5)
        self.assertTrue(list(data.values())[-1]['text'].endswith('-20원'))
    def test_excerpt(self):
        c=dict(missing_explanation=True,sources=['a'])
        src=dict(page=2,text='전문')
        self.assertEqual(pg.source_excerpt(c,{'a':src})[0]['text'],'전문')
        for k in ('ocr','table_context','unreadable_page','layout_cells'):
            self.assertFalse(pg.source_excerpt(c,{'a':dict(src,**{k:True})}))
        self.assertFalse(pg.source_excerpt(c,{'a':dict(src,text='예외'*600)}))
    def test_phone_ending(self):
        typo='전화는 02-800-1000이에\u0cd5.'
        self.assertEqual(pg.phone_ending(typo,'02-800-1000'),'전화는 02-800-1000입니다.')
        self.assertEqual(pg.phone_ending(typo,'02-800-1001'),typo)
        self.assertEqual(pg.phone_ending('1577-1234이에요.','1577-1234'),'1577-1234이에요.')
