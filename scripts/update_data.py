import json
import math
import os
import time
from datetime import datetime, timezone, timedelta

import requests

KST = timezone(timedelta(hours=9))
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; StockTimingPages/1.0)"}

PORTFOLIO = [
    {"symbol": "005930.KS", "name": "삼성전자", "short": "삼성전자", "market": "KR", "currency": "KRW"},
    {"symbol": "105560.KS", "name": "KB금융", "short": "KB금융", "market": "KR", "currency": "KRW"},
    {"symbol": "005935.KS", "name": "삼성전자우", "short": "삼성전자우", "market": "KR", "currency": "KRW"},
    {"symbol": "458730.KS", "name": "TIGER 미국배당다우존스", "short": "TIGER 미배당다우", "market": "KR", "currency": "KRW"},
    {"symbol": "486290.KS", "name": "TIGER 미국나스닥100타겟데일리커버드콜", "short": "TIGER 나스닥타겟CC", "market": "KR", "currency": "KRW"},
    {"symbol": "455890.KS", "name": "RISE 머니마켓액티브", "short": "RISE 머니마켓", "market": "KR", "currency": "KRW"},
    {"symbol": "379810.KS", "name": "KODEX 미국나스닥100", "short": "KODEX 미나스닥100", "market": "KR", "currency": "KRW"},
    {"symbol": "379800.KS", "name": "KODEX 미국S&P500", "short": "KODEX 미S&P500", "market": "KR", "currency": "KRW"},
    {"symbol": "279530.KS", "name": "KODEX 고배당주", "short": "KODEX 고배당주", "market": "KR", "currency": "KRW"},
    {"symbol": "373220.KS", "name": "LG에너지솔루션", "short": "LG엔솔", "market": "KR", "currency": "KRW"},
    {"symbol": "441640.KS", "name": "KODEX 미국배당커버드콜액티브", "short": "KODEX 미배당CC", "market": "KR", "currency": "KRW"},
    {"symbol": "950260.KQ", "name": "인제니아테라퓨틱스(Reg.S)", "short": "인제니아", "market": "KR", "currency": "KRW"},
    {"symbol": "282620.KQ", "name": "기도산업", "short": "기도산업", "market": "KR", "currency": "KRW"},
    {"symbol": "494120.KQ", "name": "큐리오시스", "short": "큐리오시스", "market": "KR", "currency": "KRW"},
    {"symbol": "0156T0.KQ", "name": "에이치엘지노믹스", "short": "HL지노믹스", "market": "KR", "currency": "KRW"},
    {"symbol": "475040.KQ", "name": "스트라드비젼", "short": "스트라드비젼", "market": "KR", "currency": "KRW"},
    {"symbol": "365660.KQ", "name": "레몬헬스케어", "short": "레몬헬스케어", "market": "KR", "currency": "KRW"},
    {"symbol": "SCHD", "name": "SCHWAB US DIVIDEND EQUITY", "short": "SCHD", "market": "US", "currency": "USD"},
    {"symbol": "QQQ", "name": "INVESCO QQQ TRUST", "short": "QQQ", "market": "US", "currency": "USD"},
    {"symbol": "JEPQ", "name": "JP MORGAN NASDAQ EQUITY PREMIUM INCOME", "short": "JEPQ", "market": "US", "currency": "USD"},
    {"symbol": "VOO", "name": "VANGUARD S&P 500", "short": "VOO", "market": "US", "currency": "USD"},
    {"symbol": "NVDA", "name": "엔비디아", "short": "엔비디아", "market": "US", "currency": "USD"},
    {"symbol": "AMZN", "name": "아마존닷컴", "short": "아마존", "market": "US", "currency": "USD"},
]

MACRO_TICKERS = [
    {"symbol": "^KS11", "label": "코스피", "fmt": "idx"},
    {"symbol": "^KQ11", "label": "코스닥", "fmt": "idx"},
    {"symbol": "^IXIC", "label": "나스닥", "fmt": "idx"},
    {"symbol": "^GSPC", "label": "S&P 500", "fmt": "idx"},
    {"symbol": "^VIX", "label": "VIX 공포지수", "fmt": "num"},
    {"symbol": "KRW=X", "label": "원/달러 환율", "fmt": "krw"},
    {"symbol": "^TNX", "label": "미 10년물 금리", "fmt": "pct"},
]

