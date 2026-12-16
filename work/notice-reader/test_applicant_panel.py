import unittest,applicant_panel as ap,reading_map as rm
from test_form_fields import row
class Documents(unittest.TestCase):
    def test_scoped(self):
        unit=row('도서관 대출증 재발급','1. 재학증명서\n2. 본인 사진 1장','1,400원')
        other=row('출입증 신규 신청','1. 재학증명서\n2. 본인 사진 1장','1,800원')
        k=['p4:t0r0','p4:t0r1'];units=dict(zip(k,(unit,other)))
        valid=[dict(role='할 일',text='받을 사람을 확인하세요.',spans=[])]
        out=ap.complete(valid,units,k,rm)
        self.assertEqual(len(valid),2,out);doc=valid[1]
        self.assertIn('대출증 재발급',doc['text']);self.assertIn('출입증 신규',doc['text'])
        self.assertIn('본인 사진 1장',doc['text'])
        self.assertNotIn('가입',doc['text']);self.assertNotIn('1,800',doc['text'])
        self.assertEqual(len(doc['spans']),2)
        for s in doc['spans']:
            self.assertIn(s['quote'],units[s['id']]['text'])
            self.assertNotIn('담당공무원',s['quote'])
        self.assertFalse(ap.complete(valid,units,k,rm))
    def test_no_invented_supplies(self):
        for z in ['신분증 또는 재학증명서','미성년인 경우에만 신분증','1. 신분증\n3. 여행자 증명서','신분증 ※ 만 15세 이하는 제외','교직원 신분증, 미해당','이력서, 원본 1부 ※ 사본 불가','신청서 대신 확인서']:
            self.assertFalse(ap.unpack(z),z)
        for v in [row('차량 등록','운전면허증 및 사진 1장','7,000원','신청인이 추가 제출'),
                  dict(row('회원증 발급','여권 및 사진 1장','2,000원'),layout_boxes=[])]:
            self.assertFalse(ap.parts(v))
    def test_months_and_notes(self):
        q='1. 여권\n2. 접수일 전 3개월 이내에 촬영된 사진(3cm×4cm) 2장\n※ 여권은 확인 후 반환합니다.\n※ 대리 신청 시: 위임장 및 대리인 신분증'
        items,notes=ap.unpack(q)
        self.assertIn('접수일 전 3개월 안에 찍은 사진(3cm×4cm) 2장',items)
        self.assertIn('확인한 뒤',notes[0]);self.assertIn('대신 신청하는 사람의 신분증',notes[1])
        self.assertFalse(ap.unpack(q+' 또는 대리인 등록증'))
