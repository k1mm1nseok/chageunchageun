"""Integration and failure regressions. All provider calls are intercepted locally."""
import copy
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import service
from validation import validate_guidance
from rag import collect

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/notice-reader/verification'
PASSAGES={'p1.1':{'page':1,'text':'신청 기간은 2026. 11. 1.부터 2026. 11. 30.까지입니다.'},
          'p2.1':{'page':2,'text':'신청자는 65세 이상이어야 합니다. 구비서류를 제출합니다.'}}

def draft():
    return dict(title='지원 신청 안내',items=[dict(group='신청 기간과 날짜',heading='신청하는 기간',
      clauses=[dict(kind='안내',text='2026년 11월 1일부터 2026년 11월 30일까지 신청할 수 있어요.',sources=['p1.1'],wording_references=[])]),
      dict(group='신청 대상과 조건',heading='신청할 수 있는 사람',clauses=[
      dict(kind='조건',text='65세 이상이어야 해요. 65세도 포함돼요.',sources=['p2.1'],wording_references=[])])],
      source_review=[dict(source_id=r,disposition='explained',reason='안내에 반영함') for r in PASSAGES])

def pdf_fixture():
    # Two-page real text PDF, deliberately synthetic and not a public-notice evaluation file.
    texts=['Applications: 2026-11-01 through 2026-11-30.', 'Applicants must be 65 years or older.']
    objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R 5 0 R] /Count 2 >>']
    for i,t in enumerate(texts):
        content=f'BT /F1 16 Tf 40 780 Td ({t}) Tj ET'.encode()
        objects += [f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 7 0 R >> >> /Contents {4+2*i} 0 R >>'.encode(),
          b'<< /Length '+str(len(content)).encode()+b' >>\nstream\n'+content+b'\nendstream']
    objects.append(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    data=b'%PDF-1.4\n';offsets=[0]
    for i,obj in enumerate(objects,1):offsets.append(len(data));data+=f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n'
    xref=len(data);data+=f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode()
    data+=b''.join(f'{x:010} 00000 n \n'.encode() for x in offsets[1:])
    data+=f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF'.encode()
    return data

class ReaderTests(unittest.TestCase):
    def test_numeric_mismatch_quarantined(self):
        d=draft();d['items'][1]['clauses'][0]['text']='19세 이상이면 신청할 수 있어요.'
        r=validate_guidance(d,PASSAGES,{'references':[]})
        self.assertEqual(r['state'],'needs_review');self.assertNotIn('19세',r['items'][1]['clauses'][0]['text'])

    def test_wrong_unit_quarantined(self):
        d=draft();d['items'][1]['clauses'][0]['text']='65개월 이상이어야 해요.'
        r=validate_guidance(d,PASSAGES,{'references':[]})
        self.assertEqual(r['items'][1]['clauses'][0]['state'],'needs_review')

    def test_rag_cannot_be_source(self):
        d=draft();d['items'][0]['clauses'][0]['sources']=['PAIR-V2-002']
        r=validate_guidance(d,PASSAGES,{'references':[]})
        self.assertEqual(r['items'][0]['clauses'][0]['sources'],[])
        self.assertEqual(r['state'],'needs_review')

    def test_wrong_context_reference_quarantined(self):
        d=draft();d['items'][0]['clauses'][0]['wording_references']=['R1']
        r=validate_guidance(d,PASSAGES,{'references':[{'id':'R1','eligible_source_ids':['p2.1']}]})
        self.assertEqual(r['items'][0]['clauses'][0]['state'],'needs_review')

    def test_unreviewed_and_skipped_conditions_flagged(self):
        d=draft();d['source_review']=[]
        r=validate_guidance(d,PASSAGES,{'references':[]})
        self.assertTrue(any(x['code']=='missing_coverage' for x in r['issues']))
        d=draft();d['source_review'][1]['disposition']='not_relevant'
        r=validate_guidance(d,PASSAGES,{'references':[]})
        self.assertTrue(any(x['code']=='skipped_condition' for x in r['issues']))

    def test_no_semantic_certification(self):
        r=validate_guidance(draft(),PASSAGES,{'references':[]})
        self.assertEqual(r['state'],'generated')
        self.assertFalse(r['validation']['all_conditions_verified'])
        self.assertEqual(r['passages']['p2.1']['page'],2)

    def test_real_local_retrieval(self):
        r=collect({'p1.1':{'page':1,'text':'신청 구비서류는 홈페이지에서 확인합니다. 검사 결과 이상이 없습니다.'}})
        terms={c['term'] for c in r['references']}
        self.assertIn('구비서류',terms);self.assertIn('홈페이지',terms);self.assertNotIn('이상',terms)
        r=collect({'p1.1':{'page':1,'text':'국민임대주택을 인터넷으로 신청한 사람 중 서류제출대상자로 발표된 사람은 서류를 제출합니다.'}})
        self.assertTrue(any(c['role']=='style_candidate_not_document_facts' for c in r['references']))

    def test_pdf_to_request_to_saved_response(self):
        pdf=pdf_fixture();passages=service.extract_passages(pdf)
        self.assertEqual({p['page'] for p in passages.values()},{1,2})
        d=draft();captured={}
        provider_facts={'facts':[{'topic':'eligibility','scope':'모두','text':c['text'],
            'sources':c['sources'],'uncertain':False,'owner':c['sources'][0]}
            for item in d['items'] for c in item['clauses']], 'non_content':[], 'repeated':[]}
        def local_provider(req,timeout):
            captured.update(json.loads(req.data))
            self.assertEqual(req.full_url,'https://api.openai.com/v1/responses')
            units=json.loads(captured['input'])['source_units']
            data=json.loads(captured['input'])
            if captured['text']['format']['name']=='meaning_plan':
                response={'title':'로컬 연결 검사','rules':[], 'coverage':[]}
                for j,(key,unit) in enumerate(units.items()):
                    rid='r'+str(j)
                    response['rules'].append({'id':rid,'heading':'문서에 적힌 안내','subject':'','root':'a','uncertainty':'',
                        'nodes':[{'id':'a','op':'atom','role':'information','modality':'statement','children':[],
                                  'evidence':[{'unit':key,'quote':unit['text']}]}]})
                    response['coverage'].append({'unit':key,'kind':'content','rules':[rid],'duplicate_of':'','reason':'원문 확인'})
            else:
                response={'wordings':[{'rule':r['id'],'node':n['id'],'text':n['evidence'][0]['quote']}
                    for r in data['meaning_rules'] for n in r['nodes'] if n['op']=='atom'],
                    'reviews':[{'rule':r['id'],'verdict':'supported','reason':'모의 원문 대조'} for r in data['meaning_rules']], 'source_findings':[]}
            return io.BytesIO(json.dumps(dict(status='completed',model=service.MODEL,usage={'input_tokens':1,'output_tokens':1},
                output=[dict(type='message',content=[dict(type='output_text',text=json.dumps(response,ensure_ascii=False))])])).encode())
        with tempfile.TemporaryDirectory() as directory, patch.object(service,'api_key',return_value='local-test-only'), \
             patch.object(service.request,'urlopen',side_effect=local_provider) as provider, patch.dict(os.environ,{'NOTICE_DISABLE_API':'0'}):
            result=service.analyze_pdf(pdf,Path(directory))
            self.assertEqual(provider.call_count,2)
            source=json.loads(captured['input']);self.assertIn('source_units',source);self.assertIn('wording_references',source)
            self.assertEqual(captured['model'],'gpt-6-luna')
            folder=next(Path(directory).iterdir())
            for name in ['input.json','passages.json','retrieval.json','meaning-plan.json','meaning-final.json','draft.json','notice.json','usage-all.json']:
                self.assertTrue((folder/name).exists(),name)
            self.assertEqual(result['state'],'generated')
            self.assertFalse(result['validation']['all_conditions_verified'])
            self.assertEqual(result['semantic_review']['status'],'checked_by_model')
            self.assertFalse(result['semantic_review']['human_verified'])
            self.assertEqual(result['passages']['p2.1']['page'],2)
        OUT.mkdir(parents=True,exist_ok=True)
        # UI fixture is labelled and is never installed as a live server response.
        demo=draft();demo['title']='화면 연결 확인용 예시'
        demo['items'][1]['clauses'][0]['text']='신청할 수 있는 나이는 65 이상이에요. 65도 포함돼요.'
        checked=validate_guidance(demo,passages,{'references':[]})
        (OUT/'ui-fixture.json').write_text(json.dumps(checked,ensure_ascii=False,indent=2))
        (OUT/'synthetic.pdf').write_bytes(pdf)

    def test_incomplete_provider_saved_and_no_retry(self):
        body=io.BytesIO(json.dumps({'status':'incomplete','usage':{},'output':[]}).encode())
        with tempfile.TemporaryDirectory() as directory, patch.object(service,'api_key',return_value='local-test-only'), \
             patch.object(service.request,'urlopen',return_value=body) as provider, patch.dict(os.environ,{'NOTICE_DISABLE_API':'0'}):
            with self.assertRaises(service.ReaderError):service.request_luna(PASSAGES,Path(directory),{'references':[]})
            self.assertTrue((Path(directory)/'provider.json').exists());self.assertEqual(provider.call_count,1)

    def test_api_off_blocks_network(self):
        with patch.dict(os.environ,{'NOTICE_DISABLE_API':'1'}),patch.object(service.request,'urlopen') as provider:
            with self.assertRaises(service.ReaderError):service.request_luna(PASSAGES,Path('/unused'))
            provider.assert_not_called()

if __name__=='__main__':unittest.main(verbosity=2)
