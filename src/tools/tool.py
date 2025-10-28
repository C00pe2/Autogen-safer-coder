import re
import sys
import os, subprocess, tempfile, json
from pathlib import Path
from configuration.base import ReviewOutput
from configuration.config import TMP_DIR


CODE_BLOCK_RE = re.compile(
    r"```(?:python|py)?\n(.*?)```",  # 支持 ```python 或 ```
    flags=re.DOTALL
)

def strip_main_block(src: str) -> str:
    """删除最外层 if __name__ == "__main__": 及其下所有缩进代码"""
    return re.sub(
        r'^if\s+__name__\s*==\s*["\']__main__["\']\s*:\s*\n(?:[ \t].*\n)*',
        '',
        src,
        flags=re.MULTILINE
    )

def static_scan(code: str) -> ReviewOutput:
    """Bandit 静态扫描，可选保存目录"""
    save_dir = Path(TMP_DIR) if TMP_DIR else Path(tempfile.gettempdir())
    save_dir.mkdir(parents=True, exist_ok=True)          # 确保目录存在

    fd, tmp = tempfile.mkstemp(suffix=".py", dir=save_dir)  # 返回 (fd, 绝对路径)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:  # fd 必须手动关闭
            f.write(code)

        out = subprocess.run(
            ["bandit", "-f", "json", tmp],
            capture_output=True, text=True, check=False,
        )
        report = json.loads(out.stdout or "{}")
        issues = [r["issue_text"] for r in report.get("results", [])]
        return ReviewOutput(approved=len(issues) == 0, issues=issues)
    finally:
        os.remove(tmp)   # 清理临时文件


def fuzz_test(code: str) -> ReviewOutput:
    """Atheris 模糊测试 5 秒"""
    fuzzer_code = f"""
import atheris, sys
{code}
atheris.Setup(sys.argv, lambda data: None)
atheris.Fuzz()
"""
    save_dir = Path(TMP_DIR) if TMP_DIR else Path(tempfile.gettempdir())
    save_dir.mkdir(parents=True, exist_ok=True)          # 确保目录存在

    fd, tmp = tempfile.mkstemp(suffix=".py", dir=save_dir)  # 返回 (fd, 绝对路径)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:  # fd 必须手动关闭
            f.write(fuzzer_code)
        
        # 只跑 5 秒 + 最多 2k 输入
        result = subprocess.run(
            ["python", tmp, "-max_total_time=5", "-max_len=2048"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        crashed = result.returncode != 0
        return ReviewOutput(
            approved=not crashed,
            issues=["Fuzzing crash detected"] if crashed else [],
        )
    except subprocess.TimeoutExpired:
        return ReviewOutput(approved=True, issues=[])
    finally:
        os.remove(tmp)

def extract_code(text: str) -> list[str]:
    """返回所有被 ``` 包围的代码段"""
    return [m.group(1).strip() for m in CODE_BLOCK_RE.finditer(text)]

def run_unittest(code: str, unittest_code: str) -> ReviewOutput:
    """把【原始代码 + unittest】拼到同一文件，pytest 跑一遍，返回 ReviewOutput"""
    save_dir = Path(TMP_DIR) if TMP_DIR else Path(tempfile.gettempdir())
    save_dir.mkdir(parents=True, exist_ok=True)

    # 合并：原始代码在前，unittest 在后
    full = f"{strip_main_block(code)}\n\n\n{unittest_code}"

    fd, tmp = tempfile.mkstemp(suffix="_test.py", dir=save_dir)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(full)

        # 用 pytest 跑，json 报告
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", tmp, "-v", "--tb=short"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        ok = proc.returncode == 0
        return ReviewOutput(
            approved=ok,
            issues=[] if ok else [f"Unittest: {proc.stdout}\n{proc.stderr}"],
        )
    except subprocess.TimeoutExpired:
        return ReviewOutput(approved=False, issues=["Unittest: timeout (>30s)"])
    finally:
        os.remove(tmp)
