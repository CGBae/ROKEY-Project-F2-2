# DUM-E 통합 프로젝트

## 조립 Vision 안전 판정 정책

조립 Vision 출력은 상태 변경 명령이 아니라 관측 제안으로 취급합니다. 매뉴얼 생성기는
`visual_state`에서 안정적인 `check_id`의 `visual_checks`를 만들고, 런타임 검증기는
VLM이 같은 ID로 반환한 `true`/`false`/`unknown` 결과를 결정론적으로 대조합니다. 필수
체크가 누락되거나 `unknown`/`false`이면 confidence 숫자와 관계없이 `UNCERTAIN`이며,
오류 체크가 참이면 `NEEDS_CORRECTION`입니다.

`WRONG_STEP`, `NEEDS_CORRECTION`, `UNCERTAIN`, `NOT_VISIBLE`은 추적 단계를 변경하지
않습니다. `CORRECT` 또는 `STEP_COMPLETE` 전이도 기본적으로 두 번 연속 같은 관측이
필요합니다. 횟수는 `ASSEMBLY_TRANSITION_CONSENSUS` 환경변수로 조정할 수 있습니다.
RealSense depth는 의미 판정이나 완료 증거로 사용하지 않고, 유효 깊이와 전경 가림을
이용해 최근 프레임 중 품질이 좋은 프레임을 고르는 데만 사용합니다.
조립 Vision API 제한 시간은 기본 60초이며 `ASSEMBLY_VISION_TIMEOUT_SECONDS`로
조정할 수 있습니다. 대화형 지연이 두 배가 되지 않도록 Vision 요청은 자동 재시도하지
않습니다.

터미널은 기본적으로 `사용자>` 음성 인식문과 `코파일럿>` 최종 결과만 표시합니다.
ALSA와 성능·Vision 내부 진단을 확인해야 할 때만 `DUME_VERBOSE_LOGS=true`로 실행합니다.

이 폴더는 다음 세 자료를 원본 변경 없이 합친 독립 통합본입니다.

1. `dum_E_project`: RealSense 조립 코파일럿, PDF 매뉴얼 생성기, 로봇·비전 도구
2. `/home/taehwan/corecode/VoiceProcessing`: 자유 대화, STT/TTS, SQLite 기억, 물체·시각 기억
3. `SPEEDUP.md`: 로컬 STT, 선파싱, 비동기 TTS, 캐시와 GPU 운영 기준

API 키가 있는 `.env`, 실행 중 생성된 SQLite DB, 녹화 세션, TTS 캐시와 Python 캐시는
통합본에 복제하지 않았습니다. `.env.example`을 `.env`로 복사해 키를 설정해야 합니다.

## 안전한 단일 실행 진입점

마이크를 사용하는 프로그램은 한 번에 하나만 실행합니다.

### JARVIS 홀로그램 UI와 텍스트 테스트

`copilot`은 기본적으로 사용자 홀로그램 UI와 개발자 진단 UI를 함께 시작합니다.

- 사용자 UI: `http://127.0.0.1:8765`
- 진단 UI: `http://127.0.0.1:8765/debug`
- 대기 상태에서는 `jarvis`를 먼저 입력해야 텍스트 요청이 전달됩니다.
- `jarvis 1단계 작업 설명해줘`처럼 호출어와 요청을 한 번에 입력할 수도 있습니다.
- `OPENAI_API_KEY`가 없으면 음성 Realtime만 자동으로 꺼지고 텍스트 UI와 로컬
  조립 단계 안내는 그대로 실행됩니다.

카메라와 API 없이 UI만 개발할 때는 다음처럼 실행합니다.

```bash
python3 run_integrated.py copilot --no-voice --camera off \
  --manual ../dum_E_project/assembly_manuals/mini_conveyor_module/assembly.yaml
```

브라우저 자동 실행을 끄려면 `--no-open-ui`, UI 전체를 끄려면 `--no-ui`를 사용합니다.
local 음성 백엔드에서 커스텀 JARVIS openWakeWord 모델을 사용할 때는
`--wake-word-model /path/to/jarvis.tflite` 또는 ONNX 경로를 지정합니다. Realtime
백엔드에서도 중앙 입력 게이트가 `jarvis`가 없는 발화를 무시하지만, 완전한 로컬
상시대기와 API 연결 지연 시작은 후속 Audio Supervisor 단계에서 분리합니다.

```bash
cd ~/Downloads/cobot2_ws/cobot2_ws/integrated_dum_e_project
```

### 권장: 실제 단일 코파일럿 모드

다음 명령 하나로 마이크, STT, RealSense와 자유 대화 오케스트레이터를 시작합니다.

```bash
python3 run_integrated.py copilot \
  --manual assembly_manuals/conveyor-motor-timing-belt-assembly/assembly.yaml \
  --camera realsense --no-wake --device-index 12 --sample-rate 44100
```

