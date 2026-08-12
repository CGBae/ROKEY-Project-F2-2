# DUM-E 로봇 스킬 통합 전달 명세

이 문서는 이 ZIP을 받은 팀원과 후속 LLM이 기존 코파일럿을 훼손하지 않고
`실시간 장애물 회피 + 경로 재생성 + 물체 파지 + 사용자 손 전달` 기능을 하나의
로봇 스킬로 통합하기 위한 작업 계약이다.

## 1. 전달본의 기준 실행

ZIP을 해제하면 다음 구조가 유지되어야 한다.

```text
dume_team_handoff/
├── integrated_dum_e_project/
└── dum_E_project/
    └── assembly_manuals/
        └── mini_conveyor_module/
```

기준 실행 위치와 명령:

```bash
cd dume_team_handoff/integrated_dum_e_project
python3 run_integrated.py copilot \
  --voice-backend realtime \
  --manual ../dum_E_project/assembly_manuals/mini_conveyor_module/assembly.yaml \
  --camera realsense \
  --device-index 12 \
  --sample-rate 16000 \
  --display on-demand \
  --realtime-eagerness low
```

API 키와 카메라 없이 UI만 확인:

```bash
python3 run_integrated.py copilot --no-voice --camera off \
  --manual ../dum_E_project/assembly_manuals/mini_conveyor_module/assembly.yaml
```

- 사용자 UI: `http://127.0.0.1:8765`
- 개발자 UI: `http://127.0.0.1:8765/debug`
- 대기 중에는 `jarvis`를 먼저 입력해야 텍스트 요청이 전달된다.

## 2. 현재 프로젝트의 경계

### 코파일럿 런타임

```text
run_integrated.py
  -> unified_copilot/app.py       프로세스·카메라·요청 실행 레인
  -> unified_copilot/turn_manager.py
  -> unified_copilot/engine.py    대화·조립·Vision·매뉴얼 상태의 권위자
  -> unified_copilot/ui_server.py 사용자/진단 UI 상태와 텍스트 입력
```

### 작업 코파일럿

```text
assembly_copilot/
  manual.py                 assembly.yaml 로딩
  state_tracker.py          현재 단계와 완료 상태
  multimodal_assessor.py    VLM 장면 판정
  assessment_validator.py   구조화 판정 검증
  realsense_source.py       손목 RGB-D 입력
```

### 기존 로봇·비전 실험 코드

```text
tools/curobo_hybrid_demo.py  cuRobo + MPC + ServoJ 실기 스트리밍
vision/perceive.py           다중 카메라 3D 대상/장애물 발행
llm/voice_prompt_node.py     구형 음성 -> ROS 목표/승인 흐름
```

이 코드는 참고 및 재사용 가능하지만 현재 `run_integrated.py copilot`과 직접 연결되어
있지 않다. 특히 `unified_copilot`은 현재 ROS 로봇 동작을 실행하지 않는다.

## 3. 팀원이 제공해야 할 로봇 기능

가능하면 팀원 ZIP에 다음 자료를 포함한다.

```text
robot_feature/
├── README.md
├── launch/ 또는 실행 스크립트
├── ROS 패키지/노드 소스
├── 메시지·서비스·액션 정의
├── 설정 YAML
├── 로봇 URDF 및 collision sphere 설정
├── 카메라 intrinsic/extrinsic/hand-eye 설정
├── 모델 파일 또는 다운로드 방법
├── 의존성 목록
└── 단독 실행 및 정지 시험 절차
```

README에는 반드시 다음을 적는다.

- ROS 2 배포판과 `ROS_DOMAIN_ID`
- Doosan 로봇 ID, 모델, 네임스페이스
- 사용하는 토픽·서비스·액션과 메시지 타입
- 좌표 프레임 이름과 단위(m/mm, rad/degree)
- 카메라 4대의 역할과 캘리브레이션 파일
- cuRobo/ServoJ/SpeedL 제어권 전환 조건
- 파지 성공·실패 판정 방식
- 사용자 손 전달 완료 판정 방식
- 즉시 정지 명령과 안전 상태 확인 방법
- 시뮬레이션/드라이런 실행법

## 4. 통합할 스킬

첫 통합 대상 스킬 이름은 `fetch_object`로 고정한다.

### 입력 계약

