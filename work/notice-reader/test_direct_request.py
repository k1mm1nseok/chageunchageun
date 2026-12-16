import unittest
import direct_request as dr
class Direct(unittest.TestCase):
    def test_coordination(self):
        for s,t in [
          ('안내원의 지도에 적극 협조하고, 무단 출입 금지 등 안전 규칙을 지켜 주시기 바랍니다.', '안내원의 안내에 협조해 주세요.'),
          ('명찰을 착용하고, 지정 구역 외 주차 금지 등 안내 사항을 지켜 주세요.', '명찰을 착용해 주세요.'),
          ('안전모를 착용하고, 무단 통행 금지 등 수칙을 지켜 주시기 바랍니다.', '안전모를 착용해 주세요.')]:
            self.assertTrue(dr.proof(s,t),s)
            self.assertFalse(dr.proof(s,t.replace('해 주세요','해야 해요')))
            self.assertFalse(dr.proof(s,t.replace('해 주세요','할 수 있어요')))
            self.assertFalse(dr.proof(s,'직원은 '+t))
            self.assertFalse(dr.proof(s,'다만 '+t))
            self.assertFalse(dr.proof(s.replace('하고,','하거나,'),t))
            self.assertFalse(dr.proof('점검하는 경우 '+s,t))
            self.assertFalse(dr.proof(s+' 미성년자는 제외합니다.',t))
    def test_shared_ban(self):
        for s in ['오토바이 이용, 자동차 이용 금지 등 준수 바랍니다.',
           '오토바이, 자동차 이용 금지에 협조해 주세요.',
           '오토바이 이용하고, 자전거 타는 것을 금지해 주세요.',
           '오토바이 이용하고, 자전거 대여 금지의 폐지에 협조 바랍니다.']:
            self.assertFalse(dr.proof(s,'오토바이를 이용해 주세요.'),s)
