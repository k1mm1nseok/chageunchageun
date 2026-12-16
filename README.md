# 차근차근

공문서에서 신청 대상과 기한, 준비할 서류를 찾아 쉬운 문장으로 보여 주는 웹 서비스입니다. 설명 옆의 쪽수를 누르면 원본에서 해당 부분을 확인할 수 있습니다. 신청 자격을 최종 판정하지는 않습니다.

[웹에서 사용하기](https://chageunchageun.vercel.app/)  |  [소스코드 ZIP 내려받기](https://github.com/k1mm1nseok/chageunchageun/archive/refs/heads/main.zip)

## 로컬에서 바로 확인하기

Python 3.10 이상으로 저장소 최상위 폴더에서 다음 명령을 실행합니다. 추가 패키지와 API 키는 필요하지 않습니다.

```sh
python3 preview.py
```

생성된 `Chageun.html`을 Chrome에서 엽니다. **연습용 공고 읽기 → 원문 1쪽 보기 → 신청 대상** 순으로 누르면 예외에 해당하는 문장을 원문과 대조할 수 있습니다. 휴대폰 너비에서는 원문을 닫으면 읽던 위치로 돌아옵니다.

이 예제는 직접 작성한 가상의 도서관 공고와 미리 작성한 풀이를 사용합니다. 새 파일을 분석하거나 서버로 전송하지 않습니다. 실제 분석은 온라인 시연에서 개인정보를 가린 공개 문서로만 사용하세요. 시연 서버가 꺼져 있어도 사이트의 저장된 예시를 열 수 있습니다.

## 구현

| 기능 | 주요 파일 | 처리 내용 |
|---|---|---|
| 입력 | `work/notice-reader/ocr.swift`, `pdf_tables.py` | Apple Vision으로 사진 속 글자 인식, PDF의 표와 위치 추출 |
| 쉬운 표현 검색 | `review_bridge.py`, `hybrid_rank.py` | 검토한 용어와 예문에서 문맥에 맞는 표현 검색 |
| 설명과 검증 | `progressive.py`, `action_integrity.py`, `fact_checks.py` | GPT-6 Luna로 설명을 생성하고 대상, 날짜, 조건을 원문과 대조 |
| 읽기 화면 | `guide.js`, `source-position.js`, `reading-screen.css` | 설명과 PDF 비교, 글자 크기 조절, 고대비와 키보드 이동 |
| 시연 서버 | `public-demo/` | 웹 요청 중계와 로컬 분석 서버 연결 |

파일명이 단독으로 적힌 코드는 `work/notice-reader/`에 있습니다. 검색 자료는 표현을 다듬는 데만 사용합니다. 복잡한 표에서 신청할 수 있는 사람과 기한이 잘못 연결될 수 있으므로 중요한 정보는 원문을 확인하세요.

## 전체 분석 환경

수업 제출 ZIP에 동봉한 소스코드 ZIP에는 수업에서 검토할 검색 색인과 실행용 자료가 포함되어 있습니다. 이 공개 저장소에는 원본 공고 모음, 검색 DB와 평가 자료, 모델 가중치, 사용자 문서 및 인증키를 포함하지 않았습니다. 공개 ZIP만으로는 전체 분석과 데이터에 의존하는 회귀 검사를 재현할 수 없습니다.

동봉된 소스코드 ZIP을 받은 경우 해당 파일의 압축을 풀고 `chageun/` 안의 README를 따라 실행하세요. 공개 저장소와 함께 사용할 경우 동봉본의 `outputs/`와 `work/notice-reader/guide-example.json`을 같은 위치에 복사합니다. Apple Silicon Mac, Python 3.12, Poppler, Xcode 명령줄 도구가 필요합니다.

1. `sh setup.sh`로 가상환경과 고정 버전의 검색 모델을 설치합니다.
2. `sh check.sh`로 외부 모델 호출 없이 회귀 검사를 실행합니다.
3. 본인 계정의 `OPENAI_API_KEY`를 환경변수로 설정하고 `sh start.sh`를 실행합니다. 새 문서 분석은 외부 API를 사용하며 요금이 발생할 수 있습니다. 로컬 실행 기록은 공유하지 마세요.

## 사용 자료와 라이선스

- 원문 확인에는 PDF.js와 Adobe CMaps를, 화면에는 SUIT를 사용합니다. 라이선스는 [vendor](work/notice-reader/vendor)에 있습니다.
- 일부 삽화는 생성형 AI로 제작했습니다. [제작 기록](work/notice-reader/assets/README.txt)을 참고하세요.
- 검색에는 [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small)을 사용합니다. 설치 시 모델 파일의 SHA256을 확인합니다.
- [연습용 원문](example/notice.pdf)은 시연을 위해 작성한 가상 문서이며 실제 공고가 아닙니다.
