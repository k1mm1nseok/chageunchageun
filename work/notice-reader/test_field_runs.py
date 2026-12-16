import unittest
from field_runs import read,split,slim
class TestFieldRuns(unittest.TestCase):
    lines='◇ 승강기 운행 안내\nm 사용기간 : 3월 4일부터 5월 말까지\nm 사용 시간 : 10시부터 19시까지 (일요일 제외)\nm 장소 : 본관 2층'
    def test_siblings(self):
        for mark in ['m','◯','\uf011','‣','⦁','Ÿ']:
            t=self.lines.replace('m',mark)
            blocks=list(read([t],{}))
            self.assertEqual(len(blocks),3)
            self.assertEqual(slim(''.join(blocks)),slim(t))
            self.assertIn('일요일 제외',blocks[1])
            self.assertTrue(blocks[0].startswith('◇'))
    def test_scopes(self):
        for x in [self.lines.replace('안내','다음 중 하나 이상'),self.lines.replace('일요일 제외)','일요일 제외'),
                  self.lines.replace('장소','사용기간'), self.lines.replace('장소','다만 장소'),
                  self.lines.replace('장소 :','단, 아래에 해당할 때'),self.lines.replace('m ','A ')]:
            self.assertFalse(split(x))
        for key in ('table_context','unresolved_columns','column','ocr','layout_cells','grid_ref','extraction_warnings'):
            self.assertEqual(list(read([self.lines],{key:True})),[self.lines])
    def test_indent(self):
        s=self.lines.replace('\nm 장소','\n 차고\nm 장소')
        heads=[dict(text=v,bbox=[80,30*i,200,30*i+20])for i,v in enumerate(self.lines.splitlines())if i]
        p=dict(layout_evidence=heads+[dict(text='차고',bbox=[10,65,50,80])])
        self.assertEqual(list(read([s],p)),[s])
    def test_sublist(self):
        s='◯ 채용요건:\n    Ÿ 자격 증명이 필요합니다.\n    Ÿ 2년 경력도 필요합니다.\n◯ 인원: 2명(주말 1명, 평일 1명)'
        parts=split(s)
        self.assertEqual(len(parts),2)
        self.assertIn('자격 증명',parts[0])
        self.assertIn('2년 경력',parts[0])
    def test_scoped_lead(self):
        s='(단, 두 달까지 연장 가능)\n'+self.lines.split('\n',1)[1]
        self.assertEqual(split(s)[0],'(단, 두 달까지 연장 가능)')
class PrintedNotes(unittest.TestCase):
    def layout(self,s):
        return dict(layout_evidence=[dict(text=t.strip(),bbox=[35,18*i,320,18*i+13])for i,t in enumerate(s.splitlines())])
    def test_numbered(self):
        before='☞ 위 예시의 경우 어린이실만 문을 닫습니다.'
        s=before+'\n (안내 1) 작은 도서관을 이용하려면 방문 전 예약이 필요합니다.\n (안내 2) 몸이 불편하면 도서관 직원에게 신청을 부탁할 수 있습니다.'
        pieces=list(read([s],self.layout(s)))
        self.assertEqual(len(pieces),3)
        self.assertEqual(pieces[0],before)
        self.assertEqual(slim(s),slim(''.join(pieces)))
        for v in [s.replace('안내','사례'),s.replace('안내 2','안내 4'),
                  s.replace(before,'다음 중 하나'),s.replace('안내 2','조건 2')]:
            self.assertEqual(list(read([v],self.layout(v))),[v])
    def test_relationship(self):
        import field_runs as fr
        s='✔ 교재를 빌리려면 자신이 듣는 강좌를 선택하세요.\n✔ 학생 본인의 수강증이나 등록 확인서를 가져오세요.\n   ⇒ 위 사항들을 확인한 뒤 담당자가 책을 빌려드립니다.'
        parts=list(read([s],self.layout(s)))
        self.assertEqual(len(parts),2)
        self.assertEqual(slim(s),slim(''.join(parts)))
        units={i:dict(text=t,source='p1',kind='text')for i,t in enumerate(parts)}
        d={};fr.advise(d,units,{0:[13],1:[14,15]},set(units))
        self.assertEqual(d['여러문장에이어진설명']['groups'],[[[13],[14,15]]])
        units[1]['source']='p2'
        d={};fr.advise(d,units,{0:[13],1:[14]},set(units))
        self.assertFalse(d)
        z=s.replace('✔ 학생','시설 사용  ✔ 학생')
        self.assertEqual(list(read([z],self.layout(z))),[z])
        for z in [s.replace('강좌','다음 중 하나'),s.replace('학생','다만 학생')]:
            self.assertEqual(list(read([z],self.layout(z))),[z])
