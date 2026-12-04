# -*- coding: utf-8 -*-
"""効果音ラボから「ショート動画・競馬予想動画でよく使う定番SE」148件を 11〜18 のフォルダへ追加取得する。
使い方: python -I dl_extra.py <保存先>   （既にあるファイルはSKIP）"""
import urllib.request, os, sys, time
D=sys.argv[1]
B="https://soundeffect-lab.info/sound/"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
SETS={
 "11_競馬（ゲート・馬・レース）":[("various",["keiba-start1","keiba-start2"]),("animal",["horse-dash1","horse-dash2","horse-walk1","horse-walk2","horse-cry1","horse-cry2","horse-cry3","horse-nose1"]),("anime",["gong-played1","match-card1","match-card2","tympani-roll1"]),("machine",["f1-race-start1"])],
 "12_歓声・拍手・お祝い":[("voice",["people-stadium-cheer1","people-stadium-cheer2","people-stadium-applause1","stadium-buzz1","people-performance-cheer1","people-performance-cheer2","people-performance-uwaa1","people-shout-oo1","people-shout-oo2","people-studio-kyaa1"]),("various",["cheer1","clapping-hands1","stadium-clapping-hands1","hall-clapping-hands1","cracker1","fireworks1","fireworks-barrage1"])],
 "13_お金・抽選・ルーレット":[("various",["money1","clearing1","coin-toss1","money-drop1","lottery-machine1","lottery-machine-ball1"]),("button",["electronic-roulette1","electronic-roulette-wheel1","electronic-roulette-button1","electronic-roulette-stop1","electronic-roulette-flashing1"])],
 "14_ボタン・UI（テロップ出し）":[("button",["decision1","decision2","decision3","decision5","decision7","decision9","decision22","decision29","cursor1","cursor2","cursor8","cancel2","data-display1","data-display2","data-display3","data-display4","message-display1","message-display2","message-display3","menu1","warning1","warning2","success1","gauge-recovery1","description-window1"])],
 "15_ショート定番の演出":[("anime",["shakin1","shakin2","shakin3","doon1","papa1","peta1","pico-pico-hammer1","pafu1","dj-scratch1","dj-scratch2","buun1","emergency-alert1","piano-single1","anxiety-piano1","trumpet-greasedown1","trumpet-dub1","tirin1","temple-bell1","wood-fish1","puyon1","touch1","cute-pose1","cute-pose2","stupid5","stupid6","stupid7","feed1","machdash1","jump-anime1","blink1","fall-down1","recollection1","remember-the-past1","quiz-timer-x2-1","mens-ou1","mens-yeah1","mens-katsu1","mens-hajimei1","fate1","fate2"])],
 "16_シュッ・ドン・衝撃（場面転換）":[("battle",["punch-swing1","punch-real-swing1","punch-real-swing2","kick-real-swing1","highspeed-movement1","super-arts-hit1","punch-heavy1","ko1","pushed-back1","aura1","magic-charge1","slow-motion1"]),("battle/battle2.html",["bomb1","big-explosion1","power-up1","speed-up1"])],
 "17_小物（カメラ・紙・時計など）":[("machine",["camera-shutter1","camera-press-conference-shutter1","keyboard-high-speed1","click1"]),("various",["page1","newspaper-turn-over1","paper-tear1","fingersnapping1","clock-hand1","glasses-up1","shop-chime1"])],
 "18_ボイス（結果発表・カウントダウン）":[("voice",["info-lady1-countdown1","info-lady1-countdown3","info-lady1-seikaidesu1","info-lady1-zannendeshita1","info-lady1-omedetougozaimasu1","line-girl1-kekkawohappyoushimasu1","line-girl1-chuumokunokekkaha1","line-girl1-panpakapan1","line-girl1-hirameita1","line-girl1-hee1","line-girl1-ee1","line-girl1-uso1","line-girl1-yattaa1"])],
}
ok=fail=skip=0
for cat,groups in SETS.items():
    os.makedirs(os.path.join(D,cat),exist_ok=True)
    for page,names in groups:
        pdir=page.split("/")[0]
        ref=B+(page if page.endswith(".html") else page+"/")
        for n in names:
            out=os.path.join(D,cat,n+".mp3")
            if os.path.exists(out) and os.path.getsize(out)>0: skip+=1; continue
            sub=("/"+n.split("-")[0]+"-"+n.split("-")[1] if n.startswith(("info-lady1","line-girl1")) else "/people") if pdir=="voice" else ""
            url=B+pdir+"/mp3"+sub+"/"+n+".mp3"
            try:
                data=urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":UA,"Referer":ref}),timeout=30).read()
                if len(data)<1000 or not (data[:3]==b"ID3" or data[0]==0xFF): raise Exception("not mp3")
                open(out,"wb").write(data); ok+=1
            except Exception as e:
                fail+=1; print("FAIL",cat,n,e)
            time.sleep(0.3)
print(f"OK={ok} SKIP={skip} FAIL={fail}")
