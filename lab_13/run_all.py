"""全検証を順に実行し、各スクリプトの出力を results/log_<名前>.txt に保存する。"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
OUT.mkdir(exist_ok=True)

scripts = sorted(HERE.glob("v[0-9][0-9]_*.py"))
failed = []
for s in scripts:
    t0 = time.time()
    proc = subprocess.run([sys.executable, str(s)], cwd=HERE, capture_output=True, text=True)
    log = proc.stdout + ("\n[stderr]\n" + proc.stderr if proc.returncode else "")
    (OUT / f"log_{s.stem}.txt").write_text(log, encoding="utf-8")
    n_ng = log.count("[NG ]")
    status = "失敗" if proc.returncode else ("NGあり" if n_ng else "OK")
    print(f"{s.name:<28s} {time.time() - t0:5.1f}秒  {status}{f'（NG {n_ng}件）' if n_ng else ''}")
    if proc.returncode:
        failed.append(s.name)
        print(proc.stderr[-2000:])
sys.exit(1 if failed else 0)
