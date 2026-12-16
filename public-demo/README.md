# 공개 시연 구성

공개 사이트에서 쓰는 화면과 중계 함수, Mac에서 실행하는 연결 프로그램의 소스다. 체험과 로컬 실행은 상위 README만으로 가능하다.

## 요청 흐름
- 공개 사이트에서 파일을 보내면 Vercel 함수가 크기, 요청 형식과 사이트 주소를 검사한다. 날짜마다 바뀌는 키로 접속 IP를 가명 처리한다.
- 시연 서버가 연결됐을 때 AES-256-GCM으로 암호화한 요청과 결과를 한 지역의 임시 캐시에 짧게 둔다. 문서 조각은 30초의 만료 시간을 두고 읽은 직후 삭제를 요청한다. 영구 대기열이 없어 서버 중단이나 캐시 손실 시 다시 시도해야 한다.
- Mac의 worker.py가 바깥으로 요청해 작업을 가져온다. 분석 서버는 루프백에서 서명된 요청만 받는다. 외부 모델은 추출된 글을 처리한다. 공개 시제품에는 개인정보를 지운 공개 문서만 사용해야 한다.
- 분석은 같은 IP 하루 3건, 전체 하루 20건까지다. 한국 시간 자정에 날짜가 바뀐다. 유효한 파일로 분석을 시작하면 실패해도 횟수에 포함될 수 있다. 사진을 PDF로 바꾸는 단계를 따로 제한한다. 분석은 한 번에 한 건만 처리한다.
- 모델 사용량은 별도 원장에 기록한다. 호출 전에 예상 상한을 확인한다. 작업용 임시 폴더는 정상 처리나 예외 처리 후 삭제한다. 인증키, 원장, 사용자 파일과 서버 설정은 제출하지 않았다.

## 별도 설치와 검증
상위 폴더의 로컬 환경과 OCR 설정을 마친 후 chageun 폴더에서 실행한다.

    .venv/bin/python work/notice-reader/build.py
    .venv/bin/python public-demo/gateway/build.py outputs/notice-reader
    PYTHONPATH="$PWD/work/notice-reader" .venv/bin/python public-demo/gateway/test.py

테스트는 분석기를 모의 함수로 바꿔 호출 한도와 서명, 중복 요청, 동시 실행 및 임시 폴더 정리를 확인한다. 모델 요금이 발생하지 않는다.

다른 배포에 사용할 때는 publish/api/relay.js의 prod와 gateway/worker.py의 url을 직접 소유한 HTTPS 도메인으로 함께 변경한다. publish 폴더만 Vercel에 배포한다. CC_GATE_KEY는 별도 생성한 32바이트 난수의 64자리 소문자 16진수 표현으로 등록하고, Mac의 비공개 폴더 CC_STATE 아래 key 파일에 동일한 문자열을 둔다. 모델 API 키는 Mac에만 설정한다. 기존에 공개된 사이트의 연결 키를 포함하지 않았다.

Mac에서 V는 가상환경 Python 절대 경로, PYTHONPATH는 work/notice-reader 절대 경로, NOTICE_PDF_PYTHON은 V와 동일하게 설정한다. NOTICE_RUN_BUDGET은 로컬 실행으로 초기화한 비공개 원장 폴더다. NOTICE_CAP_MICRO에는 누적 사용 한도를 100만분의 1달러 단위 정수로 지정한다. 설정 후 sh public-demo/gateway/run.sh와 .venv/bin/python public-demo/gateway/worker.py를 같은 환경에서 각각 실행한다. 임시 시연용이며 장기 운영에는 별도 서버와 안정적인 작업 대기열, 보관 정책 점검이 필요하다.
