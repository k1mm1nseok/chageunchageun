import unittest
from copy import deepcopy
import reading_flow as f
def row(name,span):
    return dict(heading=name,group=name,scope='',clauses=[dict(fact_ids=[k],text=k) for k in span])
def form():
    def line(t,x1,y,x2,h=11):
        return dict(text=t,bbox=[x1,y,x2,y+h])
    def title(t,y):
        return dict(kind='text',source='f'+str(y),page=2,text=t,layout_evidence=[line(t,115,y,315,15)])
    def signer(t,y):
        parts=[line(t,210,v,250)for v in (160,365)]+[line('(서명 또는 인)',272,v,361)for v in (160,365)]
        return dict(kind='text',page=2,source='f'+str(y),text=t+' (서명 또는 인)',layout_evidence=parts)
    u={k:v for k,v in enumerate([title('문화시설 사용 신청서',32),signer('이용자',160),
                                  title('문화시설 이용 동의서',220),signer('이용자',365)],1)}
    u={'u'+str(k):v for k,v in u.items()}
    return u,{v['source']:dict(v,page_geometry=dict(width=430))for v in u.values()}
class Tests(unittest.TestCase):
    def test_mixed(self):
        rows=[row('운영 시간','abd'),row('지역','c'),row('문의','e')]
        units={s:dict(page=1)for s in 'abcde'}
        items,sections=f.arrange(rows,[],units)
        self.assertEqual(len(items),4)
        self.assertEqual([x['text']for a in items for x in a['clauses']],list('abcde'))
        self.assertNotEqual(sections[0]['id'],sections[2]['id'])
        self.assertEqual(rows[0]['clauses'][2]['text'],'d')
    def test_anchors(self):
        u,p=form()
        original=deepcopy(p)
        f.bind(u,p)
        self.assertEqual(u['u2']['form_owner'],'u1')
        self.assertEqual(u['u4']['form_owner'],'u3')
        self.assertEqual(p,original)
        out=dict(passages=dict(p))
        f.highlight(out,u)
        self.assertEqual(len(out['passages']['f365']['layout_evidence']),2)
        self.assertEqual(out['passages']['f365']['layout_evidence'][0]['bbox'][1],365)
        self.assertEqual(p,original)
    def test_placement(self):
        import reading_map as rm
        u,p=form();f.bind(u,p)
        out=[];f.points(dict(passages=p),u,list(u),out,rm)
        self.assertEqual(out,[])
        out=[dict(text='이용자는 서명하거나 도장을 찍어요.',spans=[dict(id='u2')],role='작성할 칸')]
        f.points(dict(passages=p),u,list(u),out,rm)
        self.assertEqual(len(out),2)
        self.assertTrue('신청서' in out[0]['text'])
        self.assertTrue('동의서' in out[1]['text'])
        self.assertEqual([s['id']for s in out[1]['spans']],['u3','u4'])
        self.assertNotIn('모두',out[1]['text'])
    def test_incomplete(self):
        for culprit in ('source_quality','column','ocr'):
            u,p=form()
            u['u1'][culprit]=True
            self.assertFalse(f.scopes(u,p))
        u,p=form()
        u['u4']['text']='담당자 (서명 또는 인)'
        self.assertFalse(f.scopes(u,p))
    def test_regrouping(self):
        units={k:dict(page=2,section_owner=k)for k in 'ab'}
        a=[row('준비물','ab')]
        after,sects=f.arrange(a,[],units)
        self.assertEqual(len(after),2)
        self.assertEqual(len(sects),2)

    def test_same_name(self):
        import reading_map as rm
        u,p=form();f.bind(u,p)
        out=[dict(text='신청서에 이용자가 서명하거나 도장을 찍어요.',spans=[dict(id='u2')],role='작성할 칸')]
        f.points(dict(passages=p),u,list(u),out,rm)
        self.assertEqual([s['id']for s in out[0]['spans']],['u1','u2'])
        items,titles=f.arrange([row('이용자 서명',['u2','u4'])],[],u)
        self.assertEqual([e['heading']for e in items],[u[k]['text']+'의 이용자 서명' for k in ('u1','u3')])
    def test_named_pair(self):
        import reading_map as rm
        u,p=form();f.bind(u,p)
        def e(k):
            return dict(id=k,quote=u[k]['text'])
        line=dict(text='문화시설 사용 신청서와 문화시설 이용 동의서에 이용자가 서명하거나 도장을 찍어요.',role='작성할 칸',spans=[e(k)for k in ('u2','u3','u4')])
        f.points(dict(passages=p),u,list(u),[line],rm)
        self.assertEqual([s['id']for s in line['spans']],list(u))
        line.update(text='이용자 서명을 두 곳에 해야 해요.',spans=[e('u2'),e('u4')])
        f.points(dict(passages=p),u,list(u),[line],rm)
        self.assertEqual(len(line['spans']),2)
