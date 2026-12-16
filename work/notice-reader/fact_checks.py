# coding: utf-8
"""Conservative typed checks. Equivalence of notation is not semantic certification."""
import re
from decimal import Decimal
import amount_groups

VERSION = '2026-11-25-typed-facts-v4'

def evidence_text(passage):
    """Visible original cells, extracted by coordinates, are also source evidence."""
    parts=[passage['text']]
    parts.extend(passage.get('coordinate_reading_lines',[]))
    parts.extend(c['text'] for c in passage.get('layout_cells',[]))
    for table in passage.get('table_context',[]):
        parts.append(' | '.join(table['columns']))
        parts.extend(' | '.join(row) for row in table['rows'])
    return '\n'.join(parts)

def value(n):
    return str(Decimal(n).normalize())

def restore_source_year_notation(text,evidence):
    """Undo an unsupported century expansion, never guess a year or a date."""
    evidence=re.sub(r"(?<![\d.])(?:′|＇)(?=\s*\d{2}\s*(?:년|[./]\s*\d{1,2}[./]))","’",evidence)
    if '년' in evidence:
        from compact_print import years
        evidence=years(evidence)
    abbreviated={m[1]:m[0] for m in re.finditer(r"[’‘'`]\s*(\d{2})\s*년",evidence)}
    explicit=set(re.findall(r'(?<!\d)((?:19|20)\d{2})\s*년',normalize(evidence)))
    changes=[]
    def replace(m):
        if m[1] in explicit or m[1][-2:] not in abbreviated:return m[0]
        original=abbreviated[m[1][-2:]]
        changes.append({'from':m[0],'to':original,'reason':'원문에 없는 세기 확정을 제거하고 원문 연도 표기를 유지'})
        return original
    text=re.sub(r'(?<!\d)((?:19|20)\d{2})\s*년',replace,text)
    # A month-only example may give the start and end in the same
    # short form. Reproduce the printed notation; never choose a century.
    for stamp in re.finditer(r"(?<![\d.])[’‘']\s*(\d{2})[.]\s*(0?[1-9]|1[012])(\s*[~∼～]\s*(?:0?[1-9]|1[012]))?월",evidence):
        yy,mo,end=stamp.groups()
        tail=rf"\s*[~∼～]\s*0?{int(re.findall('[0-9]+',end)[0])}월" if end else "월"
        def restore_month(m):
            if m[1] in explicit:return m[0]
            changes.append({'from':m[0],'to':stamp[0],'reason':'근거에 적힌 연월 표기를 유지'})
            return stamp[0]
        text=re.sub(rf'(?<!\d)((?:19|20){yy})\s*년\s*0?{int(mo)}'+tail,restore_month,text)
    for stamp in re.finditer(r"[’‘'`]\s*(\d{2})[./]\s*(\d{1,2})[./]\s*(\d{1,2})\.?",evidence):
        yy,month,day=stamp.groups()
        pattern=rf'(?<!\d)((?:19|20){yy})\s*년\s*0?{int(month)}월\s*0?{int(day)}일'
        def restore_stamp(m):
            if m[1] in explicit:return m[0]
            changes.append({'from':m[0],'to':stamp[0],'reason':'원문의 축약 연도 표기 유지'})
            return stamp[0]
        text=re.sub(pattern,restore_stamp,text)
        dotted=rf'(?<!\d)((?:19|20){yy})[./][ \t]*0?{int(month)}[./][ \t]*0?{int(day)}(?!\d)[.]?'
        text=re.sub(dotted,restore_stamp,text)
    return text,changes

_PRINTED_DAY=re.compile(r'(?<![\d.])(?:(?P<year>(?:19|20)\d{2})[ \t]*년[ \t]*)?(?P<month>0?[1-9]|1[0-2])[ \t]*월[ \t]*(?P<day>0?[1-9]|[12]\d|3[01])[ \t]*일(?![가-힣]자와|\d)')
def compact_calendar(v):
    from datetime import date
    y,m,d=v['year'],v['month'],v['day']
    try:date(int(y or 2000),int(m),int(d))
    except ValueError:return v[0]
    return (y+'년 ' if y else '')+m+'월 '+d+'일'

