# まとまりの声を、字幕の文（漢字・算用数字）と文字起こしの語ごとの時刻で突き合わせて切り直す。使い方: python realign_chunks.py <script_xxx.json> <まとまり番号>
# 2026-12-11 声を大きなまとまり（40場面・2500字）で作ると、split_chunks.py の切れ目が場面の途中の間にずれることがある（カペラS 枠順確定版で 74場面中 約30場面）。
#   split_chunks.py のあと、解説役のまとまりにこれをかけ、切ったあと全場面を文字起こしで確かめる。元の切り分けは _bak2/ に残る
import json,sys,re,subprocess,difflib,os,shutil
from faster_whisper import WhisperModel
sp=sys.argv[1]; c=int(sys.argv[2]); os.chdir(os.path.dirname(os.path.abspath(sp))); tag=os.path.basename(sp)[7:-5]
S={s["id"]:s for s in json.load(open(os.path.basename(sp),encoding="utf-8"))["scenes"]}
ids=json.load(open(f"_chunks/{tag}_chunks.json"))[c-1]; wav=f"_chunks/{tag}_c{c:02d}.wav"
cj=f"_al_c{c}.json"
if os.path.exists(cj): W=json.load(open(cj,encoding="utf-8"))
else:
    m=WhisperModel("small",device="cpu",compute_type="int8"); segs,_=m.transcribe(wav,language="ja",beam_size=3,word_timestamps=True)
    W=[[w.word,w.start,w.end] for s in segs for w in s.words]; json.dump(W,open(cj,"w",encoding="utf-8"),ensure_ascii=False)
norm=lambda t: re.sub(r"<[^>]+>|[、。！？!?\s・「」『』（）()…,.]","",t)
A="";At=[]
for w,a,b in W:
    t=norm(w)
    for k,ch in enumerate(t): A+=ch; At.append((a+(b-a)*k/len(t), a+(b-a)*(k+1)/len(t)))
B="";bound=[]
for i in ids:
    B+=norm("".join(S[i]["subtitle"]) if isinstance(S[i]["subtitle"],list) else norm(S[i]["subtitle"])); bound.append(len(B))
sm=difflib.SequenceMatcher(None,B,A,autojunk=False); blocks=sm.get_matching_blocks()
print("一致率",round(sm.ratio(),3))
def b2t(p):   # 台本の p 文字目の直前で終わる時刻・直後で始まる時刻
    prev=None;nxt=None
    for a,b,n in blocks:
        if n==0: continue
        if a<p: 
            q=min(p,a+n)-1; prev=At[b+(q-a)][1]
        if a+n>p and nxt is None:
            q=max(p,a); nxt=At[b+(q-a)][0]
    return prev,nxt
log=subprocess.run(["ffmpeg","-hide_banner","-i",wav,"-af","silencedetect=noise=-35dB:d=0.3","-f","null","-"],capture_output=True,text=True,encoding="utf-8",errors="replace").stderr
st=[float(x) for x in re.findall(r"silence_start: ([\d.]+)",log)]; en=[float(x) for x in re.findall(r"silence_end: ([\d.]+)",log)]
sil=list(zip(st,en)); cuts=[0.0]
for k,p in enumerate(bound[:-1]):
    a,b=b2t(p); t=((a or b)+(b or a))/2
    cand=[(x,y) for x,y in sil if y>(a or t)-0.5 and x<(b or t)+0.5]
    if not cand: cand=sorted(sil,key=lambda s:abs((s[0]+s[1])/2-t))[:1]; print("  ? 場面",ids[k],"の終わり 無音が近くにない",round(t,2))
    x,y=max(cand,key=lambda s:(s[1]-s[0])-0.5*abs((s[0]+s[1])/2-t)); cuts.append((x+y)/2)
    print(f"  {ids[k]:>3}|{ids[k+1]:>3} 見込み{a}-{b} → 無音{round(x,2)}-{round(y,2)}（{round(y-x,2)}秒）")
dur=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",wav],capture_output=True,text=True).stdout); cuts.append(dur)
assert all(cuts[k]<cuts[k+1] for k in range(len(cuts)-1)), "順番が崩れた"
os.makedirs("_bak2",exist_ok=True)
for k,i in enumerate(ids):
    out=f"_raw/{tag}_{i:02d}.wav"
    if os.path.exists(out) and not os.path.exists(f"_bak2/{tag}_{i:02d}.wav"): shutil.copy(out,f"_bak2/{tag}_{i:02d}.wav")
    subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{cuts[k]:.3f}","-to",f"{cuts[k+1]:.3f}","-i",wav,"-af","silenceremove=start_periods=1:start_threshold=-40dB,areverse,silenceremove=start_periods=1:start_threshold=-40dB,areverse",out],check=True)
print("切り直した",len(ids),"場面")
