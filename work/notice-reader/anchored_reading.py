"""Lossless display and narrow, independently checkable repairs for public PDFs."""
import re
from fact_checks import check_facts, normalize
from general_reader import unit_text

def compact(s):
    return re.sub(r'\s+','',s)

def table_lines(u):
    table=u.get('table_cells',{})
    cols=table.get('columns',[])
    cells=table.get('cells',[])
    if not cols or len(cols)!=len(cells) or not all(c.strip() for c in cols+cells):return []
    return [(compact(k),' '.join(v.split())) for k,v in zip(cols,cells)]

def dense_table(u):
    pairs=table_lines(u)
    return len(pairs)>1 and any(len(re.findall('[▪●◆]',s))>=4 for _,s in pairs)

def table_reading(u):
    # Each cell keeps its original column, every bullet, qualifiers and footnotes.
    # No suggestion that a source transcription has passed semantic review.
    pairs=table_lines(u)
    if not pairs:return None
    label={'구분':'구분','대상':'해당하는 사람이나 기관','신청대상':'신청할 수 있는 사람',
           '지원규모':'지원 규모','유형':'해당하는 경우','조치사항':'적용되는 조치'}
    if not all(k in label for k,v in pairs):return None
    lines=[]
    for k,v in pairs:
        value=re.sub(r'\s*([▪●◆])\s*',r'\n\1 ',v)
        lines.append(label[k]+'  '+value)
    return '\n'.join(lines)

def restore_period(u,text):
    # Only a line recovered at the original PDF coordinates can repair a
    # complete date range absent from a proposed correction. No inferred years.
    lines=u.get('coordinate_reading_lines',[])
    if len(lines)!=1 or re.search(r'\d',text) or u.get('source_quality'):return None
    line=lines[0].strip()
    m=re.fullmatch(r'[○●◆□*\s]*(신청|접수|등록|모집|제출|납부)\s*기간\s*[:：]\s*(.+)',line)
    if not m:return None
    day=r'(?:\d{4}\s*[.]\s*)?\d{1,2}\s*[.]\s*\d{1,2}[.]?(?:\s*\([월화수목금토일]\))?(?:\s+\d{1,2}:\d{2})?'
    when=re.fullmatch('('+day+r')\s*[~∼〜～]\s*('+day+')',m[2])
    if not when:return None
    def readable(d):
        return re.sub(r'(?:(\d{4})\s*\.\s*)?(\d{1,2})\s*\.\s*(\d{1,2})\.?',
                      lambda x:((x[1]+'년 ') if x[1] else '')+str(int(x[2]))+'월 '+str(int(x[3]))+'일',d)
    period=f'{m[1]} 기간은 {readable(when[1])}부터 {readable(when[2])}까지예요.'
    if check_facts(period,line,line):return None
    return period+' '+text

def plain_terms(text,source):
    # Exact phrases in a matching context only. Keep identifiers and quotations.
    if re.search(r'["“”「」『』\[\]<>]',text):return text
    rules=[
      ('연세액','연세액의','한 해 세금의'),('연세액','연세액을','한 해 세금을'),
      ('세액','세액의','세금의'),('공제','공제해요','빼 줘요'),('공제','공제받아요','할인받아요'),
      ('공제','공제하는 내용이에요','빼 주는 거예요'),
      ('납부','납부하지 않으면','돈을 내지 않으면'),('납부','납부하면','돈을 내면'),
      ('납부','납부할 수 있어요','돈을 낼 수 있어요'),
      ('신청일','신청일 기준 주민등록주소지가','신청하는 날 주민등록에 적힌 주소가'),
      ('미취업','미취업 상태인','현재 취업하지 않은'),
      ('접수처','접수처는','신청을 받는 곳은'),('서류','제출해야 하는 서류','내야 하는 서류'),
      ('반납','반납기일까지','정해진 날까지'),('신청','신청 완료 여부를','신청을 끝까지 마쳤는지'),
      ('우선선정','우선 선정해요','먼저 뽑아요'),
      ('지참','지참해야 해요','가져가야 해요'),('지참','지참하세요','가져가세요'),
      ('구비서류','구비서류는','준비할 서류는'),
      ('신청일','신청일 기준 주민등록 주소가','신청하는 날 주민등록에 적힌 주소가'),
      ('신청가능','신청 가능해요','신청할 수 있어요'),
      ('선발','우선 선발해요','먼저 뽑아요'),('접수','접수 기간은','신청을 받는 기간은')]
    for anchor,old,new in rules:
        if anchor not in compact(source):continue
        if anchor in ('연세액','공제','세액') and not re.search(r'세액|자동차세|소득세|세금',source):continue
        if anchor=='납부' and re.search(r'세금|금액|회비|요금|비용|부담금|세액|원[을를]',text):continue
        text=re.sub(r'(?<![가-힣])'+re.escape(old),new,text)
    if '자동차세' in source and '연세액' in source:
        text=text.replace('자동차세 한 해 세금을','한 해 자동차세를')
    return text

def eligibility_from_fields(u):
    """A narrow typed row. No facts borrowed from adjacent rows or examples."""
    pairs=table_lines(u)
    if [k for k,v in pairs]!=['구분','신청대상','지원규모'] or u.get('source_quality'):return
    name,condition,count=[v for k,v in pairs]
    if not re.fullmatch(r'[가-힣A-Za-z ·‧]{2,22}',name):return
    if not re.fullmatch(r'[\d,]+\s*명(?:\s*내외)?',count):return
    m=re.fullmatch(r'((?:만\s*)?\d+\s*세\s*이상)\s*성인\s*중\s*([^※\n]+?)\s*※\s*(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.\s*(이전|이후)\s*출생한\s*자',condition)
    if not m or re.search(r'제외|한정|우선|선착순|예외|제한|다만|경우|미만|가능|해당|아닌|아니',m[2]):return
    if not re.fullmatch(r'[가-힣 *·‧]{2,70}',m[2]):return
    return (f'{name} 신청 대상은 {m[1]} 성인 중 {m[2]}이에요. '
            f'{m[3]}년 {int(m[4])}월 {int(m[5])}일 {m[6]}에 태어난 사람이어야 해요. '
            f'지원 규모는 {count}예요.')

def location_field(u,body):
    """Replace an invented subgroup only for a closed, explicit place field."""
    if u.get('source_quality') or u.get('table_cells'):return
    s=' '.join(u['text'].split())
    m=re.fullmatch(r'[○●◆□]\s*(사용기관|사용처|이용기관|이용장소)\s*[:：]?\s+([가-힣]{2,10})\s+(?:내|관내)\s+([가-힣 ]{2,36}(?:기관|센터|시설|도서관|가맹점))\s*[:：]?\s*\*?',s)
    if not m or re.search('제외|경우|해당|또는|단,|외의|모든|미등록',s):return
    first,sep,rest=body.partition('. ')
    if not sep or not re.fullmatch(r'[가-힣A-Za-z·‧ ]{2,28}(?:은|는) [가-힣 ]{2,70}(?:에서 쓸 수 있어요|에서 사용할 수 있어요|에서 이용할 수 있어요)',first):return
    if m[2] not in first or compact(m[3]) not in compact(first):return
    if m[1]=='사용기관':
        return f'{m[2]} 안에 있는 {m[3]}에서 쓸 수 있어요. '+rest
    particle='은' if (ord(m[1][-1])-44032)%28 else '는'
    ending='이에요' if (ord(m[3][-1])-44032)%28 else '예요'
    return f'{m[1]}{particle} {m[2]} 안에 있는 {m[3]}{ending}. '+rest
