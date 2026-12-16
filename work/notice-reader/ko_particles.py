"""Noun replacement with agreement, restricted to Korean common nouns
and their own particles. No dictionary lookup inside named documents."""
import re

# Particles that change depending on whether there is a final consonant.
_FORMS=(('은','는'),('이','가'),('을','를'),('과','와'),('으로','로'),('이나','나'),('이라면','라면'),('으로서','로서'),('이라도','라도'),('이라고','라고'),('이랑','랑'),('이라는','라는'))
_PAIRS={v:z for z in _FORMS for v in z}
_SAME='에게서 에게 한테서 한테 에서는 에서 에는 에도 에만 에 까지 의 도 만 부터 까지도 께 께서 조차 처럼 보다'.split()
_SUFFIX='(?:'+'|'.join(sorted(list(_PAIRS)+_SAME,key=len,reverse=True))+')'
def particle(noun,old):
    if old not in _PAIRS or not noun or not '가'<=noun[-1]<='힣':return old
    end=(ord(noun[-1])-ord('가'))%28
    return _PAIRS[old][int(not end or end==8 and old in ('으로','로','으로서','로서'))]

def noun(s,word,repl,allow_modifier=True):
    """No substring replacement within a form name. Require the particle
    to end or only be followed by a second, explicit suffix."""
    pat=(r'(?<![가-힣A-Za-z0-9])(?:'+word+')('+_SUFFIX+r')'+('?' if allow_modifier else '')+
         r'(?=$|[\s.,?!·ㆍ/)\]}]|(?:만|까지|도|는|요|부터|에게|께|처럼|로서|라면|보다|만을|만이|께서|이며|이고|과는|와는)(?:\s|[,.)]|$))')
    def edit(m):
        # A space alone before a compound suffix is not a predication.
        if not m[1] and re.match(r'\s*(?:신청서|동의서|확인서|번호|라는|제출서류|체크|버튼|항목|메뉴|정보란|등록란|선택|파일명|칸|원본|사본|대상증)',s[m.end():]):return m[0]
        return repl+particle(repl,m[1]or'')
    return re.sub(pat,edit,s)
def method(s):
    if re.search(r'메뉴|제목|선택지|누르|버튼|단계명|인증번호|표시된|클릭|인증서|대리인',s):return s
    def tool(m):
        return m[1]+particle(m[1],'으로')+' 본인 인증'
    return re.sub(r'(?<![가-힣/·])(휴대전화|휴대폰|휴대 전화|핸드폰|스마트폰|휴대 전화기)\s+본인\s*인증(?=(?:을\s*|이\s*|\s*)(?:진행|해|하|한\s|필요|마친))',tool,s)
