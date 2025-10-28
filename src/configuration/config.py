from pathlib import Path

RESULT_DIR = Path(__file__).resolve().parent.parent / "result"
TMP_DIR = Path(__file__).resolve().parent.parent / "tmp"

SAFEGUARD_ENABLED = True   # 是否开启模糊测试
HITL_ENABLED = True        # 是否开启人类审批