from unittest import TestCase
from types import SimpleNamespace as Struct
from spread_geometry import frame_box,independent_frames

class Framed(TestCase):
    def test_rim(self):
        side=Struct(cells=[(30,12,530,16),(30,16,34,684),(34,16,526,684),(526,16,530,684),(30,684,530,688)])
        t=Struct(bbox=(30,12,530,688),rows=[side])
        self.assertEqual(frame_box(t,1080,700),list(t.bbox))
        side.cells.append((50,30,160,70))
        self.assertIsNone(frame_box(t,1080,700))
    def setUp(self):
        def build(x,t,h,y):
            b=[x,0,x+428,680]
            s=[dict(text=t,bbox=[x+10,7,x+310,h+7])]
            s.extend(dict(text='▶ 방문 시 필요한 서류',bbox=[x+15,i*28,x+260,i*28+13])for i in range(2,19))
            return s,dict(rim=b,tables=[b,[x+6,y,x+408,y+150]])
        a,p=build(10,'시설 이용 절차',15,116)
        b,q=build(480,'신청 방법 안내',30,230)
        self.data=([a,b],[p,q],900,720)
    def test_cover_and_interior(self):
        j,grids=independent_frames(*self.data)
        self.assertEqual(j,1)
        self.assertEqual(list(map(len,grids)),[1,1])
        self.data[0][1][0]['text']='변경 후 안내'
        self.assertFalse(independent_frames(*self.data))
    def test_not_two_matching_tables(self):
        self.data[0][0][0]['bbox'][3]=37
        self.assertFalse(independent_frames(*self.data))
    def test_identical_boxes_not_enough(self):
        self.data[0][0][3]['bbox'][2]=500
        self.assertFalse(independent_frames(*self.data))
