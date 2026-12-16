"""Column-bound lookup for printed schedules, including a separately printed count.

Only applies to a complete physical sheet. No joining pages, currency
inference, or policy inference from rates. An apparent count has to agree
with the number of distinct, complete, named records.
"""
import re
def compact(s):return re.sub(r'\s','',s)
IDENT=re.compile(r'[가-힣A-Za-z]{1,14}(?:구분|명|이름|위치|종류|유형|구역|번호)$|(?:건물|숙소|캠핑장|구분|유형|시설|객실|지역|시도|시군구|소재지|장소|위치|종류|형태|구역|품명|호수)$')
BAND=re.compile(r'(?:(?:준?성수기|비수기|평일|주중|공휴일|휴일|토요일|일요일|주말)(?:(?:및|과|와|또는|/|,|·|ㆍ)(?:공휴일|휴일|주중|주말|평일|토요일|일요일))?)(?:요금)?(?:[（(]원[)）])?')
CAP=re.compile(r'(?:(?:최대|기준|이용|수용|숙박|입실|이용가능|최대수용)인원|정원|인원수?)(?:[（(]명[)）])?')
AREA=re.compile(r'(?:(?:전용|시설|객실|사용)?면적|크기)(?:[（(](?:㎡|m²|평)[)）])?')
TITLE=re.compile(r'(?:현황|목록|명단|요금표?|요금안내|금액|가격표?|이용료|대관료|사용료|대여료|비용|일람표)(?:[（(](?:단위[:：]?)?원[）)])?$')
def match_title(s):
    s=compact(s)
    if not TITLE.search(s)or re.search(r'예시|안[)）]|할인|취소|제외|이하|미만|이전|이후|마감|기한|신청기간|각주|※|[*]|[~∼]',s):return False
    return True
def classify(head,data,cells,price):
    # Contiguous name, measure, charge fields. Never treat a blank day
    # as zero, or an ID/name field as a measurable item.
    charges=[j for j,h in enumerate(head) if BAND.fullmatch(h)]
    if not 2<=len(charges)<=4 or charges!=list(range(charges[0],len(head))):return
    if len(set(head))!=len(head)or any('※'in x or not x for x in head):return
    dims=[i for i,h in enumerate(head)if CAP.fullmatch(h)or AREA.fullmatch(h)]
    if not 1<=len(dims)<=3 or dims!=list(range(dims[0],charges[0])):return
    names=list(range(dims[0]))
    if not 1<=len(names)<=6:return
    if not any(re.search('명$|이름$|객실$|시설$|장소$|숙소$|구역$',head[i]) for i in names):return
    if not all(IDENT.fullmatch(head[i]) for i in names[1:]):return
    if not IDENT.fullmatch(head[0]) and (not re.fullmatch(r'[가-힣]{2,10}',head[0]) or len(names)<2 or re.search('합계|순번|번호|비고|유의|예외|수량|금액|인원|이름|연락|담당|전화',head[0])):return
    has_count=not any(x.strip() for x in data[0][1:])
    if has_count and (compact(data[0][0])!=str(len(data)-1)or len({tuple(b) for b in cells[0]})!=len(head)):return
    start=int(has_count)
    if len(data)-start<3:return
    fingerprints=set()
    for row,rects in zip(data[start:],cells[start:]):
        if len({tuple(b)for b in rects})!=len(head):return
        if any(not price(row[i])for i in charges):return
        if any(not re.fullmatch(r'[\w가-힣 ,·ㆍ()./\-~호]{1,40}', ' '.join(row[i].split()))
               or re.search('합계|소계|제외|가능|별도|문의|연락처|만원|포함|제한',compact(row[i])) for i in names):return
        fp=tuple(compact(row[i])for i in names)
        if not all(fp) or fp in fingerprints or not re.search('[가-힣a-zA-Z]',''.join(fp)):return
        fingerprints.add(fp)
        for j in dims:
            pat=r'\d{1,4}(?:명|인)' if CAP.fullmatch(head[j]) else r'\d{1,5}(?:[.]\d+)?(?:㎡|m²|평)'
            if not re.fullmatch(pat,compact(row[j])):return
    return dict(kind='bands',identity=names,when=dims,charge=charges,start=start)

def lines(t):
    specs=t['spec'];cols=t['columns'];head=compact(t['title'])
    qty=next((j for j in specs['when']if CAP.fullmatch(compact(cols[j]))),None)
    fees=[cols[j]for j in specs['charge']]
    messages=[]
    # Limit the transformation to an explicit age and a complete
    # beneficiary phrase in the same heading. Keep all other titles verbatim.
    # Restrict the age paraphrase to a generic beneficiary label.
    # Keep qualification-bearing words such as membership or residence.
    m=re.fullmatch(r'(?:[가-힣]{1,16}(?:관|터|장|센터|림|공원|회관|시설|숙소|도서관|숙박소|체육관))?(?:실버고객|어르신|고령자|노인|시니어|청소년|어린이|성인|이용자|고객)?[(]((?:만)?\d{1,3}세)이상[)]전용우선예약(객실|시설|숙소|좌석|숙박시설)(?:현황|목록|요금표|일람표)',head)
    if m:
        from ko_particles import particle
        messages.append(('대상',m[1]+' 이상인 분만 먼저 예약할 수 있는 '+m[2]+particle(m[2],'을')+' 모은 표예요.','title'))
    if specs['start']:
        obj=m[2] if m else '항목'
        messages.append(('이용 방법','아래에서 '+obj+' '+compact(t['rows'][0][0])+'개를 이름으로 찾아볼 수 있어요.','header'))
    a='한 번에 몇 명까지 이용할 수 있는지 살펴보세요. ' if qty is not None and compact(cols[qty]).startswith(('최대','정원')) else ''
    if len(fees)==2 and all(len(f)<=17 and '요금'not in f and '원'not in f for f in fees):
        a+=fees[0]+' 요금과 '+fees[1]+' 요금을 나눠 적었어요.'
    else:a+='이용할 날짜에 맞는 요금을 비교하세요.'
    messages.append(('비용',a,'header'))
    if all(any(s in h for h in fees)for s in ['비수기','성수기']):
        messages.append(('언제','사람이 많이 몰리는 때를 성수기, 적게 오는 때를 비수기라고 해요.','header'))
    if m and not re.search(r'신청|문의|접수|예약|방법|기간|날짜|누리집|일자|[.]com|[.]kr|[.]net|홈페이지|방문|전화|온라인|사이트|추첨|\d월|\d일|[0-9][/.-][0-9]',
          compact(''.join(cols)+''.join(''.join(v) for v in t['rows']))):
        messages.append(('예약 방법','이 표에는 언제, 어떻게 예약하는지는 적혀 있지 않아요.','title'))
    return messages

def single_amounts(sheet,areas,words):
    # No coalescing two differently placed numbers. An apparent split
    # from character spacing is repairable only when the independent
    # parser read the entire value as exactly one word in this same cell.
    addr={tuple(r['bbox']):j for j,r in enumerate(areas)}
    shape=sheet['spec']
    for i,boxes in enumerate(sheet['cell_boxes']):
        for col in ([0] if i<shape['start'] else shape['charge']):
            value=compact(sheet['rows'][i][col])
            tokens=words[addr[tuple(boxes[col])]]
            if len(tokens)!=1 or len(tokens[0])!=5 or tokens[0][-1]!=value:return False
    return True
