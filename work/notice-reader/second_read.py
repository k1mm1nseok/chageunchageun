"""An independent pass over reader decisions, before seeing draft prose.
The second reader proposes branches, it cannot publish them. A single
reviewer must account explicitly for all proposed branches; sources, facts,
scope and the final browser reconstruction are checked on both paths.
"""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import re
from notice_relations import flat
from service import obj,array,STRING

READ="""공공문서 원문을 읽고 독자가 중요한 결정을 잘못할 수 있는 갈림길을 찾아라. 첫 문단이나 공고 요약만 보고 쓰지 말고 표, 각주와 마지막 쪽까지 검토한다. 읽는 사람이 바로 행동하는 데 필요한 것만 독립적으로 찾아라. 업무 소개나 일정을 늘어놓지 마라. 이미 어느 안내에 들어갔는지 추측하지 마라.
branch는 한 가지 판단을 바꾸는 정보다. 서로 다른 사람, 단계, 사업은 구분한다. 한 가지 행동과 그에 딸린 조건, 예외, 하지 말아야 할 일과 예외의 적용 범위는 한 줄에서 함께 설명한다. 부정과 긍정, 전과 후, 둘 중 하나와 모두, 나중에 해야 할 별도의 신청, 선착순과 추첨, 제출하는 날과 도착하는 날, 기간을 놓친 결과를 확인한다. 자격과 선정, 지급 보장 여부도 구분한다. 제출 방법이 여럿이면 담당하는 곳마다 빠짐없이, 제출 서류가 여러 종류면 공통인지 해당자만인지 적는다. 한 줄 안에서 결정하기 어려운 복합 내용은 판단별로 나눈다. 담당자가 해야 하는 일을 신청자가 하라고 하지 않는다. 단순 항목 제목을 의무로 만들지 마라. 실제로 받는 사람이 기관이면 그 기관의 조치도 판단에 포함한다.
교통이나 시간표라면 요일과 방향, 첫 회와 마지막 회, 변경 전후와 시점을 구분한다. 서식에서는 대신 쓰는 사람, 비워 두는 곳, 서명, 필수와 선택, 증명 서류가 달라지는 경우를 주의한다. 안전 안내라면 위험이 생겼을 때 바로 할 일과 절대 하지 않을 일을 장소와 사람별로 먼저 골라라. 시설과 돈은 사용 시간, 부담액, 신청과 취소, 제한과 예외를 구분한다. 제도 안내는 일반 원칙에서 벗어나는 대상, 기존과 새 기준, 시작일을 우선한다. 여러 기준일이나 수치가 서로 맞지 않을 때는 단정하지 말고 두 근거를 모두 밝히고 어디가 다른지 적는다.
처음부터 끝까지 독자의 입장에서 필요한 순서를 따라간다. 준비와 제출을 마쳤어도 참여할 날, 뽑힌 뒤 확인할 일, 제한되는 경우, 놓치면 다시 신청해야 하는 기간, 직접 취할 행동과 현장에 가져갈 준비물이 빠졌는지 별도로 확인한다. 신청 길이 여러 갈래이거나 제도가 여러 개라면 자기 조건을 구분할 수 있어야 한다. 단순한 홍보와 세부 배경은 넣지 않는다.
각 line은 판단의 단위다. t는 읽는 이에게 직접 보일 짧고 구체적인 문장이다. 누가 무엇을 할 때 어떻게 해야 하는지 주어부터 쓰고, 어려운 이름은 문장으로 풀어라. 대상 이름과 단계를 문장 안에 넣고 원문에 있는 날짜와 금액을 빠뜨리지 말 것. 중요한 판단이 없으면 빈 목록이다. 비슷한 말이나 배경 설명은 제외한다. ids에는 설명의 각 부분을 직접 뒷받침하는 최소한의 원문 번호를 빠짐없이 담아라. 관련 없는 다른 열이나 다른 사업의 번호를 덧붙이지 않는다.
"""
EDIT="""수신자에게 무엇을 해야 하는지가 가장 중요하다. 제목을 다시 말한 문장, 인쇄된 수신처, 본문에 없는 것을 나열하는 말, 책임을 독자에게 돌리는 문구, 배경과 행정 절차는 앞에 두지 마라. 단, 독자가 실제로 제출하거나 납부하거나 조치해야 하는 의무는 정확히 남긴다. 설명에 백틱, 별표 강조, 인용 부호를 넣지 말 것. 명사 여러 개가 이어진 어려운 말은 문장 속에서 누가 어떤 일을 한다는 뜻으로 풀어라. 숫자, 단서와 기준이 되는 날을 빠뜨리지 말고, 같은 조건에 적용하는 한도들을 개별 줄로 흩어놓지 마라.
"""
COMPARE="""alternate_from부터는 별도의 독자가 원문만 읽고 고른 판단 후보들이다. 기존 설명과 후보를 전부 원문에서 독립적으로 대조한다. 반드시 필요한 내용을 먼저 골라 순서와 근거를 보존한다. 같은 결론은 한 번만 전달한다. 다른 후보에만 있는 예외나 제한을 앞의 행동으로 합치면 한쪽만 correct로 주소와 원문을 모두 붙여 보존하고 다른 쪽은 duplicate. 나머지 중 같은 주제라도 결정이 다르거나 시간, 경로, 수치나 예외가 다르면 중복이 아니다. 그 후보만 온전하면 keep, 낱말이 어렵다면 polish, 근거가 부족하거나 틀렸다면 근거를 좁혀 correct. 내부 절차, 담당자 소감, 같은 제목과 애매한 예시, 결정에 영향을 주지 않는 세부 설명만 duplicate다. 첫 독자와 두 번째 독자가 모두 선택했다는 사실은 맞다는 증거가 아니다. 두 문장을 모두 빠뜨리지 마라. 실제 기준이 충돌할 때 한쪽을 골라 단정하면 안 된다.
"""
def worth(labels):
    # No second read on short single-purpose forms or giant unaligned
    # arrays. There the first pass still receives all the source labels.
    if len(labels)<4:return False
    s='\n'.join(labels.values());n=len(flat(s))
    if n>68000:return False
    return n>=580 or n>=210 and bool(re.search(r'예외|다만|제외|금지|한해|아니|대신|대리|서명|방문|선착순|추첨|이외|바뀌|달라|한정|기간|서류',s))