```json
{
  "skill": "fetch_object",
  "request_id": "uuid",
  "target": {
    "query": "빨간 손잡이 드라이버",
    "class_name": "screwdriver",
    "attributes": {"color": "red"},
    "resolved_object_id": null
  },
  "destination": {
    "type": "user_handover"
  },
  "options": {
    "dry_run": true,
    "require_confirmation": true,
    "timeout_seconds": 90
  }
}
```

LLM/VLM은 `query`, 의미 속성과 대화 맥락만 만든다. LLM이 로봇 관절값, TCP 좌표,
SpeedL 속도 또는 ServoJ 명령을 직접 생성해서는 안 된다. 실제 object ID, 3D 좌표와
파지점은 로봇 인지 스킬이 현재 센서 스냅샷에서 확정한다.

### 피드백 상태

```text
ACCEPTED
SEARCHING_TARGET
AMBIGUOUS_TARGET
TARGET_LOCKED
PLANNING_PREGRASP
WAITING_FOR_CONFIRMATION
MOVING_SERVOJ
ALIGNING_SPEEDL
GRASPING
VERIFYING_GRASP
TRACKING_HAND
WAITING_FOR_HANDOVER
RELEASING
RETREATING
SUCCEEDED
CANCELLED
FAILED
SAFETY_STOPPED
```

각 피드백은 최소한 다음 필드를 가진다.

```json
{
  "request_id": "uuid",
  "state": "MOVING_SERVOJ",
  "progress": 0.52,
  "message": "사람 팔을 피해 접근 경로를 갱신하고 있습니다.",
  "requires_confirmation": false,
  "recoverable": true,
  "error_code": null,
  "evidence": {}
}
```

### 최종 결과

```json
{
  "request_id": "uuid",
  "outcome": "SUCCEEDED",
  "message": "드라이버를 사용자의 전달 위치에 놓았습니다.",
  "resolved_object_id": "track-17",
  "grasp_verified": true,
  "handover_verified": true,
  "error_code": null
}
```

권장 오류 코드는 다음과 같다.

```text
TARGET_NOT_FOUND
TARGET_AMBIGUOUS
TARGET_LOST
INVALID_DEPTH
NO_GRASP_CANDIDATE
PATH_BLOCKED
HUMAN_TOO_CLOSE
CONTROL_HANDOFF_FAILED
GRASP_FAILED
HAND_NOT_STABLE
HANDOVER_TIMEOUT
DRIVER_DISCONNECTED
SAFETY_STOP
```

## 5. 권장 코드 배치

후속 LLM은 다음 구조를 새로 만들거나 이에 준하는 명확한 경계를 유지한다.

```text
integrated_dum_e_project/
└── robot_skills/
    ├── __init__.py
    ├── models.py             위 입력·피드백·결과 모델
    ├── registry.py           스킬 이름 -> 구현 등록
    ├── manager.py            한 번에 하나의 물리 스킬, 취소·타임아웃
    ├── base.py               RobotSkill 추상 인터페이스
    ├── fetch_object.py       코파일럿 관점의 fetch 스킬
    ├── ros_bridge.py         별도 ROS 프로세스와 연결
    ├── mock_fetch.py         로봇 없는 UI/테스트 구현
    └── tests/
```

물리 ROS 노드는 가능하면 별도 ROS 패키지/프로세스로 유지한다. FastAPI/UI 스레드나
VLM 실행 스레드에서 `rclpy.spin()` 또는 ServoJ/SpeedL 스트림을 직접 돌리지 않는다.
ROS 브리지가 피드백을 `robot_skills.manager`에 전달하고, manager가 UI와 코파일럿에
상태를 전달한다.

권장 전송 방식 우선순위:

1. ROS 2 Action: 긴 작업, feedback/cancel/result에 가장 적합
2. 기존 인터페이스를 바꿀 수 없으면 service + status topic 조합
3. 임시 통합에만 subprocess JSON line protocol 사용

## 6. 코파일럿 연결 지점

후속 LLM은 다음 순서로 연결한다.

1. `UnifiedIntentRouter`에 `ROBOT_SKILL` 도메인과 `FETCH_OBJECT` intent 추가
2. `CentralTurnManager`가 문맥과 복합 요청을 보존한 채 스킬 요청 생성
3. `UnifiedCopilotEngine`은 의미 요청과 확인만 담당
4. `RobotSkillManager`가 실제 스킬 실행·취소·타임아웃의 유일한 권위자가 됨
5. `unified_copilot.app`의 별도 `ROBOT` 실행 레인에서 비동기 실행
6. 스킬 feedback을 `HologramUIServer`에 전달
7. `/debug`에 ROS 연결·대상 ID·경로·제어 모드·안전 정지 이유 표시
8. 사용자 UI에는 세부 토픽 대신 `대상 탐색`, `경로 계획`, `접근`, `전달`만 표시

