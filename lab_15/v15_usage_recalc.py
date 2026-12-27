"""v15: v11〜v14 の主な数値の検算。元のスクリプトと engine.py を使わず、素朴な書き方で計算し直す。"""
from __future__ import annotations

import csv
import math
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta, timezone
from statistics import mean
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

import common as c
from data import DATA, _fx_file, sp500_price, vix

NY = ZoneInfo("America/New_York")


def stop_width() -> dict:
    """ドル円の損切り。1日ずつ、1本ずつたどる。"""
    days: dict = {}
    with open(_fx_file("USDJPY")) as f:
        for t, o, h, l, cl, _ in csv.reader(f, delimiter="\t"):
            u = datetime.strptime(t, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).astimezone(NY).replace(tzinfo=None) + timedelta(hours=7)
            if u.weekday() < 5:
                days.setdefault(u.date(), []).append((u.hour, float(o), float(h), float(l), float(cl)))
    full = [d for d in sorted(days) if len(days[d]) >= 12]
    close = [days[d][-1][4] for d in full]
    ret = [None] + [b / a - 1 for a, b in zip(close, close[1:])]
    vol = [None if i < 21 else math.sqrt(sum(x * x for x in ret[i - 20:i + 1]) / 21) for i in range(len(full))]
    order = sorted(days)
    pos = {d: i for i, d in enumerate(order)}
    seen, out = [], []
    for i in range(1, len(full) - 5):
        if vol[i - 1] is None:
            continue
        w = math.sqrt(5) * vol[i - 1]
        seen.append(w)
        start = [k for k, b in enumerate(days[full[i]]) if b[0] == 2]
        stop_at = [k for k, b in enumerate(days[full[i + 5]]) if b[0] == 2]
        if len(seen) < 63 or not start or not stop_at:
            continue
        path = days[full[i]][start[0]:]
        for d in order[pos[full[i]] + 1:pos[full[i + 5]]]:
            path = path + days[d]
        path = path + days[full[i + 5]][:stop_at[0]]
        last = days[full[i + 5]][stop_at[0]][1]
        p0 = path[0][1]
        for rule, width in (("固定", mean(seen)), ("予測", w)):
            for side in (1, -1):
                line, hit, px = p0 * (1 - side * width), False, last
                for _, o, h, l, _ in path:
                    if (side == 1 and l <= line) or (side == -1 and h >= line):
                        hit, px = True, (min(o, line) if side == 1 else max(o, line))
                        break
                out.append((rule, vol[i - 1], hit, (side * (px / p0 - 1) - 0.006 / p0) * 0.01 / width))
    t = pd.DataFrame(out, columns=["幅", "vol", "hit", "pnl"])
    q = t[t["幅"] == "固定"]["vol"][::2].quantile([1 / 3, 2 / 3]).to_list()
    res = {}
    for k, g in t.groupby("幅"):
        res[k] = (g[g["vol"] > q[1]]["hit"].mean() - g[g["vol"] <= q[0]]["hit"].mean(), g["pnl"].mean())
    return res


def equal_risk() -> dict:
    """3市場のリスクの割合とMaxDD。金額（口数）を1日ずつ動かして計算する。"""
    px = {}
    for k, f in (("qqq", "qqq_1d.csv"), ("btc", "btc-usd_1d.csv")):
        d = pd.read_csv(DATA / f)
        px[k] = {str(a)[:10]: b for a, b in zip(d["datetime"], d["close"]) if b == b}
    d = pd.read_csv(_fx_file("USDJPY"), sep="\t", header=None)
    u = pd.to_datetime(d[0]).dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None) + pd.Timedelta(hours=7)
    d["day"] = u.dt.strftime("%Y-%m-%d")
    d = d[u.dt.dayofweek < 5]
    n = d.groupby("day")[4].agg(["last", "size"])
    px["usdjpy"] = n[n["size"] >= 12]["last"].to_dict()
    # 元の計算は各系列の最初の日のリターンを持たないので、2日目以降の日付でそろえる
    days = sorted(set.intersection(*(set(sorted(v)[1:]) for v in px.values())))
    keys = ("qqq", "usdjpy", "btc")
    P = np.array([[px[k][x] for k in keys] for x in days])
    R = P[1:] / P[:-1] - 1
    ans = {}
    for how in ("同じ金額", "予測に合わせる"):
        money, target, gains = None, None, []
        top, low = 1.0, 0.0
        for t in range(252, len(R)):
            if money is not None:
                total = money.sum()
                gains.append(money * R[t] / total)
                money = money * (1 + R[t])
                top = max(top, money.sum())
                low = min(low, money.sum() / top - 1)
            if target is not None:
                money, target = target * (1.0 if money is None else money.sum()), None
            if (t - 252) % 21 == 0:
                vol = np.sqrt((R[t - 62:t + 1] ** 2).mean(axis=0))
                target = np.ones(3) / 3 if how == "同じ金額" else (1 / vol) / (1 / vol).sum()
        G = np.array(gains)
        tot = G.sum(axis=1)
        ans[how] = ((G - G.mean(axis=0)) * (tot - tot.mean())[:, None]).sum(axis=0) / ((tot - tot.mean()) ** 2).sum()
        ans[how, "MaxDD"] = low
    return ans