def proposals(book,roles,make_line,send,rules,folder):
    schema=obj({'branches':array(make_line(roles))})
    n=sum(map(len,book.labels.values()))
    try:
        import reader_journey as journey
        direct=journey.payload(book,make_line(roles))
        if direct:
            data,shape,names=direct
            res=send('guide_branches',0,READ+rules+journey.DIRECT,data,shape,folder,26 if n>=7000 else 19)
            if isinstance(res,dict)and set(res)==set(names):return journey.collect(res,names)
            return res['branches'] if isinstance(res,dict) and isinstance(res.get('branches'),list) else []
        res=send('guide_branches',0,READ+rules,book.payload,schema,folder,26 if n>=7000 else 19)
        return res['branches'] if isinstance(res,dict) and isinstance(res.get('branches'),list) else []
    except Exception:
        # The original passage-level review and first guide remain active.
        return None

def parallel(book,roles,make_line,send,rules,folder,main):
    if not worth(book.labels):return main(),[]
    with ThreadPoolExecutor(max_workers=1) as pool:
        future=pool.submit(proposals,book,roles,make_line,send,rules,folder)
        primary=main()
        others=future.result()
    return primary,others

def propose(primary,others,book,roles):
    # Preserve source distinctions. Only remove identical wording supported
    # by the same exact addresses, and malformed or unknown addresses.
    active=list(primary)
    seen={(flat(x['t']),tuple(sorted(set(x['ids'])))) for x in active}
    for x in others or []:
        if not isinstance(x,dict) or not isinstance(x.get('t'),str) or x.get('role') not in roles:continue
        if not book.convert(x).get('support'):continue
        sig=flat(x['t']),tuple(sorted(set(x['ids'])))
        if sig in seen:continue
        if len(active)>=65:break
        seen.add(sig);active.append(x)
    return active
