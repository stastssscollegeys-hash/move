"""90%の回の「続けて外れたのは最大2回」を、日付と発走時刻の順で数え直す（コメントの質問への答え・2026-12-11）。
対象: 2016-01〜2026-03 の JRA 平地・1番人気の単勝が1.5倍未満。複勝の払い戻しに1番人気の馬番があれば当たり
（7頭以下は複勝が2着までなので、3着は外れになる）。最大連敗・2連敗の回数（年別）・2連敗の次のレースを出す。"""
import sys, json, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import D  # データの場所＝_paths.py（KEIBA_KP で変えられる）
races={}
for l in open(f"{D}/races.jsonl"):
    if l[13:17]<"2016": continue
    d=json.loads(l); tc=d["track_cd"]
    if d["race_id"][:8]>="20260401" or not tc or int(tc)>=51: continue
    races[d["race_id"]]=d
fav={}
heads=collections.Counter()
for l in open(f"{D}/horses.jsonl"):
    if l[13:17]<"2016": continue
    d=json.loads(l); r=d["race_id"]
    if r not in races: continue
    if d["ninki"]=="01" and r not in fav: fav[r]=d
pays={}
for l in open(f"{D}/payoffs.jsonl"):
    if l[13:17]<"2016": continue
    d=json.loads(l)
    if d["race_id"] in races: pays[d["race_id"]]=d["fukusho"]
rows=[]
for r,h in fav.items():
    o=int(h["odds"]) if h["odds"].isdigit() else 0
    if not (0<o<15): continue
    fk=pays.get(r,"")
    um={x.split(":")[0]:int(x.split(":")[1]) for x in fk.split("|") if x and x.split(":")[0].strip("0")}
    hit=h["umaban"] in um
    rc=races[r]
    rows.append((r[:8]+rc["hasso_time"], r, hit, um.get(h["umaban"],0), int(rc["syusso_tosu"] or 0)))
rows.sort()
print("レース数",len(rows),"的中",sum(x[2] for x in rows), "回収", round(sum(x[3] for x in rows)/len(rows),1))
print("7頭以下",sum(1 for x in rows if x[4]<=7), "その外れ", sum(1 for x in rows if x[4]<=7 and not x[2]))
# streaks
cur=0; mx=0; ends=[]; after2=[]
for i,x in enumerate(rows):
    if not x[2]:
        cur+=1; mx=max(mx,cur)
    else:
        if cur>=2: ends.append((rows[i-1][1],cur))
        cur=0
    if i>=2 and not rows[i-1][2] and not rows[i-2][2]: after2.append(x)
print("最大連敗",mx)
print("2連敗以上の回",len(ends), collections.Counter(e[0][:4] for e in ends))
for e in ends: print(" ",e, races[e[0]]["syusso_tosu"])
print("2連敗の直後",len(after2),"当たり",sum(a[2] for a in after2))
# same-day collisions
day=collections.Counter(x[0][:8] for x in rows); print("同じ日に2R以上ある日",sum(1 for v in day.values() if v>=2))