def forecast_and_options() -> dict:
    s = sp500_price()
    r, idx = s.r.to_numpy(), s.r.index
    X = np.array([[1.0] + [math.log(math.sqrt(np.mean(r[t - k + 1:t + 1] ** 2))) if t >= 62 else np.nan for k in (5, 21, 63)] for t in range(len(r))])
    fut = np.array([math.log(math.sqrt(np.mean(r[t + 1:t + 22] ** 2))) if t + 21 < len(r) else np.nan for t in range(len(r))])
    v = vix()
    start = next(i for i, d in enumerate(idx) if d >= pd.Timestamp("1990-01-02"))
    buy, pred, miss, b, last = [], [], [], None, None
    for t in range(start, len(r) - 21, 21):
        fit = s.init + (t - s.init) // 21 * 21  # この日に使える、いちばん新しい推定
        if fit != last:
            k = slice(62, fit - 20)
            b, last = np.linalg.lstsq(X[k], fut[k], rcond=None)[0], fit
        V = v[:idx[t]].iloc[-1]
        R = math.exp(fut[t]) * math.sqrt(252)
        buy.append(100 * (R * R - V * V) / (2 * V)); pred.append(X[t] @ b); miss.append(fut[t] - X[t] @ b)
    return {"予測": np.corrcoef(buy, pred)[0, 1], "外れ": np.corrcoef(buy, miss)[0, 1], "売り手": -mean(buy)}


def accuracy() -> float:
    """ドル円：直近21日の実績で、誤差が減った割合。"""
    from data import others
    s = next(x for x in others() if x.key == "usdjpy")
    r, a, b = s.r.to_list(), [], []
    lv = lambda z: 0.5 * math.log(sum(x * x for x in z) / len(z))
    for t in range(s.init, len(r) - 21, 21):
        y = lv(r[t + 1:t + 22])
        a.append((y - lv(r[t - 20:t + 1])) ** 2); b.append((y - lv(r[: t + 1])) ** 2)
    return 1 - mean(a) / mean(b)


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        w, e, o, a = (f.result() for f in [ex.submit(g) for g in (stop_width, equal_risk, forecast_and_options, accuracy)])
    d12 = pd.read_csv(c.OUT / "v11_forecast_methods.csv", index_col=0)
    d13, d14, d15 = pd.read_csv(c.OUT / "v12_stop_width.csv").iloc[0], pd.read_csv(c.OUT / "v13_equal_risk.csv"), pd.read_csv(c.OUT / "v14_options.csv").iloc[0]
    m = d14[d14["設定"] == "主：3市場、直近63日"]
    print("素朴な計算と、v11〜v14 の結果の差")
    tol = 1e-6
    out = [c.judge("v11 ドル円・直近21日の精度", a - d12.loc["ドル円", "直近21日の実績"], -tol, tol, "+.1e")]
    for k in ("固定", "予測"):
        out += [c.judge(f"v12 ドル円・{k}の、荒れ−静か", w[k][0] - d13[f"{k} 差"], -tol, tol, "+.1e"), c.judge(f"v12 ドル円・{k}の平均損益", w[k][1] - d13[f"{k} 損益"], -tol, tol, "+.1e")]
    for h in ("同じ金額", "予測に合わせる"):
        for i, name in enumerate(m[m["持ち方"] == h]["市場"]):
            out.append(c.judge(f"v13 {h}・{name}の割合", e[h][i] - m[m["持ち方"] == h]["リスクの割合"].iloc[i], -tol, tol, "+.1e"))
        out.append(c.judge(f"v13 {h}・MaxDD", e[h, "MaxDD"] - m[m["持ち方"] == h]["MaxDD"].iloc[0], -tol, tol, "+.1e"))
    out += [c.judge("v14 買い手と予測できた分", o["予測"] - d15["買い手と予測できた分"], -tol, tol, "+.1e"), c.judge("v14 買い手と外れた分", o["外れ"] - d15["買い手と外れた分"], -tol, tol, "+.1e"),
            c.judge("v14 売り手の平均", o["売り手"] - d15["売り手の平均"], -tol, tol, "+.1e")]
    pd.DataFrame(out).to_csv(c.OUT / "v15_usage_recalc.csv", index=False)
    raise SystemExit(0 if all(x["合格"] for x in out) else 1)
