"""Detect omitted actions in retrieved example pairs. This is a partial coverage check."""
import re

ACTIONS = (
    (r'(?:취득|도입|구입|설치|운영|개발|준비|구축|참여|비용|경비)\s*지원', r'지원|돕|도와|보조|대신 내|부담해'),
    (r'(?:지정서|증명서|확인서|허가증|인증서)\s*발급', r'발급|내주|내줍|내어 주|만들어 주'),
    (r'(?:지정\s*주체|지정\s*기관)\s*[:：]', r'지정|선정|선택|정합|정했|정하'),
    (r'장관\s*명[의이]', r'장관.{0,6}(?:이름|명의)'),
    (r'위탁\s*[:：]', r'위탁|맡'),
)
def missing_action(source, easy):
    return any(re.search(cue,source) and not re.search(action,easy) for cue,action in ACTIONS)
