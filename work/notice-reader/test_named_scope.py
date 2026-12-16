import unittest
import named_scope
import reading_map as rm

def packet(lines,selected):
    units={str(i):dict(text=t,kind='text',source='p1.'+str(i),page=1,column=1)for i,t in enumerate(lines,1)}
    return units,list(units),[dict(i=j,q=lines[j-1])for j in selected]
class ProgrammeProof(unittest.TestCase):
    def test_heading_does_not_supply_transaction_date(self):
        units,keys,source=packet(['시민에게 「2028 가을 한마당」을 개최합니다.','지난 4월 10일부터 참가자를 모집해 하루 만에 마감했습니다.'],[2])
        t='2028 가을 한마당은 2028년 4월 10일부터 참가자를 모집해 하루 만에 마감했어요.'
        row,err=rm.inspect(dict(role='신청 기간',t=t,support=source),keys,units)
        self.assertFalse(err)
        self.assertIn('지난 4월 10일',row['text'])
        self.assertEqual({p['ref']for p in row['spans']},{'p1.1','p1.2'})
        self.assertTrue(rm.inspect(dict(role='신청 기간',t=t.replace('10일','11일'),support=source),keys,units)[1])
        units['1']['column']=2
        self.assertTrue(rm.inspect(dict(role='신청 기간',t=t,support=source),keys,units)[1])
    def test_support_year_does_not_prove_application_year(self):
        u,k,s=packet(['여름학교이란?','지원대상 8세부터 12세까지의 학생','지원기간 연 4개월 이내(2027년 4월부터 지원)','신청기간 2026년 11월 2일~9일'],[2])
        t='2027년 여름학교는 8세부터 12세까지의 학생이 신청할 수 있어요.'
        row,err=rm.inspect(dict(role='대상',support=s,t=t),k,u)
        self.assertFalse(err)
        self.assertEqual(len(row['spans']),3)
        self.assertTrue(row['text'].startswith('2027년 4월부터 지원하는 여름학교'))
        row2,err2=rm.inspect(dict(role='대상',support=[dict(i=k.index(a['id'])+1,q=a['quote'])for a in row['spans']],t=row['text']),k,u)
        self.assertFalse(err2)
        self.assertEqual(row2,row)
        check=lambda txt:rm.inspect(dict(role='대상',support=s,t=txt),k,u)[1]
        for bad in [t.replace('2027','2028'),t.replace('12세','4세'),t.replace('여름학교','겨울학교'),t+' 2027년 11월에 신청하세요.']:
            self.assertTrue(check(bad))
        u['3']['column']=2
        self.assertTrue(check(t))
    def test_quotation_only_and_once(self):
        for header in ['참고 예시 「2028 겨울캠프」 개최 안내','「2028 겨울캠프」 개최 예정','2028년도 신규 사업 모집','「2028 겨울캠프」 개최 / 「2027 겨울캠프」 개최']:
            u,k,s=packet([header,'무료 프로그램입니다.'],[2])
            t='2028 겨울캠프는 무료예요.'
            refs=rm.original_spans(s,k,u)
            self.assertEqual(named_scope.support(t,refs,k,u,rm),(t,refs))
