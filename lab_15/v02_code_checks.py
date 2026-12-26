"""v02: 答えのわかる人工市場で、計算コードを確かめる（実データの結果を見る前に実行する）。

市場の作り方：ボラティリティは、遅い成分と速い成分を持つ確率ボラティリティ。平均超過リターンは年8%。
合格条件は、下の main() に数値で固定する。
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import common as c
from engine import (corr, edge, edge_interval, har_forecast, managed, period_starts, period_sums, positions, worst_days, year_vol)

PPY, YEARS, BATCH = 252.0, 94, 50
T = int(PPY) * YEARS + c.INIT_LONG
FLIPS = 199  # 偶然の範囲を1市場ごとに作る回数（誤判定率の検査用）


def market(kind: str, rho: float, S: int, rng: np.random.Generator, T: int = T):
    """リターン r と、その日の期待リターン m。rho<0 は「下がると荒れる」性質。"""
    e, u1, u2 = (rng.standard_normal((T, S)) for _ in range(3))
    slow, fast = 0.38 * rng.standard_normal(S), 0.30 * rng.standard_normal(S)
    logs, k = np.empty((T, S)), np.sqrt(1 - rho**2)
    for t in range(T):
        logs[t] = slow + fast
        slow = 0.996 * slow + 0.38 * np.sqrt(1 - 0.996**2) * (rho * e[t] + k * u1[t])
        fast = 0.950 * fast + 0.30 * np.sqrt(1 - 0.950**2) * (rho * e[t] + k * u2[t])
    if kind == "持続なし":
        logs = rng.permuted(logs, axis=0)
    sig = 0.145 / np.sqrt(PPY) * np.exp(logs)
    m = {"比例": sig, "分散比例": sig**2}.get(kind, np.ones_like(sig))
    m = 0 * m if kind == "期待0" else m / m.mean() * 0.08 / PPY
    return m + sig * e, m


def run(job):
    kind, rho, seed, size_test = job
    rng = np.random.default_rng([c.SEED, seed])
    r, m = market(kind, rho, BATCH, rng)
    logvol = har_forecast(r, c.INIT_LONG)
    st = period_starts(T, c.INIT_LONG)
    ret, lv = period_sums(r, st)
    pred = logvol[st]
    miss = lv - pred
    out = {"市場": [kind] * BATCH, "rho": rho, "予測相関": corr(pred, ret), "外れ相関": corr(miss, ret)}
    if size_test:
        blk = r[st[:, None] + 1 + np.arange(c.H)]  # 期間 × 21日 × 市場
        sign = rng.choice([-1.0, 1.0], (FLIPS, len(st), c.H))
        fl = np.einsum("fph,phs->pfs", sign, blk, optimize=True)
        for name, x in (("予測", pred), ("外れ", miss)):
            null, obs = corr(x[:, None, :], fl), corr(x, ret)
            out[name + " p両側"] = (1 + (np.abs(null) >= np.abs(obs)).sum(axis=0)) / (FLIPS + 1)
            out[name + " p負側"] = (1 + (null <= obs).sum(axis=0)) / (FLIPS + 1)
            t = obs * np.sqrt((len(st) - 2) / (1 - obs**2))
            out[name + " 公式で有意"] = np.abs(t) > 1.962
        return pd.DataFrame(out)
    ppy = np.full(T, PPY)
    w = positions(logvol, ppy, c.INIT_LONG)
    s, fixed, ratio = managed(r, w, c.INIT_LONG, cost=0.0)
    a = c.INIT_LONG + 2
    out["差"] = edge(s, fixed, PPY)
    out["差の正解"] = PPY * ((w[a:] - ratio) * m[a:]).mean(axis=0)
    y = lambda z: (lambda v: v.max(axis=0) / v.min(axis=0))(year_vol(z, PPY))
    out["比の縮小"] = 1 - y(s) / y(fixed)
    out["最悪1%改善"] = worst_days(s) > worst_days(fixed)
    ci = np.array([edge_interval(s[:, i], r[a:, i], PPY, rng, n=400) for i in range(BATCH)])
    out["区間下"], out["区間上"] = ci.T
    return pd.DataFrame(out)


def lookahead(leak: int, **rule) -> int:
    """ある日より後のデータを差し替えても、その日までの比率が変わらないか。変わった回数を返す。

    10ポイントの幅と上限100%は小さな漏れを隠すので、rule でこの2つを外した設定でも調べる。
    """
    rng, bad = np.random.default_rng(c.SEED), 0
    r, _ = market("一定", -0.6, 2, rng, T=4000)
    ppy = np.full(len(r), PPY)
    calc = lambda z: positions(np.roll(har_forecast(z, c.INIT_LONG), -leak, axis=0), ppy, c.INIT_LONG, **rule)
    base = calc(r)
    for t in rng.integers(1100, 3800, 20):
        z = r.copy()
        z[t + 1:] *= rng.uniform(0.2, 5, z[t + 1:].shape)
        bad += not np.allclose(calc(z)[:t + 3], base[:t + 3], atol=1e-12)
    return bad


def main() -> None:
    kinds = [("一定", 0.0), ("比例", 0.0), ("分散比例", 0.0), ("一定", -0.6), ("持続なし", 0.0)]
    jobs = [(k, rho, 1000 * i + j, False) for i, (k, rho) in enumerate(kinds) for j in range(8)]
    jobs += [("期待0", 0.0, 9000 + j, True) for j in range(160)]  # 8,000市場。標準誤差は約0.2%
    with ProcessPoolExecutor(c.WORKERS) as ex:
        res = list(ex.map(run, jobs))
    d = pd.concat(res[: 8 * len(kinds)], ignore_index=True)
    z = pd.concat(res[8 * len(kinds):], ignore_index=True)
    d["誤差"] = d["差"] - d["差の正解"]
    g = d.groupby(["市場", "rho"], sort=False)
    mean = g["差"].mean()
    d["正解を含む"] = [lo <= mean[k, h] <= hi for k, h, lo, hi in zip(d["市場"], d["rho"], d["区間下"], d["区間上"])]
    t = pd.DataFrame({"差の平均": mean, "正解との誤差": g["誤差"].mean(), "誤差の標準誤差": g["誤差"].sem(),
                      "差のばらつき": g["差"].std(), "95%区間が正解を含む": g["正解を含む"].mean(), "予測相関": g["予測相関"].mean(),
                      "外れ相関": g["外れ相関"].mean(), "比の縮小 中央値": g["比の縮小"].median(),
                      "3b成立": g.apply(lambda q: ((q["比の縮小"] >= c.RISK_CUT) & q["最悪1%改善"]).mean(), include_groups=False)})
    t.to_csv(c.OUT / "v02_markets.csv")
    print(f"人工市場（{YEARS}年分、各{8 * BATCH}回、費用なし）")
    print(t.to_string(float_format=lambda v: f"{v:+.4f}"))

    print("\n合格条件")
    out = []
    for k in ("一定", "比例", "分散比例"):
        e, se = t.loc[(k, 0.0), "正解との誤差"], t.loc[(k, 0.0), "誤差の標準誤差"]
        out.append(c.judge(f"{k}：差が正解と一致（誤差÷標準誤差）", e / se, -3, 3, "+.2f"))
    a, b, v = (mean[k, 0.0] for k in ("一定", "比例", "分散比例"))
    out.append(c.judge("一定と比例の差（年率）", a - b, 1e-9, 1, "+.4f"))
    out.append(c.judge("比例と分散比例の差（年率）", b - v, 1e-9, 1, "+.4f"))
    out.append(c.judge("95%区間が正解を含む割合（一定）", t.loc[("一定", 0.0), "95%区間が正解を含む"], 0.92, 0.98, ".3f"))
    n = len(z)
    for q in ("予測", "外れ"):
        out.append(c.judge(f"符号反転の誤判定率・両側5%（{q}、{n}市場）", (z[q + " p両側"] <= 0.05).mean(), 0.04, 0.06, ".3f"))
    out.append(c.judge("符号反転の誤判定率・負の側2.5%（外れ）", (z["外れ p負側"] <= 0.025).mean(), 0.018, 0.032, ".3f"))
    free = {"band": 0.0, "cap": np.inf}
    out.append(c.judge("未来を見ていない・本番の設定（20日で検査、変化した回数）", lookahead(0), 0, 0, ".0f"))
    out.append(c.judge("未来を見ていない・幅と上限なし（同）", lookahead(0, **free), 0, 0, ".0f"))
    out.append(c.judge("わざと1日先を見せると検出できる・幅と上限なし（同）", lookahead(1, **free), 20, 20, ".0f"))
    print(f"  参考：通常の公式の誤判定率 予測 {z['予測 公式で有意'].mean():.1%}、外れ {z['外れ 公式で有意'].mean():.1%}")
    o = pd.DataFrame(out)
    o.to_csv(c.OUT / "v02_checks.csv", index=False)
    print(f"\n{'すべて合格' if o['合格'].all() else '不合格あり'}（{int(o['合格'].sum())}/{len(o)}）")
    raise SystemExit(0 if o["合格"].all() else 1)


if __name__ == "__main__":
    main()
