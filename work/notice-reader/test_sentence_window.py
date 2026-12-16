import unittest
import sentence_window as sw
import verified_repairs
class Window(unittest.TestCase):
    def setUp(self):
        self.first='인터넷에서 바로 신청할 수 있어요.'
        self.mid='같은 날에 수수료를 납부해야 해요.'
        self.last='다만, 금요일에는 오후 3시까지 신청하세요.'
        self.t=' '.join((self.first,self.mid,self.last))
        self.job=dict(n=1,style=0,line={'t':self.t},hard=['납부'])
        self.guide=sw.offer(self.job,dict(t=self.t,ids=[2]))
    def test_address(self):
        self.assertEqual(self.guide['t'],self.mid)
        self.assertEqual(self.guide['before'].strip(),self.first)
        self.assertEqual(self.guide['after'].strip(),self.last)
        self.assertEqual(self.guide['ids'],[2])
        self.assertEqual(sw.apply(self.job,self.mid.replace('납부','내')),self.t.replace('납부','내'))
    def test_fail_closed(self):
        for x in ['같은 날에 수수료를 내도 돼요.','당일에는 수수료를 낼 필요가 없어요.','다음 날 수수료를 내야 해요.',
                  '같은 날 수수료 3천 원을 내야 해요.','수수료를 내야 해요. 같은 날 수수료를 내야 해요. 금요일에는 신청하세요.',
                  '같은 날 수수료를 내야 해요. 담당자에게 문의하세요.',self.t,'',self.mid]:
            row=verified_repairs.unpack({'answers':{'1':{'wording':x}}},[self.job],None)
            self.assertFalse(row['edits'],x)
            self.assertIn(1,row['unclear'])
    def test_preserve(self):
        for a,b in [('10명 이상이면 언제나 면제돼요.','10명 미만이면 면제돼요.'),
                    ('직접 받아야 해요.','직접 받아도 돼요.'),
                    ('1회 또는 2회 내야 해요.','1회에 2번 내야 해요.'),
                    ('지금부터 1인당 5명까지 신청해요.','지금부터 1인당 5세까지 신청해요.')]:
            self.assertFalse(sw.safe(a,b))
    def test_keep_boundaries(self):
        text='마감일은 2027. 1. 5.이에요. “나는 가요. 너는 와요.”라고 써요. 2.5%를 내야 해요.'
        self.assertEqual([text[a:b]for a,b in sw.ranges(text)],['마감일은 2027. 1. 5.이에요.','“나는 가요. 너는 와요.”라고 써요.','2.5%를 내야 해요.'])
        self.assertIsNone(sw.choose(self.mid))
        self.assertIsNone(sw.choose('처음부터 보세요. 다음 장을 열어 주세요.'))
