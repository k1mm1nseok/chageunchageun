"""Shared editorial contract. Findings are work items, never comprehension proof.

No document IDs, prepared answers, replacement dictionary, or network calls.
Facts remain in the source; retrieved definitions only explain their vocabulary.
"""
import re
from term_matching import matches_term

VERSION = '2026-12-10-source-bound-language-v1'
POLICY = '''쉬운 설명은 말끝만 해요로 바꾸는 작업이 아니다.
누가 무엇을 해야 하는지, 어떤 경우에 해당하는지 일상적인 동사로 설명한다. 명사만 이어진 행정 표현은 행동이나 상태를 나타내는 문장으로 풀어 쓴다.
한 문장에 여러 행동을 몰아넣지 않는다. 문장을 나누더라도 대상, 조건의 모두/하나 이상 관계, 예외, 날짜와 금액, 단위, 의무/가능/금지는 유지한다. 짧게 쓰려고 조건을 지우지 않는다.
법정 자격명, 서류명, 기관명은 알아볼 수 있도록 유지하되 낯선 말만 남겨 놓지 않는다. 문맥에 맞는 쉬운 뜻을 먼저 설명하고 필요한 정식 명칭을 함께 적는다.
단어 하나뿐 아니라 복합 표현도 살핀다. 어려운 말을 다른 어려운 말로 바꾸지 않는다. 이미 익숙한 말이나 화면의 버튼 이름을 억지로 바꾸지 않는다.
용어 풀이와 표현 사례는 말뜻 참고다. 원문에 없는 신청 기준이나 예외, 조언을 보충하는 근거로 사용하지 않는다. 다의어는 이 원문의 뜻과 일치할 때만 참고한다.
정확한 뜻을 원문이나 제공된 풀이로 확인할 수 없으면 임의로 정의하지 않는다. 원문의 이름은 유지하고 확인이 필요한 용어로 남긴다.
같은 정의를 문장마다 되풀이하지 않는다. 반복된 조건은 적용 대상이 완전히 같은 경우에만 함께 설명한다.'''


def grounded_terms(candidates, units):
    """Keep model-suggested vocabulary only when literally present in its refs."""
    accepted = []; rejected = []
    if not isinstance(candidates, list):
        return [], [{'reason': 'invalid_term_list'}]
    for item in candidates:
        if (not isinstance(item, dict) or set(item) != {'term', 'refs'}
                or not isinstance(item['term'], str) or not 2 <= len(item['term'].strip()) <= 96
                or not isinstance(item['refs'], list) or not item['refs']):
            rejected.append({'reason': 'invalid_term_item'}); continue
        term = item['term'].strip()
        refs = list(dict.fromkeys(k for k in item['refs'] if isinstance(k, str)))
        needle = re.sub(r'\s+', '', term)
        if len(refs) != len(item['refs']) or any(k not in units or needle not in re.sub(r'\s+', '', units[k]['text']) for k in refs):
            rejected.append({'term': term, 'reason': 'term_not_in_cited_source'}); continue
        old = next((r for r in accepted if r['term'] == term), None)
        if old:
            old['refs'] = list(dict.fromkeys(old['refs'] + refs))
        else: accepted.append({'term': term, 'refs': refs})
    return accepted, rejected


def sentence_findings(text):
    findings = []
    for sentence in re.split(r'\n|(?<=[.!?])\s+', text):
        if len(sentence) > 90:
            findings.append({'code': 'long_sentence', 'text': sentence,
                             'action': '조건을 빼지 말고 의미 단위로 문장을 나누기'})
        if re.search(r'(?:여부(?:를|가|는)?\s*(?:확인|판단)|에\s*(?:의거|의하여)|의\s*이행|실시\s*예정)', sentence):
            findings.append({'code': 'administrative_expression', 'text': sentence,
                             'action': '누가 무엇을 하는지 일상적인 동사로 풀어 쓰기'})
    return findings


def wording_tasks(rules, units, references, discovered=(), texts=None):
    """Atom-specific obligations for the EXISTING writing/audit call.

    Referenced phrases absent from the generated text remain rewrite tasks: the
    auditor must verify that their meaning survived rather than simply deleting
    the difficult word. A missing dictionary definition is explicit.
    """
    tasks = []
    for rule in rules:
        for node in rule['nodes']:
            if node['op'] != 'atom': continue
            ids = {e['unit'] for e in node['evidence']}
            source_ids = {units[k]['source'] for k in ids if k in units}
            source = '\n'.join(units[k]['text'] for k in ids if k in units)
            text = (texts or {}).get(rule['id'], {}).get(node['id'], node.get('claim', ''))
            refs = [r for r in references if source_ids & set(r.get('eligible_source_ids', []))
                    and (not r.get('eligible_units') or ids.intersection(r['eligible_units']))
                    and matches_term(source, r.get('aliases') or [r.get('term', '')])]
            preserved = {r['term'] for r in refs if r['role'] == 'keep_original_name'}
            terms = list(dict.fromkeys([r['term'] for r in refs if r['role'] not in
                          ('keep_original_name', 'style_only_not_document_facts', 'style_candidate_not_document_facts')]
                          + [t['term'] for t in discovered if ids & set(t['refs'])]))
            requirements = []
            for term in terms:
                if term in preserved: continue
                related = [r for r in refs if r['term'] == term]
                requirements.append({'term': term,
                    'present_in_draft': matches_term(text, [term]),
                    'reference_ids': [r['id'] for r in related],
                    'definition_available': any(r['role'] in ('curated_term_help', 'term_explanation_candidate') for r in related)})
            # Keep model-facing directions in Korean, including missing-reference handling.
            for requirement in requirements:
                requirement['action'] = ('이 문맥의 뜻을 쉬운 문장으로 설명하고 필요한 정식 명칭은 함께 유지하기'
                    if requirement['definition_available'] else
                    '원문과 표현 참고만으로 풀 수 있는지 확인하기. 확인되지 않는 뜻이나 자격을 추측하지 않기')
            findings = sentence_findings(text)
            if requirements or findings:
                tasks.append({'rule': rule['id'], 'node': node['id'], 'source_units': sorted(ids),
                              'terms': requirements, 'findings': findings})
    return tasks


def residual_report(rules, units, references, discovered, texts):
    tasks = wording_tasks(rules, units, references, discovered, texts)
    return {'policy_version': VERSION, 'human_comprehension_verified': False,
            'automatic_detection_is_exhaustive': False,
            'items': [{'rule': t['rule'], 'node': t['node'], 'findings': t['findings'],
                       'retained_terms_to_check': [x for x in t['terms'] if x['present_in_draft']]}
                      for t in tasks if t['findings'] or any(x['present_in_draft'] for x in t['terms'])]}