사용자 대화 예:

```text
사용자: jarvis 빨간 드라이버 가져와
JARVIS: 빨간 드라이버 후보를 확인하고 있습니다.
JARVIS: 오른쪽 작업대의 드라이버를 가져올까요?
사용자: 응, 가져와줘
JARVIS: 사람 팔을 피해 접근하겠습니다. 언제든 “멈춰”라고 말해 주세요.
```

후속 `응`은 pending confirmation의 request ID에만 적용해야 한다. 오래된 승인이나 다른
물체에 대한 승인을 재사용하면 안 된다.

## 7. 제어 및 안전 불변조건

- cuRobo/ServoJ: 장애물 회피가 필요한 큰 이동과 pre-grasp 접근
- SpeedL: pre-grasp 도착 후 제한된 거리의 폐루프 미세 정렬/하강
- ServoJ와 SpeedL을 동시에 발행하지 않는다.
- 제어권 전환 전 현재 명령 스트림 정지와 실제 속도 0을 확인한다.
- target ID가 바뀌거나 depth/track이 stale하면 SpeedL 하강을 시작하지 않는다.
- 사람 팔은 동적 장애물이며, 전달 시에도 손바닥 자체가 아닌 안전한 handover offset을
  목표로 한다.
- 안전 정지·드라이버 연결 끊김·사람 침입은 LLM을 거치지 않고 로컬에서 즉시 처리한다.
- `STOP`은 wake word 없이도 물리 동작 중 항상 처리되어야 한다.
- 모든 실제 동작은 dry-run을 기본값으로 하고 명시적 승인 후에만 활성화한다.
- 코파일럿 UI 종료가 로봇 정지를 보장하지 않는 구조는 허용하지 않는다.

## 8. UI 연결

사용자 UI는 기존 홀로그램 상태를 유지하고 로봇 스킬 실행 시 work/motion scene을 연다.

필요 UI 상태:

```text
ROBOT_SEARCHING
ROBOT_PLANNING
ROBOT_WAITING_CONFIRMATION
ROBOT_MOVING
ROBOT_GRASPING
ROBOT_HANDOVER
ROBOT_SUCCEEDED
ROBOT_FAILED
SAFETY_STOP
```

물리 동작 중에는 항상 다음을 표시한다.

- 현재 행동과 대상 표현
- 취소/즉시 정지 버튼
- 사용자에게 필요한 행동(손을 빼기, 손을 안정적으로 유지하기 등)
- 실패 이유와 재시도 가능 여부

진단 UI에는 다음을 추가한다.

- 4개 카메라 health/FPS
- 후보 bbox/mask/track ID와 멀티카메라 합의 점수
- target 및 handover 3D 좌표, frame_id, timestamp
- 사람 팔 skeleton/충돌 구
- cuRobo global path와 최신 replan 시간
- 활성 제어기 `NONE | SERVOJ | SPEEDL`
- 명령/실제 관절 추종 오차
- 마지막 안전 정지 코드

## 9. 포터블 경로 정리

기존 실험 파일 일부에는 `/home/rokey/.../dum_E_project` 같은 절대경로가 남아 있다.
후속 통합에서 사용되는 파일은 반드시 다음 원칙으로 고친다.

```python
HERE = Path(__file__).resolve().parent
CFG = Path(os.getenv("DUME_ROBOT_CONFIG", HERE / "m0609.yml"))
```

사용하지 않는 문서/실험 파일의 절대경로까지 무작정 수정할 필요는 없지만, 실제 launch와
스킬 실행 경로에는 사용자 홈 디렉터리 하드코딩을 남기지 않는다.

## 10. 외부 설치 의존성

다음은 이 ZIP에 포함되지 않으며 대상 PC에 별도로 설치해야 한다.

