from unittest import TestCase
import evidence_partitions as ep
import reading_map
from reading_sources import AddressBook

def table(note):
    c=['유형','참고사항','신청방법','제출서류']
    v=['주중 이용권',note,'홈페이지 또는 방문 접수','본인 확인을 위한 신분증 사본']
    t='\n'.join(k+': '+x for k,x in zip(c,v))
    return dict(text=t,table_cells=dict(cells=v,columns=c),source='A',page=2,kind='table_row')

class Story(TestCase):
    def setUp(self):
        self.note='‣ 한 사람은 최대 2개 초과 불가\n‣ 개강 후 3주가 지난 뒤 신청하면 등록한 것으로 인정하고 관리실에 이용 신청서를 제출해야 함'
    def test_keep_owner(self):
        u=table(self.note)
        parts=ep.partitions(u,u['text'])
        self.assertEqual(len(parts),4)
        self.assertTrue(ep.intact(parts,u['text']))
        book=AddressBook({'A':u},['A'],dict(sources={1:u['text']}),[])
        self.assertIn('표의관련근거',book.payload)
        for i in (2,3,4):
            item=book.convert(dict(ids=[i]))
            orig=reading_map.original_spans(item['support'],['A'],{'A':u})
            self.assertEqual(orig[0]['quote'],parts[0])
            self.assertEqual(orig[1]['quote'],parts[i-1])
            for a in orig:
                self.assertEqual(u['text'][slice(*a['offset'])],a['quote'])
    def test_never_separate(self):
        for text in ['\n단, 본인만', '\n제외 대상', '\n신청 불가','\n추가 서류 필요','\n기타 제출처','\n지급 불가','\n우대 기준']:
            u=table(self.note+text)
            self.assertFalse(ep.partitions(u,u['text']))
        u=table(self.note)
        self.assertFalse(ep.partitions(u,u['text']+' 추가'))
        self.assertFalse(ep.partitions(dict(u,source_quality='uncertain'),u['text']))
        u['table_cells']['columns'][1]='제출서류'
        self.assertFalse(ep.partitions(u,u['text']))
    def test_join_new_markers(self):
        for dot in '∙‣·○◆ú':
            s='회원 등록 시 증명서와 사진 두 장 지참 필요\n  '+dot+' 월 이용료 납부 후에는 환불이 어렵습니다.'
            a=ep.bullets([s],s)
            self.assertEqual(len(a),2)
            self.assertTrue(ep.intact(a,s))
    def test_excluded_list(self):
        for s in ['지원 제외 단체\n· 체험 시설을 보유하는 단체\n· 문화시설 중 일부 지원을 받은 단체',
                  '할인 신청은 방문해서 하면 됩니다.\n· 다만 등록을 취소하면 재신청할 수 없습니다.',
                  '행사 신청을 하려면 다음 중\n· 온라인 접수 뒤 전화를 하는 방법, 또는\n· 방문하여 현장에서 서류 작성이 가능합니다.',
                  '요일별 가입 방법을 안내합니다.\n신청절차   ∙ 주 중 등록은 일반 회원에게 허용됩니다.',
                  '공통 조건\n· 방문하여 가입을 완료할 것\n· 주민 등록이 된 주소지를 확인할 것']:
            self.assertEqual(ep.bullets([s],s),[s])

def kind(name='그림',count=1,team=False,specification=''):
    cols=['분야','출품 규격','신청 방법','비고']
    cells=[name,'가로 18cm 세로 12cm의 종이에 내용을 씁니다. 그림의 제목은 한글 30자 이내(공백 제외)'+specification,
           '온라인 홈페이지의 양식에 맞게 파일을 직접 올립니다.'+(' 팀 참여 가능 (4인 이내)' if team else ''),
           '1인 최대\n'+str(count)+'작품']
    t='\n'.join(x+': '+y for x,y in zip(cols,cells))
    return dict(source=name,kind='table_row',table_cells=dict(columns=cols,cells=cells),text=t,page=1)
class Entry(TestCase):
    def test_format_separate(self):
        u=kind();b=AddressBook({'A':u},['A'],dict(sources={1:u['text']}),[])
        self.assertIn('규격과접수',b.payload)
        self.assertIn('공백 제외',b.labels[2])
        self.assertIn('1인 최대',b.labels[3])
        t='그림은 홈페이지에 파일을 올려서 신청하세요.'
        line=b.convert(dict(role='신청 방법',ids=[3],t=t))
        yes,e=reading_map.inspect(line,['A'],{'A':u})
        self.assertFalse(e);self.assertEqual(len(yes['spans']),2)
        self.assertIn('분야: 그림',yes['spans'][0]['quote'])
        wrong=b.convert(dict(role='신청 방법',ids=[2,3],t='그림 제목은 공백도 넣어 30자 이내로 쓰세요.'))
        self.assertIn('polarity',reading_map.inspect(wrong,['A'],{'A':u})[1])
    def test_bound_format(self):
        for marker in [' 해당 분야는 온라인 불가',' 기간 내 접수', ' 수상작은 제외', ' 단, 개인만 가능', ' 팀별로']:
            u=kind(specification=marker)
            self.assertFalse(ep.partitions(u,u['text']))
    def test_team_ownership(self):
        units=[kind(),kind('사진',2,True)]
        self.assertFalse(ep.entry_checks(units,'그림은 한 사람이 1작품, 사진은 한 사람 또는 한 팀이 2작품을 낼 수 있어요.'))
        for s in ['그림과 사진은 한 팀이 2작품을 낼 수 있어요.','그림은 2작품, 사진은 1작품까지 받아요.','그림, 사진은 팀으로 응모하세요.']:
            self.assertTrue(ep.entry_checks(units,s))
        self.assertTrue(ep.entry_checks(units,'사진은 팀 단위로 응모할 수 있어요.','분야: 사진'))
