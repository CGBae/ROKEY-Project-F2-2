# DUM-E 작업 코파일럿 구현 및 통합 인계서

## 1. 이번 구현 범위

이번 버전은 로봇을 움직이지 않습니다. 고정된 RealSense 앞에 작업 대상과 작업자의 손이
보이도록 배치하고 아래 흐름을 시험하기 위한 독립 골격입니다.

```text
RealSense RGB·Depth 직접 입력
  → 작업 화면 및 세션 기록
  → 매뉴얼 단계 상태 추적
  → 사용자의 작업 질문 분류 및 근거 기반 답변
  → 현재 단계·설명·판단 결과를 카메라 화면에 AR HUD로 표시
```

기존 `vision/perceive.py`, `llm/voice_prompt_node.py`, `tools/curobo_*`와 로봇 제어 파일은
수정하지 않았습니다. 이번 변경은 모두 `dum_E_project` 내부에만 있습니다.

PDF 조립서를 제품별 매뉴얼로 변환하는 독립 모듈은 `manual_generator/`에 있으며,
사용법과 출력 구조는 `PDF_MANUAL_GENERATOR.md`를 참고합니다.

## 2. 실행 방법

### RealSense로 전체 화면 실행

OpenCV, PyYAML, Pillow가 필요하며 RealSense를 쓸 때만 `pyrealsense2`가 필요합니다.
기본 실행은 RealSense를 먼저 시도한 뒤 사용할 수 없으면 OpenCV 0번 카메라로 자동
전환합니다. 카메라를 Python이 직접 열기 때문에 같은 카메라에 대해
`realsense2_camera`를 동시에 실행하면 안 됩니다.

```bash
cd ~/cobot2_ws/dum_E_project
python3 -m assembly_copilot.app
```

음성 질문, Vision 비교, AI 음성 답변을 함께 실행하려면:

```bash
cp llm/VoiceProcessing/.env.example llm/VoiceProcessing/.env
# .env의 OPENAI_API_KEY를 실제 키로 교체
python3 -m assembly_copilot.app --voice --speak
```

기본 `--voice`는 `hello rokey` 웨이크워드 뒤 질문을 듣습니다. `--no-wake`와
`--speak`를 함께 사용하면 스피커 답변이 마이크에 다시 들어갈 수 있으므로 현장에서는
웨이크워드 또는 헤드셋 사용을 권장합니다.

다른 위치의 매뉴얼은 다음처럼 지정합니다.

```bash
python3 -m assembly_copilot.app \
  --manual assembly_manuals/my_product/assembly.yaml
```

### 웹캠 또는 녹화 영상으로 개발

```bash
python3 -m assembly_copilot.app --camera opencv --camera-index 0
python3 -m assembly_copilot.app --video /path/to/test.mp4
```

### 카메라 없이 질문 흐름 확인

```bash
python3 -m assembly_copilot.app --question "이 다음은 뭘 어떻게 해야 해?"
python3 -m assembly_copilot.app --question "지금 잘 조립하고 있는 거야?"
```

### 실행 중 키

| 키 | 기능 |
|---|---|
| `A` | 터미널에서 질문 입력 후 AR와 터미널에 답 표시 |
| `C` | 현재 단계를 작업자가 완료했다고 확인 |
| `P` | 현재 프레임 저장 |
| `V` | 컬러 영상 녹화 시작/종료 |
| `B` | 이전 단계로 돌아가기 |
| `Q`/`Esc` | 종료 |

단계는 `C` 키, 사용자의 명시적 완료 발화, 또는 검증된 Vision `STEP_COMPLETE`
판정으로 진행됩니다. 단순 `CORRECT`는 진행 방향이 맞다는 뜻일 수 있어 자동 진행하지
않습니다.

## 3. 추가된 파일

