"""第1回の実験をすべて実行し、出力を results/log_<名前>.txt に保存する。

使い方（リポジトリのルートから）:
    python3 lab_16/run_all.py

data/market.csv がない場合は、データを使わない計算と照合だけを行い、保存済みの結果は書き換えない。
"""
from __future__ import annotations

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from model import HERE, MARKET, OUT

STAGES = [["v01_data_check", "v02_price_tables", "v03_history", "v04_figures"], ["v05_article_numbers"]]
if not MARKET.exists():
    print("data/market.csv がないので、照合だけを行います。過去の相場の実験には、先に python3 lab_16/get_data.py を実行してください。")
    STAGES = [["v05_article_numbers"]]


def run(name: str) -> bool:
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
    p = subprocess.run([sys.executable, f"{name}.py"], cwd=HERE, capture_output=True, text=True, encoding="utf-8", env=env)
    if MARKET.exists():
        (OUT / f"log_{name}.txt").write_text(p.stdout, encoding="utf-8")
    print(f"{'失敗' if p.returncode else 'OK  '} {name}（NG {p.stdout.count('[NG ]')}件）", flush=True)
    if p.returncode:
        print(p.stdout[-1500:] + p.stderr[-1500:])
    return p.returncode == 0


OUT.mkdir(exist_ok=True)
for stage in STAGES:
    with ThreadPoolExecutor(len(stage)) as ex:
        if not all(list(ex.map(run, stage))):
            sys.exit(1)
