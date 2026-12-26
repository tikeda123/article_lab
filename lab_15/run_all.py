"""全検証を実行し、出力を results/log_<名前>.txt に保存する。

段階ごとに並列で実行し、前の段階が失敗したら次へ進まない。
v01（データ照合）と v02（コード確認）→ v03〜v07（実データ）→ v08（検算）と v09（図）→ v10（数字の照合）。
続けて、使い方の実験 v11〜v14 → v15（検算）と v16（図）→ v17（記事とREADMEの数字の照合）。
価格データがない場合は、動くスクリプトだけを実行し、正本のログは上書きしない。
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from data import FF, FILES

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
STAGES = [["v01_data_audit", "v02_code_checks"], ["v03_persistence", "v04_decompose", "v06_var"], ["v05_sizing"], ["v07_markets"],
          ["v08_recalc", "v09_article_figures"], ["v10_article_numbers"],
          ["v11_forecast_methods", "v12_stop_width", "v13_equal_risk", "v14_options"], ["v15_usage_recalc", "v16_usage_figures"], ["v17_usage_numbers"]]
NO_DATA = {"v02_code_checks", "v10_article_numbers", "v17_usage_numbers"}  # 価格データがなくても動く
ALL_DATA = all(p.exists() for p in FILES.values())


def run(name: str) -> bool:
    t0 = time.time()
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
    p = subprocess.run([sys.executable, f"{name}.py"], cwd=HERE, capture_output=True, text=True, encoding="utf-8", env=env)
    if ALL_DATA:
        (OUT / f"log_{name}.txt").write_text(p.stdout, encoding="utf-8")
    ng = p.stdout.count("[NG ]")
    print(f"{name:<20s} {time.time() - t0:5.1f}秒  {'失敗' if p.returncode else 'OK'}{f'（NG {ng}件）' if ng else ''}", flush=True)
    if p.returncode:
        print(p.stderr[-2000:])
    return p.returncode == 0


if not ALL_DATA:
    print("足りない価格データ：", "、".join(p.name for p in FILES.values() if not p.exists()))
    print("動くスクリプトだけを実行します（置き方は lab_15/data/README.md）。")
    can = NO_DATA | ({"v09_article_figures"} if FF.exists() else set())
    STAGES = [[n for n in stage if n in can] for stage in STAGES]
for stage in filter(None, STAGES):
    with ThreadPoolExecutor(len(stage)) as ex:
        if not all(ex.map(run, stage)):
            sys.exit(1)