def rp(v, c="KRW"):
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return None
    return int(round(v)) if c == "KRW" else round(float(v), 2)

def rn(v, d=1):
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
        return None
    return round(float(v), d)

def sma(vals, p):
    out = [None] * len(vals)
    s = 0.0
    for i, v in enumerate(vals):
        s += v
        if i >= p: s -= vals[i - p]
        if i >= p - 1: out[i] = s / p
    return out

def bb(closes, p=20, m=2.0):
    up = [None]*len(closes); lo = [None]*len(closes); pb = [None]*len(closes)
    for i in range(p-1, len(closes)):
        w = closes[i-p+1:i+1]
        mu = sum(w)/p
        sd = math.sqrt(sum((x-mu)**2 for x in w)/p)
        u, l = mu + m*sd, mu - m*sd
        up[i], lo[i] = u, l
        pb[i] = (closes[i]-l)/(u-l)*100.0 if u > l else 50.0
    return up, lo, pb

def rsi_s(closes, p=14):
    out = [None]*len(closes)
    if len(closes) <= p: return out
    g = [max(closes[i]-closes[i-1], 0.0) for i in range(1, len(closes))]
    l = [max(closes[i-1]-closes[i], 0.0) for i in range(1, len(closes))]
    ag, al = sum(g[:p])/p, sum(l[:p])/p
    out[p] = 100.0 if al == 0 else 100.0 - 100.0/(1+ag/al)
    for i in range(p, len(g)):
        ag = (ag*(p-1)+g[i])/p; al = (al*(p-1)+l[i])/p
        out[i+1] = 100.0 if al == 0 else 100.0 - 100.0/(1+ag/al)
    return out

def stoch_s(h, l, c, kp=14, sk=3, sd=3):
    rk = [None]*len(c)
    for i in range(kp-1, len(c)):
        hh, ll = max(h[i-kp+1:i+1]), min(l[i-kp+1:i+1])
        rk[i] = (c[i]-ll)/(hh-ll)*100.0 if hh > ll else 50.0
    K = [None]*len(c)
    for i in range(len(c)):
        w = [rk[j] for j in range(max(0, i-sk+1), i+1) if rk[j] is not None]
        if i >= kp-1+sk-1 and len(w) == sk: K[i] = sum(w)/sk
    D = [None]*len(c)
    for i in range(len(c)):
        w = [K[j] for j in range(max(0, i-sd+1), i+1) if K[j] is not None]
        if len(w) == sd: D[i] = sum(w)/sd
    return K, D

def cci_s(h, l, c, p=20):
    out = [None]*len(c)
    tp = [(x+y+z)/3.0 for x, y, z in zip(h, l, c)]
    for i in range(p-1, len(c)):
        w = tp[i-p+1:i+1]; m = sum(w)/p
        md = sum(abs(x-m) for x in w)/p
        out[i] = 0.0 if md == 0 else (tp[i]-m)/(0.015*md)
    return out

def atr_s(h, l, c, p=14):
    tr = [h[0]-l[0]] + [max(h[i]-l[i], abs(h[i]-c[i-1]), abs(l[i]-c[i-1])) for i in range(1, len(c))]
    out = [None]*len(c)
    if len(c) < p: return out
    cur = sum(tr[:p])/p; out[p-1] = cur
    for i in range(p, len(c)):
        cur = (cur*(p-1)+tr[i])/p; out[i] = cur
    return out

def fetch_chart(sym, interval="1d", range_="1y"):
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", params={"interval": interval, "range": range_}, headers=HEADERS, timeout=10)
    r.raise_for_status()
    item = r.json()["chart"]["result"][0]
    meta = item.get("meta", {})
    ts = item.get("timestamp") or []
    q = (item.get("indicators", {}).get("quote") or [{}])[0]
    bars = []
    for i, t in enumerate(ts):
        if i >= len(q.get("close", [])): break
        o, h, l, c, v = q["open"][i], q["high"][i], q["low"][i], q["close"][i], (q["volume"][i] or 0)
        if None in (o, h, l, c): continue
        bars.append({"t": datetime.fromtimestamp(t, tz=KST).strftime("%Y-%m-%d"), "o": float(o), "h": float(h), "l": float(l), "c": float(c), "v": int(v)})
    return meta, bars

