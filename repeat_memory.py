"""Conservative, temporary OCR repeat recognition.

Never creates a translation or writes guessed spellings to the persistent cache.
Only reuses a recently seen and already translated original in the same location.
"""
import re
from dataclasses import replace

def exact_text(text):
    # Preserve punctuation and numbers: 1.5 != 1/5, +10 != -10.
    return " ".join(str(text).split()).casefold()

# Only common optical letter confusions. No arbitrary edit distance.
CONFUSIONS=(("i","l"),("rn","m"),("vv","w"),("cl","d"))
PROTECTED=re.compile(r"[\d\[\]{}<>%+/=|]|\b(?:press|hold|tap|naciśnij|przytrzymaj|pulsa|mantén)\b",re.I)
TOKEN=re.compile(r"[^\W\d_]+|[^\w\s]|\d+|_",re.UNICODE)

def optical_repeat(a,b):
    a,b=exact_text(a),exact_text(b)
    if a==b:return bool(a)
    if not a or not b or min(len(a),len(b))<7 or max(len(a),len(b))>420:return False
    # Avoid suppressing changing HUD values, key bindings, placeholders or math.
    if PROTECTED.search(a) or PROTECTED.search(b):return False
    ta,tb=TOKEN.findall(a),TOKEN.findall(b)
    if len(ta)!=len(tb):return False
    diffs=[(x,y) for x,y in zip(ta,tb) if x!=y]
    if len(diffs)!=1:return False
    x,y=diffs[0]
    if min(len(x),len(y))<4 or not x.isalpha() or not y.isalpha():return False
    for p,q in CONFUSIONS:
        for left,right in ((p,q),(q,p)):
            start=0
            while True:
                pos=x.find(left,start)
                if pos<0:break
                if x[:pos]+right+x[pos+len(left):]==y:return True
                start=pos+1
    return False

class RecentSubtitleMemory:
    def __init__(self,known,window=2.0):
        self.known=known
        self.window=window
        self.anchor=""
        self.seen=0.0
        self.reused=0
    def resolve(self,text,now):
        self.reused=0
        if not exact_text(text):
            self.anchor=""
            return text
        if self.anchor and exact_text(text)==exact_text(self.anchor):
            self.seen=now
            return self.anchor
        if (self.anchor and now-self.seen<=self.window and optical_repeat(self.anchor,text)
                and self.known(self.anchor) and not self.known(text)):
            self.reused=1
            # Do NOT refresh the expiry when the original was not actually read.
            return self.anchor
        self.anchor=text
        self.seen=now
        return text

def _near(a,b):
    tolerance=max(8,min(24,max(a.h,b.h)))
    if abs(a.x-b.x)>tolerance or abs(a.y-b.y)>tolerance:return False
    if max(a.w,b.w)>1.4*max(1,min(a.w,b.w)) or max(a.h,b.h)>1.4*max(1,min(a.h,b.h)):return False
    overlap=max(0,min(a.x+a.w,b.x+b.w)-max(a.x,b.x))*max(0,min(a.y+a.h,b.y+b.h)-max(a.y,b.y))
    return overlap>=.55*min(a.w*a.h,b.w*b.h)

class RecentLabelMemory:
    def __init__(self,known,window=2.0):
        self.known=known
        self.window=window
        self.anchors=[]
        self.reused=0
    @staticmethod
    def cell(box):
        return box.x//64,box.y//64
    def resolve(self,boxes,now):
        # Only the previous observation at that position, not all history.
        # Nearby-cell indexing avoids a full search of the translation database.
        grid={}
        for i,(box,seen) in enumerate(self.anchors):
            grid.setdefault(self.cell(box),[]).append((i,box,seen))
        used=set();new=[];out=[];self.reused=0;memo={}
        def known(text):
            if text not in memo:memo[text]=bool(self.known(text))
            return memo[text]
        for box in boxes:
            cx,cy=self.cell(box)
            nearby=[(i,b,seen) for dx in (-1,0,1) for dy in (-1,0,1)
                    for i,b,seen in grid.get((cx+dx,cy+dy),())
                    if i not in used and _near(b,box)]
            exact=[p for p in nearby if exact_text(p[1].text)==exact_text(box.text)]
            selected=None
            if exact:
                selected=min(exact,key=lambda p:abs(p[1].x-box.x)+abs(p[1].y-box.y))
                seen=now
            else:
                possible=[p for p in nearby if now-p[2]<=self.window and optical_repeat(p[1].text,box.text)]
                if len(possible)==1 and known(possible[0][1].text) and not known(box.text):
                    selected=possible[0]
                    seen=selected[2]
                    self.reused+=1
            if selected:
                used.add(selected[0])
                box=replace(box,text=selected[1].text)
            else:seen=now
            new.append((box,seen));out.append(box)
        self.anchors=new
        return out
