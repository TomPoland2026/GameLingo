"""Spatial overlay for menus. No game injection, hooks, or input interception."""
import tkinter as tk
import tkinter.font as tkfont

TRANSPARENT = "#010203"

def bounds_for(box, all_boxes, width, height):
    """Available space for one translation, limited by neighboring UI labels."""
    x=max(0,box.x-2); y=max(0,box.y-2)
    right=min(width,box.x+max(box.w+5,int(box.w*1.65)+6))
    bottom=min(height,box.y+box.h+4)
    for other in all_boxes:
        if other == box:
            continue
        overlap=min(box.y+box.h,other.y+other.h)-max(box.y,other.y)
        if overlap>min(box.h,other.h)*.35 and other.x>=box.x+box.w-1:
            right=min(right,max(box.x+box.w,other.x-3))
    return x,y,max(1,right-x),max(1,bottom-y)

def shorten(text, measure, limit):
    if measure(text)<=limit:
        return text
    if measure("…")>limit:
        return ""
    low, high=0,len(text)
    while low<high:
        mid=(low+high+1)//2
        if measure(text[:mid]+"…")<=limit:
            low=mid
        else:
            high=mid-1
    return text[:low].rstrip()+"…"

def wrap_words(text,measure,limit):
    """Wrap without losing content; hard-wrap exceptionally wide words."""
    if limit<=0:return []
    lines=[];line=""
    for word in text.split():
        trial=f"{line} {word}" if line else word
        if measure(trial)<=limit:
            line=trial;continue
        if line:lines.append(line);line=""
        if measure(word)<=limit:
            line=word;continue
        piece=""
        for char in word:
            if piece and measure(piece+char)>limit:
                lines.append(piece);piece=char
            else:piece+=char
        line=piece
    if line:lines.append(line)
    return lines

def room_for_full_text(box,all_boxes,width,height):
    x,y,w,h=bounds_for(box,all_boxes,width,height)
    right=min(width,max(x+w,box.x+max(box.w+5,int(box.w*2.3)+10)))
    for other in all_boxes:
        if other==box:continue
        overlap=min(box.y+box.h,other.y+other.h)-max(box.y,other.y)
        if overlap>min(box.h,other.h)*.35 and other.x>=box.x+box.w-1:
            right=min(right,max(box.x+box.w,other.x-3))
    bottom=min(height,max(y+h,box.y+max(box.h*4,45)))
    for other in all_boxes:
        if other==box:continue
        if other.y>=box.y+box.h-1 and other.x+other.w>x and other.x<right:
            bottom=min(bottom,max(box.y+box.h,other.y-2))
    return x,y,max(1,right-x),max(h,bottom-y)

