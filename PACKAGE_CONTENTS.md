# Package Contents

This zip contains a minimal runnable source tree:

- `pick_and_place_voice/`: current ROS 2 robot/vision package.
- `od_msg/`: custom ROS 2 service definitions.
- `integrated_dum_e_project/`: JARVIS/dum_E voice, LLM, VLM, manual, state, and robot skill orchestration code.
- `scripts/`: setup and run helpers adjusted to this clean repository layout.
- `requirements.txt`: Python dependencies used by the robot and voice/LLM stack.
- `README.md`: setup, run modes, and safety notes.

Excluded from the package:

- build outputs, install outputs, logs
- `.git`
- secrets and `.env`
- SQLite runtime databases
- presentation files, videos, screenshots, inspection captures
- backup folders and old experimental packages
- fruit detection dataset/training outputs
- optional large DUME vision/path-planning experiment assets

