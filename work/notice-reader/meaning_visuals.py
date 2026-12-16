"""Choose an existing illustration only when its meaning fits a supported atom."""
import re


def choose(rule,texts):
    if rule.get('uncertainty') or any(n['op']=='unknown' for n in rule['nodes']):return None
    atoms=[n for n in rule['nodes'] if n['op']=='atom']
    if any(n['role']=='time' and re.search(r'\d+\s*(?:월|일|년)|\d{4}[.\-/]',texts.get(n['id'],'')) for n in atoms):
        return {'asset':'calendar','alt':'달력에서 날짜를 확인하는 모습','purpose':'date_reference_not_eligibility'}
    for n in atoms:
        t=texts.get(n['id'],'')
        if n['role']!='action' or n['modality'] not in ('required','permitted','recommended'):continue
        if re.search(r'안\s*돼|금지|불가|하지\s*않|할\s*수\s*없|내지\s*않',t):continue
        if re.search(r'서류|신청서|동의서',t):return {'asset':'document','alt':'서류를 준비하고 작성하는 모습','purpose':'action_support'}
        if re.search(r'카드.{0,12}결제|카드로',t):return {'asset':'card','alt':'카드를 단말기에 대고 결제하는 모습','purpose':'action_support'}
        if re.search(r'수업|강좌|교재',t):return {'asset':'learning','alt':'책을 읽으며 배우는 모습','purpose':'action_support'}
    return None
