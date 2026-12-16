import unittest
import form_fields as ff
import reading_map as rm

def row(task,app,fee,check='가입 조회(해당 이력이 없는 신청인은 제외)'):
    labels=['민원명','민원인 제출서류','담당공무원 확인사항','발급비']
    vals=[task,app,check,fee]
    return dict(text='\n'.join(x+': '+v for x,v in zip(labels,vals)),kind='table_row',page=4,source='p4',
                table_cells=dict(columns=labels,cells=vals),
                responsibility=dict(task=task,submit=app,check=check,apply_title=labels[1],check_title=labels[2]),
                layout_boxes=[[2+i,4,3+i,6]for i in range(8)])
class Facets(unittest.TestCase):
    def setUp(self):
        self.a=row('자원봉사증 첫 신청','본인 사진 1장 및 신분증','2,500원')
        self.b=row('자원봉사증 재신청','신분증','1,800원')
        self.field=dict(text='신청인 성명 사진 칸 4cm',kind='text',source='p1',page=1)
        self.units={'field':self.field,'p4:t0r1':self.a,'p4:t0r2':self.b}
        self.charge='자원봉사증 재신청 발급비는 1,800원이에요.'
    def check(self,row,claim=None):
        return ff.price_witness([row],row['text'],claim if claim else self.charge)
    def test_no_row_shift(self):
        self.assertEqual(self.check(self.b)['value'],'1,800원')
        self.assertFalse(self.check(self.a))
        self.assertFalse(self.check(self.b,self.charge.replace('재신청','첫 신청')))
        self.assertFalse(self.check(self.b,'발급비는 1,800원이에요.'))
        self.assertFalse(self.check(self.b,self.charge+' 이력이 없어도 받을 수 있어요.'))
        self.assertFalse(self.check(self.b,self.charge.replace('1,800','18,00')))
        self.assertFalse(self.check(dict(self.b,layout_boxes=[])))
        self.assertFalse(self.check(dict(self.b,ocr=True)))
        self.assertFalse(self.check(dict(self.b,text=self.b['text'].replace('1,800','2,500'))))
        self.assertFalse(self.check(row('자원봉사증 재신청','신분증','1,800원','발급 비용 제외')))
        self.assertFalse(self.check(row('자원봉사증 재신청','신분증','1,800원(해당자는 제외)')))
        self.assertFalse(self.check(row('자원봉사증 재신청','미성년자 면제','1,800원')))
    def test_no_general_photo(self):
        field=self.field
        broad='신청인 이름과 사진을 적고 붙이세요. 수령 날짜를 쓰세요.'
        def fix(line,units=None):return ff.conditional_field(units or self.units,[field],line)
        new=fix(broad)
        self.assertIn('신청인 이름을 적으세요.',new)
        self.assertIn('사진을 내야 하는 신청이라면',new)
        self.assertTrue(new.endswith('수령 날짜를 쓰세요.'))
        self.assertEqual(fix(new),new)
        self.assertEqual(fix(broad,dict(self.units,**{'p4:t0r2':self.a})),broad)
        self.assertEqual(fix('처음 신청할 때는 사진을 붙이세요.'),'처음 신청할 때는 사진을 붙이세요.')
        field['text']+=' 모두 반드시 제출'
        self.assertEqual(fix(broad),broad)
    def test_record_citation_and_assignment(self):
        guide={};ff.prompt(guide,self.units,{k:[i]for i,k in enumerate(self.units)},set(self.units))
        self.assertEqual(guide['종류별준비물']['표'][0]['제출란에등장'],{'사진':[[1]]})
        result,errors=rm.inspect(dict(t=self.charge,role='비용',support=[dict(i=3,q='@')]),list(self.units),self.units)
        self.assertFalse(errors)
        self.assertEqual(result['field_witness']['column'],'발급비')
        self.assertIn('이력이 없는',result['spans'][0]['quote'])
