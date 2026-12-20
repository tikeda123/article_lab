"""全検証を順に実行し、各スクリプトの出力を results/log_<名前>.txt に保存する。

価格データがない場合は、正本CSVだけで動くスクリプト（v03〜v05、v08、v11）だけを実行する。
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

from common import has_data

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
NEEDS_DATA = {"v01_simulate", "v02_usdjpy_equity", "v06_luck", "v07_checks", "v09_one_combination", "v10_why"}

failed, data = [], has_data()
if not data:
    print("価格データがないため、v01・v02・v06・v07・v09・v10 を飛ばします（置き方は lab_14/data/README.md）。")
# 記事の数字の照合（v08）は、ほかの結果がそろった最後に実行する
for s in sorted(HERE.glob("v[0-9][0-9]_*.py"), key=lambda p: (p.stem == "v08_article_numbers", p.name)):
    if not data and s.stem in NEEDS_DATA:
        continue
    t0 = time.time()
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
    proc = subprocess.run([sys.executable, str(s)], cwd=HERE, capture_output=True, text=True, encoding="utf-8", env=env)
    if data:  # データなしの実行で、正本のログを上書きしない
        (OUT / f"log_{s.stem}.txt").write_text(proc.stdout, encoding="utf-8")
    n_ng = proc.stdout.count("[NG ]")
    status = f"NG {n_ng}件" if n_ng else ("失敗" if proc.returncode else "OK")
    print(f"{s.name:<24s} {time.time() - t0:5.1f}秒  {status}")
    if proc.returncode:
        failed.append(s.name)
        print(proc.stderr[-2000:])
sys.exit(1 if failed else 0)