| 파일/폴더 | 역할 |
|---|---|
| `assembly_copilot/models.py` | 매뉴얼, 관측, 단계 상태의 데이터 계약 |
| `assembly_copilot/manual.py` | YAML 매뉴얼 로드, 필수 값·단계 ID 검증, 미디어 경로 해석 |
| `assembly_copilot/realsense_source.py` | `pyrealsense2` RGB·Depth 직접 입력 및 OpenCV 개발 입력 |
| `assembly_copilot/storage.py` | 세션 메타데이터, 이벤트, 키프레임, 컬러 영상 저장 |
| `assembly_copilot/state_tracker.py` | 결정론적 단계 상태 기계와 완료·오류 조건 평가 |
| `assembly_copilot/copilot.py` | 질문 의도 분류 및 현재 상태·매뉴얼에 근거한 안내 |
| `assembly_copilot/ar_overlay.py` | 현재 단계, 안내문, 참고 이미지를 영상에 표시 |
| `assembly_copilot/app.py` | 위 모듈을 연결하는 실행 진입점 |
| `assembly_copilot/question_router.py` | 질문 의도와 사용자가 주장한 단계 추출 |
| `assembly_copilot/frame_buffer.py` | 질문 직전 최근 8초의 JPEG 프레임 순환 버퍼 |
| `assembly_copilot/manual_retriever.py` | 현재 단계 판별 시 YAML의 전체 단계 후보 제공 |
| `assembly_copilot/assessment_models.py` | Vision 구조화 판정 스키마 |
| `assembly_copilot/multimodal_assessor.py` | RealSense 최근 장면과 YAML 전체 단계의 OpenAI Vision 비교 |
| `assembly_copilot/assessment_validator.py` | 시야·신뢰도·단계 ID 검증 및 자동 상태 변경 차단 |
| `assembly_copilot/voice_io.py` | 기존 STT와 TTS를 코파일럿 질문·답변에 연결 |
| `assembly_copilot/reference_player.py` | 매뉴얼 참고 영상 구간을 AR 패널에서 재생 |
| `assembly_copilot/tests/test_scaffold.py` | 템플릿 로드, 단계 전환, 질문 응답 기본 테스트 |
| `assembly_manuals/template/assembly.yaml` | 실제 제품 매뉴얼을 만들 때 복사할 빈 템플릿 |
| `assembly_manuals/template/media/README.md` | 단계별 이미지·영상 배치 규칙 |
| `assembly_data/sessions/` | 실행 중 생성되는 작업 세션 기록 위치 |
| `ASSEMBLY_COPILOT_HANDOFF.md` | 이 인계 문서 |

기존 파일은 수정하지 않았고 위 파일만 추가했습니다.

## 4. 실제 작업 선정 후 채워야 할 정보

`assembly_manuals/template`을 제품별 새 폴더로 복사합니다.

```text
assembly_manuals/
└── product_a/
    ├── assembly.yaml
    └── media/
        ├── step_01/
        ├── step_02/
        └── ...
```

`assembly.yaml`에 다음을 채워야 합니다.

1. `manual_id`, `product`, `version`: 제품과 매뉴얼 버전을 유일하게 식별하는 값
2. `parts`: 부품 ID, 한국어 이름, 영문 시각 질의, 색·형태·재질 특징
3. `tools`: 공구 ID, 규격, 사용 목적
4. 각 단계의 `title`, `instruction`: 위치·방향·수치·기준점을 포함한 작업 설명
5. `required_parts`, `required_tools`: 단계별 필요 자원
6. `preconditions`: 작업 시작 전에 만족해야 하는 조건
7. `completion_conditions`: 완료를 판정할 수 있는 관측 가능한 조건
8. `error_conditions`: 뒤집힘, 누락, 정렬 불량 등 오류 조건과 사용자 안내 문구
9. `safety_notes`: 끼임, 절단, 전기, 열, 보호구 등 단계별 주의사항
10. `visual_state`: 현재 화면에서 보여야 할 물체·위치·결합 관계, 아직 없어야 할 상태, 시각으로 확인할 수 없는 항목

단계별 JPG와 참고 영상은 현재 판정 경로에서 필수가 아니며 Vision LLM에
전송하지 않습니다. 정확도를 위해 `visual_state.required`,
`visual_state.absent_or_not_done`, `visual_state.cannot_verify_visually`를 구체적으로
작성해야 합니다. 사진과 영상을 저장하는 P/V 키는 세션 기록용으로만 남아 있습니다.

## 5. 현재 자동 평가가 지원하는 조건

`state_tracker.py`는 다음 조건을 평가할 수 있습니다.

| 조건 `type` | 필요한 관측 |
|---|---|
| `manual_confirmation` | 작업자가 `C` 키로 완료 확인 |
| `part_visible` | `objects[].class`에 지정 부품 ID가 존재 |
| `measurement` | `measurements[name]`과 `min`/`max`/`expected`/`tolerance` 비교 |
| `relation` | subject-relation-object 관계가 관측에 존재 |

아직 실제 검출기는 연결하지 않았으므로 앱이 만드는 관측에는 가시성만 들어갑니다.
제품이 정해지면 별도 인지 모듈이 `AssemblyObservation`을 만들어
`tracker.update(observation)`에 전달해야 합니다. 예를 들어 테이프 작업이라면 다음
관측값을 생산해야 합니다.

```json
{
  "objects": [{"id": "tape_01", "class": "white_tape", "confidence": 0.94}],
  "measurements": {"offset_mm": 2.1, "angle_deg": 1.8},
  "relations": [
    {"subject": "white_tape", "relation": "aligned_with", "object": "guide_line"}
  ],
  "visibility": "VISIBLE"
}
```

영상으로 알 수 없는 토크, 전류, 압력은 카메라로 추측하지 말고 공구나 별도 센서 값을
`measurements`에 넣어야 합니다.

## 6. AI Vision 및 음성 실행 경로

`NEXT_STEP`, `SHOW_REFERENCE`는 로컬 매뉴얼로 답합니다. `IDENTIFY_STEP`, `CHECK_PROGRESS`와
`CHECK_CLAIMED_STEP`은 `multimodal_assessor.py`가 다음 입력을 Responses API에
전달합니다.

