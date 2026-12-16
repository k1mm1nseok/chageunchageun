import unittest
import decision_reconcile as dr,guide_protocol as gp,reading_map as rm
class Ordering(unittest.TestCase):
    def test_residual_is_written_after_resolved(self):
        s=dr.extend(gp.decisions(['기한'],3,{5:''}),[dict(n=4)])
        keys=list(s['properties'])
        self.assertEqual(keys[-3:],['reconciliation','key_checks','missing'])
        self.assertEqual(s['required'],keys)
    def test_verbatim_challenger(self):
        import reading_sources as src
        units=dict(a=dict(page=1,kind='text',source='p1.1',text='9월 5일까지 방문해 신청'),b=dict(page=1,kind='text',source='p1.1',text='신분증을 가지고 오세요.'))
        keys,body=rm.sources(units)
        book=src.AddressBook(units,keys,body,[])
        first=dict(role=rm.ROLE[0],t='9월 5일까지 방문해 신청하세요.',ids=[1])
        check=dict(role=rm.ROLE[1],t='신분증을 가지고 오세요.',ids=[2])
        for text in [check,dict(check,t='신분증 46개를 가지고 오세요.')]:
            v=dr.votes(dict(title_ok=True,title_fix=[],decisions={'1':'keep'},reconciliation={'2':'adopt'},missing=[]),[dict(n=2,line=text)],1)
            raw=dict(title=[],lines=[book.convert(first),book.convert(text)])
            self.assertEqual(v['decisions'],{'1':'keep','2':'keep'})
            result=rm.resolve(raw,gp.decode_check(book,raw,v),units,keys)
            visible=[r['proposal']for r in result['lines']]
            self.assertEqual(2 in visible,check==text)
    def test_forged_replacement(self):
        v=dict(decisions={'1':'keep'},corrections=[dict(n=2,line={})],reconciliation={'2':dict(disposition='adopt')})
        self.assertEqual(dr.votes(v,[dict(n=2)],1)['decisions']['2'],'unsure')
