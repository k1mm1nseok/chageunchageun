import unittest,copy
import press_face,reading_map
def sample(across=False):
    def line(t,x,y,r,h):return dict(text=t,bbox=[x,y,r,y+h])
    w,h=600,820
    def p(*lines):
        return dict(text='\n'.join(row['text']for row in lines),page=1,layout_evidence=list(lines),page_geometry=dict(width=w,height=h))
    head='새롭게 문을 여는 작은도서관'
    sub='이번 달부터 대출을 시작합니다'
    lead=[line(head,120,114,480,25),line(sub,116,144,484,25)]
    if across:lead=[line(head+' '+sub,61,117,539,25)]
    intro=line('도서를 빌릴 수 있는 곳을 알아보세요',90,179,500,13)
    copy=p(line('보도자료',240,55,360,16),line('별첨 도서관 이용 시간표',310,78,589,13))
    d={'a':copy,'b':p(*lead,intro),'c':p(*[line('도서관 공간을 소개하는 내용입니다',65,y,492,13) for y in range(226,492,32)])}
    def row(k,s):return dict(page=1,kind='text',source=k,text=s)
    u={'a1':row('a',copy['text'])}
    if across:u.update(b1=row('b',head),b2=row('b',sub))
    else:u.update(b1=row('b',head+'\n'+sub))
    u.update(b3=row('b',intro['text']),c1=row('c',d['c']['text']))
    return d,u,head,sub
def run(d,u,old=None):return press_face.recover(d,list(u),u,reading_map,old)
class Banner(unittest.TestCase):
    def test_one_or_two(self):
        for layout in (True,False):
            d,u,h,s=sample(layout)
            proposal=run(d,u)
            self.assertEqual(proposal['text'],h+' '+s)
            self.assertEqual(len(proposal['spans']),1+int(layout))
            prev=dict(text=h,spans=[dict(ref='b')])
            self.assertEqual(run(d,u,prev)['text'],h+' '+s)
            self.assertFalse(run(d,u,proposal))
    def test_competition(self):
        d,u,h,s=sample()
        self.assertFalse(run(d,u,dict(text='다른 행사 안내',spans=[dict(ref='a')])))
        item=d['c']['layout_evidence'][0]
        item['bbox'][-1]=item['bbox'][1]+26
        self.assertFalse(run(d,u))
    def test_ambiguity(self):
        d,u,_,_=sample(True)
        for field in ['source_quality','ocr','ambiguous_panel','diagram_context','extraction_warnings']:
            altered=copy.deepcopy(d);altered['b'][field]=True
            self.assertFalse(run(altered,u))
        u['b2']['text']='다른 문장'
        self.assertFalse(run(d,u))
    def test_masthead_and_attachments(self):
        d,u,_,_=sample(True)
        d['a']['extraction_warnings']=['표 확인']
        prev=dict(text='도서관 이용 시간표',spans=[dict(ref='a')])
        self.assertTrue(run(d,u,prev))
        d['a']['text']=d['a']['text'].replace('보도자료','')
        self.assertFalse(run(d,u,prev))
