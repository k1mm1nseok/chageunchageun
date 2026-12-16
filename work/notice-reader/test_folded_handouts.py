from unittest import TestCase
from panel_flow import broad_spread,blocks,column_of,compact
def setup(columns=4,cover=-1):
 lines=[]
 for side in range(columns):
  for i in range(20 if cover!=side else 5):
   t='이용 안내'if i==0 else '수업 전에 모여서 신청서를 작성해 주세요.'
   size=9
   if cover==side:
    t=('새소식','생활 속','지원제도','알아보기','사무실')[i]
    size=(9,24,30,19,10)[i]
   l=side*315+34;b=i*30+7
   lines.append(dict(text=t,bbox=[l,b,l+200,b+size]))
 return [lines,315*columns,680,'\n'.join(q['text']for q in lines),[]]
class Folded(TestCase):
 def test_four_to_six(self):
  for n in range(4,7):
   args=setup(n)
   plan=broad_spread(*args)
   self.assertEqual(plan['fold_count'],n)
   self.assertEqual(plan['verified_glyph_count'],len(compact(args[3])))
   self.assertEqual(column_of([350,0,512,70],plan),2)
   self.assertFalse(column_of([233,0,512,70],plan))
   self.assertEqual({v['column'] for t,v in blocks(plan)},set(range(1,n+1)))
 def test_cover_not_last_largest_word(self):
  for side in [0,1,3]:
   plan=broad_spread(*setup(4,side))
   chunks=blocks(plan)
   self.assertEqual(chunks[0][1]['panel_heading'],'생활 속\n지원제도\n알아보기')
   self.assertEqual(chunks[0][1]['column'],side+1)
   self.assertEqual(len([t for t,d in chunks if 'panel_heading'in d]),1)
   self.assertTrue(all('print_span'in d for _,d in chunks))
 def test_obstacle(self):
  a=setup();a[-1]=[[600,50,870,80]]
  self.assertIsNone(broad_spread(*a))
 def test_native_disagreement(self):
  a=setup();a[3]=a[3].replace('수업','예약',1)
  self.assertIsNone(broad_spread(*a))
 def test_crossed(self):
  a=setup();a[0][1]['bbox'][2]=548
  self.assertIsNone(broad_spread(*a))
 def test_numeric_or_thin(self):
  a=setup()
  for l in a[0]:l['text']='35,000 20 50,000'
  a[3]='\n'.join(l['text']for l in a[0])
  self.assertIsNone(broad_spread(*a))
  a=setup()
  for row in a[0]:
   if row['bbox'][0]<315:row['bbox'][2]=311
  self.assertIsNone(broad_spread(*a))
