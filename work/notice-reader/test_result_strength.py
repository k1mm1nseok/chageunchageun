import unittest
import result_strength as r

class Consequence(unittest.TestCase):
    s='거짓 서류가 확인되면 합격이 취소될 수 있어요.'
    def propose(self,source,status='definite',s=None,k='합격취소',body='거짓 서류를 냈다면'):
        return r.proposal(s or self.s,[dict(id='q',quote=source)],{('q',k):[(status,r.cues(body))]})
    def test_qualified(self):
        for raw in ('허위 서류 발견 시 합격 취소 예정','신체검사 부적합 시 합격 취소','허위 서류 발견 시 합격 취소 여부 검토',
                    '허위 입력이 발견된 경우 합격이 취소될 수 있습니다.','허위 자료 적발 시 당첨 취소','허위 서류는 합격 취소하지 않습니다.',
                    '예시로 허위 서류가 발견되면 합격취소','허위 서류 발견 시 합격 취소 또는 경고','허위 서류 발견 시 합격취소를 검토합니다.',
                    '허위 서류 확인 시 합격취소. 다만 허위 신청 시 합격취소 가능함.'):
            with self.subTest(s=raw):self.assertFalse(self.propose(raw))
    def test_other_clause(self):
        answer=self.propose('허위 서류 확인 시 합격취소. 별도로 벌금을 받을 수 있음.')
        self.assertEqual(answer[0],'거짓 서류가 확인되면 합격이 취소돼요.')
        opt='허위 서류 확인 시 합격 취소될 수 있음.'
        self.assertFalse(self.propose(opt))
        self.assertEqual(self.propose(opt,'possible',answer[0])[0],self.s)
    def test_scope(self):
        self.assertFalse(self.propose('허위 서류를 낸 경우 합격 취소',body='기한 위반 시'))
        self.assertFalse(self.propose('허위 서류를 낸 경우 합격 취소',s='거짓이거나 신체검사에 문제가 있으면 합격이 취소될 수 있어요.'))
        self.assertFalse(self.propose('허위 서류를 낸 경우 합격 취소',s='거짓이라면 서류에서 탈락하거나 합격이 취소될 수 있어요.'))
        self.assertFalse(self.propose('허위 서류를 낸 경우 합격 취소',status='possible'))
        self.assertFalse(r.proposal(self.s,[dict(id='q',quote='허위 서류를 낸 경우 합격 취소')],{}))
    def test_separate_parenthesis(self):
        p='서류를 거짓으로 내면 선정되지 않을 수 있어요.'
        v=self.propose('허위 제출한 경우 미선정(선정 이후에는 선정 취소)되며, 형사처벌을 받을 수 있음.',s=p,k='미선정')
        self.assertEqual(v[0],'서류를 거짓으로 내면 선정되지 않아요.')
        self.assertFalse(self.propose('허위 제출한 경우 미선정(일부 예외)되며, 통보 예정.',s=p,k='미선정'))
        self.assertFalse(self.propose('허위 제출한 경우 미선정 처리될 수 있습니다.',s=p,k='미선정'))
    def test_candidate_must_stay_whole(self):
        v=self.propose('구비 서류 미첨부 시 서류심사 탈락',s='서류가 빠지면 심사에서 탈락할 수 있고, 마감 후 접수할 수 없어요.',body='서류를 빠뜨리면',k='탈락')
        self.assertEqual(v[0],'서류가 빠지면 심사에서 탈락하고, 마감 후 접수할 수 없어요.')
