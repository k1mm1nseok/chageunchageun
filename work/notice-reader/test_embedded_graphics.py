from types import SimpleNamespace
import unittest
import embedded_graphics as ink

def photo(x,y,t,score=1,width=.15):
    return dict(text=t,box=[x,y,width,.018],confidence=score)
def paper(rows,body='로그인 후 신청 메뉴를 선택합니다.'):
    return {'p3.1':dict(page=3,text=body),'p3.2':dict(page=3,text='\n'.join(v['text'] for v in rows),supplemental_image=True,ocr_lines=rows,ocr=dict(mixed_native_ocr=True))}
parts=[dict(kind='layout_lines',page=3,embedded_panels=[[.1,.16,.8,.23],[.1,.41,.8,.26]])]
def examples():
    return [photo(.18,.2,'로그인'),photo(.65,.2,'비밀번호'),photo(.35,.24,'메뉴'),photo(.39,.25,'숨잉텀치',.3),photo(.3,.44,'추가정보'),photo(.35,.49,'접수기한 9월 30일',.5),photo(.27,.56,'버튼'),photo(.21,.60,'선택 후 확인')]
class Pictures(unittest.TestCase):
    def test_stripes(self):
        groups=ink.panels(SimpleNamespace(width=500,height=700,images=[dict(x0=40,x1=200,top=t,bottom=t+50) for t in (40,90,140,199)]))
        self.assertEqual(len(groups),2)
        self.assertAlmostEqual(groups[0][3],150/700)
    def test_new_block_same_order(self):
        rows=examples()
        source=paper(rows)
        before=source['p3.2']['text']
        ink.allocate(source,parts)
        self.assertEqual(list(source),['p3.1','p3.2','p3.3'])
        self.assertEqual('\n'.join(source[x]['text']for x in ['p3.2','p3.3']),before)
        self.assertEqual([v for p in source.values()for v in p.get('ocr_lines',[])],rows)
        units={k:dict(source=k,text=v['text'],source_quality=bool(v.get('ocr')))for k,v in source.items()}
        ink.annotate(units,source)
        self.assertNotIn('picture',units['p3.1'])
        self.assertEqual(units['p3.3']['picture']['number'],2)
        self.assertEqual(units['p3.2']['uncertain_captions'],['숨잉텀치'])
        q={}
        ink.prompts(q,units,{'p3.2':[2],'p3.3':[3,4]})
        self.assertEqual(q['삽입자료']['자료'][-1][-1],[3,4])
        self.assertTrue(ink.errors(list(units.values()),'화면에 표시된 글자는 로그인, 비밀번호, 숨잉텀치예요.'))
        self.assertFalse(ink.errors(list(units.values()),'9월 30일까지 신청하세요. 로그인해서 신청 메뉴를 고르세요.'))
        self.assertFalse(ink.errors([units['p3.2'],dict(text='숨잉텀치')],'화면에 적힌 글자는 숨잉텀치예요.'))
    def test_ambiguous_preserves_order(self):
        rows=examples()
        for seq in [rows[:2]+rows[-2:]+rows[2:-2],rows+[photo(.4,.8,'새로 만든 메뉴')]]:
            p=paper(seq);ink.allocate(p,parts)
            self.assertEqual(list(p),['p3.1','p3.2'])
            self.assertEqual(p['p3.2']['ocr_lines'],seq)
    def test_poster_not_subordinate(self):
        r=paper(examples());r['p3.2']['ocr']['mixed_native_ocr']=False
        ink.allocate(r,parts)
        self.assertNotIn('picture',r['p3.2'])
        self.assertEqual(len(r),2)
    def test_independent_screens_with_rule(self):
        rows=[photo(.2,.18,'2028년 5월 1일까지 제출',.3),photo(.2,.21,'본인의 동의 필요',.3),photo(.3,.27,'사용자 이름',.3)]
        p=paper(rows)
        p['p3.2']['picture']=dict(kind='screen',number=1,page=3)
        units={'k':dict(source='p3.2',text=p['p3.2']['text'],source_quality=True)}
        ink.annotate(units,p)
        self.assertEqual(units['k']['uncertain_captions'],['사용자 이름'])
        self.assertFalse(ink.errors(list(units.values()),'화면에 적힌 글자는 5월 1일까지 제출이에요.'))
    def test_only_literal_weak_tail(self):
        lead='화면에서 본인의 정보를 입력하세요.'
        tail='흐르각, 텝스치라는 글자도 화면에 적혀 있어요.'
        u=dict(text='흐르각\n텝스치\n글상자',picture=dict(kind='screen'),uncertain_captions=['흐르각','텝스치'])
        self.assertEqual(ink.keep_instructions([u],lead+' '+tail),lead)
        for q in [tail,lead+' '+tail.replace('텝스치','신청'),lead+' '+tail.replace('텝스치','글상자'),lead+' '+tail.replace('적혀 있어요','따라 제출하세요')]:
            self.assertEqual(ink.keep_instructions([u],q),q)
