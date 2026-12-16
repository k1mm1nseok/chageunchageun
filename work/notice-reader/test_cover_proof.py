import unittest
import cover_proof as cp, reading_map as core

class Cover(unittest.TestCase):
    def check(self,native,scanned,banner='깨지 그림'):
        lines=[banner,'(2026년 5월)',scanned,'^ 남 서 면']
        text='\n'.join(lines)
        p={'page':1,'text':text,'ocr_lines':[dict(text=s,box=[.25,.1+i*.15,.5,.06])for i,s in enumerate(lines)]}
        p['ocr_lines'][-1]['box'][1]=.8
        r=dict(title=banner,printed_title={'text':banner},passages={'p1.1':p,'p2.1':{'page':2}})
        u={'p1.1:u1':dict(page=1,text=text,kind='text',source='p1.1'),'p2.1:u1':dict(page=2,kind='text',text='기록',source='p2.1')}
        cp.retain(r['passages'],'(2026년 5월)\n'+native+'\n남 서 면')
        cp.enhance(r,list(u),u,core)
        return r['title']
    def test_cross(self):
        self.assertEqual(self.check('시 정 소 식 지','시정 소식지'),'남서면 시정소식지 (2026년 5월)')
    def test_mismatch(self):
        self.assertEqual(self.check('시 정 소 식 지','질병 소식지'),'깨지 그림')
        self.assertEqual(self.check('시 정 소 식 지','시정 소식지','생활 안내'),'생활 안내')
    def test_two_forms(self):
        ps={};u={}
        for i,name in enumerate(['강좌 수강 신청서','시설 사용 신청서'],1):
            k=f'p{i}.1'
            u[k+':u1']=dict(page=i,source=k,text=name,layout_evidence=[dict(text=name,bbox=[160,50,440,69])])
            ps[k]=dict(page=i,text=name+'\n접수번호',page_geometry=dict(width=600,height=840))
        raw=dict(text='강좌 수강 신청서')
        v=cp.forms(ps,list(u),u,core,raw)
        self.assertEqual(v['text'],'강좌 수강 신청서 / 시설 사용 신청서')
        ps['p2.1']['text']='시설 사용 신청서\n참고하세요'
        self.assertIsNone(cp.forms(ps,list(u),u,core,raw))

class PhysicalHeadings(unittest.TestCase):
    def filing(self):
        first='시 교육청 공고 제2026-44호'
        line='가을 학기 우리말 교실 참가자 모집 공고'
        def block(t,y,left,right,h):
            return dict(page=1,text=t,page_geometry=dict(width=590,height=830),
                        layout_evidence=[dict(text=t,bbox=[left,y,right,y+h])])
        p={'p0':block(first,30,65,177,11),'p1':block(line,86,100,490,19),'p2':block('다음과 같이 알립니다.',141,50,335,13)}
        u={id:dict(text=v['text'],source=id,kind='text',page=1)for id,v in p.items()}
        return dict(title='공문서 쉬운 안내',passages=p),u
    def test_cover_before_service(self):
        r,u=self.filing()
        core.attach(r,u,None)
        self.assertEqual(r['title'],u['p1']['text'])
        self.assertEqual(r['printed_title']['spans'][0]['id'],'p1')
        core.attach(r,u,None)
        self.assertEqual(r['title'],u['p1']['text'])
    def test_conflicting(self):
        for name in ['source_quality','column','incomplete_extraction','ocr','extraction_warnings','unresolved_columns','diagram_context']:
            r,u=self.filing();u['p1'][name]=True
            core.attach(r,u,None);self.assertNotIn('printed_title',r)
        for bbox in ([130,113,450,132],[100,88,400,108],[99,90,405,110]):
            r,u=self.filing();r['passages']['p2']['layout_evidence'][0]['bbox']=bbox
            core.attach(r,u,None);self.assertNotIn('printed_title',r)
    def test_existing_title(self):
        r,u=self.filing();r.update(title='강좌(수정)',printed_title=dict(text='강좌(수정)'))
        cp.enhance(r,list(u),u,core);self.assertEqual(r['title'],'강좌(수정)')
    def test_no_relocated_cover(self):
        r,u=self.filing()
        u['p1']['text']='다른 수업 공고'
        core.attach(r,u,None)
        self.assertNotIn('printed_title',r)
        r,u=self.filing()
        u['p0']['text']='I 사업별 세부 내용'
        core.attach(r,u,None)
        self.assertNotIn('printed_title',r)
    def test_heading_and_logo(self):
        original=['(2027년 6월)','주 민 회 보','누 리 동']
        def verdict(decoration,height,wanted):
            text='\n'.join([decoration]+original)
            boxes=[dict(text=t,box=[.14,.10,.23,height]if not i else [.26,[0,.2,.35,.76][i],.46,.055])for i,t in enumerate(text.splitlines())]
            v=dict(text=text,page=1,kind='text',source='a')
            u={'a':v,'b':dict(text='기록',page=2,kind='text',source='b')}
            ps={'a':dict(v,ocr_lines=boxes,cover_copy=original),'b':dict(u['b'])}
            titles=[decoration,original[1],original[2]]
            record=dict(title=' '.join(titles),passages=ps,printed_title=dict(text=' '.join(titles),spans=[dict(page=1,quote=t)for t in titles]))
            cp.enhance(record,list(u),u,core)
            self.assertEqual(record['title'],'누리동 주민회보 (2027년 6월)'if wanted else ' '.join(titles))
        verdict('좋은 도시',.024,True)
        verdict('알림장',.024,False)
        verdict('세번째 소식',.069,False)
        verdict('하반기 변경',.024,False)
