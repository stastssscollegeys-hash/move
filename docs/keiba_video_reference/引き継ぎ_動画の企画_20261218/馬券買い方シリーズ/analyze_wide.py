#!/usr/bin/env python3
"""ワイドの「4つの勝ちパターン」を JV-Link の過去データで数える（アスメシ競馬の動画用）。

対象: 2016-01〜2026-04 の JRA 平地レース（障害を除く）。
人気・単勝オッズ・ワイドのオッズは確定（締切時）の値。1点100円で買ったとして数える。
脚質・休み明け・乗り替わりなどの「レース前に分かる条件」は、その馬の【前の走】までの記録から作る
（そのレースの結果の脚質は使わない）。

出力: results.json（動画の数字の正本）
"""
import json, sys, collections, os
from itertools import combinations

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import D  # データの場所＝_paths.py（KEIBA_KP で変えられる）
OUT = os.path.join(os.environ.get("OUT_DIR", os.getcwd()), "results.json")
Y0, Y_HIST = "2016", "2013"


def load_races():
    races = {}
    with open(f"{D}/races.jsonl") as f:
        for l in f:
            if not (l[13:15] in ("20",) and l[13:17] >= Y_HIST):
                continue
            d = json.loads(l)
            tc = d["track_cd"]
            if not tc or int(tc) >= 51:  # 障害
                continue
            races[d["race_id"]] = d
    return races


def load_horses(races):
    by_race = collections.defaultdict(list)
    with open(f"{D}/horses.jsonl") as f:
        for l in f:
            if l[13:17] < Y_HIST:
                continue
            d = json.loads(l)
            if d["race_id"] not in races:
                continue
            by_race[d["race_id"]].append(d)
    return by_race


def load_wide_odds(rids):
    od = {}
    with open(f"{D}/odds.jsonl") as f:
        for l in f:
            if '"O3"' not in l[:60]:
                continue
            d = json.loads(l)
            rid = d["race_id"]
            if rid[:4] < Y0 or rid not in rids:
                continue
            s = d["data"]
            if s[:8] != "00000000":
                continue
            m = {}
            p = 13
            while p + 17 <= len(s):
                e = s[p:p + 17]
                p += 17
                if not e.strip() or not e[:4].isdigit():
                    continue
                a, b = int(e[:2]), int(e[2:4])
                lo = e[4:9]
                if not lo.isdigit() or int(lo) == 0:
                    continue
                m[(a, b)] = int(lo) / 10.0
            od[rid] = m
    return od


def load_payoffs(rids):
    pay = {}
    with open(f"{D}/payoffs.jsonl") as f:
        for l in f:
            d = json.loads(l)
            rid = d["race_id"]
            if rid[:4] < Y0 or rid not in rids or not d["wide"]:
                continue
            w = {}
            for x in d["wide"].split("|"):
                k, v, _ = x.split(":")
                if not k.strip("0") or not v.strip("0"):
                    continue
                a, b = int(k[:2]), int(k[2:])
                w[(min(a, b), max(a, b))] = int(v)
            u = {}
            if d["umaren"]:
                for x in d["umaren"].split("|"):
                    k, v, _ = x.split(":")
                    if k.strip("0") and v.strip("0"):
                        a, b = int(k[:2]), int(k[2:])
                        u[(min(a, b), max(a, b))] = int(v)
            pay[rid] = {"wide": w, "umaren": u}
    return pay