def build_stock(cfg, interval="1d"):
    meta, bars = fetch_chart(cfg["symbol"], interval, "1y" if interval == "1d" else "3y")
    cur = cfg["currency"]
    cl = [b["c"] for b in bars]; hi = [b["h"] for b in bars]; lo = [b["l"] for b in bars]
    m5, m20, m60, m100, m120 = sma(cl, 5), sma(cl, 20), sma(cl, 60), sma(cl, 100), sma(cl, 120)
    bu, bl, pb = bb(cl, 20, 2.0)
    rs = rsi_s(cl, 14)
    sk, sd = stoch_s(hi, lo, cl, 14, 3, 3)
    cc = cci_s(hi, lo, cl, 20)
    at = atr_s(hi, lo, cl, 14)

    li = len(bars) - 1; lb = bars[li]
    prev = bars[li-1]["c"] if li >= 1 else lb["c"]
    p = lb["c"]; diff = p - prev; pct = diff/prev*100.0 if prev else 0.0
    cpb = pb[li] if pb[li] is not None else 50.0
    csk = sk[li] if sk[li] is not None else 50.0
    csd = sd[li] if sd[li] is not None else 50.0
    ccc = cc[li] if cc[li] is not None else 0.0
    crs = rs[li] if rs[li] is not None else 50.0
    cat = at[li] if at[li] is not None else p*0.03
    atp = cat/p*100.0 if p else 0.0
    cm20 = m20[li] or p; cm60 = m60[li] or p; cm100 = m100[li] or cm60; cm120 = m120[li] or cm100
    cbu = bu[li] or p*1.08; cbl = bl[li] or p*0.92

    buy_c = [
        {"label": "볼린저 %B ≤ 2", "current": rn(cpb, 1), "met": cpb <= 2.0},
        {"label": "스토캐스틱 ≤ 15", "current": rn(csk, 1), "met": csk <= 15.0},
        {"label": "CCI ≤ -130", "current": rn(ccc, 1), "met": ccc <= -130.0},
        {"label": "RSI ≤ 28", "current": rn(crs, 1), "met": crs <= 28.0},
    ]
    sell_c = [
        {"label": "볼린저 %B ≥ 96", "current": rn(cpb, 1), "met": cpb >= 96.0},
        {"label": "스토캐스틱 ≥ 88", "current": rn(csk, 1), "met": csk >= 88.0},
        {"label": "CCI ≥ +140", "current": rn(ccc, 1), "met": ccc >= 140.0},
        {"label": "RSI ≥ 75", "current": rn(crs, 1), "met": crs >= 75.0},
    ]
    bm = sum(1 for x in buy_c if x["met"]); sm_ = sum(1 for x in sell_c if x["met"])
    r60 = bars[max(0, li-59):]; r20 = bars[max(0, li-19):]
    low20 = min(b["l"] for b in r20); high20 = max(b["h"] for b in r20); high60 = max(b["h"] for b in r60)
    entry1 = max(min(cbl, low20) if p > cbl else p - cat*1.2, p*0.80)
    floor2 = entry1*0.90
    stop = max(min(floor2, entry1 - cat*1.5), p*0.65)
    tp1 = max(cbu, high20, p + cat*1.5)
    uhold = max(high60, tp1*1.04)
    rr_e = (tp1 - entry1)/max(entry1 - stop, 1e-6)
    rr_n = (tp1 - p)/max(p - stop, 1e-6)
    a20, a60, a100 = p >= cm20, p >= cm60, p >= cm100
    rec = sum([a20, a60, a100])
    esc_c = sum([p < cm20, p < cm60, p < cm100, sm_ >= 2])
    mw = "≤10%" if atp >= 5 else "≤15%" if atp >= 3.5 else "≤20%" if atp >= 2.2 else "≤25%"
    t_sc = 20 + (20 if a20 else 0) + (20 if a60 else 0) + (20 if a100 else 0) + (20 if cm20 >= cm60 else 0)
    rev_sc = int(max(5, min(100, 50 + (50-crs)*0.8 + (50-cpb)*0.4 + (50-csk)*0.3 + bm*8 - sm_*12)))
    rr_sc = int(max(10, min(100, 35 + rr_e*20 - max(0, atp-2.5)*6)))
    ht_sc = int(max(10, min(100, 65 + (15 if 40 <= crs <= 65 else -15 if crs > 75 else 5) + (10 if csk > csd else -10) + (10 if diff > 0 else -5))))
    tot = int(round(t_sc*0.30 + rev_sc*0.25 + rr_sc*0.25 + ht_sc*0.20))

    if bm >= 4: v, sv, tn = "적극 분할 매수", "패닉 과매도 · 4조건 동시 충족", "buy"
    elif bm >= 3: v, sv, tn = "매수 준비 · 분할 접근", f"매수 조건 {bm}/4 충족", "buy"
    elif sm_ >= 3: v, sv, tn = "과열 경고 · 분할 익절", f"매도 조건 {sm_}/4 충족", "sell"
    elif esc_c >= 3 and not a100: v, sv, tn = "관망 · 현금 사수", f"탈출 {esc_c}단계 · 물타기 금지", "wait"
    elif a100 and a20: v, sv, tn = "추세 보유 · 눌림목 대기", "100일선 상회 · 추격 매수 주의", "hold"
    else: v, sv, tn = "관망 · 추세 확인", f"회복 {rec}/3 · 방향성 탐색", "wait"

    keep = min(140, len(bars)); si = len(bars) - keep
    ob = []
    for i in range(si, len(bars)):
        b = bars[i]
        b_m = sum([pb[i] is not None and pb[i] <= 2, sk[i] is not None and sk[i] <= 15, cc[i] is not None and cc[i] <= -130, rs[i] is not None and rs[i] <= 28])
        s_m = sum([pb[i] is not None and pb[i] >= 96, sk[i] is not None and sk[i] >= 88, cc[i] is not None and cc[i] >= 140, rs[i] is not None and rs[i] >= 75])
        ob.append({"t": b["t"], "o": rp(b["o"], cur), "h": rp(b["h"], cur), "l": rp(b["l"], cur), "c": rp(b["c"], cur), "v": b["v"],
                   "m5": rp(m5[i], cur), "m20": rp(m20[i], cur), "m60": rp(m60[i], cur), "m100": rp(m100[i], cur),
                   "bu": rp(bu[i], cur), "bl": rp(bl[i], cur), "r": rn(rs[i], 1), "k": rn(sk[i], 1), "d": rn(sd[i], 1),
                   "sig": "B" if b_m >= 3 else ("S" if s_m >= 3 else "")})
    return {
        "symbol": cfg["symbol"], "name": cfg["name"], "short": cfg["short"], "market": cfg["market"], "currency": cur,
        "exchange": meta.get("fullExchangeName") or meta.get("exchangeName") or ("KRX" if cfg["market"] == "KR" else "US"),
        "interval": interval, "as_of": lb["t"],
        "quote": {"price": rp(p, cur), "prev_close": rp(prev, cur), "diff": rp(diff, cur), "pct": rn(pct, 2),
                  "open": rp(lb["o"], cur), "high": rp(lb["h"], cur), "low": rp(lb["l"], cur), "volume": lb["v"]},
        "summary": {"verdict": v, "sub_verdict": sv, "tone": tn, "score": tot, "escape_count": esc_c, "recovery_hits": rec,
                    "above_ma100": a100, "ma100_gap_pct": rn((p-cm100)/cm100*100.0, 1), "ma100": rp(cm100, cur),
                    "ma120": rp(cm120, cur), "atr_pct": rn(atp, 1), "max_weight": mw, "rr_entry": rn(rr_e, 1), "rr_now": rn(rr_n, 1)},
        "levels": {"upper_hold": rp(uhold, cur), "upper_hold_pct": rn((uhold-p)/p*100, 1), "tp1": rp(tp1, cur),
                   "tp1_from_entry_pct": rn((tp1-entry1)/entry1*100, 1), "entry1": rp(entry1, cur), "entry1_pct": rn((entry1-p)/p*100, 1),
                   "floor2": rp(floor2, cur), "stop_loss": rp(stop, cur), "stop_loss_pct": rn((stop-p)/p*100, 1)},
        "conditions": {"buy": buy_c, "buy_met": bm, "sell": sell_c, "sell_met": sm_,
                       "trend_note": "상승 추세 — 눌림목 분할 매수" if a100 else "하락 추세 — 패닉 매수만"},
        "scorecard": [
            {"name": "추세 · 이평선", "score": t_sc, "desc": f"20일선 {'상회' if a20 else '하회'} · 60일선 {'상회' if a60 else '하회'} · 100일선 {'상회' if a100 else '하회'}"},
            {"name": "평균회귀 · 과매도", "score": rev_sc, "desc": f"RSI {rn(crs,1)} · %B {rn(cpb,1)} · 매수조건 {bm}/4"},
            {"name": "리스크 · 손익비", "score": rr_sc, "desc": f"진입 손익비 1:{rn(rr_e,1)} · ATR {rn(atp,1)}% · 권장 {mw}"},
            {"name": "모멘텀 · 과열도", "score": ht_sc, "desc": f"스토캐스틱 K {rn(csk,1)} / D {rn(csd,1)} · CCI {rn(ccc,1)}"},
        ],
        "bars": ob,
    }

