from unittest import TestCase
from types import SimpleNamespace as S
from ruled_tables import same_header,fits,reunited,continuous

class Table:
    def __init__(self,rows,raw):
        self.rows=[S(cells=row)for row in rows];self.raw=raw
        a,b,c,d=zip(*(x for row in rows for x in row if x))
        self.bbox=(min(a),min(b),max(c),max(d))
    def extract(self):return self.raw
class JoinedTest(TestCase):
    def setUp(self):
        rows=[[(10,10,150,25),None,(150,10,240,25)],
              [(10,25,75,55),(75,25,150,40),(150,25,240,40)],
              [None,(75,40,150,55),(150,40,240,55)]]
        data=[['이용 구분',None,'금액'],['오전','개인','200원'],[None,'단체','300원']]
        self.r=Table(rows,data)
        self.header=Table([[rows[0][0],rows[0][2]]],[['이용 구분','금액']])
        self.body=Table([[rows[1][1]],[rows[2][1]]],[['개인'],['단체']])
        self.hs=[(10,y,240)for y in (10,25,55)]+[(75,40,240)]
        self.vs=[(150,10,25),(150,25,55),(75,25,55)]
        cells={c:s for r,d in zip(rows,data)for c,s in zip(r,d)if c}
        self.p=S(chars=[dict(text=s,x0=c[0]+3,x1=c[2]-3,top=c[1]+2,bottom=c[3]-2)for c,s in cells.items()],
                 crop=lambda c:S(extract_text=lambda:cells[c]))
    def proof(self):
        return fits(self.p,self.header,self.body,self.r,self.hs,self.vs)
    def test_verified(self):
        self.assertTrue(same_header(self.header,self.body))
        self.assertTrue(self.proof())
    def test_no_separator(self):
        self.vs.pop(0)
        self.assertFalse(self.proof())
        self.assertFalse(continuous([(3,15),(21,33)],3,33))
    def test_narrow_footer(self):
        self.hs.pop()
        self.assertFalse(self.proof())
    def test_lost_text(self):
        self.p.chars.append(dict(text='0',x0=221,x1=229,top=30,bottom=38))
        self.assertFalse(self.proof())
    def test_wrong_heading(self):
        self.header.raw[0][1]='참가 조건'
        self.assertFalse(self.proof())
    def test_old_shape(self):
        self.body.bbox=(64,25,127,55)
        self.assertFalse(same_header(self.header,self.body))
