import os,subprocess,json,re
from PIL import Image,ImageDraw,ImageFont,ImageEnhance
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); V2=os.path.join(B,"gh"); W,H=1080,1920
FB="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def font(s): return ImageFont.truetype(FB,s)
LINK="https://muse.ai/s/closed-for-business-downloads-72291bc9-xrt6xz4xiq0haxt/utlcafssKw5vmgkbCZSSrz3cLYppmRRUojQmrkh8HK4"
ADS=[
 dict(name="ad1-stop-scrolling",bg=os.path.join(B,"gh","bg1.jpg"),voice=os.path.join(B,"gh","ad1-voice.mp3"),accent=(255,210,60),
  script="Stop scrolling. If sales are flat and you're guessing why, that guess is costing you every single week. Is it your offer? Your follow-up? Or the customers who never come back? The free Closed for Business Scorecard scores the leaks and hands you a fix list, in order. No fluff. Just your score, and what to fix first. Tap the link. It's free.",
  hooks=[["STOP","SCROLLING"],["SALES FLAT?","GUESSING WHY?"],["SCORE THE","LEAKS"],["FIX FIRST.","IT'S FREE."]],mode="leak"),
 dict(name="ad2-skeptical",bg=os.path.join(B,"gh","bg2.webp"),voice=os.path.join(V2,"ad2-voice.mp3"),accent=(60,225,255),
  script="Skeptical? Good. You should be. Generic advice won't fix a flat business. The Closed for Business Scorecard shows exactly where it's leaking, and what to fix first. Clear score. Ranked fix list. And it's free. Tap the link and get your score.",
  hooks=[["SKEPTICAL?","GOOD."],["NO GENERIC","ADVICE"],["SEE THE LEAK.","FIX IT FIRST."],["GET YOUR","FREE SCORE"]],mode="fix"),
 dict(name="ad3-three-signs",bg=os.path.join(B,"gh","bg3.jpg"),voice=os.path.join(V2,"ad3-voice.mp3"),accent=(255,150,70),
  script="Three signs guessing is about to get expensive. One, sales are flat but you can't say why. Two, you're busy all day and still not growing. Three, every fix you try is just another guess. The free Closed for Business Scorecard turns that guessing into a clear score and a fix list, ranked by what matters most. Stop guessing. Tap the link. It's free.",
  hooks=[["3 SIGNS","GUESSING COSTS"],["1 FLAT  2 BUSY","3 NOT GROWING"],["CLEAR SCORE.","RANKED FIX LIST."],["STOP GUESSING.","IT'S FREE."]],mode="free"),
]
def dur(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]))
def cover(path):
    im=Image.open(path).convert("RGB")
    if "bg1" in path or "bg3" in path: im=im.crop((0,0,im.width,int(im.height*0.60)))
    s=max(W/im.width,H/im.height)
    im=im.resize((int(im.width*s),int(im.height*s)))
    x=(im.width-W)//2; y=int((im.height-H)*0.35)
    im=im.crop((x,y,x+W,y+H))
    im=ImageEnhance.Color(im).enhance(1.15); im=ImageEnhance.Contrast(im).enhance(1.08)
    ov=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    for i in range(640): d.line([(0,i),(W,i)],fill=(5,5,20,int(190*(1-i/640))))
    for i in range(760): d.line([(0,H-i),(W,H-i)],fill=(5,5,20,int(225*(1-i/760))))
    return Image.alpha_composite(im.convert("RGBA"),ov)
