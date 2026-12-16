"""Alternatives, role changes, forms, and permission counterexamples."""
import unittest,copy
import condition_language as lang,relation_guard as guard,reading_map
class Surface(unittest.TestCase):
    def change(self,text,source):
        return guard.propose(text,[source])[0]
    def test_direction(self):
        old='교육비를 중복으로 받으면 교육비를 돌려받아요.'
        self.assertIn('준 곳',self.change(old,'교육비 중복 지급 시 교육비는 환수됩니다.'))
        for s in ['교육비를 돌려받습니다.','교육비 중복 지급 시 일부 교육비는 환수됩니다.','교육비 중복 지급 시 교육비는 환수될 수도 있습니다.','학생 본인에게 교육비가 반환됩니다.','중복으로 받으면 교육비가 환불됩니다.']:
            self.assertEqual(old,self.change(old,s))
    def test_alternative(self):
        s='이동 지원이나 통역 지원이 필요한 사람은 미리 신청하세요.'
        self.assertEqual(self.change(s,'이동 지원 및 통역 지원이 필요한 사람'),s.replace('이나','과'))
        for q in ('이동 지원 또는 통역 지원이 필요한 사람','이동 지원 및 통역 지원이 필요한 사람 중 선택'):
            self.assertEqual(self.change(s,q),s)
    def test_conditional(self):
        src='참가비에 재료비 포함 시 사용 가능'
        old='재료비가 참가비에 포함된 경우에도 사용할 수 있어요.'
        self.assertIn('들어 있으면',self.change(old,src))
        self.assertEqual(self.change(old,src+' 미포함 시 가능'),old)
        self.assertEqual(self.change(old,'숙박비에 재료비 포함 시 사용 가능'),old)
    def test_qualification(self):
        s='심사에서 등록증 사본과 영수증을 확인해요.'
        self.assertIn('복사본도 가능',self.change(s,'등록증(사본 인정)과 영수증 제출'))
        self.assertEqual(s,self.change(s,'등록증 사본과 영수증 제출'))
    def test_direction_operands(self):
        s='17번과 33번은 임시 정류소에서 타요.'
        self.assertEqual(lang.direction(s,['17번(중앙역 방향), 33번']),'17번(중앙역 방향)과 33번은 임시 정류소에서 타요.')
        for text in ['17번(시청 방면), 44번','17번(시청 방면), 33번(중앙역 방면)','117번(중앙역 방면), 33번']:
            self.assertIsNone(lang.direction(s,[text]))
    def test_ordinary_year(self):
        s='그다음 해 4월 30일까지 확인해요.'
        for q in ['2025년에 시작해 2026년 4월 30일까지','년에 가입하고 그 다음해 4월 30일까지','년 4월 30일까지']:
            self.assertEqual(s,self.change(s,q))
        self.assertEqual(self.change(s,'년에 가입한 경우 년 4월 30일까지'),'4월 30일까지 확인해요.')
    def test_independent_consents(self):
        self.assertIsNone(lang.printed_declaration('신청인은 정보를 확인한다고 적어요.',['위와 같이 정보를 확인합니다.']))
        self.assertIsNone(lang.printed_declaration('신청인은 강의를 신청한다고 적어요.',['다음 강의를 직접 적고 신청합니다.']))
        self.assertIn('뜻이에요',lang.printed_declaration('신청인은 교육비를 신청한다고 적어요.',['위와 같이 교육비를 신청합니다.']))
    def test_cannot_infer_choice(self):
        a='교육기관 신청자는 등록증 또는 증명서도 1부 제출해야 해요.'
        b='단체 신청자는 법인 등록증 또는 발급증도 1부 제출해야 해요.'
        src='법인 등록증, 발급증 (단체 신청 시) 1부.'
        self.assertEqual(self.change(a,src),a)
        self.assertNotIn('또는',self.change(b,src))
        self.assertEqual(self.change(b,src+' 택1'),b)
    def test_permission(self):
        t='결정자는 결정일부터 15일 이내에 이의신청해야 해요.'
        b='지원 결정에 대한 이의가 있는 경우 이의신청 가능'
        c='접수기간 : 지원 결정일부터 15일 이내'
        self.assertEqual(lang.request_deadline(t,b,c),'지원 결정에 동의하지 않으면 결정일부터 15일 안에 이의신청을 할 수 있어요.')
        self.assertFalse(lang.request_deadline(t,b,'접수기간 : 지원 결정일부터 10일 이내'))
        self.assertFalse(lang.request_deadline(t,'신청자는 온라인 제출 가능',c))
        self.assertFalse(lang.request_deadline(t,b+' 담당자 확인 필수',c))
    def test_table_caption_must_be_beside(self):
        a='○ 장려금 중복 지급 시 장려금은 환수됩니다.'
        b='○ 주소에 변경이 있을 때는 신고가 필요합니다.'
        c=dict(text=a+'\n'+b,bbox=[130,50,520,150])
        p=dict(text=a+'\n유의사항\n'+b,layout_cells=[c,dict(text='유의사항',bbox=[40,50,130,150])])
        u=dict(c,kind='layout_cell')
        self.assertTrue(guard.sealed_cell(u,p))
        self.assertFalse(guard.sealed_cell(u,dict(p,text=a+'\n다만 무료인 경우 제외\n'+b)))
        self.assertFalse(guard.sealed_cell(u,dict(p,layout_cells=[c])))
    def test_no_ambiguous_subject(self):
        s='도움사업과 비슷한 서비스를 이용하는 사람'
        q=['③ 정부 및 공공기관에서 제공하는 서비스 중','③ 도움사업과 유사한 서비스 이용자']
        self.assertIn('정부와 공공기관',lang.parallel_limit(s,q))
        self.assertFalse(lang.parallel_limit(s,[q[0],q[1].replace('③','④')]))
        self.assertFalse(lang.parallel_limit(s,['③ 민간에서 시행하는 사업 중',q[1]]))
    def test_unchanged_address_guard(self):
        src='이동 지원 및 통역 지원이 필요한 사람'
        old='이동 지원이나 통역 지원이 필요한 사람은 미리 신청하세요.'
        u={'a':dict(page=1,text=src,source='x',kind='text')}
        rows=[dict(text=old,spans=[dict(id='a',quote=src,ref='x',page=2)],role='조건')]
        orig=copy.deepcopy(rows);log=[]
        guard.primary(rows,u,['a'],reading_map,log)
        self.assertEqual(orig,rows);self.assertFalse(log[0]['ok'])
