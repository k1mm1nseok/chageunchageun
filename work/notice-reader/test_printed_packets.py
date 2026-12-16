"""Synthetic form tests. No example answers enter the application."""
import unittest
import printed_packets as pp
from general_reader import units_from

def passage(lines=None,title='■ 필요한 제출서류',left='등록할 때\n준비물'):
    lines=lines or ['⦁ 도서 대출 신청서 원본 한 장','⦁ 주민등록표 등본 또는 초본 한 부','  (이름 외에 번호 뒷자리가 보이지 않게 가리기)','⦁ 최근 3개월 동안 발급된 재학증명서']
    cells=[dict(text=left,bbox=[5,30,95,220]),dict(text='\n'.join(lines),bbox=[95,30,410,220])]
    def entry(t,x,y):return dict(text=t.strip(),bbox=[x,y,x+32,y+8])
    points=[entry(t,6,53+i*12)for i,t in enumerate(left.splitlines())]
    points+=[entry(t,110 if t.startswith(' ') else 98,34+i*20) for i,t in enumerate(lines)]
    if title:points.append(entry(title,8,12))
    return dict(page=2,page_geometry=dict(width=440,height=650),text='\n'.join(p['text'] for p in sorted(points,key=lambda p:(p['bbox'][1],p['bbox'][0]))),layout_cells=cells,layout_evidence=points)

class PrintPack(unittest.TestCase):
    def test_independent_entries(self):
        p=passage();r=units_from({'a':p})
        self.assertEqual(len(r),5)
        val=r['a:entry2']
        self.assertEqual(len(val['layout_evidence']),2)
        self.assertIn('보이지 않게',val['text'])
        self.assertNotIn('가리기',r['a:entry3']['text'])
        self.assertEqual(val['source'],'a')
        groups=list(pp.packets(r));self.assertEqual(groups[0][1],['a:entry1','a:entry2','a:entry3'])
        active={'a:entry1','a:entry2'}
        data={};pp.prompt(data,r,{k:[i]for i,k in enumerate(r)},active)
        self.assertEqual(len(data['서류목록']['묶음'][0]['항목']),2)
        del r['a:entry3'];self.assertFalse(list(pp.packets(r)))
    def test_also_counted(self):
        words=('수강 중인 연수기관에서 발급받은 등록 증명서','부모의 개인정보 수집 동의서 한 장(미성년자)','학력 인정기관에서 발급한 성적증명서')
        for seq in [['1.','2.','3.'],'①②③','➊➋➌','●●●']:
            self.assertEqual(len(pp.extract('ref',passage([n+s for n,s in zip(seq,words)],''))),4)
        for seq in [['1.','3.','4.'],'①②②','③③③','●•●']:
            self.assertFalse(pp.groups('\n'.join(n+s for n,s in zip(seq,words))))
    def test_uncertain_or_shared_notes(self):
        self.assertFalse(pp.extract('a',passage(title='※ 다른 기관에서 대신 발급')))
        self.assertFalse(pp.extract('a',passage(left='구비서류 예시')))
        for extra in ['※ 최근 한 달 안에 발급된 것만 인정','○ 추가로 필요한 항목','⦁ 다만, 이 중 일부만 제출 가능','⦁ 도서 대출 신청서 원본 한 장']:
            self.assertFalse(pp.groups(passage()['layout_cells'][1]['text']+'\n'+extra))
        for k in ('ocr','column','table_context','unresolved_columns','article','incomplete_extraction','grid_ref'):
            self.assertFalse(pp.extract('ref',dict(passage(),**{k:True})))
        p=passage();p['text']+='\n대상별로 달라요'
        self.assertFalse(pp.extract('a',p))
    def test_bounding_boxes(self):
        for change in ('lost','double','geometry','move','order','gap'):
            p=passage();lines=p['layout_evidence']
            if change=='lost':del lines[3]
            if change=='double':lines.append(dict(lines[3],bbox=[108,50,168,57]))
            if change=='geometry':p['page_geometry']['width']=395
            if change=='move':lines[2]['bbox'][0]=107
            if change=='order':lines[2]['bbox'][1:4:2]=[92,100]
            if change=='gap':p['layout_cells'][0]['bbox'][2]=76
            self.assertFalse(pp.extract('a',p),change)
