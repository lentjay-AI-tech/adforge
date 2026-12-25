import os, subprocess, math, json
from PIL import Image, ImageDraw, ImageFont, ImageFilter
B=os.path.dirname(os.path.abspath(__file__)); W,H=1080,1920
FB="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FR="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(s,b=True): return ImageFont.truetype(FB if b else FR,s)
def wrap(d,t,f,mw):
    words,lines,cur=t.split(),[],""
    for w in words:
        x=(cur+" "+w).strip()
        if d.textlength(x,font=f)<=mw: cur=x
        else: lines.append(cur);cur=w
    if cur:lines.append(cur)
    return lines
def bg(hue):
    src=Image.open(os.path.join(B,"bg-gta.jpg")).convert("RGB")
    sc=max(W/src.width,H/src.height); src=src.resize((int(src.width*sc),int(src.height*sc)))
    x=(src.width-W)//2; im=src.crop((x,0,x+W,H)).filter(ImageFilter.GaussianBlur(2))
    ov=Image.new("RGBA",(W,H),(8,6,36,120)); im=Image.alpha_composite(im.convert("RGBA"),ov).convert("RGB")
    d=ImageDraw.Draw(im,'RGBA')
    return im.convert('RGBA')
def card(d,mode,accent):
    d.rounded_rectangle([110,1010,970,1460],42,fill=(10,14,42,238),outline=accent,width=6)
    d.text((150,1045),"CLOSED FOR BUSINESS",font=font(44),fill=(255,255,255)); d.text((150,1105),"SCORECARD",font=font(64),fill=accent)
    if mode=="leak":
        rows=[("OFFER",38,(255,90,90)),("FOLLOW-UP",52,(255,170,60)),("REPEAT BUYERS",29,(255,90,90))]
        for i,(t,v,c) in enumerate(rows):
            y=1210+i*78; d.text((150,y),t,font=font(34),fill=(230,235,255)); d.rounded_rectangle([470,y+4,920,y+34],15,fill=(45,50,85)); d.rounded_rectangle([470,y+4,470+int(4.5*v),y+34],15,fill=c)
    elif mode=="fix":
        for i,t in enumerate(["YOUR SCORE","FIX LIST, IN ORDER","WHAT TO FIX FIRST"]):
            y=1205+i*80; d.ellipse([150,y,205,y+55],fill=(40,220,140)); d.text((163,y+2),"✓",font=font(42),fill=(5,40,25)); d.text((235,y+4),t,font=font(40),fill=(255,255,255))
    else:
        d.text((150,1210),"FREE",font=font(120),fill=(40,255,170)); d.text((560,1245),"SCORE +\nFIX LIST",font=font(52),fill=(255,255,255))