class Acc:
    def __init__(self):
        self.n = 0; self.hit = 0; self.ret = 0; self.races = set(); self.hit_races = set()
        self.pays = []
        self.per = collections.defaultdict(lambda: [0, 0])

    def add(self, rid, payout):
        self.n += 1; self.races.add(rid)
        self.per[rid][0] += 100; self.per[rid][1] += payout
        if payout:
            self.hit += 1; self.ret += payout; self.hit_races.add(rid); self.pays.append(payout)

    def out(self):
        if not self.n:
            return {"points": 0}
        ps = sorted(self.pays)
        return {
            "points": self.n,
            "races": len(self.races),
            "hit_rate_pct": round(100 * self.hit / self.n, 1),
            "race_hit_rate_pct": round(100 * len(self.hit_races) / max(1, len(self.races)), 1),
            "return_pct": round(self.ret / self.n, 1),  # 100円あたり→%
            "avg_payout_yen": round(self.ret / self.hit) if self.hit else 0,
            "median_payout_yen": ps[len(ps) // 2] if ps else 0,
        }


def main():
    races = load_races(); print("races", len(races), file=sys.stderr)
    by_race = load_horses(races); print("horses races", len(by_race), file=sys.stderr)

    # 馬ごとの履歴（前の走）
    hist = collections.defaultdict(list)
    for rid in sorted(by_race):
        for h in by_race[rid]:
            if h["kakutei_jyuni"] in ("00", "") or not h["ninki"].strip("0"):
                continue
            hist[h["ketto_num"]].append(rid)

    target = {r for r in races if r[:4] >= Y0}
    od = load_wide_odds(target); print("wide odds", len(od), file=sys.stderr)
    pay = load_payoffs(target); print("payoffs", len(pay), file=sys.stderr)

    def prev_info(h, rid):
        lst = hist[h["ketto_num"]]
        try:
            i = lst.index(rid)
        except ValueError:
            return None
        if i == 0:
            return {"first": True}
        prev = lst[i - 1]
        ph = next((x for x in by_race[prev] if x["ketto_num"] == h["ketto_num"]), None)
        pr = races[prev]
        info = {"first": False, "prev_rid": prev, "prev_style": int(ph["kyakusitu_kubun"] or 0),
                "prev_kisyu": ph["kisyu_cd"], "prev_dist": int(pr["distance"]),
                "prev_turf": int(pr["track_cd"]) < 23, "prev_blinker": ph["blinker"]}
        import datetime as dt
        def dd(r):
            x = races[r]; return dt.date(int(x["year"]), int(x["month"]), int(x["day"]))
        info["gap_days"] = (dd(rid) - dd(prev)).days
        info["gap2_days"] = (dd(prev) - dd(lst[i - 2])).days if i >= 2 else None
        info["all_turf"] = [int(races[r]["track_cd"]) < 23 for r in lst[:i]]
        info["ever_blinker"] = any(next((x for x in by_race[r] if x["ketto_num"] == h["ketto_num"]))["blinker"] == "1" for r in lst[:i])
        return info

    A = collections.defaultdict(Acc)
    umaren_when_wide = [0, 0]  # (ワイドが当たった組, そのうち馬連も当たった)
    double = Acc()  # ワイド100円+馬連100円 を同じ組で
    n_races = 0
    tan1_cnt = 0

    for rid in sorted(target):
        if rid not in od or rid not in pay:
            continue
        hs = [h for h in by_race.get(rid, []) if h["ninki"].strip("0") and h["kakutei_jyuni"] not in ("00", "")]
        if len(hs) < 8:
            continue
        n_races += 1
        r = races[rid]
        nk = {int(h["umaban"]): int(h["ninki"]) for h in hs}
        tan = {int(h["umaban"]): int(h["odds"]) / 10.0 for h in hs}
        byn = {v: k for k, v in nk.items()}
        wodds = od[rid]; wpay = pay[rid]["wide"]; upay = pay[rid]["umaren"]

        def wp(a, b):
            return wpay.get((min(a, b), max(a, b)), 0)

        # 全部の組
        for a, b in combinations(sorted(nk), 2):
            A["all"].add(rid, wp(a, b))
            p = wp(a, b)
            if p:
                umaren_when_wide[0] += 1
                if upay.get((a, b)):
                    umaren_when_wide[1] += 1

        # 型1 人気同士: 2〜3番人気 × 1〜4番人気
        fav1_tan = tan.get(byn.get(1), 99)
        pairs1 = set()
        for x in (2, 3):
            for y in (1, 2, 3, 4):
                if x != y and x in byn and y in byn:
                    pairs1.add(tuple(sorted((byn[x], byn[y]))))
        for a, b in pairs1:
            o = wodds.get((a, b))
            if o is None:
                continue
            p = wp(a, b)
            A["t1_all"].add(rid, p)
            A["t1_ge5" if o >= 5 else "t1_lt5"].add(rid, p)
            has1 = byn.get(1) in (a, b)
            if fav1_tan < 2.0:
                A["t1_fav1x_with1" if has1 else "t1_fav1x_wo1"].add(rid, p)
            else:
                A["t1_normal_with1" if has1 else "t1_normal_wo1"].add(rid, p)
            # 同じ組の馬連も100円
            if o >= 5:
                double.add(rid, p + upay.get((a, b), 0))
        if fav1_tan < 2.0:
            tan1_cnt += 1

        # 型2 人気→穴: 2番人気 or 3番人気 × 5〜9番人気
        for ax in (2, 3):
            if ax not in byn:
                continue
            for y in range(5, 10):
                if y in byn:
                    A[f"t2_ax{ax}"].add(rid, wp(byn[ax], byn[y]))
                    A["t2_all"].add(rid, wp(byn[ax], byn[y]))
        # 比べ: 1番人気 × 5〜9番人気
        if 1 in byn:
            for y in range(5, 10):
                if y in byn:
                    A["t2_ax1"].add(rid, wp(byn[1], byn[y]))

        # 型3 穴同士: 5番人気以下の組（荒れる条件 / 脚質）
        baba = r["siba_baba_cd"] if int(r["track_cd"]) < 23 else r["dirt_baba_cd"]
        handi = r["jyuryo_cd"] == "1"
        heavy = baba == "4"
        cond = "rough" if (handi or heavy) else "normal"
        anas = [u for u, n in nk.items() if n >= 5]
        styles = {}
        for h in hs:
            u = int(h["umaban"])
            if nk[u] >= 5:
                pi = prev_info(h, rid)
                styles[u] = (pi or {}).get("prev_style", 0) if pi and not pi.get("first") else 0
        for a, b in combinations(sorted(anas), 2):
            p = wp(a, b)
            A["t3_all"].add(rid, p)
            A[f"t3_{cond}"].add(rid, p)
            if handi:
                A["t3_handi"].add(rid, p)
            if heavy:
                A["t3_heavy"].add(rid, p)
            sa, sb = styles.get(a, 0), styles.get(b, 0)
            if sa and sb:
                fa, fb = sa <= 2, sb <= 2
                A["t3_same_style" if fa == fb else "t3_diff_style"].add(rid, p)
                if fa and fb:
                    A["t3_same_front"].add(rid, p)
                elif not fa and not fb:
                    A["t3_same_back"].add(rid, p)
        # 5〜8番人気 4頭ボックス（6点）
        box = [byn[n] for n in (5, 6, 7, 8) if n in byn]
        if len(box) == 4:
            for a, b in combinations(box, 2):
                A["t3_box5_8"].add(rid, wp(a, b))
                A[f"t3_box5_8_{cond}"].add(rid, wp(a, b))

        # 型4 大穴(10番人気以下) × 1〜3番人気、一発条件
        top = [byn[n] for n in (1, 2, 3) if n in byn]
        for h in hs:
            u = int(h["umaban"])
            if nk[u] < 10:
                continue
            pi = prev_info(h, rid)
            conds = []
            if pi and not pi.get("first"):
                g2 = pi.get("gap2_days")
                if g2 is not None and g2 >= 70 and pi["gap_days"] <= 35:
                    conds.append("kyumake2")
                if h["kisyu_cd"] != pi["prev_kisyu"]:
                    conds.append("norikawari")
                turf = int(r["track_cd"]) < 23
                if all(t != turf for t in pi["all_turf"]):
                    conds.append("first_surface")
                if abs(int(r["distance"]) - pi["prev_dist"]) >= 400:
                    conds.append("dist_change")
                if h["blinker"] == "1" and not pi["ever_blinker"]:
                    conds.append("first_blinker")
                try:
                    if int(h["zogen_sa"]) >= 10 and h["zogen_fugo"] in ("+", "-"):
                        conds.append("weight10")
                except ValueError:
                    pass
            for t in top:
                p = wp(u, t)
                A["t4_all"].add(rid, p)
                A["t4_any" if conds else "t4_none"].add(rid, p)
                for c in conds:
                    A[f"t4_{c}"].add(rid, p)
                if len(conds) >= 2:
                    A["t4_two_plus"].add(rid, p)

    res = {k: v.out() for k, v in sorted(A.items())}
    import random
    random.seed(1)
    for k, v in A.items():
        keys = list(v.per)
        vals = [v.per[x] for x in keys]
        bs = []
        for _ in range(300):
            sp = rt = 0
            for _ in range(len(vals)):
                a, b = vals[random.randrange(len(vals))]
                sp += a; rt += b
            bs.append(100 * rt / sp)
        bs.sort()
        res[k]["ci95"] = [round(bs[7], 1), round(bs[292], 1)]
    res["_meta"] = {
        "period": "2016-01〜2026-04", "races": n_races,
        "fav1_under2_races": tan1_cnt,
        "umaren_also_hit_pct_of_wide_hits": round(100 * umaren_when_wide[1] / umaren_when_wide[0], 1),
        "wide_plus_umaren_t1_ge5_return_pct_per_200yen": round(double.ret / (double.n * 2), 1),
        "note": "確定オッズ・確定人気。1点100円。return_pct=払い戻し合計/購入額×100",
    }
    json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