def build_macro():
    items = []; vix = us10 = fx = None; kpct = npct = 0.0
    for c in MACRO_TICKERS:
        try:
            _, b = fetch_chart(c["symbol"], "1d", "1mo")
            la, pr = b[-1]["c"], (b[-2]["c"] if len(b) >= 2 else b[-1]["c"])
            pc = (la - pr)/pr*100.0 if pr else 0.0
            items.append({"symbol": c["symbol"], "label": c["label"], "fmt": c["fmt"], "value": rn(la, 2), "pct": rn(pc, 2), "as_of": b[-1]["t"]})
            if c["symbol"] == "^VIX": vix = la
            elif c["symbol"] == "^TNX": us10 = la
            elif c["symbol"] == "KRW=X": fx = la
            elif c["symbol"] == "^KS11": kpct = pc
            elif c["symbol"] == "^IXIC": npct = pc
        except Exception:
            items.append({"symbol": c["symbol"], "label": c["label"], "fmt": c["fmt"], "value": None, "pct": None, "as_of": None})
    fng = None
    try:
        r = requests.get("https://api.alternative.me/fng/?limit=7", timeout=5)
        d = r.json().get("data") or []
        if d:
            fng = {"value": int(d[0]["value"]), "label": d[0].get("value_classification", "")}
    except Exception:
        pass
    df = 65; warns = []
    if vix is not None:
        if vix >= 30: df -= 30; warns.append(f"VIX {vix:.1f} 급등")
        elif vix >= 22: df -= 15; warns.append(f"VIX {vix:.1f} 주의 구간")
        elif vix < 16: df += 10
    if us10 is not None:
        if us10 >= 4.8: df -= 18; warns.append(f"미 10년물 {us10:.2f}% 고금리 부담")
        elif us10 >= 4.3: df -= 8
    if fx is not None:
        if fx >= 1420: df -= 15; warns.append(f"원/달러 {fx:,.1f}원 고환율")
        elif fx <= 1350: df += 5
    if fng and fng["value"] <= 20:
        df -= 10; warns.append(f"크립토 공포·탐욕 {fng['value']} (극단적 공포)")
    df = max(10, min(95, df))
    st, tn = ("양호 · 정상 비중", "safe") if df >= 70 else ("중립 · 분할 대응", "wait") if df >= 45 else ("방어 · 현금 확대", "risk")
    nfg = int(max(5, min(95, round(55 - (vix - 18)*2.2 + npct*4)))) if vix is not None else None
    kfg = int(max(5, min(95, round(52 - (vix - 18)*1.9 + kpct*4.5)))) if vix is not None else None
    return {"defense_score": df, "status": st, "tone": tn, "warnings": warns, "indicators": items, "fng": fng, "estimated_fng": {"KOSPI": kfg, "NASDAQ": nfg}}

def main():
    stocks_1d = {}
    stocks_1wk = {}
    for cfg in PORTFOLIO:
        sym = cfg["symbol"]
        try:
            stocks_1d[sym] = build_stock(cfg, "1d")
            print(f"OK 1d {sym}")
        except Exception as e:
            print(f"FAIL 1d {sym}: {e}")
        try:
            stocks_1wk[sym] = build_stock(cfg, "1wk")
            print(f"OK 1wk {sym}")
        except Exception as e:
            print(f"FAIL 1wk {sym}: {e}")
        time.sleep(0.1)
    macro = build_macro()
    out = {
        "updated_at": datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
        "watchlist": PORTFOLIO,
        "stocks_1d": stocks_1d,
        "stocks_1wk": stocks_1wk,
        "macro": macro,
    }
    os.makedirs("stock-data", exist_ok=True)
    with open("stock-data/snapshot.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("Saved stock-data/snapshot.json")

if __name__ == "__main__":
    main()