def normalize(text, context=''):
    if ('년'in text and any(x in text for x in "‘’'′＇")) or '/'in text:
        from compact_print import years as printed_years,days as printed_days
        text=printed_days(printed_years(text))
    if '년' in text and '생' in text or '인' in text and ('최소'in text or '적어도' in text):
        from measure_proof import canonical
        text=canonical(text)
    if '月' in text or ('.' in text and ('월' in text or '~' in text or '∼' in text or '～' in text)):
        from calendar_notation import corroborated
        text=corroborated(text)
    # Match numeric components in the same text row only. Never remove
    # the weekday after the date or move a number across table columns.
    if re.search(r'\d[ \t]+[년월일]',text):
        text=_PRINTED_DAY.sub(compact_calendar,text)

    if '/' in text and ':' in text and '\n' in text:
        from typed_cells import axis_text
        text=axis_text(text)
    text=text.replace('\x01',' ').replace('\x00','')
    if '분기' in text or '반기' in text or '개월' in text or '달마다' in text:
        from condition_links import periods
        text=periods(text)
    # A prime before a two-digit date, two adjacent months, and a day
    # count are distinct: preserve the printed abbreviation unless a
    # single independently cited full year matches.
    text=re.sub(r"(?<![\d.])(?:′|＇)(?=\s*\d{2}\s*(?:년|[./]\s*\d{1,2}[./]))","’",text)
    text=re.sub(r"(?<![\d.])((?:19|20)\d{2})\.[ \t]*(0?[1-9]|1[012])[ \t]*([~∼～])[ \t]*(0?[1-9]|1[012])월",
                r"\1년 \2\3\4월",text)
    # Identify the age bound on either side of a printed birth-year
    # clarification. Preserve the parenthetical text for separate checks.
    text=re.sub(r"(\d{1,3}\s*세)[ ]*(\((?:19|20)\d{2}년(?:생|[ ]*생일)[^()\n]{0,22}\))[ ]*(이상|이하|초과|미만)",
                r"\1 \3\2",text)
    # A number printed as an immediate clarification of a named ceiling.
    # Keep strict and inclusive limits distinct. No inference from an age alone.
    text=re.sub(r'(정년|제한[ ]*연령|상한[ ]*연령|연령[ ]*제한)(?:을|를)[ ]*(?:도과|초과)한[ ]*(?:경우|사람|자)[ ]*[(（][ ]*(?:만[ ]*)?(\d{1,3}[ ]*세)[ ]*[)）]',r'\1 (\2 초과)',text)
    text=re.sub(r'(\d{1,3}[ ]*세)[ ]*(?:를)?[ ]*넘긴(?=[ ]*(?:경우|사람|분|자|나이))',r'\1 초과',text)
    # A unit word is not the same as a percentage-point change.
    text=re.sub(r'(\d)\s*퍼센트(?!\s*포인트)',r'\1%',text)
    text=re.sub(r'(?<![\d가-힣])(?:인|일인)\s*당\s*(?=(?:(?:최대|최소|매월|연간|월|각)\s*)?\d[\d,]*(?:\.\d+)?\s*(?:천|만)?\s*원(?!본|칙|문))','1명당 ',text)
    # Preserve strict and inclusive thresholds when particles or plain verbs
    # replace the noun. Never read a negated verb as an affirmative boundary.
    boundary=r'(\d+(?:\.\d+)?[ ]*(?:개월|일|명|인|세|년|회|원|만원|%|시간))'
    text=re.sub(boundary+r'[ ]*(?:을|를)?[ ]*(?:초과하|넘)지[ ]*않',r'\1 이하',text)
    text=re.sub(boundary+r'[ ]*(?:을|를)?[ ]*(?:초과하|넘)(?:면|으면)[ ]*안[ ]*(?:돼|되)',r'\1 이하',text)
    text=re.sub(boundary+r'[ ]*(이상|이하|초과|미만)(?:은|는|이)?[ ]*아니',lambda m:m[1]+' '+{'이상':'미만','이하':'초과','초과':'이하','미만':'이상'}[m[2]],text)
    text=re.sub(r'(\d+(?:\.\d+)?[ ]*(?:개월|일|명|인|세|년|회|원|만원|%|시간))[ ]*(?:을|를)[ ]*(?=초과(?!하?지)|넘(?!지))',r'\1 ',text)
    text=re.sub(r'(\d+(?:\.\d+)?[ ]*(?:개월|일|명|인|세|년|회|원|만원|%|시간))[ ]*넘(?=는|을|으면|어야|어서|었|어요)',r'\1 초과',text)
    text=re.sub(r'(\d+[ ]*(?:시간|일|개월|년|주|분))[ ]*안에',r'\1 이내',text)
    text=re.sub(r'(?:다음|이후)[ ]*한[ ]*차례(?=[ ]*(?:에|만|는|의|프로그램|신청|참여|이용))','다음 1회 ',text)
    text=re.sub(r'(?:다음[ ]*차례[ ]*)?1회[ ]*에[ ]*한해','1회만 ',text)
    text=re.sub(r'((?:기간|기한)(?:이|은|는|:|：)?[ ]*)(\d+)[ ]*월(?=[ ]*(?:이상|초과|미만|이하|이내))',r'\1\2개월',text)
    text=re.sub(r'(?<![.\d])((?:19|20)\d{2})[.]\s+[.]\s+[.](?=\s*$)',r'\1년 월 일',text)
    # Only the exact span of a strictly increasing single-period range can
    # inherit 오후. A 10-to-2 or overnight span must be written explicitly.
    def afternoon(m):
        return m[0] if int(m[1])>=int(m[3]) else m[0][:m.start(3)-m.start()]+'오후 '+m[0][m.start(3)-m.start():]
    text=re.sub(r'오후[ ]*(1[01]|0?[1-9])[ ]*시(?:[ ]*\d{1,2}분)?[ ]*(부터|[~∼～])[ ]*(1[01]|0?[1-9])[ ]*시(?!간)',afternoon,text)
    # Only a complete numeric millions-of-won field. Never rewrite a
    # decimal, a component of a larger sum, or a different currency.
    def millions(m):
        if re.search(r'(?:억|조|천만|천)\s*$',m.string[:m.start()]):return m[0]
        return str(int(m[1])*100)+'만원'
    text=re.sub(r'(?<![\d.,])([1-9]\d{0,2})\s*백\s*만\s*원',millions,text)
    # A threshold of e.g. N천만원 and N,000만원 is the same. Reject
    # partial matches inside composite, decimal, or foreign-currency amounts.
    def thousands(m):
        if re.search(r'[\d억조천백십만][ ]*$',m.string[:m.start()]):return m[0]
        return str(int(m[1])*1000)+'만원'
    text=re.sub(r'(?<![\d.,])([1-9]\d{0,2})[ ]*천[ ]*만[ ]*원(?!화폐|문|본|칙|서)',thousands,text)
    text=re.sub(r'(\d+)\s*천\s*원',r'\1천원',text)
    # The second endpoint carries the hour unit. No inference across AM/PM.
    def range_hours(m):
        if re.search(r'(?:오전|오후|밤)\s*$',m.string[:m.start()]):return m[0]
        return m[1]+'시~'+m[2]+'시'
    text=re.sub(r'(?<![\d:])([01]?\d|2[0-3])\s*[~∼～]\s*([01]?\d|2[0-4])\s*시(?!간)',range_hours,text)
    # An explicit annual amount already denotes one year. This is lexical
    # equivalence, not permission to infer a new payment period or amount.
    # Keep the distribution and the count together. In particular a
    # quantity said after the object has the same denominator. Only
    # class-like nouns immediately followed by a count participate.
    text=re.sub(r'(?<![가-힣\d])(?:한[ \t]*사람(?:당|은|이|에게|에)|1[ \t]*(?:인|명)(?:당|은|이|에게))'
                r'[ \t]*(프로그램|교육[ \t]*과정|과목|강좌|수업|강의)(?:을|를|은|는)?[ \t]*(?:최대[ \t]*)?(\d+)[ \t]*개(?!월)',
                r'1명당 \2개 \1',text)
    text=re.sub(r'(?<![가-힣\d])(?:한[ \t]*사람(?:당|은|이|에게|에)|1[ \t]*(?:인|명)(?:[ \t]*당)?)[ \t]*'
                r'(?=(?:최대[ \t]*)?\d+[ \t]*(?:개[ \t]*)?(?:프로그램|교육[ \t]*과정|과목|강좌|수업|강의))','1명당 ',text)
    # Match an explicit distribution only before a count. Names, totals,
    # fractions, a household and collective subject stay distinct.
    text=re.sub(r'(?<![가-힣\d])(?:한\s*사람(?:당|은|이|에게)|1(?:인|명)당)\s*(?=(?:최대\s*)?\d+\s*(?:과목|강좌|건(?!물)|개(?!월)|매|장(?!소)|점|권|회(?!원|사)))','1명당 ',text)
    if '가구'in text or '세대'in text:
        from household_rates import canonical
        text=canonical(text)
    # Normalize only an explicitly per-person count, never a group total.
    text=re.sub(r'(?<![가-힣])한\s*사람(?:당|은|이|에게|에)\s*(?=\d+\s*(?:권|점|매|회|만원|원))','1명당 ',text)
    text=re.sub(r'(?<![가-힣])한\s*권당\s*(?=\D{0,16}\d+\s*명)','1권당 ',text)
    text=re.sub(r'(?<![가-힣])한\s*번(?=에?\s*한(?:해|하여))','1회',text)
    text=re.sub(r'(?<![\d가-힣])1(?:인|명)\s*(?=\d+\s*(?:권|점|매|회(?!원|사)|과목|강좌|건(?!물)|책|장(?!소)))','1명당 ',text)
    text=re.sub(r'(?<![\d가-힣])1명(?:은|이)\s+(?=(?:[가-힣]{2,12}에서\s+)?(?:책을\s+)?\d+\s*(?:권|점|매|회))','1명당 ',text)
    text=re.sub(r'연세액|연간\s*세액|한\s*해\s*세금|한\s*해\s*자동차세|(?<![\d.])1\s*년(?:간|[ ]*동안)?(?:의|[ ]*치(?:의)?)?[ ]*(?:세금|세액)(?:[ ]*금액)?','1년 동안의 세금 금액',text)
    # 人 counts in common count/quota notation, not an arbitrary 인 suffix.
    text=re.sub(r'(?<![\d가-힣])(\d+)\s*인(?=\s*(?:당|이상|이하|이내|미만|초과|\d+\s*(?:권|점|원|만원|회|매)))',r'\1명',text)
    text=re.sub(r'낮\s*12시(?:\s*0분)?|정오', '12:00', text)
    text = re.sub(r'(?<=\d),(?=\d{3}(?:\D|$))', '', text)
    text = re.sub(r'(\d+)\s*만\s*원',r'\1만원',text)
    if any(c in text for c in ('자녀','명','여','인','한 사람','작품','출품작','누구든','가구','세대','개소','천','만','백')):
        from counter_roles import equivalent
        text=equivalent(text)
    # Only independently labelled prices in an explicit money field.
    if '원' in text and (',' in text or '，' in text):text=amount_groups.expand(text)
    # Count people only in explicit group ranges and counting rules.
    text=re.sub(r'(?<![\d.])(\d+[ ]*[~∼～][ ]*\d+)[ ]*인(?=[ \t]*(?:[)）\]]|팀|조|구성|참여|모임|그룹|단체))',r'\1명',text)
    text=re.sub(r'(?<!\d)(\d+)인(?:으로|을로)(?=[ \t]*(?:인정|계산|간주|본다|처리))',r'\1명으로',text)
    # The separator is essential: 원/팀 does not imply 원/인. Only simple
    # fields are converted. Never fold a standalone number into a rate.
    text=re.sub(r'(?<![.\d,])(\d+[ \t]*(?:만|천)?원)[ \t]*/[ \t]*(?:인|명)(?=[ \t]*(?:$|\n|[|,)\]]))',r'1명당 \1',text)
    # Exact integer hectare rates. Reject partial matches in composite
    # prices, approximate values, increases, discounts and different units.
    def rate(m):
        if re.search(r'[\d억조만천백][ ]*$',m.string[:m.start()]):return m[0]
        val=int(m[1])
        return '1ha당 '+str(val//10)+'만원' if val>=10 and not val%10 else m[0]
    text=re.sub(r'(?<![\d.,])([1-9]\d{0,6})천원[ \t]*/[ \t]*ha(?![a-zA-Z0-9²])',rate,text)
    # Explicit one-person monetary ceiling. A total or group amount cannot match.
    text=re.sub(r'(?<![\d가-힣])1\s*(?:인|명)당?\s+(?=최대\s*\d[\d,]*\s*(?:만원|원))','1명당 ',text)
    # Keep the count distinct from an ordinal, route number or suggestion.
    text=re.sub(r'(?<![가-힣\d])한\s+번(?=\s*(?:만\s*)?(?:지급|지원|제출|이용|신청|배부|받을|쓸\s*수|발급|에\s*한해))','1회',text)
    # Two adjacent brackets in a narrow table may space out the
    # digits of a duration. Require an independently printed identical
    # number with the same unit and the same bracket label on both lines.
    if '개월' in text and '[' in text:
        def compact_month(m):
            if m[2][0]=='0':return m[0]
            val=m[2]+m[3]
            if not re.search(r'(?<!\d)'+val+r'\s*개월',text):return m[0]
            labels=re.findall(r'\[([가-힣 ]{2,25}?)\s*(?=\d[ ]*\d\s*개월\s*(?:이하|이상|미만|초과))',text)
            if len(labels)<2 or len({v.replace(' ','') for v in labels})!=1:return m[0]
            return m[1]+val
        text=re.sub(r'(\[[가-힣 ]{2,25}?)\s*(\d)[ ]+(\d)(?=\s*개월\s*(?:이하|이상|미만|초과))',compact_month,text)
    # Count, not another loan, sale or document. Apply this notation
    # to an explicit distributive only. A total or unqualified noun does
    # not support a one-per-person rate.
    text=re.sub(r'(?<![가-힣])(?:개별\s*)?(대출|거래|신청|계약|신청서|공사|사건|제출서류)별(?=[\s,:·.)]|로|최대|한도|$)',
                r'\1 1건당',text)
    text=re.sub(r'(?<!\d)(\d+[ \t]*[~∼～][ \t]*\d+)[ \t]*인(?=\s*(?:내외|이내|이하|정도|안팎))',r'\1명',text)
    # Typeset calendar labels next to a clock can have padding, or an
    # empty weekday field. A nearby amount/decimal is not a date. Neither
    # use the system year nor manufacture a weekday from the month.
    def pair_day(m):
        from datetime import date
        try:date(2000,int(m[1]),int(m[2]))
        except ValueError:return m[0]
        return f'{m[1]}월 {m[2]}일'
    text=re.sub(r'(?<![\d.,])(\d{1,2})[ \t]*\.[ \t]*(\d{1,2})(?=[ \t]*\([ \t]*(?:[월화수목금토일](?:요일)?)?[ \t]*\)[ \t]*(?:[01]?\d|2[0-3])[:시])',
                pair_day,text)
    # A list of fixed reference dates in parentheses after a calendar
    # label. Both parts must be genuine month/day fields. Decimal amounts,
    # arbitrary pairs, malformed dates and years are not expanded.
    def anchors(m):
        from datetime import date
        try:
            for mo,day in ((m[2],m[3]),(m[4],m[5])):date(2000,int(mo),int(day))
        except ValueError:return m[0]
        return f'{m[1]}{m[2]}월 {m[3]}일, {m[4]}월 {m[5]}일)'
    text=re.sub(r'((?:기준일|일자|지급일|입금일|기한|신청일|마감일|접수일|개최일|납기일|휴관일)[ \t]*\([ \t]*)(\d{1,2})\.[ \t]*(\d{1,2})\.?[ \t]*[,，][ \t]*(\d{1,2})\.[ \t]*(\d{1,2})\.?[ \t]*\)',anchors,text)
    # A date field whose labels and values were separated by PDF text ordering.
    text = re.sub(r'(년\s*월\s*일[^\n\d]{0,30})\n\s*((?:19|20)\d{2})\s+(\d{1,2})\s+(\d{1,2})(?=\s|\()',
                  r'\1\n\2년 \3월 \4일',text)
    years = set(re.findall(r'(?<!\d)(?:19|20)\d{2}(?!\d)', context))
    def year(m):
        candidates = [y for y in years if y.endswith(m[1])]
        return candidates[0]+'년' if len(candidates)==1 else m[0]
    # A bare YY.MM.DD requires an independently printed, unique matching
    # year and a real calendar date. Never expand an ambiguous century.
    def short_stamp(m):
        from datetime import date
        candidates=[y for y in years if y.endswith(m[1])]
        if len(candidates)!=1:return m[0]
        try:date(int(candidates[0]),int(m[2]),int(m[3]))
        except ValueError:return m[0]
        return f'{candidates[0]}년 {m[2]}월 {m[3]}일'
    text=re.sub(r"(?<![\d.'’‘/])(\d{2})\.[ \t]*(\d{1,2})\.[ \t]*(\d{1,2})\.(?=[ \t]*(?:\([월화수목금토일](?:요일)?\)|\d{1,2}:\d{2}|[~∼～]|$))",short_stamp,text)
    text=re.sub(r'(?<!\d)((?:19|20)\d{2})[ \t]+(0?[1-9]|1[012])\.[ \t]*(\d{1,2})\.(?=\s*\([월화수목금토일]\))',r'\1년 \2월 \3일',text)
    # Some stamps are printed with both the final dot/number and an
    # explicit day suffix. Consume just the suffix, never an adjacent
    # Sunday label or a following word such as 일정.
    text=re.sub(r"((?:[’‘'\x60]\s*\d{2}|(?<!\d)(?:19|20)\d{2})[./]\s*\d{1,2}[./]\s*\d{1,2})\.?일(?=부터|까지|이후|이전|당일|에는|을|에|이내|경|[~∼,，;，)）.(（\s]|$)",r"\1",text)
    # Expand only explicitly abbreviated years, with a unique year in this document.
    text = re.sub(r"[’‘'`]\s*(\d{2})[./]\s*(\d{1,2})[./]\s*(\d{1,2})\.?",r"’\1년 \2월 \3일",text)
    text = re.sub(r"[’‘'`]\s*(\d{2})\s*년", year, text)
    text = re.sub(r'(?<!\d)(\d{4})\s*[./-]\s*(\d{1,2})\s*[./-]\s*(\d{1,2})\s*\.?', r'\1년 \2월 \3일', text)
    text = re.sub(r'(?<![\d.])(\d{1,2})\s*\.\s*(\d{1,2})\s*\.(?!\d)',lambda m:f'{m[1]}월 {m[2]}일' if 1<=int(m[1])<=12 and 1<=int(m[2])<=31 else m[0], text)
    # A weekday explicitly disambiguates day notation from a decimal amount.
    text = re.sub(r'(?<![\d.])(\d{1,2})\s*\.\s*(\d{1,2})(?=\s*\([월화수목금토일](?:요일)?\))',
                  lambda m:f'{m[1]}월 {m[2]}일' if 1<=int(m[1])<=12 and 1<=int(m[2])<=31 else m[0],text)
    # A range made up of two complete year/month fields, not versions,
    # decimal amounts, individual years or partial day dates.
    ym=r'((?:19|20)\d{2})\.[ \t]*(0?[1-9]|1[012])\.'
    text=re.sub(r'(?<![\d./])'+ym+r'[ \t]*[~∼～][ \t]*'+ym+r'(?![ \t]*\d)',
                r'\1년 \2월~\3년 \4월',text)
    # In an explicit same-month range only, restore a day-only endpoint.
    def same_month(m):
        from datetime import date
        y,month,day,join,last=m.groups()
        if int(last)<int(day):return m[0]
        try:date(int(y or 2000),int(month),int(last))
        except ValueError:return m[0]
        return m[0][:m.start(5)-m.start()]+f'{month}월 {last}일'
    text=re.sub(r'(?:(\d{4})년\s*)?(\d{1,2})월\s*(\d{1,2})일(\s*(?:\([월화수목금토일]\)\s*)?[~∼～]\s*)(\d{1,2})\.(?=\s*\([월화수목금토일]\))',same_month,text)
    # A comma-delimited same-month list of printed calendar days is
    # neither a duration nor a time range. Both weekday labels must exist.
    text=re.sub(r'(?:(\d{4})년[ \t]*)?(\d{1,2})월[ \t]*(\d{1,2})일([ \t]*\([월화수목금토일]\)[ \t]*[,，][ \t]*)(\d{1,2})(?=일[ \t]*\([월화수목금토일]\))',
                lambda m:same_month(m).removesuffix('일') if int(m[5])>=int(m[3]) else m[0],text)
    def clock(m):
        hour=int(m[2]);minute=int(m[3] or m[4] or 0)
        if not 1<=hour<=12 or minute>59:return m[0]
        hour=hour%12+(12 if m[1]=='오후' else 0)
        return f'{hour:02}:{minute:02}'
    text=re.sub(r'(오전|오후)\s*(\d{1,2})(?::(\d{2})|시(?:\s*(\d{1,2})분)?)',clock,text)
    def night_clock(m):
        hour=int(m[1]);minute=int(m[2] or 0)
        if not 1<=hour<=12 or minute>59:return m[0]
        if hour>=6:hour=24 if hour==12 else hour+12
        if hour==24 and minute:return m[0]
        return f'{hour:02}:{minute:02}'
    text=re.sub(r'밤\s*(\d{1,2})시(?:\s*(\d{1,2})분)?',night_clock,text)
    from reading_equivalence import not_clock,short_calendar
    text=short_calendar(text)
    def bare_clock(m):
        if not_clock(m):return m[0]
        hour=int(m[1]);minute=int(m[2] or 0)
        return f'{hour:02}:{minute:02}' if 0<=hour<=24 and 0<=minute<60 and (hour<24 or minute==0) else m[0]
    # 09시 and 오전 9시는 같은 시각이다. '9시간'의 기간은 변환하지 않는다.
    text=re.sub(r'(?<![\d:])(\d{1,2})\s*시(?!간)(?:\s*(\d{1,2})\s*분)?',bare_clock,text)
    return text

def numbers(text):
    return {value(n) for n in re.findall(r'\d+(?:\.\d+)?', normalize(text))}

def quantities(text):
    """No conversion between currencies, age, duration or totals and per-person rates."""
    text=normalize(text)
    pairs=set()
    fields=text.splitlines()
    # Do not let minutes, a phone number or a label in the next cell
    # form a spurious age (16:20 LF 세 부 일 정) or unit. A split unit in
    # running text remains covered. Keep all clocks for the clock checker.
    text=re.sub(r'(?<!\d)\d{1,2}:\d{2}(?!\d)', ' / ', text)
    text=re.sub(r'(\d)[ \t]*\n(?=[^\d:：\n]{1,35}[:：])',r'\1 | ',text)
    for n,u,per in re.findall(r'(\d+(?:\.\d+)?)\s*(만원|천원|개월|퍼센트|세(?!대|금|부\s*일정)|명(?!단|칭)|인|원(?!문|본|칙|서)|%)\s*(당(?!일|사|초|첨))?',text):
        if u=='인' and not per:continue  # Do not read legal article suffixes as people.
        u={'인':'명','퍼센트':'%'}.get(u,u)
        pairs.add((value(n),u+('당' if per else '')))
    # Explicit per-person quota notation, e.g. 1인 5권. This does not turn a
    # total amount or an arbitrary people count into a per-person allowance.
    if re.search(r'(?<!\d)1명\s*\d+\s*(?:권|점|회|매|원|만원)',text):pairs.add(('1','명당'))
    # A single value after a reversed PDF field label, not an arbitrary table value.
    for line in text.splitlines():
        m=re.fullmatch(r'\s*[○□\-]?\s*[^\d:：\n]{1,35}\b(명|원|만원)\s*[:：]\s*(\d+(?:\.\d+)?)\s*',line)
        if m:pairs.add((value(m[2]),m[1]))
    # Unit in parentheses is part of exactly one labelled cell. Require
    # the whole field on its own line and preserve its precise multiplier.
    if '(' in text or '（' in text:
        from typed_cells import plain_field
        for line in fields:
            field=plain_field(line)
            if field:pairs.add((value(field[0]),field[1]))
    # A PDF may extract an amount's parenthesized value after the label and unit.
    # Accept only a monetary field with one value and no intervening number/unit.
    for m in re.finditer(r'(?:한도액|지원액|지원금액|금액)\s*(만원|천원|원)\s*([^\d()\n]{0,60})\n\s*\(\s*(\d+(?:\.\d+)?)\s*\)',text):
        if not re.search(r'만원|천원|원|금액|한도액',m[2]):pairs.add((value(m[3]),m[1]))
    return pairs

def dates(text):
    return {(int(y) if y else None,int(m),int(d)) for y,m,d in re.findall(r'(?:(\d{4})년\s*)?(\d{1,2})월\s*(\d{1,2})일',text)}

def thresholds(text):
    text=re.sub(r'(\d+)\s*개월\s*령(?=\s*(?:이상|이하|미만|초과))',r'\1개월',text)
    # An explicit shared operator on two named amounts. The ordinary
    # parenthesis of an exception must never inherit a condition.
    text=re.sub(r'((?:급여|임금|소득|소득액|수입액|매출액|자산|지원금|보수|연봉|재산|급여액|단가)\s*(?:가|이)?\s*\d+(?:\.\d+)?\s*(?:만)?원)\s*([（(]\s*[가-힣]{2,13}(?:소득|금액|급여|월액|소득액|소득금액|자산|매출액)\s*(?:이|가)?\s*\d+(?:\.\d+)?\s*(?:만)?원)\s*[)）]\s*(이하|이상|미만|초과)',r'\1 \3 \2 \3)',text)
    return {(value(n),u,op) for n,u,op in re.findall(r'(\d+(?:\.\d+)?)\s*(세|명|원|만원|개월|년|일|%)\s*(이상|이하|미만|초과)',text)}

def course_limits(normalized):
    loc=r'(?<!\d)1명당[ \t]*(?:최대[ \t]*)?(\d+)[ \t]*(?:개[ \t]*)?(?:프로그램|교육[ \t]*과정|과목|강좌|수업|강의)'
    return set(re.findall(loc,normalized))

def check_facts(text,evidence,document=''):
    source=normalize(evidence,document);answer=normalize(text,document)
    from value_evidence import matching_won,rate_conflict,moved_price
    source,answer=matching_won(source,answer)
    failures=[]
    def add(code,message):failures.append({'code':code,'message':message})
    if '*'in evidence or '＊'in evidence:
        from form_columns import reversed_requirement
        for err in reversed_requirement(evidence,text):add('required_field_optional',err)
    if any(v in evidence+text for v in ('분기','반기','개월','달마다')):
        from condition_links import period_conflict
        if period_conflict(evidence,text):add('period_mismatch','기간과 반복 주기는 다르게 확인해야 해요.')
    import formula_order
    for message in formula_order.issues(evidence,text):add('expression_order',message)
    import measure_proof
    for message in measure_proof.closed_issues(evidence,text):add('closed_range',message)
    import qualifying_events
    for message in qualifying_events.checks(evidence,text):add('scope_condition',message)
    import reporting_window
    for message in reporting_window.checks(evidence,text):add('reporting_window',message)
    if '원'in answer and '원'in source:
        from household_rates import conflict
        if msg:=conflict(source,answer):add('household_rate',msg)
        if moved_price(source,answer):add('price_owner','해당 항목과 금액의 연결을 다시 확인해 주세요.')
        if rate_conflict(source,answer):add('fee_scope','금액이 같아도 시간당, 한 번에, 사람마다 적용되는 기준은 서로 달라요.')
        from source_recovery import measure_swap
        for err in measure_swap(source,answer):add('named_amount',err)
    from counter_roles import mismatches
    if msg:=mismatches(source,answer):add('count_assignment',msg)
    from value_evidence import excess_misread
    if excess_misread(source,answer):add('excess_basis','기준을 넘었을 때 본인이 내는 돈이 생기는 것과 넘은 금액만 내는 것은 달라요.')
    limits=course_limits(source)
    if limits and course_limits(answer)-limits:
        add('personal_limit','한 사람이 신청할 수 있는 수가 원문과 달라요.')
    if numbers(answer)-numbers(source):add('number_mismatch','설명에 적힌 숫자를 연결된 원문에서 찾지 못했어요.')
    import member_limits
    missing,wrong=member_limits.reconcile(source,answer,quantities(answer)-quantities(source))
    if missing and '인' in source:
        from compact_print import named_counts
        missing=named_counts(source,answer,missing)
    if '명' in answer and ('(' in source or '（' in source):
        from compact_print import lost_modifier
        wrong=wrong or lost_modifier(source,answer)
    if wrong:add('named_interval','누가 몇 명까지 참여할 수 있는지 다시 확인해 주세요.')
    if missing:add('quantity_mismatch','인원, 금액 또는 나이의 단위가 연결된 원문과 맞는지 확인하지 못했어요.')
    clocks=lambda s:{(int(h),int(m)) for h,m in re.findall(r'(?<!\d)(\d{1,2}):(\d{2})(?!\d)',s)}
    if clocks(answer)-clocks(source):add('time_mismatch','설명에 적힌 시각이 연결된 원문과 맞는지 확인하지 못했어요.')
    from compact_print import cross
    if cross(evidence,answer,source):add('paired_date','원문과 다른 기간의 시작일과 마지막 날이 함께 적혔어요.')
    source_dates=dates(source)
    for y,m,d in dates(answer):
        # A yearless source date is valid only if the surrounding document has one unique year.
        supported=(y,m,d) in source_dates or (y is None and any((sm,sd)==(m,d) for _,sm,sd in source_dates))
        if not supported and (None,m,d) in source_dates:
            years=set(re.findall(r'(?<!\d)((?:19|20)\d{2})(?!\d)',source))
            supported=years=={str(y)}
        if not supported:
            add('date_mismatch','날짜의 연도, 월, 일이 원문과 같은지 확인하지 못했어요.');break
    for n,u,op in thresholds(answer):
        same=[o for sn,su,o in thresholds(source) if (sn,su)==(n,u)]
        if same and op not in same:
            add('boundary_mismatch','이상, 이하, 미만, 초과의 조건이 원문과 달라요.');break
    return failures


def omitted_cautions(passages,clauses):
    """Narrow omission alarms for explicit exception phrases, not an NLI judge.

A cited paragraph may contain several conditions. Citing it is not proof that its
qualifier was retained. These rules name the limited cases actually inspected.
"""
    alarms=[]
    for ref,passage in passages.items():
        outputs=' '.join(c.get('scope','')+' '+c['text'] for c in clauses if ref in c.get('sources',[]) and c.get('state')!='needs_review')
        compact=re.sub(r'\s+','',outputs)
        # Explicit place restriction in a labelled field. Matching a region in
        # an institution name or a recommendation is not preserving a restriction.
        region=re.search(r'(?:사용기관|사용처|이용기관)\s*[:：]?\s*([가-힣]{2,12})\s+(?:내|안|관내)\b',passage['text'])
        if region:
            place=region[1]
            supported=any(re.search(re.escape(place)+r'(?:특별자치도|특별시|광역시|도|시)?(?:의)?(?:지역)?(?:의|안|내|에있는)',re.sub(r'\s+','',s))
                          for s in re.split(r'[.!?\n]',outputs) if not re.search(r'권장|독려|권해',s))
            if not supported:
                alarms.append({'code':'missing_location_restriction','sources':[ref],
                    'message':'이용할 수 있는 기관의 지역 제한이 설명에 포함됐는지 확인해야 해요.',
                    'source_excerpt':passage['text'],'check_scope':'explicit_location_field_only'})
        for line in passage['text'].splitlines():
            source=re.sub(r'\s+','',line)
            m=re.search(r'(신청|접수|사용|이용)(기간|기한|일정).*변경',source)
            period_words = ('사용기간','이용기간') if m and m[1] in ('사용','이용') and m[2]=='기간' else ((m[1]+m[2],) if m else ())
            if m and not (any(w in compact for w in period_words) and re.search(r'변경|바뀔|달라질',compact)):
                alarms.append({'code':'missing_change_caution','sources':[ref],
                    'message':m[1]+m[2]+'이 바뀔 수 있다는 원문의 안내가 설명에 빠져 있을 수 있어요.',
                    'source_excerpt':line.strip(),'check_scope':'literal_caution_only'})
            if '유효기간' in source and re.search(r'갱신|재발급',source) and not ('유효기간' in compact and re.search(r'갱신|재발급|다시발급',compact)):
                alarms.append({'code':'missing_card_renewal','sources':[ref],
                    'message':'카드 유효기간과 갱신에 관한 원문의 안내가 설명에 빠져 있을 수 있어요.',
                    'source_excerpt':line.strip(),'check_scope':'literal_caution_only'})
    return alarms