def scene(path,hue,hook,accent,mode):
    im=bg(hue); d=ImageDraw.Draw(im,'RGBA')
    y=120
    for line,col in hook:
        f=font(118)
        while d.textlength(line,font=f)>960 and f.size>60: f=font(f.size-6)
        for dx,dy in [(5,5),(-3,3)]: d.text((W//2+dx,y+dy),line,font=f,fill=(0,0,0,180),anchor="ma")
        d.text((W//2,y),line,font=f,fill=col,anchor="ma"); y+=int(f.size*1.08)
    card(d,mode,accent)
    d.rounded_rectangle([90,1600,990,1735],68,fill=accent)
    d.text((W//2,1632),"TAP THE LINK — IT'S FREE",font=font(56),fill=(8,10,30),anchor="ma")
    d.text((W//2,1785),"CLOSED FOR BUSINESS",font=font(42),fill=(255,255,255),anchor="ma")
    im.convert("RGB").save(path,quality=92)
ADS=[
 dict(name="ad1-stop-scrolling",hue=0,accent=(255,210,60),voice="ad1-voice.mp3",
  script="Stop scrolling. If sales are flat and you're guessing why, that guess is costing you every single week. Is it your offer? Your follow-up? Or the customers who never come back? The free Closed for Business Scorecard scores the leaks and hands you a fix list, in order. No fluff. Just your score, and what to fix first. Tap the link. It's free.",
  beats=[([("STOP",(255,255,255)),("SCROLLING",(255,210,60))],"leak"),([("SALES FLAT?",(255,255,255)),("GUESSING WHY?",(255,120,120))],"leak"),([("SCORE THE",(255,255,255)),("LEAKS",(40,255,170))],"fix"),([("FIX FIRST.",(255,255,255)),("FREE.",(40,255,170))],"free")]),
 dict(name="ad2-skeptical",hue=1,accent=(60,225,255),voice="ad2-voice.mp3",
  script="I was skeptical too. Another scorecard? Really? But this one didn't give me generic advice. It showed me exactly where my business was leaking, and what to fix first. That's the Closed for Business Scorecard, and it's free. Tap the link and get your score.",
  beats=[([("I WAS",(255,255,255)),("SKEPTICAL TOO",(60,225,255))],"leak"),([("NO GENERIC",(255,255,255)),("ADVICE",(255,210,60))],"leak"),([("SEE THE LEAK.",(255,255,255)),("FIX IT FIRST.",(40,255,170))],"fix"),([("GET YOUR",(255,255,255)),("FREE SCORE",(40,255,170))],"free")]),
 dict(name="ad3-three-signs",hue=2,accent=(255,150,70),voice="ad3-voice.mp3",
  script="Three signs guessing is about to get expensive. One, sales are flat but you can't say why. Two, you're busy all day and still not growing. Three, every fix you try is just another guess. The free Closed for Business Scorecard turns that guessing into a clear score and a fix list, ranked by what matters most. Stop guessing. Tap the link. It's free.",
  beats=[([("3 SIGNS",(255,210,60)),("GUESSING COSTS",(255,255,255))],"leak"),([("FLAT. BUSY.",(255,255,255)),("NOT GROWING.",(255,120,120))],"leak"),([("CLEAR SCORE.",(255,255,255)),("RANKED FIX LIST.",(40,255,170))],"fix"),([("STOP GUESSING.",(255,255,255)),("IT'S FREE.",(40,255,170))],"free")]),
]
def dur(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]))
def ass_time(s): return f"{int(s//3600)}:{int(s//60)%60:02d}:{s%60:05.2f}"
results=[]
for ad in ADS:
    vd=dur(os.path.join(B,ad["voice"])); total=vd+0.9
    imgs=[]
    for i,(hook,mode) in enumerate(ad["beats"]):
        p=os.path.join(B,f"{ad['name']}-scene{i}.jpg"); scene(p,ad["hue"],hook,ad["accent"],mode); imgs.append(p)
    # captions: chunks of 4 words timed by word share
    import re as _re
    sents=_re.split(r'(?<=[.?!]) ',ad["script"]); chunks=[]; weights=[]
    for sent in sents:
        ws=sent.split(); n=max(1,round(len(ws)/3)); per=len(ws)/n
        for i in range(n):
            ch=" ".join(ws[round(i*per):round((i+1)*per)]); chunks.append(ch); weights.append(len(ch)+(6 if i==n-1 else 0))
    words=ad["script"].split()
    ass=os.path.join(B,ad["name"]+".ass")
    with open(ass,"w") as f:
        f.write("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\nStyle: Cap,DejaVu Sans,60,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,4,3,2,40,40,330,1\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
        done=0; tot=sum(weights)
        for ch,wgt in zip(chunks,weights):
            st=0.25+vd*done/tot; en=0.25+vd*(done+wgt)/tot; done+=wgt
            f.write(f"Dialogue: 0,{ass_time(st)},{ass_time(en)},Cap,,0,0,0,,{ch}\n")
    # score bed: soft chord pad, no SFX
    score=os.path.join(B,ad["name"]+"-score.wav")
    subprocess.run(["ffmpeg","-y","-v","error","-f","lavfi","-i",f"sine=frequency=196:duration={total}","-f","lavfi","-i",f"sine=frequency=294:duration={total}","-f","lavfi","-i",f"sine=frequency=392:duration={total}","-filter_complex","[0][1][2]amix=3,volume=0.05,afade=t=in:st=0:d=1,afade=t=out:st="+str(total-1.2)+":d=1.2[a]","-map","[a]",score],check=True)
    fr=[0,0.22,0.52,0.82,1.0]; segs=[]
    for i,p in enumerate(imgs):
        seg=total*(fr[i+1]-fr[i])
        sp=os.path.join(B,f"{ad['name']}-seg{i}.mp4"); segs.append(sp)
        subprocess.run(["ffmpeg","-y","-v","error","-i",p,"-vf",f"scale=1188:2112,zoompan=z='1+0.06*on/{int(seg*30)}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(seg*30)}:s=1080x1920:fps=30,setsar=1","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",sp],check=True)
    lst=os.path.join(B,ad["name"]+"-list.txt"); open(lst,"w").write("".join(f"file '{s}'\n" for s in segs))
    out=os.path.join(B,ad["name"]+"-raw.mp4")
    cmd=["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",lst,"-i",os.path.join(B,ad["voice"]),"-i",score,"-filter_complex",f"[0:v]ass={ass}[vout];[1:a]adelay=250|250[vo];[2:a][vo]amix=2:duration=first:dropout_transition=0,aresample=48000[aout]","-map","[vout]","-map","[aout]","-t",str(total),"-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",out]
    subprocess.run(cmd,check=True)
    import re as _r
    meas=subprocess.run(["ffmpeg","-i",out,"-af","loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json","-f","null","-"],capture_output=True,text=True).stderr
    m=_r.search(r'\{[^{}]*"input_i"[^{}]*\}',meas); d=json.loads(m.group(0))
    final=os.path.join(B,ad["name"]+"-v2.mp4")
    subprocess.run(["ffmpeg","-y","-v","error","-i",out,"-c:v","copy","-af",f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true,alimiter=limit=0.70:level=false,volume="+str({'ad1-stop-scrolling':2.2,'ad2-skeptical':1.7,'ad3-three-signs':0.6}[ad['name']])+"dB","-c:a","aac","-b:a","192k",final],check=True)
    out=final
    # poster
    subprocess.run(["ffmpeg","-y","-v","error","-ss","1","-i",out,"-frames:v","1",os.path.join(B,ad["name"]+"-poster.jpg")],check=True)
    vol=subprocess.run(["ffmpeg","-i",out,"-af","volumedetect","-f","null","-"],capture_output=True,text=True).stderr
    mean=[l for l in vol.splitlines() if "mean_volume" in l][0].split(":")[-1].strip()
    results.append(dict(file=out,duration=round(dur(out),2),voice_seconds=vd,mean_volume=mean,script=ad["script"]))
    print(results[-1])
json.dump(results,open(os.path.join(B,"manifest.json"),"w"),indent=1)
