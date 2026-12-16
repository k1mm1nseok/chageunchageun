import unittest
from decision_guard import polarity_errors
from column_permissions import paired,roles
class ScopeTable(unittest.TestCase):
    def test_two_predicates(self):
        q='기한: 6월 1일\n이용 가능 항목: 도구반납만 가능 (옥외반납함 이용)\n이용 불가 항목: 실습장 포함 연구실 전체 이용 불가, 장비 전면 중단'
        t='연구실 전체가 문을 닫아요. 실습장과 장비는 이용할 수 없지만, 도구는 옥외반납함으로 반납할 수 있어요.'
        self.assertFalse(polarity_errors(q,t))
        for bad in ['실습장은 이용할 수 없어요.',t.replace('실습장','옥외반납함'),t.replace('반납할 수 있','반납할 수 없'),t.replace('옥외반납함으로','도서실로')]:
            self.assertTrue(polarity_errors(q,bad))
        self.assertTrue(polarity_errors(q,'실습장은 이용할 수 있어요. 옥외반납함은 이용할 수 없어요.'))
    def test_ambiguous(self):
        q='이용 가능 항목: 회의실, 서류수령 가능\n이용 불가 항목: 전시실, 실습실'
        t='전시실은 이용할 수 없어요. 회의실에서 서류를 수령해 주세요.'
        self.assertTrue(paired(q,t)[0])
        self.assertFalse(paired(q+chr(10)+q,t)[0])
        self.assertFalse(paired(q.replace('서류수령','예약자만 수령'),t)[0])
        self.assertFalse(paired(q,'전시실은 이용할 수 없어요. 서류 수령에 대해 문의하세요.')[0])
        self.assertTrue(paired(q,'회의실은 이용할 수 없어요. 서류는 우편으로 받을 수 있어요.')[1])
        self.assertFalse(paired(q,'전시실은 이용할 수 없어요. 서류를 수령할 수 있는지 문의해요.')[0])
    def test_actors(self):
        q='신청 자격은 기관 및 담당자 신청 가능. 개인 신청 불가'
        t='개인은 신청할 수 없어요. 소속 기관의 담당자가 신청해야 해요.'
        self.assertTrue(roles(q,t)[0]);self.assertFalse(polarity_errors(q,t))
        self.assertTrue(polarity_errors(q,t.replace('기관의 담당자','학교 관리인')))
        self.assertTrue(polarity_errors(q,t.replace('개인은 신청할 수 없어요.','개인은 신청할 수 있어요.')))
        self.assertFalse(roles(q,t.replace('해야','하지 않아도 돼'))[0])
        self.assertTrue(polarity_errors(q,'담당자가 신청할 수 없어요. 개인이 신청할 수 있어요.'))
