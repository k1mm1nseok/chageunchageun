import predicate_join as pj,unittest
class Joints(unittest.TestCase):
    def check(self,source,rendered,desired):
        self.assertEqual(pj.restore(source,rendered),desired)
        self.assertEqual(pj.restore(source,desired),desired)
        self.assertEqual(bool(pj.advice(source,rendered)),desired!=rendered)
    def test_both(self):
        self.check('장비가 충분하고, 담당자가 배치된 경우','장비가 충분하거나 담당자가 있으면 돼요.','장비가 충분하고 담당자가 있으면 돼요.')
    def test_either(self):
        self.check('신청을 취소하거나 수령지를 변경할 수 있습니다.','신청을 취소하고 수령지를 바꿀 수 있어요.','신청을 취소하거나 수령지를 바꿀 수 있어요.')
    def test_siblings(self):
        q='신청을 취소하고 수령지를 바꿔요.'
        for x in ('신청을 취소하거나 수령지를 바꿀 수 있다.\n신청을 취소하고 수령지를 바꾼다.',
                  '신청을 취소하거나 수령지를 바꿀 수 있다.\n신청을 취소하거나 수령지를 바꾼다.',
                  '신청을 취소하거나 접수 기간을 바꾼다.', '신청을 취소하거나, 주소도 변경한다.',
                  '신청을 취소하거나 수령지를 바꾸는 것 중 하나만 정해 주세요.',
                  '신청을 취소하거나. 수령지를 바꿔 주세요.',
                  '신청을 취소하거나\n○ 수령지를 바꾼다.', '신청을 취소하고 수령지를 바꾼다.'):
            self.check(x,q,q)
    def test_different_anchor(self):
        t='정보가 부족하거나 반납함이 가득 찬 경우예요.'
        self.check('정보가 부족하고, 평가가 달라요.',t,t)
    def test_context(self):
        t='둘 중 하나만 해당하면 돼요. 장비가 충분하거나 담당자가 배치된 팀이에요.'
        self.check('장비가 충분하고, 담당자가 배치된 팀',t,t)
        u='모임은 취소되지 않아요. 장비가 충분하거나 담당자가 배치된 팀이에요.'
        self.check('장비가 충분하고, 담당자가 배치된 팀',u,u.replace('하거나','하고'))
