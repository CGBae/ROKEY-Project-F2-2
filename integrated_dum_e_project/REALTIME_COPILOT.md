# Realtime 하이브리드 코파일럿

기본 음성 백엔드는 OpenAI Realtime입니다. Realtime은 음성 입출력, semantic VAD,
끼어들기와 문맥 기반 되묻기를 담당합니다. 단계 판단, RealSense 분석, PDF/YAML 조회,
완료 검증과 상태 변경은 기존 `UnifiedCopilotEngine`만 수행합니다.

```bash
python3 run_integrated.py copilot \
  --manual assembly_manuals/conveyor-motor-timing-belt-assembly/assembly.yaml \
  --camera realsense \
  --device-index 12 \
  --sample-rate 44100
```

`--realtime-eagerness low`가 기본값이라 짧은 침묵에 발화를 너무 빨리 끊지 않습니다.
Realtime 음성은 항상 재생되므로 `--speak`는 필요하지 않습니다. 기존 녹음/STT/TTS
방식으로 실행하려면 `--voice-backend local --speak`를 추가합니다.

환경 변수는 `OPENAI_API_KEY`가 필수이며, 필요하면 `REALTIME_MODEL`,
`REALTIME_VOICE`, `REALTIME_EAGERNESS`를 지정할 수 있습니다. 상세 연결 오류는
`DUME_VERBOSE_LOGS=true`일 때만 터미널에 표시됩니다.

정상 동작 확인 순서:

1. “작업을 시작해 줘”라고 말해 현재 단계 안내를 확인합니다.
2. 작업 중 “지금 몇 단계 같아?”라고 물어 RealSense 판정이 실행되는지 확인합니다.
3. 현재 단계에서 “다음”이라고만 말해 단계 설명과 완료 처리 중 필요한 선택지만
   되묻는지 확인합니다.
4. “8단계 완료”처럼 명시적으로 말한 뒤에도 기존 검증/상태 머신을 거쳐 다음 단계로
   이동하는지 확인합니다.
5. 코파일럿이 말하는 도중 발화해 이전 음성이 중단되고 새 요청을 받는지 확인합니다.

스피커 소리가 마이크로 크게 재입력되는 환경에서는 헤드셋이나 운영체제의 에코 제거
입력을 사용하는 것이 좋습니다. 네트워크 또는 Realtime 모델 접근이 불가능하면 local
백엔드를 사용해야 합니다.
