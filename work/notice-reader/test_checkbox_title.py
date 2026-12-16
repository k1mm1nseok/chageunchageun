import unittest
import cover_proof as cp, reading_map as rm
def sheet(chapters,alien=False,merged=False):
    p={};u={}
    for j,(title,second)in enumerate(chapters):
        n=1+j*2
        key='p%d.1'%n
        stamp='■ 이용 규정 [별지 제4호서식'+(' 부표'if j else '')+']'
        if j and alien:stamp=stamp.replace('4','6')
        data=[title,stamp]
        boxes=[dict(text=title,bbox=[100,52,440 if second else 500,69])]
        if second:
            data.append(second+' 신청서')
            boxes.extend([dict(text='신청서',bbox=[454,63,518,80]),
                     dict(text=second,bbox=[100,73,435,90])])
        p[key]=dict(page=n,text='\n'.join(data),layout_evidence=boxes,
                page_geometry=dict(width=600,height=840))
        if merged:
            p[key].update(layout_cells=[dict(bbox=[100,50,280,69])],
                          extraction_warnings=['표에서 빈 칸을 확인하세요.'])
        for i,line in enumerate(data):
            u[key+':u'+str(i+1)]=dict(page=n,kind='text',source=key,text=line)
    return cp.checkbox_face(p,list(u),u,rm,None)
class Checkboxes(unittest.TestCase):
    primary=('이용료 ([ ]할인 / [ ]환급) 신청서','')
    extra=('사용 ([ ]개인 / [ ]단체) 명세서','')
    def test_legal_reference(self):
        v=sheet([self.primary,self.extra])
        self.assertEqual(v['text'],'이용료(할인 / 환급) 신청서 / 사용(개인 / 단체) 명세서')
        self.assertEqual([r['page'] for r in v['spans']],[1,3])
        self.assertIn('[ ]',v['spans'][0]['quote'])
        self.assertEqual(sheet([self.primary,self.extra],True)['text'],'이용료(할인 / 환급) 신청서')
    def test_two_lines(self):
        v=sheet([('차량 등록[ ] 주소 변경[ ]','번호 변경[ ] 말소[ ]')])
        self.assertEqual(v['text'],'차량 등록, 주소 변경, 번호 변경, 말소 신청서')
        self.assertEqual(len(v['spans']),2)
    def test_no_implication_of_choice(self):
        self.assertIsNone(sheet([('이용료 ([v]할인 / [ ]취소 / [ ]연장) 신청서','')]))
        self.assertIsNone(sheet([self.primary],merged=True))
        self.assertIsNone(sheet([('접수일 [ ] 성명 [ ] 승인서','')]))