def scene(ad,idx):
    im=cover(ad["bg"]); d=ImageDraw.Draw(im,'RGBA'); acc=ad["accent"]; y=70
    for j,line in enumerate(ad["hooks"][idx]):
        f=font(124)
        while d.textlength(line,font=f)>980 and f.size>58: f=font(f.size-6)
        col=(255,255,255) if j==0 else acc
        for dx,dy in [(6,6),(-3,3)]: d.text((W//2+dx,y+dy),line,font=f,fill=(0,0,0,200),anchor="ma")
        d.text((W//2,y),line,font=f,fill=col,anchor="ma"); y+=int(f.size*1.06)
    # owner default avatar (Becky/Rebecca relay set 2026-12-25: natural arms/body)
    avp=os.path.join(B,"gh","avatar-default.webp")
    if os.path.exists(avp):
        av=Image.open(avp).convert("RGB"); av=av.crop((int(av.width*0.18),0,int(av.width*0.92),int(av.height*0.72)))
        av=av.resize((430,int(430*av.height/av.width)))
        mask=Image.new("L",av.size,0); md=ImageDraw.Draw(mask); md.rounded_rectangle([0,0,av.width,av.height],36,fill=255)
        im.paste(av,(620,600),mask)
        d=ImageDraw.Draw(im,'RGBA'); d.rounded_rectangle([620,600,1050,600+av.height],36,outline=acc,width=6)
    d.rounded_rectangle([90,1120,990,1490],44,fill=(8,12,38,242),outline=acc,width=7)
    d.text((140,1155),"CLOSED FOR BUSINESS",font=font(42),fill=(255,255,255))
    d.text((140,1205),"SCORECARD",font=font(72),fill=acc)
    rows=[("OFFER",38,(255,90,90)),("FOLLOW-UP",52,(255,170,60)),("REPEAT BUYERS",29,(255,90,90))]
    if ad["mode"]=="fix": rows=[("YOUR SCORE",82,(40,220,140)),("FIX LIST, IN ORDER",74,(40,220,140)),("WHAT TO FIX FIRST",66,(40,220,140))]
    if ad["mode"]=="free": rows=[("FREE SCORE",88,(40,255,170)),("RANKED FIX LIST",76,(40,255,170)),("NO FLUFF",70,(255,210,60))]
    prog=[0.35,0.55,0.8,1.0][idx]
    for i,(t,v,c) in enumerate(rows):
        yy=1300+i*62; d.text((140,yy),t,font=font(32),fill=(235,240,255))
        d.rounded_rectangle([560,yy+4,940,yy+32],14,fill=(45,50,85))
        d.rounded_rectangle([560,yy+4,560+int(3.8*v*prog),yy+32],14,fill=c)
    d.rounded_rectangle([90,1545,990,1685],70,fill=acc)
    d.text((W//2,1572),"TAP THE LINK — IT'S FREE",font=font(56),fill=(8,10,30),anchor="ma")
    d.text((W//2,1715),"CLOSED FOR BUSINESS  •  SCORECARD",font=font(38),fill=(255,255,255),anchor="ma")
    p=os.path.join(B,f"{ad['name']}-scene{idx}.jpg"); im.convert("RGB").resize((720,1280)).save(p,quality=90); return p
def at(s): return f"{int(s//3600)}:{int(s//60)%60:02d}:{s%60:05.2f}"
results=[]
for ad in ADS:
    vd=dur(ad["voice"]); total=vd+0.9; imgs=[scene(ad,i) for i in range(4)]
    words=ad["script"].split(); weights=[len(w)+2+(7 if w[-1] in ".?!" else 0) for w in words]; tot=sum(weights)
    ass=os.path.join(B,ad["name"]+".ass")
    with open(ass,"w") as f:
        f.write("[Script Info]\nScriptType: v4.00+\nPlayResX: 720\nPlayResY: 1280\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\nStyle: Cap,DejaVu Sans,72,&H00FFFFFF,&H0000FFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,5,4,8,40,40,430,1\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
        done=0
        for w,wgt in zip(words,weights):
            st=0.25+vd*done/tot; en=0.25+vd*(done+wgt)/tot; done+=wgt
            f.write(f"Dialogue: 0,{at(st)},{at(en)},Cap,,0,0,0,,{{\\fad(40,40)}}{w}\n")
    fr=[0,0.22,0.52,0.82,1.0]; segs=[]
    for i,p in enumerate(imgs):
        seg=total*(fr[i+1]-fr[i]); sp=os.path.join(B,f"{ad['name']}-seg{i}.mp4"); segs.append(sp)
        pan=f"x='iw/2-(iw/zoom/2)+(on-{int(seg*15)})*0.35'" if i%2 else f"x='iw/2-(iw/zoom/2)-(on-{int(seg*15)})*0.35'"
        subprocess.run(["ffmpeg","-y","-v","error","-i",p,"-vf",f"scale=864:1536,zoompan=z='1+0.10*on/{int(seg*24)}':{pan}:y='ih/2-(ih/zoom/2)':d={int(seg*24)}:s=720x1280:fps=24,setsar=1","-c:v","libx264","-preset","ultrafast","-crf","32","-maxrate","1600k","-bufsize","3200k","-threads","2","-pix_fmt","yuv420p",sp],check=True)
    lst=os.path.join(B,ad["name"]+"-list.txt"); open(lst,"w").write("".join(f"file '{s}'\n" for s in segs))
    raw=os.path.join(B,ad["name"]+"-raw.mp4")
    subprocess.run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",lst,"-i",ad["voice"],"-filter_complex",f"[0:v]ass={ass}[vout];[1:a]adelay=250|250,apad,aresample=48000[aout]","-map","[vout]","-map","[aout]","-t",str(total),"-c:v","libx264","-preset","ultrafast","-crf","32","-maxrate","1600k","-bufsize","3200k","-threads","2","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k",raw],check=True)
    meas=subprocess.run(["ffmpeg","-i",raw,"-af","loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json","-f","null","-"],capture_output=True,text=True).stderr
    d=json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}',meas).group(0))
    final=os.path.join(B,ad["name"]+"-v3.mp4")
    subprocess.run(["ffmpeg","-y","-v","error","-i",raw,"-c:v","copy","-af",f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true,alimiter=limit=0.7:level=false","-c:a","aac","-b:a","128k","-metadata",f"comment=Clickable product link: {LINK}",final],check=True)
    Image.open(imgs[3]).save(os.path.join(B,ad["name"]+"-thumb.jpg"),quality=93)
    vol=subprocess.run(["ffmpeg","-i",final,"-af","volumedetect","-f","null","-"],capture_output=True,text=True).stderr
    mean=[l for l in vol.splitlines() if "mean_volume" in l][0].split(":")[-1].strip()
    results.append(dict(file=final,duration=round(dur(final),2),voice_seconds=round(vd,2),wpm=round(len(words)/vd*60),mean_volume=mean,link=LINK,thumb=os.path.join(B,ad["name"]+"-thumb.jpg"),script=ad["script"]))
    print(results[-1],flush=True)
json.dump(results,open(os.path.join(B,"manifest-v3.json"),"w"),indent=1)
