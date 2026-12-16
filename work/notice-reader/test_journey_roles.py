from unittest import TestCase
from journey_roles import check,specific_turns
from visual_join import connect_paragraphs

class Junction(TestCase):
    def test_reverse(self):
        raw='중앙길에서 우회전, 새들길에서 좌회전 금지'
        text='새빛 사거리에서 중앙길 방향 우회전과 새들길 방향 좌회전이 금지돼요.'
        self.assertTrue(check(raw,text))
        fixed=specific_turns(raw,text)
        self.assertEqual(fixed,'새빛 사거리에서는 중앙길에서 우회전하거나 새들길에서 좌회전할 수 없어요.')
        self.assertFalse(check(raw,fixed))
        self.assertTrue(check(raw,'중앙길에서 좌회전할 수 없어요.'))
        self.assertTrue(check(raw,'새들길에서 오른쪽으로 돌지 마세요.'))
    def test_direction_left_only_when_explicit(self):
        t='문화로 방향으로 좌회전하세요.'
        for raw in ['문화로 방향 좌회전','문화로에서 좌회전, 반대편 문화로 방면 우회전','문화로 앞에서 좌회전','문화로에서는 좌회전 금지','문화로로 좌회전']:
            self.assertEqual(specific_turns(raw,t),t)
        self.assertTrue(check('시장길 쪽으로 우회전','시장길에서 우회전하세요.'))
        self.assertFalse(check('시장길로 우회전','시장길 방향 우회전'))
    def test_tail(self):
        head='기타 안내입니다.'
        start='○ 모집하는 인원이 많으므로 정해진 날짜에만 현장에서'
        end='안내하는 대로 접수하세요.'
        def line(t,x,y,r):return dict(text=t,bbox=[x,y,r,y+12])
        first=dict(text=head+'\n'+start,layout_evidence=[line(head,40,45,150),line(start,40,70,550)],page=2,page_geometry=dict(width=580))
        last=dict(text=end,layout_evidence=[line(end,59,95,313)],page=2)
        def merged(**kw):return connect_paragraphs({'a':first,'b':dict(last,**kw)})
        self.assertEqual(merged()['a']['text'],head+'\n'+start+'\n'+end)
        self.assertEqual(len(merged()['a']['layout_evidence']),3)
        for change in [dict(page=1),dict(ocr=True),dict(table_context=True),dict(layout_evidence=[line(end,40,95,313)])]:
            self.assertEqual(len(merged(**change)),2)
        first['layout_evidence'][0]['text']='다른 글자'
        self.assertEqual(len(merged()),2)
