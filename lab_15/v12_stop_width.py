"""v12: 損切り幅と数量。固定した幅と、予測した値動きに合わせた幅を比べる。設定と仮説は DESIGN_usage.ja.md。

向きを当てる力がない売買なので、毎日、買いと売りの両方を建てる。
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

import common as c
from data import _fx_file
from engine import har_forecast

PAIRS = {"USDJPY": ("ドル円", 0.01), "EURUSD": ("ユーロドル", 0.0001), "EURJPY": ("ユーロ円", 0.01), "AUDUSD": ("豪ドル米ドル", 0.0001)}
RISK = 0.01  # 許容する損失（資金に対する割合）
PIPS = 0.6  # 往復の費用
HOUR = 2  # NY 17時を0時とした、建てる足（0から数えて2＝3本目）
WARM = 63  # 固定幅の平均を作り始めるまでの日数


def bars(pair: str) -> pd.DataFrame:
    d = pd.read_csv(_fx_file(pair), sep="\t", header=None, names=["t", "o", "h", "l", "c", "v"])
    d.index = pd.DatetimeIndex(pd.to_datetime(d["t"])).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None) + pd.Timedelta(hours=7)
    d = d.sort_index()
    return d[d.index.dayofweek < 5][["o", "h", "l", "c"]]


def trades(pair: str, mult: float = 1.0, hold: int = 5, whole: bool = False, extra: bool = False) -> pd.DataFrame:
    d = bars(pair)
    day = d.index.normalize()
    size = d["c"].groupby(day).size()
    close = d["c"].groupby(day).last()[size >= 12]
    vol = close.pct_change().pow(2).rolling(21).mean().pow(0.5)  # その日の終値までの、1日の値動きの大きさ
    entry = pd.Series(np.arange(len(d)), d.index)[d.index.hour == HOUR]
    entry.index = entry.index.normalize()
    days = close.index
    o, h, l = (d[k].to_numpy() for k in "ohl")
    known = vol.shift(1)  # 前の日の終値までで計算し、その後の足で建てる
    wide = mult * np.sqrt(hold) * known
    fixed = wide.expanding(WARM).mean()
    if whole:  # 全期間の平均（未来を含む）。始まりの日は主な設定とそろえる
        fixed = fixed.where(fixed.isna(), wide.mean())
    widths = {"固定": fixed, "予測": wide}
    if extra:  # 結果を見た後に加えた幅。中間と回帰は、予測が平均に戻る分を織り込む
        k = mult * np.sqrt(hold)
        ret = close.pct_change().dropna()
        har = pd.Series(np.exp(har_forecast(ret.to_numpy()[:, None], c.INIT_SHORT)[:, 0]), ret.index).reindex(close.index)
        near = ret.pow(2).ewm(alpha=0.06, adjust=False).mean().pow(0.5).reindex(close.index)
        widths |= {"中間": (wide + fixed) / 2, "回帰": k * har.shift(1), "0.94": k * near.shift(1)}
    ready = pd.concat(widths, axis=1).notna().all(axis=1)
    rows = []
    for i in range(len(days) - hold):
        a, b = entry.get(days[i]), entry.get(days[i + hold])
        if a is None or b is None or not ready.iloc[i]:
            continue
        p0, hi, lo, op = o[a], h[a:b], l[a:b], o[a:b]
        for rule, w in ((n, x.iloc[i]) for n, x in widths.items()):
            for side in (1, -1):
                stop = p0 * (1 - side * w)
                hit = np.flatnonzero(lo <= stop if side == 1 else hi >= stop)
                if len(hit):
                    j = hit[0]
                    out = op[j] if side * (op[j] - stop) < 0 else stop
                else:
                    out = o[b]
                pnl = (side * (out / p0 - 1) - PIPS * PAIRS[pair][1] / p0) * RISK / w
                rows.append((days[i], rule, side, w, known.iloc[i], bool(len(hit)), pnl, RISK / w))
    return pd.DataFrame(rows, columns=["日", "幅", "向き", "損切り幅", "予測", "当たり", "損益", "数量"])


def summary(job) -> dict:
    pair, label, kw = job
    t = trades(pair, **kw)
    cut = t.drop_duplicates("日").set_index("日")["予測"]
    grp = pd.cut(cut, [-np.inf, *cut.quantile([1 / 3, 2 / 3]), np.inf], labels=[0, 1, 2]).astype(int)
    t["群"] = t["日"].map(grp)
    out = {"市場": PAIRS[pair][0], "設定": label, "開始": t["日"].iloc[0].date(), "終了": t["日"].iloc[-1].date(), "日数": len(cut)}
    for rule, g in t.groupby("幅"):
        r = g.groupby("群")["当たり"].mean()
        daily = g.groupby("日")["損益"].mean()
        sd = g.groupby("群")["損益"].std()
        out |= {f"{rule} 当たり 静か": r[0], f"{rule} 当たり 中": r[1], f"{rule} 当たり 荒れ": r[2], f"{rule} 差": r[2] - r[0],
                f"{rule} 損益": g["損益"].mean(), f"{rule} 損益の標準誤差": _se(daily, kw.get("hold", 5)), f"{rule} 1.5%超の損失": (g["損益"] < -1.5 * RISK).mean(),
                f"{rule} 最悪": g["損益"].min(), f"{rule} ばらつき 静か": sd[0], f"{rule} ばらつき 荒れ": sd[2],
                f"{rule} 幅 下": g["損切り幅"].quantile(0.05), f"{rule} 幅 上": g["損切り幅"].quantile(0.95)}
    for rule in t["幅"].unique():
        if rule != "固定":
            out[f"{rule} 差の大きさの比"] = abs(out[f"{rule} 差"]) / abs(out["固定 差"])
    return out


def _se(x: pd.Series, hold: int) -> float:
    """保有期間が重なるので、重なりの分だけ相関を入れた標準誤差（Newey-West）。"""
    z, n = x.to_numpy() - x.mean(), len(x)
    v = (z @ z + 2 * sum((1 - k / (hold + 1)) * (z[k:] @ z[:-k]) for k in range(1, hold + 1))) / n
    return (v / n) ** 0.5


CASES = [(p, "主な設定", {}) for p in PAIRS]
CASES += [(p, n, k) for p in PAIRS for n, k in (("損切り幅 0.5倍", {"mult": 0.5}), ("損切り幅 1.5倍", {"mult": 1.5}), ("損切り幅 2倍", {"mult": 2.0}),
                                                ("保有 1日", {"hold": 1}), ("保有 10日", {"hold": 10}), ("固定幅を全期間の平均にする", {"whole": True}))]
EXTRA = [(p, "追加：平均に戻る分を織り込む", {"extra": True}) for p in PAIRS]

if __name__ == "__main__":
    with ProcessPoolExecutor(c.WORKERS) as ex:
        t, e = pd.DataFrame(ex.map(summary, CASES)), pd.DataFrame(ex.map(summary, EXTRA))
    t.to_csv(c.OUT / "v12_stop_width.csv", index=False)
    e.to_csv(c.OUT / "v12_stop_width_extra.csv", index=False)
    p = lambda v: f"{v:.0%}"
    for _, r in t.iterrows():
        if r["設定"] == "主な設定":
            print(f"{r['市場']}（{r['開始']}〜{r['終了']}、{r['日数']}日、買いと売り）")
            for k in ("固定", "予測"):
                print(f"  {k}： 損切りに当たる割合 静か {p(r[k + ' 当たり 静か'])}・中 {p(r[k + ' 当たり 中'])}・荒れ {p(r[k + ' 当たり 荒れ'])}（差 {100 * r[k + ' 差']:.0f}ポイント）"
                      f"  損切り幅 {r[k + ' 幅 下']:.2%}〜{r[k + ' 幅 上']:.2%}  1回の平均 {r[k + ' 損益']:+.3%}（標準誤差 {r[k + ' 損益の標準誤差']:.3%}）"
                      f"  1.5%超の損失 {r[k + ' 1.5%超の損失']:.2%}  最悪 {r[k + ' 最悪']:.1%}"
                      f"  損益のばらつき 静か {r[k + ' ばらつき 静か']:.2%}・荒れ {r[k + ' ばらつき 荒れ']:.2%}")
            print(f"  差の大きさは、固定の {r['予測 差の大きさの比']:.2f}倍")
    print("\n感度：静かな時期と荒れる時期の差（固定 → 予測）")
    for _, r in t[t["設定"] != "主な設定"].iterrows():
        print(f"  {r['市場']} {r['設定']}： {100 * r['固定 差']:.0f} → {100 * r['予測 差']:.0f}ポイント（大きさ {r['予測 差の大きさの比']:.2f}倍）")
    m = t[t["設定"] == "主な設定"].set_index("市場")["予測 差の大きさの比"]
    print(f"\n仮説（差の大きさが半分以下になる）： ドル円は{'支持' if m.iloc[0] <= 0.5 else '不支持'}、ほかの3市場で半分以下は {(m.iloc[1:] <= 0.5).sum()}/3")
    print("\n追加分析（結果を見た後に加えた。同じ日どうしで5つの幅を比べる）")
    for _, r in e.iterrows():
        print(f"  {r['市場']}（{r['開始']}〜、{r['日数']}日） 静か→荒れの当たる割合： " + "、".join(f"{k} {p(r[k + ' 当たり 静か'])}→{p(r[k + ' 当たり 荒れ'])}（差 {100 * r[k + ' 差']:+.0f}）" for k in ("固定", "予測", "0.94", "中間", "回帰"))
              + "  1回の平均 " + "、".join(f"{k} {r[k + ' 損益']:+.3%}" for k in ("固定", "予測", "0.94", "中間", "回帰")))
