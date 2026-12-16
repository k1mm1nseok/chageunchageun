import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import service
import review_bridge as b
from expression_bank import as_sentence,editorial_checks
from test_progressive import issue

class ExpressionTests(unittest.TestCase):
    def test_bank(self):
        lib=b.load()
        self.assertEqual(len(lib.extra),107)
        self.assertEqual(len(lib.examples.support),65)
        self.assertGreaterEqual(lib.counts['glosses'],220)
        for term,(easy,yes,no) in lib.extra.items():
            with self.subTest(term=term):
                text=f"{term} {yes.split('|')[0]}"
                self.assertIn((term,easy),[(t,e) for t,e,i in lib.terms_for(text)])
                if no:self.assertNotIn(term,[t for t,e,i in lib.terms_for(text+' '+no.split('|')[0])])
        for term in lib.examples.support:
            with self.subTest(term=term):self.assertIn(term,[t for t,e in lib.examples.find(term)])

    def test_boundaries(self):
        for phrase in ['공동명의 부부의 공유재산을 확인합니다.','경찰이 청원 경찰을 모집합니다.','가드레일 교체 공사','심의. 신청 방법은 다음과 같습니다.','청원구청에서 신청하세요.','회의 방송을 방청합니다.','주민세법은 따로 봐요.']:
            self.assertFalse(set(b.load().extra)&{t for t,e,n in b.load().terms_for(phrase)},phrase)
        for phrase in ['미등재지참가','교육을 이수하지참여','신청일 기준표','주소지 관할구역도','「본인 신분증 지참」 메뉴를 누르세요.','재발급이 되지 않습니다만','중복 신청 불가능성','누리집관리자']:
            self.assertFalse(b.load().examples.find(phrase),phrase)
        self.assertFalse(b.load().examples.find('주차장에 주차할지 참고하세요.'))
        self.assertFalse(b.load().examples.find('「누리집」 공고'))
        self.assertTrue(b.load().examples.find('신청 [링크] 다음은 위임장 제출'))
        self.assertFalse(b.load().terms_for('노래를 부를 때 간주 중에는 쉬어요.'))
    def test_only_assigned(self):
        units={str(i):dict(text=t,source='p') for i,t in enumerate(['선정이 취소될 수 있음','기수혜자 제외','선급금과 위임장','예산 소진 시까지'])}
        units['2']['source_quality']='poor';units['3']['kind']='section_heading'
        keys=list(units);found=b.retrieve(units,keys)
        body={};b.attach(body,found,['0','2','3'],units=units)
        self.assertEqual(body['review_aids']['표현 예시'],[(['0'],'선정이 취소될 수 있음','뽑힌 뒤에도 선정이 취소될 수 있어요')])
        body={'hints':[(['1'],'기수혜자','도움을 받은 사람')]}
        b.attach(body,found,['1'],units=units)
        self.assertNotIn('표현 예시',body.get('review_aids',{}))

    def test_sentence(self):
        for src,want in [
            ('소득 요건을 충족하는 자만 신청할 수 있습니다.','소득 기준에 맞는 사람만 신청할 수 있어요.'),
            ('신청일 기준 주민등록상 주소지가 부산광역시인 자는 신청할 수 있습니다.','신청하는 날을 기준으로 주민등록에 적힌 주소가 부산광역시인 사람은 신청할 수 있어요.'),
            ('다음 조건 중 어느 하나에 해당하는 자만 신청할 수 있습니다.','다음 조건 중 하나 이상에 해당하는 사람만 신청할 수 있어요.'),
            ('신청자는 신분증을 지참하고 신청서를 제출하여야 합니다.','신청자는 신분증을 가져가야 해요. 또 신청서를 내야 해요.'),
            ('재직증명서 또는 위임장을 3월 5일까지 제출해야 합니다.','3월 5일까지 재직증명서 또는 위임장을 내야 해요.'),
            ('재직증명서를 제출하지 않아도 됩니다.','재직증명서를 내지 않아도 돼요.'),
            ('신청자는 구비서류를 제출할 수 있습니다.','신청자는 준비할 서류를 낼 수 있어요.'),
            ('대리인의 경우 동의서 제출이 면제됩니다.','대리인은 동의서를 내지 않아도 돼요.')]:
            with self.subTest(src=src):
                self.assertEqual(as_sentence(src,src),want);self.assertFalse(issue(src,want))
        for src in ['서류를 제출해야 합니다. 다만 학생은 제외합니다.','서류를 제출해야 할 수도 있습니다.','신청서를 내지 마세요.','[서류를 제출해야 합니다]','신분증과 신청서를 지참하세요.']:
            self.assertEqual(as_sentence(src,src),src)
        self.assertTrue(editorial_checks('조건을 충족하는 자에 한하여 가능합니다.','조건 충족 시'))
    def test_note_safety(self):
        from easy_language import enrich
        for text,src,state,allow in [('선급금을 줘요.','돈을 줘요.','generated',True),
           ('선급금을 줘요.','선급금을 줘요.','needs_review',True),
           ('선급금을 줘요.','선급금을 줘요.','generated',False),
           ('선급금을 줘요.','「선급금」 메뉴','generated',True)]:
            c=dict(text=text,sources=['p'],state=state)
            enrich(c,[],src,allow_supplement=allow)
            self.assertFalse(c['reading_notes'])
    # Exercise the parallel plan and the original two body passes separately.
    @patch.dict("os.environ", NOTICE_GUIDE="1", NOTICE_DISABLE_API="0")
    def test_pipeline(self):
        def run(text):
            calls=[];plans=[]
            def fake(request,folder,*args,**kw):
                data=json.loads(request['input'])
                if folder.parent.name=='guide_plan':
                    plans.append(data)
                    return None  # body must survive an unavailable guide
                calls.append(data)
                if 'assigned' in data:return {'rows':[dict(ids=[i],h='안내',t=data['sources'][str(i)]) for i in data['assigned']]}
                return {'checks':[dict(i=row['i'],t='',status='ok') for row in data['targets']]}
            with tempfile.TemporaryDirectory() as folder,patch.object(service,'extract_passages',return_value={'p':{'text':text,'page':1}}),patch.object(service,'provider_call',side_effect=fake):
                response=service.analyze_pdf(b'%PDF-mock',Path(folder),progress=lambda e:None)
            self.assertEqual(len(plans),1)
            self.assertTrue(plans[0]['sources'])
            return calls,response,response['items'][0]['clauses'][0]
        calls,r,c=run('신청자는 신분증을 지참하고 신청서를 제출하여야 합니다.')
        self.assertEqual(len(calls),2)
        self.assertIn('쉬운말점검',calls[1]['targets'][0])
        self.assertEqual(c['text'],'신청자는 신분증을 가져가야 해요. 또 신청서를 내야 해요.')
        self.assertEqual(c['sources'],['p'])
        calls,r,c=run('선급금은 신청할 때 위임장과 함께 확인해야 합니다.')
        self.assertTrue(any(n['term']=='선급금' for n in c['reading_notes']),c)
        self.assertIn('표현 예시',calls[0]['review_aids'])
        self.assertIn('선급금',[ref['term'] for ref in r['references_used']])
        self.assertIn('위임장',[ref['term'] for ref in r['references_used']])
        calls,r,c=run('재직증명서 또는 위임장을 3월 5일까지 제출해야 합니다.')
        self.assertEqual(c['text'],'3월 5일까지 재직증명서 또는 위임장을 내야 해요.')
        self.assertEqual({n['term'] for n in c['reading_notes']},{'재직증명서','위임장'})
        self.assertTrue(all(n['sources']==['p'] for n in c['reading_notes']))
