import role_boundary as rb
import unittest
class Roles(unittest.TestCase):
    def match(self,branch='(학생반)',extra='각각 수업',phrase='학생이 있는 분이',clause='12세 이상 학생',heading=True):
        head='수영 고급 '+branch
        rest='교육대상: 시민('+clause+') 15명\n'+extra
        units={'a':dict(text=head+'\n'+rest,kind='text',layout_evidence=[dict(text=head)] if heading else [])}
        return rb.participant('수영 고급 과정은 12세 이상 '+phrase+' 참여할 수 있어요.',[dict(id='a',quote=rest)],units)
    def test_own_unit_and_ending(self):
        for p,want in [('학생이 있는 분이','학생이'),('학생을 둔 부모는','학생은'),('학생이 있는 사람을','학생을')]:
            self.assertIn(want+' 참여',self.match(phrase=p)[0])
    def test_ambiguous_roles_lack_of_proof_and_shared(self):
        for kwargs in (dict(branch='(부모반)'),dict(branch='(자녀반)'),dict(extra='신청자는 보호자'),dict(extra='동반 신청, 별도 수업'),dict(heading=False),dict(extra='각각 수업, 8세 이하 동생 포함'),dict(clause='12세 이상 학생 동반'),dict(extra='단독'),dict(clause='만 12세 이상 학생')):
            self.assertIsNone(self.match(**kwargs),str(kwargs))
    def dated(self,rule='2023.3.31. 이전에 가입한 사람',x='2023.3.31.',event='가입',p='불가',q='가능',out='승인할 수 없지만',other='2023.4.1.',split=False):
        proof='(예시) '+x+' '+event+' → 승인 '+p+', '+other+' '+event+' → 승인 '+q
        text='2023.3.31. 전에 가입한 사람은 '+out+', '+other+'에 가입한 사람은 승인할 수 있어요.'
        units={'a':dict(kind='text',text=rule),'b':dict(kind='text',text=proof if not split else '다른 표')}
        return rb.edge(text,[dict(id='a',quote=rule,page=1),dict(id='b',quote=proof,page=1)],units)
    def test_explicit_example(self):
        self.assertIn('또는 그 전에',self.dated()[0])
    def test_no_boundary_guess(self):
        for d in [dict(rule='2023.3.31. 전에 가입한 사람'),dict(event='등록'),dict(p='가능'),dict(out='승인할 수 있지만'),dict(x='2023.3.30.'),dict(other='2023.4.2.'),dict(split=True)]:
            self.assertIsNone(self.dated(**d))