- 사용자 질문
- `AssemblyState.to_dict()` 결과
- 최신 키프레임과 직전 상태 변화 키프레임
- YAML 전체 단계의 매뉴얼 텍스트와 `visual_state`
- RealSense의 최근 프레임(참고 JPG/영상은 전송하지 않음)
- 현재 단계의 정상/오류 참고 이미지
- 실제 인지 노드가 측정한 물체·관계·수치

최근 8초는 MP4를 다시 읽지 않고 4FPS JPEG 순환 버퍼에 보관합니다. 질문 시 시간순
대표 프레임 최대 6장과 관련 단계의 참고 이미지를 전송합니다. 사용자가 “3단계 맞아?”
라고 하면 주장 단계, 추적 단계 및 주변 단계 매뉴얼을 함께 비교합니다.

응답은 `AssemblyAssessment` 구조로 받고 `AssessmentValidator`가 매뉴얼에 없는 단계,
시야 가림, 낮은 신뢰도를 차단합니다. 검증된 `STEP_COMPLETE`는 판정 대상 단계가 현재
단계와 일치할 때만 자동 진행합니다. 사용자가 “완료했어”, “다 했어”, “다음 단계로
넘어가”라고 명시해도 진행합니다. 단순 `CORRECT`는 자동 진행하지 않습니다. 음성 입력은 기존
`llm/VoiceProcessing/voice_pipeline.py`, 출력은 `llm/speech_manager.py`를 사용합니다.

## 7. AR의 현재 범위와 추후 확장

현재 AR는 화면 고정 HUD입니다.

- 현재 단계 번호와 제목
- 작업 설명과 질문 답변
- 상태/경고
- 단계 참고 이미지

실제 작업이 정해진 뒤 작업물 위에 화살표·윤곽선·놓을 위치를 정합하려면 다음 정보가
추가로 필요합니다.

1. RealSense intrinsic
2. 작업대 또는 지그 좌표계
3. 카메라와 작업대 사이 extrinsic
4. 매뉴얼 단계별 3D 관심 영역/목표 위치
5. 부품 segmentation 또는 keypoint 결과

카메라가 고정되어 있다면 작업대에 ArUco/ChArUco 보드를 부착해 카메라-작업대 변환을
구한 뒤, 단계 YAML에 `ar_annotations` 좌표를 추가하는 방식이 적합합니다. 로봇 좌표계나
핸드아이 캘리브레이션은 이 독립 코파일럿 단계에는 필요하지 않습니다.

## 8. 추후 통합 담당자에게 전달할 것

통합 시 다음을 한 묶음으로 전달해야 합니다.

- `assembly_copilot/` 전체
- 실제 제품의 `assembly_manuals/<product>/` 전체
- 사용한 매뉴얼 버전과 제품 리비전
- 학습 또는 검증에 사용한 이미지·영상 데이터셋 위치와 라이선스
- 인지 모델 가중치, 클래스 목록, 전처리·신뢰도 설정
- RealSense 모델·시리얼·해상도·FPS·intrinsic
- 카메라 고정 위치 및 작업대 캘리브레이션 파일
- 완료/오류 조건별 평가 결과와 허용 오차
- 필요한 Python 패키지의 고정 버전
- 샘플 세션의 `session.json`, `events.jsonl`, keyframe, observation

로봇과 통합할 때는 코파일럿의 조언이 기존 `/curobo/approve`나 이동 토픽으로 직접
연결되지 않게 합니다. “부품 가져와”처럼 명시적인 로봇 명령만 기존
`voice_prompt_node.py → perceive.py → cuRobo → 사용자 승인` 경로로 전달합니다.

## 9. 현재 한계

- 제품별 정밀 완료 조건은 아직 없으며, 현재 자동 진행은 Vision의 시각적 완료 판단과
  사용자 확인에 의존합니다.
- 실제 부품 검출·분할·자세 추정 모델은 연결하지 않았습니다.
- Vision 비교는 연결됐지만 실제 작업의 정상·오류 참고 자료가 없으면 제품별 판정을
  신뢰할 수 없습니다.
- 음성 STT와 TTS는 연결됐지만 API 키와 마이크·스피커·웨이크워드 보조 모델 설치가
  필요합니다.
- 참고 영상은 AR에서 재생하지만 영상 자체를 OpenAI API에 보내지 않습니다. 작업
  분석에는 질문 직전 대표 이미지가 사용됩니다.
- 화면 공간 HUD는 구현했지만 실제 작업물 좌표에 붙는 공간 AR는 캘리브레이션 후
  구현해야 합니다.

이 한계를 숨기지 않고 데이터 계약부터 고정했기 때문에, 작업 선정 후 매뉴얼·인지·AI를
각각 독립적으로 교체하거나 확장할 수 있습니다.
