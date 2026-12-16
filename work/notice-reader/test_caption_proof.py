import unittest,reading_map,cover_proof

def check(t,pre=False,table=None):
    q='■ 공공 지원법 시행규칙 [별지 제12호서식]'
    ps={};u={}
    for i,lines in enumerate([[(q,[65,40,215,49])],t]if pre else [t]):
        name='p1.'+str(i+1)
        text='\n'.join(k for k,b in lines)
        ps[name]=dict(page=1,page_geometry=dict(width=600,height=840),text=text,
                      layout_evidence=[dict(text=k,bbox=b)for k,b in lines])
        u[name+'a']=dict(source=name,kind='text',page=1,text=text)
    if table:
        ps[name]['table_context']=[table]
        u[name+'a']['kind']='table_row'
    r=dict(title='공문서 쉬운 안내',passages=ps)
    cover_proof.enhance(r,list(u),u,reading_map)
    return r.get('printed_title',{})

class CaptionProof(unittest.TestCase):
    def form(self):
        return [('( 년 도 ) 이용료에 관한',[185,68,391,84]),('신청인 이름',[424,71,520,80]),
                ('지원금 청구서',[205,84,367,100]),('[ ] 신규, [ ] 재신청',[200,106,376,116])]
    def test_aligned(self):
        hits=check(self.form(),True)
        self.assertEqual(hits['text'],'이용료에 관한 지원금 청구서')
        self.assertEqual([e['quote']for e in hits['spans']],['이용료에 관한','지원금 청구서'])
    def test_different_column(self):
        lines=self.form()
        lines[2][1][0]=99
        self.assertFalse(check(lines,True))
    def test_unmarked(self):
        self.assertFalse(check(self.form()))
    def test_duplicate(self):
        lines=self.form()
        lines.append(('지원금 청구서',[86,180,200,190]))
        self.assertFalse(check(lines,True))
    def table(self,title,headers=None):
        return check([(title,[165,66,415,77]),('연수원 앞 9시',[125,95,211,105])],
                     table=dict(header_boxes=headers or[[55,60,525,80]],columns=[title,title],
                     rows=[['연수원 앞','9시'],['터미널 앞','10시']]))
    def test_table_heading(self):
        self.assertEqual(self.table('4호선(순환/동쪽)')['text'],'4호선(순환/동쪽)')
    def test_row_head(self):
        self.assertFalse(self.table('시설 요금표',[[55,60,300,80],[300,60,525,80]]))
    def test_cell(self):
        self.assertFalse(self.table('구분 및 종류'))
