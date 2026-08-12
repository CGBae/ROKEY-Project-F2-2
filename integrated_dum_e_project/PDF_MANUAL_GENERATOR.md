# PDF 조립서 자동 변환 모듈

## 목적

`downloaded_manuals`에 저장한 제조사 PDF를 분석하여 제품별 코파일럿 매뉴얼 패키지를
`assembly_manuals/<product_slug>/`에 생성합니다. 생성 결과는 반드시 사람의 검수를 거쳐야
하며, 공식 수치나 안전 조건을 AI가 임의로 보완해서는 안 됩니다.

## 실행

환경 변수는 기존 `llm/VoiceProcessing/.env`의 `OPENAI_API_KEY`를 사용합니다. 선택적으로
`MANUAL_GENERATOR_MODEL=gpt-5.6`을 설정할 수 있습니다.

```bash
cd ~/Downloads/cobot2_ws/cobot2_ws/dum_E_project
python3 -m manual_generator.cli
```

위 명령은 `downloaded_manuals/*.pdf`를 모두 처리합니다. 하나만 처리하려면:

```bash
python3 -m manual_generator.cli \
  downloaded_manuals/conveyor_motor_timing_belt_assembly.pdf
```

동일한 `product_slug` 폴더가 있으면 기본적으로 중단합니다. 검수 후 새 결과로 교체하려면
`--overwrite`를 명시합니다. 기존 폴더는 삭제하지 않고 `.backup_날짜_시간`으로 이동합니다.

## 처리 흐름

1. PDF 확장자, 암호화, 페이지 수, 50MB 제한을 검사합니다.
2. PDF를 Responses API의 `input_file`로 보내 텍스트와 페이지 도면을 함께 분석합니다.
3. 구조화 출력으로 제품, 부품, 공구, 단계, 원본 페이지, 시각 판정 기준을 받습니다.
4. `pdftoppm`으로 모든 페이지를 JPG로 렌더링합니다.
5. 각 단계의 `source_pages`에 해당하는 페이지만 `media/step_XX/`에 복사합니다.
6. 기존 코파일럿 스키마의 `assembly.yaml`을 생성하고 다시 로드해 검증합니다.
7. 원본 PDF, 생성 manifest, 사람 검수 보고서를 제품 폴더에 함께 저장합니다.

## 출력 구조

```text
assembly_manuals/<product_slug>/
├── assembly.yaml
├── source_manual.pdf
├── generation_manifest.json
├── REVIEW_REQUIRED.md
└── media/
    ├── step_01/page_003.jpg
    ├── step_02/page_004.jpg
    └── ...
```

단계 이미지는 PDF 페이지 전체를 보존한 근거 이미지입니다. 실시간 단계 판단에서는 기존
설계대로 JPG를 LLM에 보내지 않고, 생성된 `visual_state`와 RealSense 최근 프레임을 비교합니다.
JPG는 사람의 원문 대조와 출처 확인에 사용합니다.

## 생성 후 검수

- `REVIEW_REQUIRED.md`의 불확실성 확인
- PDF와 단계 순서·부품 ID·공구·체결 방향 대조
- 토크, 치수, 안전 경고가 원문과 같은지 확인
- 각 `visual_state`가 RealSense 각도에서 실제로 관측 가능한지 확인
- 승인 후 `version`에서 `draft` 표시를 제거하고 매뉴얼 버전 고정

## 필요 프로그램

- Python 패키지: `openai`, `pydantic`, `PyYAML`, `pypdf`, `Pillow`, `python-dotenv`
- 시스템 프로그램: Poppler의 `pdftoppm` (`poppler-utils` 패키지)
