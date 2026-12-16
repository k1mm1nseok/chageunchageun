import unittest
import outcome_force as f
class Role(unittest.TestCase):
    def test_binding(self):
        b='신청서와 접수증 발급은 다음 날이에요.'
        self.assertEqual(f.restore('신청서(접수증) 발급 시점',b),'신청서(접수증) 발급은 다음 날이에요.')
        for s in ['신청서 및 접수증 발급','신청서(접수증) 제출','신청서(접수증) 발급. 접수증 재발급도 가능']:
            self.assertEqual(f.restore(s,b),b)
    def test_first_period(self):
        b='다음 학기에서 지원금을 빼요.'
        self.assertEqual(f.restore('지원금은 다음 학기부터 차감',b),'다음 학기부터 지원금을 빼요.')
        for a in ['다음 학기부터 지급','다음 학기부터 차감 가능','다음 학기 차감','다음 학기부터 차감, 다음 학기에는 별도 적용']:
            self.assertEqual(f.restore(a,b),b)
    def test_intersection(self):
        a='협회에서 교육 이수 및 등록한 경우, 제한 없음'
        b='협회에서 교육을 이수하거나 등록한 경우에는 제한이 없어요.'
        self.assertIn('이수하고 등록한',f.restore(a,b))
        for s in ['협회에서 교육 이수 또는 등록한 경우','학과 이수 및 등록한 경우','협회에서 교육 이수 및 등록하지 않은 경우','교육 이수 및 등록한 경우 중 하나','교육 이수 및 등록한 경우 또는 다른 교육 이수 및 등록한 경우']:
            self.assertEqual(f.restore(s,b),b,s)
    def test_channel(self):
        a='비대면 사전교육에 참여하지 않는 분'
        b='직접 참여하는 시민 사전교육에 참여하지 않은 분이에요.'
        self.assertIn('직접 만나지 않고 참여하는',f.restore(a,b))
        for s in ['대면 사전교육에 참여하지 않음',a.replace('사전교육','교육'),a+' 또는 대면 사전교육']:
            self.assertEqual(f.restore(s,b),b,s)
    def test_register(self):
        a='신고인(대리인 포함) : 당사자 본인, 형제 및 자매'
        b='대신 신고할 수 있는 사람은 당사자 본인, 형제, 자매예요.'
        self.assertEqual(f.restore(a,b),'신고할 수 있는 사람은 당사자 본인, 형제, 자매예요. 여기에는 본인 대신 신고하는 사람도 포함돼요.')
        for x in ['대리인 : 당사자 본인, 형제 및 자매','신고인(대리인 포함) : 형제 및 자매','신고인(대리인 제외) : 당사자 본인, 형제 및 자매']:
            self.assertEqual(f.restore(x,b),b)
    def test_name_does_not_license_condition(self):
        a='□ 제출서류 : 신분증사본 1부. 재직증명서 2부.'
        b='재직 신청이면 재직증명서 2부를 내세요.'
        self.assertEqual(f.restore(a,b),'준비할 서류 목록에 재직증명서 2부도 적혀 있어요.')
        for s in [a+' (취업자만)',a+'다른 신청인 제외',a.replace('2부','4부'),a.replace('재직','재학')]:
            self.assertEqual(f.restore(s,b),b)
    def test_title(self):
        src='사업 조기 마감 안내\n사업 예산이 소진될 것으로 예상되어 신청 접수 조기 마감.'
        b='예산이 부족해 신청을 일찍 마감할 수 있어요.'
        self.assertIn('마감해요.',f.restore(src,b))
        self.assertEqual(f.restore(src.replace('마감.','마감 여부 검토.'),b),b)
        self.assertEqual(f.restore(src.replace('마감 안내','마감 예정 안내'),b),b)
    def test_multiple_decisions(self):
        src='기한 미준수 시 지원 대상에서 제외(취소) 통보'
        b='기간을 넘기면 지원 대상에서 제외되거나 선정이 취소될 수 있어요.'
        self.assertIn('안내를 받아요',f.restore(src,b))
        for s in [src+' 예정',src.replace('제외(취소)','제외 또는 취소'),src+'할 수 있음']:
            self.assertEqual(f.restore(s,b),b)
