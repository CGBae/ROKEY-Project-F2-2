#!/usr/bin/env python3
from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REQUIRED = (
    "assembly_copilot/app.py",
    "manual_generator/cli.py",
    "unified_copilot/app.py",
    "unified_copilot/engine.py",
    "llm/VoiceProcessing/conversation_router.py",
    "llm/VoiceProcessing/conversation_memory.py",
    "llm/VoiceProcessing/speculative_intent.py",
    "llm/speech_manager.py",
    "SPEEDUP.md",
    "INTEGRATED_PROJECT.md",
)


def main() -> int:
    missing = [value for value in REQUIRED if not (ROOT / value).is_file()]
    # A local working copy may contain a chmod-600 .env. Distribution ZIPs must
    # still exclude it; ZIP exclusion is verified separately during packaging.
    secret_files = list(ROOT.rglob(".env"))
    runtime_databases = list(ROOT.rglob("*.sqlite3"))
    if missing:
        if missing:
            print("누락 파일:", *missing, sep="\n- ")
        return 1
    if secret_files:
        print("로컬 실행용 .env가 있습니다(배포 ZIP에서는 제외해야 함).")
    if runtime_databases:
        print(f"로컬 대화·상태 DB {len(runtime_databases)}개가 있습니다"
              "(배포 ZIP에서는 제외해야 함).")
    sys.path[:0] = [str(ROOT), str(ROOT / "llm")]
    for module in ("VoiceProcessing", "assembly_copilot", "manual_generator"):
        importlib.import_module(module)
    print("통합 파일, 비밀 제외 정책, 핵심 Python import가 정상입니다.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
