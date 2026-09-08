# DUM-E — 조립 검사와 로봇 스킬 연동

[시연과 기술 설명 ↗](https://cgbae.github.io/projects/dume/) · [배철규 포트폴리오 ↗](https://cgbae.github.io/)

## 프로젝트와 담당 역할

- 기간: 2026.07.30–2026.08.13 · 4인 팀 · Doosan M0609 / RG2 / RealSense
- 배철규 담당: 조립 지원 인터페이스, VLM 조립 검증, 로봇 스킬 연동
- 이동·파지·도구 전달을 수행하는 물리 로봇 계층과 매뉴얼 생성은 팀 전체 시스템의 맥락으로 설명합니다.

## 처음 보는 분을 위한 코드 안내

| 확인할 내용 | 구현 위치 |
| --- | --- |
| 현재 단계·기준 이미지·관찰의 평가 입력 | [VLM 평가](integrated_dum_e_project/assembly_copilot/multimodal_assessor.py) |
| 평가 조건과 작업 상태 | [조건 검사](integrated_dum_e_project/assembly_copilot/assessment_validator.py), [Tracker](integrated_dum_e_project/assembly_copilot/state_tracker.py) |
| 현재 단계를 검사 스킬에 전달 | [TrackerStepContext](integrated_dum_e_project/robot_skills/step_context.py) |
| 로봇 근접 검사와 ROS2 연결 | [InspectStepSkill](integrated_dum_e_project/robot_skills/inspect_step.py), [ROS2 Bridge](integrated_dum_e_project/robot_skills/ros_bridge.py) |
| 설치·실행 진입점 | [준비 스크립트](scripts/setup_workspace.sh), [코파일럿 실행](scripts/run_jarvis.sh) |

## 시연 버전과 현재 구현 범위

시연은 8단계 매뉴얼, 포트폴리오의 코드 설명은 보존된 5단계 매뉴얼을 기준으로 합니다.
조립 화면 평가는 조건 검사와 연속 판정을 거치지만, 로봇 근접 검사에는 같은 후속 상태 반영 절차가 모두 연결되어 있지 않습니다.
완료 조건의 dict/속성 접근 불일치와 검사 feedback의 후속 판정·진도 전달은 보완 대상입니다.
로봇 없이 가능한 확인 명령은 아래 [검증](#검증)에 있으며, 오프라인 확인과 실제 장비 시험의 범위는 구분합니다.

---

Doosan M0609 협동로봇, Intel RealSense, 고정 웹캠, YOLO, 음성/LLM/VLM 코파일럿을
묶은 ROS 2 Humble 기반 작업공간입니다.

이 저장소는 실제 로봇을 움직이는 ROS 패키지와, 조립 작업을 안내하고 로봇 스킬을
요청하는 JARVIS/dum_E 통합 코파일럿을 함께 제공합니다.

## 한눈에 보기

| 경로 | 역할 |
|---|---|
| `pick_and_place_voice/` | ROS 2 로봇/비전 패키지. RealSense 추적, YOLO 공구 검출, pick/place, 웹캠 기반 장애물 회피, 손 위 전달 기능 |
| `od_msg/` | 비전 노드가 3D 위치를 반환할 때 사용하는 ROS 2 service 정의 |
| `integrated_dum_e_project/` | JARVIS/dum_E 통합 코파일럿. 음성, LLM/VLM 조립 판정, PDF 매뉴얼 생성, 로봇 스킬 브리지 |
| `scripts/` | 설치와 실행을 단순화한 shell script |
| `requirements.txt` | ROS 패키지와 음성/비전 경로에서 사용하는 Python 의존성 |

## 주요 기능

### 1. 손목 RealSense 추적 / 집기

실행 파일:

```bash
ros2 run pick_and_place_voice robot_control
```

기능:

- 손목 RealSense RGB/depth 토픽을 사용해 공구를 추적합니다.
- YOLO + ByteTrack으로 동일 class의 여러 공구 중 하나의 track id를 고정합니다.
- hand-eye calibration `T_gripper2camera.npy`를 사용해 픽셀/depth를 로봇 base 좌표계로 변환합니다.
- `SpeedL` velocity streaming으로 추적하고, `G` 입력 시 움직이는 물체를 가로채듯 집습니다.
- 기본은 `dry-run`입니다. 실제 모션은 사용자가 명시적으로 `D`를 눌러 켜야 합니다.

주요 키:

| 키 | 동작 |
|---|---|
| `F` | 현재 보이는 가장 높은 score의 공구 추적 시작 |
| `G` | 추적 중인 공구 집기 |
| `B` | 공구 주변으로 카메라 orbit |
| `SPACE` | 즉시 정지 / descent 중단 |
| `R` | protective stop 이후 복구 시도 |
| `H` | home 또는 place view 이동 |
| `O` / `C` | gripper 열기 / 닫기 |
| `D` | dry-run 토글 |
| `P` | target velocity prediction 토글 |
| `L` | wrist look-at 토글 |
| `ESC` | 종료 |

### 2. 웹캠 기반 pick/place와 손 위 전달

실행 스크립트:

```bash
bash scripts/run_webcam_pnp.sh
```

기능:

- 고정 웹캠 여러 대에서 YOLO 검출 결과를 triangulation해 공구 위치를 잡습니다.
- MediaPipe hand detection으로 사람 손/팔을 obstacle로 모델링합니다.
- 접근 중 경로를 계속 재계획하며 사람 팔을 피해 이동합니다.
- 손목 D435i로 최종 grasp 위치를 refine합니다.
- 옵션에 따라 사용자의 손 위에 공구를 전달하거나, 지정 위치에 내려놓습니다.
- JARVIS 코파일럿과 `/webcam_pnp/command`, `/webcam_pnp/status`, `/webcam_pnp/inspection` 토픽으로 연결됩니다.

자주 쓰는 실행 예:

```bash
# 안전 검증: 로봇은 움직이지 않음
bash scripts/run_webcam_pnp.sh

# 실제 로봇, 손목 자유 회전, 손 위 전달
bash scripts/run_webcam_pnp.sh --live --free-wrist --hand-place

# 특정 공구를 대상으로 실행
bash scripts/run_webcam_pnp.sh --target hammer
```

웹캠 앱 주요 키:

| 키 | 동작 |
|---|---|
| `S` | 준비 또는 실행 시작 |
| `G` | armed 상태에서 실제 접근 시작 |
| `SPACE` | 즉시 정지 |
| `R` | robot recovery |
| `D` | dry-run 토글 |
| `H` | home |
| `O` / `C` | gripper 열기 / 닫기 |
| `I` | 손가락으로 가리킨 지점 촬영/검사 |
| `M` | 손 위의 물건을 받아 빈 곳에 내려놓기 |
| `T` | target class 변경 |
| `1`..`4` | 속도 preset |
| `ESC` | 종료 |

### 3. JARVIS / dum_E 통합 코파일럿

실행 스크립트:

```bash
bash scripts/run_jarvis.sh
```

기능:

- 웹 UI와 음성 입력을 통해 조립 상태 확인, 단계 안내, reference image 표시를 수행합니다.
- RealSense 현재 프레임과 YAML 매뉴얼의 `visual_checks`를 VLM으로 비교합니다.
- “해머 가져와줘”, “그리퍼 열어줘”, “이거 맞아?” 같은 요청을 로봇 스킬로 변환합니다.
- 실제 로봇 모션은 직접 만들지 않고, 실행 중인 `webcam_pick_place` 앱에 안전하게 명령만 전달합니다.
- PDF 조립서를 제품별 `assembly.yaml` 패키지로 변환할 수 있습니다.

기본 UI:

```text
http://127.0.0.1:8765
```

진단 UI:

```text
http://127.0.0.1:8765/debug
```

자주 쓰는 실행 예:

```bash
# 로봇 없이 UI/대화/조립 흐름 테스트
JARVIS_ROBOT=mock JARVIS_CAMERA=off bash scripts/run_jarvis.sh

# 실제 webcam_pick_place 앱과 연결
bash scripts/run_jarvis.sh

# 음성 사용
bash scripts/run_jarvis.sh --voice

# 특정 마이크 지정
JARVIS_MIC=13 bash scripts/run_jarvis.sh --voice

# 다른 조립 매뉴얼 사용
JARVIS_MANUAL=/absolute/path/to/assembly.yaml bash scripts/run_jarvis.sh
```

## 저장소 구조

```text
.
├── README.md
├── PACKAGE_CONTENTS.md
├── requirements.txt
├── od_msg/
│   └── srv/SrvDepthPosition.srv
├── pick_and_place_voice/
│   ├── launch/
│   ├── object_detection/
│   ├── robot_control/
│   ├── voice_processing/
│   └── resource/
├── integrated_dum_e_project/
│   ├── assembly_copilot/
│   ├── assembly_manuals/
│   ├── llm/VoiceProcessing/
│   ├── manual_generator/
│   ├── robot_skills/
│   ├── unified_copilot/
│   └── run_integrated.py
└── scripts/
```

## 사전 조건

권장 환경:

- Ubuntu 22.04
- ROS 2 Humble
- Python 3.10
- Doosan M0609 ROS driver workspace: `~/cobot_ws`
- Intel RealSense ROS driver
- OnRobot RG2 gripper와 Modbus 연결
- 선택: OpenAI API key. 음성, LLM, VLM, PDF 분석 기능에 필요합니다.

로봇 없이 UI와 로직만 볼 때는 OpenAI API key와 실제 하드웨어 없이도 `mock` 모드로
일부 기능을 확인할 수 있습니다.

## 설치

저장소 루트에서 실행합니다.

```bash
bash scripts/setup_workspace.sh
```

설치 스크립트가 수행하는 작업:

1. ROS/system package 설치
2. `requirements.txt`의 Python package 설치
3. Doosan driver workspace를 `~/cobot_ws`에 clone/build
4. 현재 ROS workspace를 `colcon build --symlink-install`로 build
5. `pick_and_place_voice/resource/.env`가 없으면 예시 파일에서 생성

새 터미널을 열 때마다 source 순서는 driver workspace가 먼저입니다.

```bash
source ~/cobot_ws/install/setup.bash
source install/setup.bash
```

JARVIS 통합 코파일럿 의존성을 별도로 설치하려면 다음을 사용합니다.

```bash
cd integrated_dum_e_project
pip3 install --user -r requirements-integrated.txt
```

## API key 설정

음성, 일반 대화, VLM 조립 판정, PDF 분석을 사용하려면 `.env` 파일을 만듭니다.

```bash
cp integrated_dum_e_project/llm/VoiceProcessing/.env.example \
   integrated_dum_e_project/llm/VoiceProcessing/.env
```

그다음 `OPENAI_API_KEY`를 채웁니다.

```text
OPENAI_API_KEY=...
```

주의:

- `.env` 파일은 commit하지 않습니다.
- `.gitignore`에 `.env`, `*.sqlite3`, `copilot_data/`, `inspections/` 등이 제외되어 있습니다.

## 실행 절차

### A. 손목 RealSense follow/snatch

터미널 1:

```bash
source ~/cobot_ws/install/setup.bash
source install/setup.bash
ros2 launch pick_and_place_voice bringup.launch.py
```

터미널 2:

```bash
source ~/cobot_ws/install/setup.bash
source install/setup.bash
ros2 run pick_and_place_voice robot_control
```

실제 모션 전 확인:

- OpenCV 창이 떠 있고 RealSense color/depth가 정상인지 확인합니다.
- YOLO box가 목표 공구를 안정적으로 잡는지 확인합니다.
- `dry-run` 상태에서 `F`, `G` 동작 로그를 먼저 봅니다.
- calibration과 workspace limit이 현재 셀에 맞는지 확인한 뒤 `D`로 live를 켭니다.

### B. 웹캠 pick/place

사전 조건:

- Doosan driver가 실행 중이어야 합니다.
- RealSense driver가 실행 중이어야 합니다.
- 고정 웹캠 calibration bundle이 `~/webcam_calibration`에 있어야 합니다.

dry-run:

```bash
bash scripts/run_webcam_pnp.sh
```

live:

```bash
bash scripts/run_webcam_pnp.sh --live --free-wrist --hand-place
```

### C. JARVIS와 실제 로봇 연결

터미널 1에서 물리 로봇 앱 실행:

```bash
bash scripts/run_webcam_pnp.sh --live --free-wrist --hand-place
```

터미널 2에서 JARVIS 실행:

```bash
bash scripts/run_jarvis.sh
```

웹 UI에서 `jarvis` 또는 `자비스`로 깨운 뒤 요청합니다.

예시:

```text
jarvis 해머 가져와줘
자비스 이거 맞아?
자비스 그리퍼 열어줘
자비스 홈으로 돌아가
멈춰
```

## 조립 매뉴얼과 VLM 판정

기본 매뉴얼:

```text
integrated_dum_e_project/assembly_manuals/conveyor-motor-timing-belt-assembly/assembly.yaml
```

매뉴얼 YAML에는 다음 정보가 들어 있습니다.

- 제품명, 버전, 설명
- 부품과 도구 목록
- 단계별 instruction
- 완료 조건과 오류 조건
- VLM이 확인해야 할 `visual_checks`
- 단계 reference image 경로
- source PDF page 정보

VLM 판정 흐름:

1. 최근 RealSense frame을 모읍니다.
2. 현재 단계와 주변 후보 단계의 YAML 정보를 준비합니다.
3. reference image와 현재 frame을 VLM에 전달합니다.
4. VLM 결과를 `AssessmentValidator`가 다시 검증합니다.
5. 필수 visual check가 확인되지 않으면 임의로 단계를 넘기지 않습니다.

## PDF 매뉴얼 생성

PDF를 `integrated_dum_e_project/downloaded_manuals/`에 넣은 뒤:

```bash
cd integrated_dum_e_project
python3 run_integrated.py manual-generator
```

특정 PDF만 처리:

```bash
python3 -m manual_generator.cli /path/to/manual.pdf
```

결과물:

```text
assembly_manuals/<product_slug>/
├── assembly.yaml
├── source_manual.pdf
├── generation_manifest.json
├── REVIEW_REQUIRED.md
└── media/
```

생성된 매뉴얼은 AI 초안입니다. `REVIEW_REQUIRED.md`와 원본 PDF를 대조해 사람이 반드시
검수해야 합니다.

## 중요한 환경 변수

| 변수 | 기본값 | 설명 |
|---|---|---|
| `DRIVER_WS` | `$HOME/cobot_ws` | Doosan driver workspace 위치 |
| `JARVIS_ROBOT` | `ros` | `ros`, `mock`, `off` |
| `JARVIS_CAMERA` | `ros` | `ros`, `realsense`, `opencv`, `off` |
| `JARVIS_PORT` | `8765` | JARVIS UI port |
| `JARVIS_MANUAL` | 기본 conveyor manual | 사용할 `assembly.yaml` |
| `JARVIS_MIC` | 자동 선택 | 음성 입력 장치 index |
| `YOLO_MODEL` | `tools_v5_4class.pt` | YOLO model resource override |
| `YOLO_CLASSES` | `class_name_tool_v5.json` | class map override |
| `INSPECT_DIR` | `~/cobot2_ws_1/inspections` | 검사 이미지 저장 위치 |
| `DUME_VERBOSE_LOGS` | `false` | 자세한 로그 출력 |

## 안전 원칙

- LLM/VLM 코파일럿은 joint, TCP 좌표, velocity, trajectory를 직접 생성하지 않습니다.
- 물리 모션은 ROS 로봇 앱과 Doosan safety stack이 소유합니다.
- 모든 실제 motion 경로는 기본적으로 dry-run에서 검증한 뒤 live로 전환합니다.
- `webcam_pick_place`와 `robot_control` 모두 stop 명령 시 velocity stream을 끊도록 설계되어 있습니다.
- RealSense hand-eye calibration과 workspace limit은 특정 셀 기준입니다. 다른 셀에서는 재보정해야 합니다.
- 실제 로봇 실행 중에는 비상정지, pendant recovery 절차, 작업자 안전거리를 항상 확보하세요.

## 문제 해결

### `fastapi` 또는 `uvicorn` import 오류

통합 코파일럿 UI 의존성이 설치되지 않은 상태입니다.

```bash
cd integrated_dum_e_project
pip3 install --user -r requirements-integrated.txt
```

### `DSR_ROBOT2` import 오류

Doosan driver workspace가 source되지 않았거나 build되지 않았습니다.

```bash
source ~/cobot_ws/install/setup.bash
source install/setup.bash
```

### RealSense depth가 맞지 않음

`bringup.launch.py`는 aligned depth를 켭니다.

```bash
ros2 launch pick_and_place_voice bringup.launch.py
```

직접 RealSense를 띄울 때는 aligned depth 또는 앱 자체 정합 조건을 확인하세요.

### gripper가 연결되지 않음

`pymodbus==2.5.3` pin이 중요합니다. 3.x에서는 `pymodbus.client.sync` import가 깨집니다.

```bash
pip3 install --user pymodbus==2.5.3
```

또한 OnRobot tool changer IP/port가 코드의 설정과 같은지 확인합니다.

```text
TOOLCHARGER_IP=192.168.1.1
TOOLCHARGER_PORT=502
```

### 웹캠 pick/place가 calibration을 못 찾음

고정 웹캠 calibration bundle은 저장소에 포함되어 있지 않습니다. 대상 장비에 다음 경로가
있어야 합니다.

```text
~/webcam_calibration
```

이 데이터는 카메라 mount와 USB device path에 종속됩니다.

### OpenAI API key가 없어서 음성/시각 판정이 꺼짐

`.env` 파일에 `OPENAI_API_KEY`를 설정합니다. 로봇 없이 UI만 확인하려면 mock/off 모드를
사용할 수 있습니다.

```bash
JARVIS_ROBOT=mock JARVIS_CAMERA=off bash scripts/run_jarvis.sh
```

## 검증

하드웨어 없이 가능한 최소 통합 확인:

```bash
python3 integrated_dum_e_project/verify_integration.py
```

통합 단위 테스트:

```bash
cd integrated_dum_e_project
python3 run_integrated.py tests
```

테스트에는 UI 의존성(`fastapi`, `uvicorn`)과 음성/비전 관련 Python package가 필요할 수
있습니다.

## 배포 전 확인

GitHub 또는 ZIP 배포 전에 확인하세요.

- `.env` 파일이 포함되어 있지 않은지 확인
- `*.sqlite3`, `*.db`, runtime log, inspection image가 포함되어 있지 않은지 확인
- `build/`, `install/`, `log/` 제외
- calibration bundle, 개인 녹음, 발표자료, 백업 폴더 제외
- GitHub가 `*.pt` model file을 거부하면 Git LFS 또는 release asset 사용

## 포함된 모델/리소스

`pick_and_place_voice/resource/`에는 다음 런타임 리소스가 포함됩니다.

- `tools_v5_4class.pt`: 현재 4-class 공구 YOLO 모델
- `yolov8n_tools_0122.pt`: 이전 공구 YOLO 모델
- `class_name_tool_v5.json`: 현재 class map
- `class_name_tool.json`: 이전 class map
- `T_gripper2camera.npy`: hand-eye calibration sample
- `hello_rokey_8332_32.tflite`: wake word model

모델과 calibration은 실제 셀 기준으로 성능과 안전성이 달라질 수 있습니다.
