"""Retrieve only reviewed, reusable phrasing. Do not read archive examples at request time."""
from functools import lru_cache
from pathlib import Path
import json,re,os,hashlib
ROOT=Path(__file__).resolve().parents[2]
CARDS=ROOT/'outputs/rag-integration/v11/wording.json'
CLAUSE=re.compile(r'[;!?\n]|(?<=[다요음함])\.(?=\s|$)')
SPACE=re.compile(r'\s+')
PARTICLE=r'(?:은|는|이|가|을|를|의|에|에서|으로|로|만|에도|에는|에게|까지|부터|으로부터|로부터|와|과|란|도|나|이나|입니다|이면|이라면|인|인만큼|에만|만을|별|이다|보다|으로는|으로도|로도|내|에서는|에따라|일|시|한|할|할때|하는|하고|하여|하지|하면|하도록|해야|하여야|합니다|한다|한후|했다|한다면|하며|하거나|할수|하세요|되면|된다|됩니다|된|될|됨|된후|받은|받을|받는|받아|받고|받으려면)?'
def pattern(term,kind):
    token=r'\s*'.join(map(re.escape,SPACE.sub('',term)))
    attached=term in ('에 한하여','에 한해','하지 아니한다','하여야 한다','할 수 없다','하지 않으면','이내에')
    prefix='' if attached else r'(?<![\w])'
    follow=PARTICLE if kind=='term' else ('(?:에|에는|에도|으로|입니다|이다|인|이며|이고|했다|이다|합니다|라면|으로는)?' if term in ('기간 내','기한 내','한도 내','발급 후','실시할 예정','위반 시','중 하나') else '')
    if term in ('신청일','제출기한','납부기한','접수처','기간 내','유효기간','보증금','재발급'):
        follow='(?:'+follow+'|로부터|으로부터|까지는|까지도|이후|전까지|만료|내에|안에|이내|에는|에도)'
    return re.compile(prefix+token+follow+r'(?!\w)')
def matches(card,source):
    term=card['term'];pat,yes,no=compiled(term,card['kind'],card['require'],card['exclude'])
    for clause in CLAUSE.split(source):
        if not pat.search(clause):continue
        compact=SPACE.sub('',clause)
        if yes.search(compact) and not (no and no.search(compact)):
            yield clause
@lru_cache(maxsize=500)
def compiled(term,kind,yes,no):
    return pattern(term,kind),re.compile(yes),re.compile(no) if no else None
def signature():
    if os.getenv('NOTICE_V11_WORDING','1')=='0':return ''
    try:return stamp(CARDS.stat().st_mtime_ns)
    except OSError:return ''
@lru_cache(maxsize=2)
def stamp(mtime):
    return hashlib.sha256(CARDS.read_bytes()).hexdigest()
@lru_cache(maxsize=2)
def load(version):
    if not version:return ()
    try:
        data=CARDS.read_bytes()
        if hashlib.sha256(data).hexdigest()!=version:return ()
        cards=json.loads(data)
        if any(not c.get('supports') or re.search(r'\d|https?://|@',c['term']+c['text']) or c['kind'] not in ('term','phrase') for c in cards):return ()
        return tuple(cards)
    except (OSError,ValueError,TypeError,KeyError):return ()
def select_more(units,ids,earlier=(),limit=5):
    hits=[];covered=set()
    for ref in earlier:
        for term in [ref.get('term') or '',ref.get('original_example') or '',*(ref.get('aliases') or [])]:
            if term:covered.update((source,SPACE.sub('',term)) for source in ref.get('eligible_source_ids',[]))
    for c in load(signature()):
        label=c['term'];compact=SPACE.sub('',label)
        refs=[]
        for k in ids:
            if k not in units:continue
            unit=units[k];source=unit['source'];text=unit['text']
            if source in refs or (source,compact) in covered:continue
            if label[0] not in text:continue
            if next(matches(c,text),None) is not None:refs.append(source)
        if refs:hits.append((c,refs))
    result=[]
    for c,refs in sorted(hits,key=lambda pair:(-pair[0]['priority'],-len(pair[0]['term']),-pair[0]['supports'],pair[0]['term'])):
        term=c['term']
        refs=[s for s in refs if not any(s in r['eligible_source_ids'] and SPACE.sub('',term) in SPACE.sub('',r['original_example']) for r in result)]
        if not refs:continue
        result.append(dict(id='notice-v11/'+c['key'],role='style_only_not_document_facts',
            reference_kind='wording',original_example=term,explanation=c['text'],eligible_source_ids=refs,
            scope='해당 원문에서 같은 뜻일 때만 참고. 조건, 예외와 수치는 현재 원문만 따른다.',
            automatic_substitution=False,do_not_copy_dates_amounts_or_eligibility=True))
        if len(result)>=limit:break
    return result
