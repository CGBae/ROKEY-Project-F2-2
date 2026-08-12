# 병합 명세

## 입력

- 기준 프로젝트: `/home/taehwan/Downloads/cobot2_ws/cobot2_ws/dum_E_project`
- 자유 대화 모듈: `/home/taehwan/corecode/VoiceProcessing`
- 성능 기록: `/home/taehwan/Downloads/SPEEDUP.md`

## 출력

- `/home/taehwan/Downloads/cobot2_ws/cobot2_ws/integrated_dum_e_project`

## 병합 결과

- `llm/VoiceProcessing`: 외부 자유 대화 모듈의 소스·테스트·모델 자산 반영
- `assembly_copilot`: RealSense 기반 조립 단계 추론 유지
- `manual_generator`: PDF 기반 제품 매뉴얼 생성 유지
- `llm/speech_manager.py`: 비동기 TTS 캐시 구현 유지
- `SPEEDUP.md`: 루트 성능 요구사항으로 포함
- `run_integrated.py`: 마이크 소유 런타임을 한 번에 하나만 시작하는 공용 실행기
- `unified_copilot`: 자유 대화·조립 Vision·PDF 생성과 재확인을 연결한 단일 런타임

## 의도적으로 제외한 실행 데이터

- `.env`: API 키 유출 방지
- `*.sqlite3`: 기존 사용자 대화·물체 기억 복제 방지
- `assembly_data/sessions`: 기존 녹화·키프레임 복제 방지
- `llm/cache_tts`: 다시 만들 수 있는 음성 캐시
- `__pycache__`, `*.pyc`, VS Code browse DB

제외된 폴더는 필요한 경우 빈 디렉터리와 `.gitkeep`으로 생성했습니다.
