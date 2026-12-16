"""Narrow source contradictions, not a semantic accuracy certificate.

These checks apply to original table cells and administrative action wording.
They contain no notice names, dates, benefit amounts or development answers.
"""
import re


def compact(text):
    return re.sub(r'\s+', '', text)


def scope_located(scope, evidence):
    if not scope:
        return True
    # A list of exact source labels is valid; do not accept arbitrary paraphrases.
    canonical = lambda s: compact(s).translate(str.maketrans({'·':'ㆍ', '‧':'ㆍ', '∙':'ㆍ'}))
    source = canonical(evidence)
    return all(canonical(part) in source for part in re.split(r'[,、]', scope) if part.strip())


def submission_conflicts(text, table_rows):
    findings=[]
    for row in table_rows:
        cells=list(zip(row['columns'],row['cells']))
        online=[v for k,v in cells if '온라인' in k and ('인증' in k or '작성' in k)]
        files=[v for k,v in cells if re.search(r'파일|스캔',k) and re.search(r'첨부|제출',k)]
        names=[v for k,v in cells if re.search(r'제출서류|서류명|구비서류',compact(k))]
        if not online or not files or not any(re.search(r'[○●✓✔O]',v) for v in online) or any(v.strip() for v in files):
            continue
        for name in names:
            label=re.split(r'[（(]',name)[0].strip()
            # A blank is not an exemption. It cannot support an upload instruction.
            sentences=re.split(r'(?<=[.!?])\s+|\n',text)
            for sentence in sentences:
                if compact(label) not in compact(sentence):continue
                if re.search(r'제출하지|내지\s*않|첨부하지|낼\s*필요.*없',sentence):continue
                explicit_upload=bool(re.search(r'첨부|업로드|파일.{0,15}(?:제출|올리|내)',sentence))
                copy_submission='사본' in name and bool(re.search(r'제출하|제출해|내야|내세요|올리세요',sentence))
                if explicit_upload or copy_submission:
                    findings.append({'code':'table_submission',
                        'message':'온라인 작성이나 인증 표시를 파일 제출 의무로 바꾼 부분이 있어요.',
                        'source_fact':f'{name}: 온라인 작성 또는 인증 칸에 표시가 있고, 파일을 따로 첨부하는 칸에는 표시가 없어요.'})
                    break
    return findings


def certainty_conflicts(text, evidence):
    # Explicit penalties are often softened into "may". Only a narrow,
    # unqualified source action is checked. Other modalities remain unverified.
    source=compact(evidence)
    definite=re.search(r'(?:패널티|불이익)(?:를|을)?(?:부여|부과)(?!될?수|할수|가능|하지|여부)',source)
    findings=[]
    # Actions printed in the action column are distinct from a narrative
    # warning about possible consequences elsewhere in the document.
    if re.search(r'(?:조치사항|처리기준|처분내용)[:：][^:：]*환수',source) and not re.search(r'환수(?:할|될)수|환수가능',source):
        if re.search(r'(?:환수(?:할|될)|돌려(?:줘야할|주어야할|받을|줄)|반환해야할)수있',compact(text)):
            findings.append(dict(code='recovery_weakened',message='표에서 정한 환수 조치를 가능성으로 바꿨어요. 해당 대상에게 적용되는 조치로 명시하세요.'))
    if not definite:return findings
    for sentence in re.split(r'(?<=[.!?])\s+|\n',text):
        if re.search(r'(?:불이익|패널티)(?:을|를)?\s*(?:받을|줄|부과할)\s*수\s*있',sentence):
            return [{'code':'certainty_changed',
                     'message':'원문에 정해진 불이익을 받을 수도 있다는 표현으로 바꿨어요.'}]
    return findings

def residence_conflicts(text,evidence):
    """Do not turn an institution's jurisdiction into an invented residence rule.

    Limited alarm: not a full geographic/eligibility equivalence checker.
    """
    source=compact(evidence)
    if not re.search(r'관내|관할',source):return []
    if re.search(r'거주|주민등록|주소지|사는(?:사람|성인|학생)|거소',source):return []
    if re.search(r'거주|(?:안에|내에|지역에|지역안에|시에|군에|구에|도에)\s*사는',text):
        return [{'code':'residence_inferred','message':'기관이 담당하는 지역이라는 표현을 원문에 없는 거주 조건으로 바꾼 부분이 있어요.'}]
    return []


def subject_conflicts(text, evidence, passages):
    """A known table subject cannot be asserted using unrelated evidence.

    This detects some invented narrowing, not all implicit subjects or scopes.
    No subject names come from a development answer list.
    """
    labels=set()
    for passage in passages.values():
        for table in passage.get('table_context',[]):
            indices=[i for i,col in enumerate(table['columns']) if compact(col) in ('구분','대상','적용대상','유형')]
            for row in table['rows']:
                for index in indices:
                    label=row[index].strip()
                    if 2<=len(compact(label))<=24 and not re.search(r'[.!?()]|이상|이하|미만|초과|서식',label):labels.add(label)
    for label in sorted(labels,key=lambda x:(-len(compact(x)),x)):
        if compact(label) in compact(evidence):continue
        literal=r'\s*'.join(re.escape(c) for c in label if not c.isspace())
        if re.search(r'(?<![가-힣A-Za-z0-9])'+literal+r'(?:은|는|의\s*경우|에\s*한해)',text):
            return [{'code':'subject_without_evidence',
                     'message':f'설명에 적은 적용 대상({label})을 연결된 원문에서 확인하지 못했어요.'}]
    return []
