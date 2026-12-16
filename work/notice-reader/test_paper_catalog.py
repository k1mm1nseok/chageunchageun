"""Numbered public-price lists in different shapes. No fixture references."""
import unittest
import paper_catalog as pc

def table(n=7,cost='단가',note='(단위 : 원)',title='도구 목록',repeat=False):
    def traces(strings,top):
        t=''.join(pc.tight(z)for z in strings)
        xs=[i*90+11+j*6 for i,z in enumerate(strings)for j,y in enumerate(pc.tight(z))]
        return dict(t=t,x=xs,end=[x+6 for x in xs],box=[min(xs),top,max(xs)+6,top+6])
    labels=['연번','품명',cost]
    pages=[];parts={}
    for j in range(2):
        lead=[[title+'('+str(n)+'개)'],[note]] if j==0 else []
        records=[[str(i+1),'공연 소품 '+chr(65+i),f'{i*1000+3400:,}']for i in range(j*5,min((j+1)*5,n))]
        cells=lead+([labels] if j==0 or repeat else [])+records
        rows=[traces(seq,7+i*10)for i,seq in enumerate(cells)]
        pages.append(dict(kind='layout_lines',page=j+1,width=300,height=140,printed_rows=rows))
        key='p'+str(j+1)
        parts[key]=dict(page=j+1,text='\n'.join('   '.join(x)for x in cells),page_geometry=dict(width=300,height=140))
        if j==0:parts[key]['layout_cells']=[dict(text=z,bbox=[i*90+8,25,i*90+98,35])for i,z in enumerate(labels)]
    return parts,pages

class PriceLists(unittest.TestCase):
    def test_prices_preserve_every_field(self):
        for n in range(6,11):
            p,z=table(n,repeat=n%2==0)
            x=pc.grid(p,z)
            self.assertEqual(len(x['entries']),n)
            self.assertEqual(x['entries'][5]['fields'],['6','공연 소품 F','8,400'])
            self.assertEqual(x['entries'][5]['page'],2)
            self.assertEqual(x['unit'],'원')
            self.assertEqual(x['columns'],dict(money=[2],name=1))
            self.assertEqual(len(x['headers']),1+int(n%2==0))
    def test_stop_if_the_page_has_no_valid_projection(self):
        p,z=table()
        for partial in [[],z[1:],z[:1]]:self.assertIsNone(pc.grid(p,partial))
        for key in ['unreadable_page','column','ocr','incomplete_extraction','extraction_warnings','table_context']:
            self.assertIsNone(pc.grid(dict(p,p2=dict(p['p2'],**{key:True})),z))
        self.assertIsNone(pc.grid(p,[z[0],dict(z[1],width=310)]))
        self.assertIsNone(pc.grid(p,[z[0],dict(z[1],printed_rows=z[1]['printed_rows'][1:])]))
    def test_mismatch_in_digit_unit_note_or_geometry(self):
        for prev,new in [('4,400','4,401'),('7개','6개'),('원','천원'),('공연','당일')]:
            p,z=table()
            p['p1']['text']=p['p1']['text'].replace(prev,new)
            self.assertIsNone(pc.grid(p,z))
        p,z=table()
        # Move the entire price into the neighbouring cell. All characters
        # still match; no amount may be assigned to the wrong column.
        line=z[1]['printed_rows'][0]
        for a in ['x','end']:
            line[a]=[x-70 if x>180 else x for x in line[a]]
        self.assertIsNone(pc.grid(p,z))
        p,z=table()
        z[1]['printed_rows'][1]['box'][1]=8
        self.assertIsNone(pc.grid(p,z))
    def test_source_safety(self):
        for options in [dict(cost='기준일'),dict(title='취소 비용표'),dict(note='단위 : 개'),
                        dict(cost='신청 비용'),dict(note='단위:원 선착순'),dict(title='제공 안내문'),
                        dict(note='원 단위 아님'),dict(note='※ 가 5개, 나 2개 (단위:원)')]:
            self.assertIsNone(pc.grid(*table(**options)))
        self.assertEqual(pc.grid(*table(note='단위:천원'))['unit'],'천원')
    def test_zero_rewriting_and_explicit_evidence(self):
        p,z=table()
        pc.attach(p,z)
        units,rows,guide=pc.prepare(p)
        self.assertFalse(rows['unit_issues'])
        self.assertEqual(guide['basis'],'printed_price_columns')
        self.assertEqual(len(rows['items'][0]['clauses']),7)
        self.assertEqual(rows['items'][0]['clauses'][-1]['direct_sources'],['p2'])
        p['p2']['text']+='\n※ 일부 수업은 별도 신청'
        self.assertIsNone(pc.prepare(p))
    def test_unknown_or_mixed_header(self):
        self.assertFalse(pc.groups(['구분','시설명','이용료','결정일']))
        self.assertFalse(pc.groups(['번호','성명','단가']))
        self.assertFalse(pc.groups(['번호','장비명','금액','금액']))
        self.assertTrue(pc.groups(['번호','강좌명','수강료']))
        self.assertTrue(pc.groups(['순번','시설명','어린이','성인']))