- Ubuntu/ROS 2 및 `rclpy`
- Doosan `dsr_bringup2`, `dsr_msgs2`, 실제 로봇 드라이버
- cuRobo와 호환 CUDA/PyTorch 환경
- RealSense SDK/`pyrealsense2`
- 웹캠 장치와 udev/권한 설정
- MediaPipe 등 팀 로봇 기능이 쓰는 Python 패키지
- OpenAI API 키(음성 Realtime, 자유대화, VLM 판정용)
- 커스텀 `jarvis` wake-word 모델(완전 로컬 호출어 사용 시)

팀원이 사용한 Doosan underlay workspace 전체를 이 ZIP에 복사하지 말고, 정확한 repository,
commit, 설치 스크립트 또는 dependency manifest를 제공한다.

## 11. 비밀 및 실행 데이터 정책

다음 파일을 팀 ZIP/커밋에 넣지 않는다.

```text
.env
*.sqlite3
llm/cache_tts/*.wav
assembly_data/sessions/*
__pycache__/
*.pyc
.vscode/browse.vc.db
개인 캘리브레이션 원본 중 공개하면 안 되는 데이터
```

`.env.example`만 전달하고 팀원이 자신의 키를 설정한다.

## 12. 후속 LLM에 그대로 줄 요청문

아래 문장을 팀원의 로봇 기능 ZIP과 이 ZIP, 그리고 이 MD 파일과 함께 제공한다.

> `ROBOT_SKILL_INTEGRATION_HANDOFF.md`를 통합 작업의 우선 명세로 읽어라. 기존
> `run_integrated.py copilot`, JARVIS wake gate, 홀로그램 사용자 UI, `/debug`, 조립
> 상태 머신과 VLM 검증 흐름을 유지하면서 팀원의 실시간 장애물 회피·경로 재생성·물체
> 파지·사용자 손 전달 기능을 `fetch_object` 로봇 스킬로 통합하라. 먼저 팀원 코드의
> 실행 진입점, ROS graph, 좌표 프레임, 단위, ServoJ/SpeedL 제어권, 정지 방법과 외부
> 의존성을 조사하라. 물리 노드는 별도 프로세스로 유지하고 ROS 2 Action 또는 명확한
> bridge를 통해 `RobotSkillManager`에 연결하라. LLM이 관절값이나 속도를 직접 생성하지
> 않게 하고, dry-run을 기본으로 하며, 승인·취소·timeout·stale target·사람 접근·드라이버
> 단절을 실패 폐쇄 방식으로 처리하라. 사용자 UI에는 고수준 진행 상태와 즉시 정지를,
> 진단 UI에는 카메라/track/path/controller/safety 상태를 표시하라. 실제 로봇이 없어도
> 전체 대화·승인·UI 상태를 검증할 mock skill과 단위 테스트를 추가하라. 기존 테스트를
> 모두 실행하고 변경된 파일, 실행 명령, 남은 하드웨어 검증 항목을 보고하라.

## 13. 완료 기준

- 기존 `python3 run_integrated.py tests` 전체 통과
- `--camera off --no-voice`에서 mock fetch의 성공·취소·실패 UI 확인
- `jarvis 드라이버 가져와`가 즉시 로봇을 움직이지 않고 후보/승인 단계로 감
- 중복 요청은 두 물리 스킬을 동시에 실행하지 않음
- 실행 중 취소와 로컬 안전 정지가 실제 스트림을 중단함
- ServoJ/SpeedL 동시 발행 방지 테스트
- target timestamp/frame/unit 검증 테스트
- ROS 단절 시 UI는 유지되고 스킬은 `DRIVER_DISCONNECTED`로 실패
- 팀 환경에서 dry-run 후 저속 실기 검증

## 14. 이 전달 ZIP의 포함·제외

포함:

- `integrated_dum_e_project`의 소스·테스트·UI·설정
- `vision/models/yoloe-26s-seg.pt`
- 미니 컨베이어 `assembly.yaml`, SVG, 단계 사진
- 이 통합 명세

용량과 실행 필요성을 고려해 제외:

- 비밀키, DB, TTS WAV, Python/VS Code 캐시
- `vision/mobileclip2_b.ts`(현재 기준 copilot/로봇 스킬 진입점에서 미사용, 약 254MB)
- 중복된 원본 PDF와 다운로드 PDF(생성 결과 YAML/이미지는 유지)
- 기존 ZIP 파일

제외 파일이 후속 기능에 실제로 필요해지면 파일을 조용히 하드코딩하지 말고 모델
다운로드/배치 절차와 checksum을 의존성 문서에 추가한다.
