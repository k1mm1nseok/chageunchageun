import unittest
import paired_criteria as p,reading_map as rm
def unit(src,i=1,**props):return dict(kind='text',source='p'+str(i),page=i,text=src,**props)
class TestLink(unittest.TestCase):
    def setUp(self):
        self.x={'a':unit('확인서 및 요청서를 모두 제출해야 함.'),
                'b':unit('확인서·요청서 신청 창구 방문 접수',3)}
        p.index(self.x)
        self.read='확인서나 요청서를 창구에 내야 해요.'
    def test_selected(self):
        self.assertEqual(p.resolve(self.read,['b'],self.x)[:2],('확인서와 요청서를 창구에 내야 해요.',['a']))
        self.assertTrue(p.notes(self.x,{'a':[1],'b':[5]},{'b'}))
    def test_no_other_topic(self):
        self.x['a']['section_owner']='a'
        p.index(self.x)
        self.assertEqual(p.resolve(self.read,['b'],self.x)[0],self.read)
    def test_local_exception(self):
        for s in ['다만 확인서와 요청서 중 하나로 접수','확인서와 요청서 제출 면제','확인서 또는 요청서 작성']:
            self.x['b']['text']=s;p.index(self.x)
            self.assertEqual(p.resolve(self.read,['b'],self.x)[0],self.read)
    def test_ambiguity(self):
        for src in ['확인서와 요청서','확인서와 요청서가 필요할 수도 있음','확인서와 요청서를 모두 제출하지 않아도 됨']:
            self.x['a']['text']=src;p.index(self.x)
            self.assertEqual(p.resolve(self.read,['b'],self.x)[0],self.read)
    def test_choice(self):
        d={'x':unit('예약증 또는 출입증 중 하나를 보여주세요')}
        p.index(d)
        self.assertEqual(p.resolve('예약증과 출입증을 보여주세요.',['x'],d)[0],'예약증 또는 출입증을 보여주세요.')
        original='여기서는 예약증과 출입증을 모두 낼 필요가 없어요.'
        self.assertEqual(p.resolve(original,['x'],d)[0],original)
    def test_transparent(self):
        a,b=rm.inspect(dict(t=self.read,role='준비물',support=[dict(i=2,q='확인서·요청서 신청 창구 방문 접수')]),list(self.x),self.x)
        self.assertFalse(b)
        self.assertEqual(a['text'],'확인서와 요청서를 창구에 내야 해요.')
        self.assertEqual({s['page']for s in a['spans']},{1,3})
    def test_incorrect_sense(self):
        d={'x':unit('주소불명 및 거주불명 (두 가지 모두 충족)',ocr=True)}
        p.index(d);self.assertNotIn('explicit_pair',d['x'])
        d={'x':unit('신청자는 주소불명 및 거주불명 (두 가지 모두 충족)'),'y':unit('대리인은 주소불명·거주불명 증명')}
        p.index(d);self.assertNotIn('explicit_pair',d['y'])