통합 모드에서는 PyAudio/PortAudio 음성 캡처를 별도 프로세스로 실행합니다. Linux에서
PortAudio가 마이크 스트림을 여는 동안 RealSense 네이티브 프레임 대기와 충돌해 발생할
수 있는 `SIGSEGV(11)`이 카메라·AR·코파일럿 본체까지 종료시키지 않도록 격리한 구조입니다.
음성 프로세스가 비정상 종료되면 AR과 카메라는 계속 실행되고 터미널에 음성 오류를
표시합니다.

현재 장비에서는 Pulse 입력 12번을 16kHz로 사용하며 음성 프로세스 하나를 계속
유지합니다. 발화마다 Python 프로세스를 만들거나 마이크 오류를 자동 재시도하며 기다리지
않습니다. 음성 프로세스가 종료되면 본체는 유지하되 오류를 한 번 표시합니다.

사용자는 정해진 전용 명령어를 외울 필요가 없습니다. 안전 종료·화면 켜기/끄기처럼
즉시 처리해야 하는 제어만 로컬에서 판별하고, 나머지 발화는 최근 대화 SQLite 문맥,
현재 제품·단계와 사용 가능한 기능을 LLM에 함께 전달해 의도와 후속 요청을 해석합니다.

이 모드는 발화 내용을 다음 기능으로 내부 분배합니다.

- “현재 몇 단계야?” → RealSense와 YAML을 사용한 조립 Vision 판정
- “작업 시작하자”, “1단계 조립” → 해당 단계 선택, 안내 후 AR 창 자동 표시
- “사진도 같이 띄워줘” → 현재 단계 YAML에 연결된 참고 JPG/PNG를 AR 창에 표시
- “다음 작업이 뭐야?” → 현재 단계의 로컬 YAML 안내(이미지·LLM 호출 없음)
- “이 부품이 뭐야?” → 현재 RealSense 이미지 설명
- “다운로드한 PDF로 매뉴얼 만들어줘” → PDF 해시 검사 후 새 파일만 생성
- 이미 처리한 PDF → 기존 제품을 알려주고 재생성 여부를 확인
- 그 밖의 발화 → 최근 SQLite 대화 문맥을 사용하는 자유 대화
- “오늘 서울 날씨 알려줘”, “이 주소를 웹에서 검색해줘” → 필요할 때만 웹 검색

참고 사진은 작업자가 정상 예시를 보기 위한 화면 자료입니다. 현재 단계 판정은 참고 JPG를
Vision API에 보내 비교하지 않고, RealSense 현재/최근 프레임과 YAML의 `visual_state`를
비교합니다.

### 화면과 종료 제어

기본 `--display on-demand`에서는 시작할 때 AR 창을 띄우지 않고 RealSense 프레임만
내부적으로 유지합니다.

- “화면 보여줘”, “AR 화면 켜줘” → AR 창 표시
- “작업 시작하자”, “3단계 조립” → 현재/지정 단계로 작업을 시작하며 AR 창 표시
- “사진도 같이 띄워줘” → 현재 단계의 첫 번째 표시 가능한 참고 사진과 AR 창 표시
- “화면 닫아줘”, “카메라 화면 숨겨줘” → 창만 닫고 음성 코파일럿 유지
- “작업 종료해줘”, “코파일럿 종료”, “이제 그만할게” → 전체 안전 종료
- 창의 `Q`/`Esc` 또는 터미널 `Ctrl+C` → 전체 종료

항상 화면을 표시하려면 `--display always`, GUI를 전혀 사용하지 않으려면
`--display off`를 지정합니다. `off`에서도 RealSense 프레임을 단계 판단에 사용합니다.

### TTS 음성 출력

`--speak`를 추가하면 답변을 음성으로 재생합니다. `--tts-voice`, `--tts-style`,
`--tts-speed`로 목소리와 말투를 바꿀 수 있습니다. 음성 프로필도 WAV 캐시 키에 포함되므로
설정을 변경했을 때 이전 목소리 캐시가 잘못 재생되지 않습니다.

```bash
--speak --tts-voice cedar --tts-speed 1.05 \
  --tts-style "한국어로 또렷하게, 신뢰감 있는 작업 코치처럼 간결하게 말하세요."
```

### 웹 검색 설정

OpenAI Responses API의 내장 웹 검색 도구를 사용하므로 별도의 날씨·주소 API 키는
필수가 아닙니다. 기존 `OPENAI_API_KEY`를 사용하고, 최신 정보가 필요한 발화에만 검색을
호출합니다. 끄려면 `.env`에 `ENABLE_WEB_SEARCH=false`, 검색 모델을 따로 지정하려면
`WEB_SEARCH_MODEL=모델명`을 설정합니다. 주소 검색은 텍스트 주소 조회이며 지도 좌표,
길찾기나 정밀 지오코딩이 필요해지면 추후 지도 API를 별도 연결해야 합니다.

