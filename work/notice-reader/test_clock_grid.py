from types import SimpleNamespace
import unittest
import clock_grid as g

def sample():
    # Synthetic classroom schedule, unrelated to any source document.
    head=['교실','시간 구분','정규 수업','연습 시간']
    rows=[head]+[['본관',f'{i}',f'{i:02d}:15',f'{i+1:02d}:55']for i in range(9,15)]
    t=SimpleNamespace(bbox=(0,0,400,len(rows)*15),columns=[None]*4,
      rows=[SimpleNamespace(cells=[(100*j,15*i,100*(j+1),15*(i+1))for j in range(4)])for i in range(len(rows))])
    # Include additional rows so a large clock matrix can be identified.
    for i in (15,16,17):
        k=len(rows);rows.append(['별관',str(i),f'{i:02d}:15',f'{i+1:02d}:55'])
        t.rows.append(SimpleNamespace(cells=[(100*j,15*k,100*(j+1),15*(k+1))for j in range(4)]))
    t.bbox=(0,0,400,len(rows)*15)
    t.extract=lambda:rows
    return t,rows

class Grid(unittest.TestCase):
    def test_data(self):
        t,r=sample();x=g.read_table(t,1);self.assertEqual(x['grid'][0]['rows'],r[1:])
        self.assertEqual(g.projection(x['grid'][0],3)['fields'][2],('정규 수업','12:15'))
    def test_body_overlap(self):
        t,r=sample();t.rows[2].cells[0]=(0,30,200,45)
        self.assertFalse(g.read_table(t,1))
    def test_references(self):
        t,r=sample();x=g.read_table(t,1);s=x['transcript']
        self.assertEqual(g.match_lines('머리말\n'+s+'\n뒤에 있는 조건',x),(1,11))
        self.assertIsNone(g.match_lines(s.replace('10:15','10:25'),x))
        self.assertIsNone(g.match_lines(s.replace('10:15','10:51'),x))
        self.assertIsNone(g.match_lines(s+'\n'+s,x))
    def test_grid_preserves_rest(self):
        t,r=sample();x=g.read_table(t,1)
        passages={'p1.1':dict(page=1,text='행사 안내\n'+x['transcript']+'\n민간인 출입 금지')}
        g.register([x],passages,set())
        self.assertIn('09:15',passages['p1.1']['text'])
        self.assertEqual('행사 안내\n민간인 출입 금지',passages['p1.1']['non_grid_text'])
        import general_reader
        u=general_reader.units_from(passages)
        self.assertTrue(any('출입 금지'in m['text'] for m in u.values()))
        self.assertEqual(9,len([n for n in u if ':t' in n]))
    def test_independent(self):
        t,r=sample();x=g.read_table(t,1)
        p={'r':dict(page=1,text=x['transcript'],ocr=True)}
        g.register([x],p,set());self.assertNotIn('grid_ref',p['r'])
        p={'r':dict(page=1,text=x['transcript'][:-1])}
        g.register([x],p,set());self.assertNotIn('grid_ref',p['r'])
    def test_lossless_transport(self):
        u={};rows={};names=['과정','회차','시작','종료']
        for i in range(8):
            vals=['수행평가',str(i+1),'10:00','10:40']
            u[str(i)]=dict(clock_verified=True,table_cells=dict(columns=names,cells=vals))
            rows[i+1]='\n'.join(k+': '+v for k,v in zip(names,vals))
        b=SimpleNamespace(raw={i:dict(i=i)for i in rows},labels=rows,payload={})
        g.encode(b,u,list(u))
        for n,record in b.payload['sources'].items():
            keys=b.payload['clock_headers'][record[0]]
            self.assertEqual('\n'.join(k+': '+v for k,v in zip(keys,record[1:])),rows[n])