class MenuOverlay:
    def __init__(self, root, region, native_setup, place):
        self.region=region; self.native_setup=native_setup; self.place=place
        self.window=tk.Toplevel(root)
        self.window.withdraw()
        self.window.overrideredirect(True)
        self.window.configure(bg=TRANSPARENT)
        self.window.attributes("-topmost",True)
        self.window.attributes("-transparentcolor",TRANSPARENT)
        self.canvas=tk.Canvas(self.window,bg=TRANSPARENT,highlightthickness=0,bd=0)
        self.canvas.pack(fill="both",expand=True)
        self.fonts={}
        self.labels=[]
        # Apply styles before the first map; verify capture exclusion after map.
        self.place(self.window,*region)
        self.native_setup(self.window)
        self.window.deiconify()
        self.place(self.window,*region)
        if not self.native_setup(self.window):
            self.window.destroy()
            raise RuntimeError("Nakładka interfejsu wymaga Windows 10 2004 lub nowszego i obsługi wykluczenia z przechwytywania. Pozostawiono podgląd tekstowy.")
    def _layout(self,b,text,all_boxes,scale):
        width,height=self.region[2:]
        x,y,w,h=room_for_full_text(b,all_boxes,width,height)
        size=max(8,min(42,round(b.h*.87*scale)))
        limit=max(1,w-6)
        while size>=8:
            font=self.fonts.get(size)
            if font is None:
                font=tkfont.Font(root=self.window,family="Segoe UI",size=-size,weight="bold")
                self.fonts[size]=font
            lines=wrap_words(text,font.measure,limit)
            lineheight=font.metrics("linespace")
            if lines and len(lines)*lineheight<=h:
                shown="\n".join(lines)
                actual_width=min(w,max(b.w+3,max(font.measure(line) for line in lines)+6))
                actual_height=min(h,max(b.h+4,len(lines)*lineheight+4))
                return (x,y,actual_width,actual_height,shown,size)
            if size==8:break
            size-=1
        # The available screen area can be too small (dense HUD). Preserve
        # maximum visible text in-place, with full result available in panel.
        if not lines:return None
        fit=max(1,h//max(1,lineheight))
        visible=lines[:fit]
        if len(visible)<len(lines):
            visible[-1]=shorten(" ".join(lines[fit-1:]),font.measure,limit)
            if visible[-1] and not visible[-1].endswith("…") and len(visible)<len(lines):
                visible[-1]=shorten(visible[-1]+"…",font.measure,limit)
        shown="\n".join(visible)
        if not shown:return None
        actual_width=min(w,max(b.w+3,max(font.measure(line) for line in visible)+6))
        actual_height=min(h,max(b.h+4,len(visible)*lineheight+4))
        return (x,y,actual_width,actual_height,shown,size)
    @staticmethod
    def _match(b,text,previous):
        # Reuse a canvas slot for both tiny OCR jitter and changing HUD values.
        # Duplicate labels in different menu columns must remain distinct.
        matches=[]
        for i,slot in enumerate(previous):
            old,oldtext,_,_,_=slot
            distance=abs(old.x-b.x)+abs(old.y-b.y)
            overlap=max(0,min(old.x+old.w,b.x+b.w)-max(old.x,b.x))*max(0,min(old.y+old.h,b.y+b.h)-max(old.y,b.y))
            if distance<=max(12,b.h*.9) and (oldtext==text or overlap>=.35*min(old.w*old.h,b.w*b.h)):
                matches.append((0 if oldtext==text else 1,distance,i))
        return min(matches)[2] if matches else None
    def draw(self, items, all_boxes, scale=1.0):
        """Keep stable canvas items alive. Never clear and repaint the screen."""
        previous=list(self.labels)
        current=[]
        for b,text in items:
            layout=self._layout(b,text,all_boxes,scale)
            if layout is None:
                continue
            x,y,w,h,shown,size=layout
            font=self.fonts[size]
            index=self._match(b,text,previous)
            if index is None:
                rectangle=self.canvas.create_rectangle(x,y,x+w,y+h,fill="#0b1722",outline="",tags="labels")
                label=self.canvas.create_text(x+3,y+h/2,text=shown,font=font,fill="#ffffff",anchor="w",justify="left",tags="labels")
            else:
                _,_,old_layout,rectangle,label=previous.pop(index)
                if old_layout!=layout:
                    self.canvas.coords(rectangle,x,y,x+w,y+h)
                    self.canvas.coords(label,x+3,y+h/2)
                    if old_layout[4:]!=layout[4:]:
                        self.canvas.itemconfigure(label,text=shown,font=font)
            current.append((b,text,layout,rectangle,label))
        # Remove only labels that actually expired or were replaced.
        for _,_,_,rectangle,label in previous:
            self.canvas.delete(rectangle); self.canvas.delete(label)
        self.labels=current
    def clear(self):
        for _,_,_,rectangle,label in self.labels:
            self.canvas.delete(rectangle); self.canvas.delete(label)
        self.labels=[]
    def close(self):
        if self.window.winfo_exists():
            self.window.destroy()