### 장시간 작업 중 대화

PDF 분석·페이지 렌더링·YAML 생성은 `copilot-background` 작업 큐에서 실행됩니다.
STT, 자유 대화와 조립 Vision은 `copilot-interactive` 큐를 사용하므로 PDF 생성 중에도
계속 질문할 수 있습니다.

```text
사용자: 다운로드한 PDF로 매뉴얼 만들어줘.
코파일럿: 백그라운드에서 시작했습니다. 계속 말씀하셔도 됩니다.
사용자: 그동안 현재 단계가 뭔지 알려줘.
코파일럿: 현재 화면은 3단계로 판단됩니다.
...PDF 작업 완료...
코파일럿: 새 매뉴얼을 생성했습니다: product_name.
```

백그라운드 작업은 한 번에 하나만 실행합니다. 작업 중 같은 생성 요청이 들어오면 중복
호출하지 않고 진행 중이라고 안내합니다. 프로그램 종료 시 파일이 반쯤 생성되는 것을
막기 위해 실행 중인 원자적 생성 작업이 안전하게 끝난 뒤 종료합니다.

### 동시 요청 실행 레인

- `CONTROL`: 화면, 단계 시작, 종료처럼 즉시 처리할 제어
- `DIALOGUE`: 자유 대화, 문맥 해석, 웹 질문
- `PERCEPTION`: RealSense 이미지 설명과 조립 상태 Vision 판정
- `BACKGROUND`: PDF 분석과 매뉴얼 생성

Vision 판정이 끝나지 않아도 새 발화를 계속 받고 자유 대화와 화면 제어를 처리합니다.
입력과 응답에는 `요청 번호/레인`이 표시되므로 비동기 결과가 완료 순서대로 도착해도
원래 질문을 구분할 수 있습니다. 같은 종류의 상태 변경은 레인 안에서 순서대로 실행하고,
SQLite 대화 기록과 조립 단계 상태에는 동시 접근 잠금을 적용합니다.

기존 매뉴얼 재생성은 “네”라는 후속 승인을 받은 경우에만 수행하며 확인은 5분 후
만료됩니다. 확인 대기 중 PDF 해시가 바뀌면 실행하지 않습니다.

자유 대화·물체 도움 런타임:

```bash
python3 run_integrated.py conversation --no-wake --show-transcript
```

RealSense 조립 코파일럿:

```bash
python3 run_integrated.py assembly \
  --manual assembly_manuals/conveyor-motor-timing-belt-assembly/assembly.yaml \
  --camera realsense --voice --no-wake --device-index 12 --sample-rate 44100
```

PDF 조립서 변환:

```bash
python3 run_integrated.py manual-generator downloaded_manuals/example.pdf
```

테스트:

```bash
python3 run_integrated.py tests
```

## 개별 진단 모드

`conversation`, `assembly`, `manual-generator`는 기능별 문제를 따로 확인할 때 사용하는
진단 모드입니다. 일반 사용은 위 `copilot` 모드를 사용합니다. 진단 모드를 동시에 두 개
실행하면 ALSA 또는 RealSense 충돌이 발생할 수 있습니다.

단일 대화 런타임에서는 `VoiceProcessing`이 마이크·STT·대화 SQLite를 소유하고,
다음 기능을 capability 어댑터로 호출합니다.

- `assembly_copilot`: 현재 단계 식별, 진행 확인, 다음 단계 안내
- `manual_generator`: PDF 검색, 해시 중복 확인, YAML 초안 생성
- `vision`: 물체 탐지와 장면 관측
- `tools`: 추후 승인된 로봇 실행

`SPEEDUP.md`의 부분 전사는 캐시 준비와 조회에만 사용하며, 파일 교체·단계 완료·로봇
동작을 확정하는 데 사용하지 않습니다. 최종 전사와 현재 상태를 다시 검증해야 합니다.

## 저장소 역할

- SQLite: 대화, 제품, 세션, 판정, 사용자 결정, PDF/YAML 해시, 확인 대기 작업
- YAML: 사람이 검수하고 편집하는 제품 조립 절차
- 파일: PDF/JPG/영상 원본
- JSON: 생성 manifest와 구조화 응답 내보내기

미디어는 SQLite BLOB으로 저장하지 않고 파일 경로와 SHA-256만 DB에 기록합니다.

## 병합 정책

- 외부 `VoiceProcessing`의 Python 소스와 테스트를 통합본 `llm/VoiceProcessing`에 반영
- 조립 전용 `ASSEMBLY_VISION_MODEL`과 `MANUAL_GENERATOR_MODEL` 설정 유지
- 원본 프로젝트와 `/home/taehwan/corecode`는 수정하지 않음
- 개인 실행 데이터와 비밀 키는 패키지에서 제외
