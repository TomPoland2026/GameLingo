"""GameLingo 0.9 — Windows screen OCR and subtitle translation demo."""
from __future__ import annotations
import ctypes
import os
import platform
import sys
import subprocess
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from engine import SAMPLES, LANGS, Translator, Settings, TranslationError, capture_loop, capture_menu_loop
from glossary import GLOSSARY
from ai_engine import RECOMMENDED_MODEL, MODELS
from menu_overlay import MenuOverlay

WIN = platform.system() == "Windows"
if WIN:
    try:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            pass

BG="#0e1420"; PANEL="#182333"; INSET="#101b29"; BLUE="#62e6c6"; WHITE="#eaf2fa"; MUTED="#a1b2c7"; BORDER="#304459"; GOLD="#ffd178"
LANG = {"Angielski":"en","Polski":"pl","Hiszpański":"es"}
BACKENDS = {"Pełne offline · MAX + model":"offline","Tylko słownik MAX (offline)":"demo","Google (online, tekst)":"online"}
OCR_PROFILES = {"Dokładny":0,"Dynamiczny 1280":1280,"Dynamiczny 960":960}

def native_hwnd(widget):
    widget.update_idletasks()
    from ctypes import wintypes
    fn = ctypes.windll.user32.GetAncestor
    fn.argtypes = [wintypes.HWND,wintypes.UINT]
    fn.restype = wintypes.HWND
    return fn(widget.winfo_id(),2) or widget.winfo_id()

def place_window(widget,x,y,width,height):
    # Tk interprets negative geometry offsets as right/bottom offsets; on Windows
    # position with the native API so monitors left/above the primary work.
    widget.geometry(f"{width}x{height}+{max(0,x)}+{max(0,y)}" if WIN else f"{width}x{height}{x:+d}{y:+d}")
    widget.update_idletasks()
    if WIN:
        try:
            from ctypes import wintypes
            fn=ctypes.windll.user32.SetWindowPos
            fn.argtypes=[wintypes.HWND,wintypes.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,wintypes.UINT]
            fn(native_hwnd(widget),None,x,y,width,height,0x0004|0x0010)
        except Exception:
            pass

def configure_overlay(widget):
    if not WIN:
        return False
    try:
        from ctypes import wintypes
        u32 = ctypes.windll.user32
        hwnd = native_hwnd(widget)
        get = u32.GetWindowLongW; get.argtypes=[wintypes.HWND,ctypes.c_int]; get.restype=ctypes.c_long
        set_ = u32.SetWindowLongW; set_.argtypes=[wintypes.HWND,ctypes.c_int,ctypes.c_long]
        set_(hwnd,-20,get(hwnd,-20) | 0x20 | 0x80000 | 0x80 | 0x08000000)
        # Exclude our own overlay from capture, Windows 10 2004+.
        u32.SetWindowDisplayAffinity.argtypes=[wintypes.HWND,wintypes.DWORD]
        u32.SetWindowDisplayAffinity.restype=wintypes.BOOL
        ok=u32.SetWindowDisplayAffinity(hwnd,0x11)
        actual=wintypes.DWORD()
        u32.GetWindowDisplayAffinity.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
        u32.GetWindowDisplayAffinity.restype=wintypes.BOOL
        verified=u32.GetWindowDisplayAffinity(hwnd,ctypes.byref(actual))
        return bool(ok and verified and actual.value==0x11 and sys.getwindowsversion().build>=19041 and (get(hwnd,-20) & (0x20|0x80000|0x08000000)) == (0x20|0x80000|0x08000000))
    except Exception:
        return False

class Hotkey(threading.Thread):
    def __init__(self, events):
        super().__init__(daemon=True)
        self.events = events
        self.tid = None
    def run(self):
        if not WIN:
            return
        from ctypes import wintypes
        u32 = ctypes.windll.user32
        self.tid = ctypes.windll.kernel32.GetCurrentThreadId()
        # Ctrl+Alt+G, no auto-repeat.
        ok = u32.RegisterHotKey(None,17,0x0001|0x0002|0x4000,ord("G"))
        if not ok:
            self.events.put(("hotkey_status", "Skrót zajęty — użyj przycisków."))
            return
        msg = wintypes.MSG()
        try:
            while u32.GetMessageW(ctypes.byref(msg),None,0,0) > 0:
                if msg.message == 0x0312:
                    self.events.put(("toggle",None))
        finally:
            u32.UnregisterHotKey(None,17)
    def close(self):
        if WIN and self.tid:
            ctypes.windll.user32.PostThreadMessageW(self.tid,0x0012,0,0)

class Voice(threading.Thread):
    def __init__(self, events):
        super().__init__(daemon=True)
        self.tasks=queue.Queue(maxsize=1)
        self.events=events
        self.closed=threading.Event()
    def say(self, text, target, volume):
        try:
            self.tasks.get_nowait()
        except queue.Empty:
            pass
        try:
            self.tasks.put_nowait((text,target,volume))
        except queue.Full:
            pass
    def stop_pending(self):
        try:
            self.tasks.get_nowait()
        except queue.Empty:
            pass
    def run(self):
        voice = None
        while not self.closed.is_set():
            try:
                text,target,volume = self.tasks.get(timeout=.25)
            except queue.Empty:
                continue
            try:
                if voice is None:
                    import pyttsx3
                    voice=pyttsx3.init()
                voice.setProperty("volume",volume/100)
                voice.setProperty("rate",185)
                # Select matching installed voice where possible; if unavailable use default.
                voices=voice.getProperty("voices")
                desired = {"pl":("polish","pl-pl","polski","paulina","adam"),"en":("english","en-us","en-gb","david","zira"),"es":("spanish","es-es","helena","sabina")}
                for v in voices:
                    meta=(str(v.name)+" "+str(v.id)+" "+str(v.languages)).lower()
                    if any(s in meta for s in desired.get(target,())):
                        voice.setProperty("voice",v.id)
                        break
                voice.say(text)
                voice.runAndWait()
            except Exception:
                self.events.put(("voice_error", "Lektor niedostępny. Sprawdź instalację pyttsx3 i głosy Windows."))
                voice=None

class App:
    def __init__(self, root):
        self.root=root
        root.title("GameLingo · 0.9 TRANSLATE AI — Interfejs gry")
        root.geometry("1060x870")
        root.minsize(820,680)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW",self.close)
        self.events=queue.Queue()
        self.translator=Translator()
        self.running=False; self.mode=None; self.token=0
        self.stop_event=None; self.selector=None; self.demo_window=None
        self.region=None; self.monitor=None; self.demo_counter=0
        self.menu_overlay=None; self.menu_items=(); self.menu_boxes=(); self.menu_signature=None
        self.capture_mode=tk.StringVar(value="Interfejs gry (w miejscu)")
        self.ocr_profile=tk.StringVar(value="Dokładny")
        self.last_result=""; self.last_spoken=""; self.overlay=None
        self.full_window=None; self.full_text=None;self.model_check_running=False
        self.status=tk.StringVar(value="Gotowy")
        self.region_text=tk.StringVar(value="Nie wybrano obszaru gry")
        self.source=tk.StringVar(value="Angielski")
        self.target=tk.StringVar(value="Polski")
        self.backend=tk.StringVar(value="Pełne offline · MAX + model")
        self.gpu=tk.BooleanVar(value=False)
        self.disk_cache=tk.BooleanVar(value=True)
        self.suppress_repeats=tk.BooleanVar(value=True)
        self.ai_enabled=tk.BooleanVar(value=False)
        self.ai_model=tk.StringVar(value=RECOMMENDED_MODEL)
        self.interval=tk.StringVar(value="0.10")
        self.stable=tk.BooleanVar(value=True)
        self.incremental=tk.BooleanVar(value=True)
        self.upscale=tk.BooleanVar(value=False)
        self.overlay_on=tk.BooleanVar(value=True)
        self.original_on=tk.BooleanVar(value=False)
        self.tts=tk.BooleanVar(value=False)
        self.volume=tk.IntVar(value=75)
        self.overlay_size=tk.IntVar(value=22)
        self.demo_pos=tk.IntVar(value=0)
        self.hotkey_hint=tk.StringVar(value="Ctrl + Alt + G   •   Start / stop" if WIN else "Start / stop z panelu")
        self._styles()
        self._ui()
        self.voice=Voice(self.events); self.voice.start()
        self.hotkey=Hotkey(self.events); self.hotkey.start()
        root.after(35,self.poll)
    def _styles(self):
        s=ttk.Style(self.root)
        s.theme_use("clam")
        s.configure(".",background=BG,foreground=WHITE,font=("Segoe UI",10),fieldbackground=INSET)
        s.configure("TCombobox",fieldbackground=INSET,background=PANEL,foreground=WHITE,arrowcolor=BLUE,padding=6,bordercolor=BORDER)
        s.map("TCombobox",fieldbackground=[("readonly",INSET)],foreground=[("readonly",WHITE)],selectbackground=[("readonly",INSET)],selectforeground=[("readonly",WHITE)])
        s.configure("TCheckbutton",background=PANEL,foreground=WHITE,focuscolor=PANEL)
        s.map("TCheckbutton",background=[("active",PANEL)],foreground=[("active",BLUE)])
        s.configure("Horizontal.TScale",background=PANEL,troughcolor=INSET)
        s.configure("Vertical.TScrollbar",background=PANEL,troughcolor=INSET,arrowcolor=MUTED)
        self.root.option_add("*TCombobox*Listbox.background",INSET)
        self.root.option_add("*TCombobox*Listbox.foreground",WHITE)
        self.root.option_add("*TCombobox*Listbox.selectBackground",BORDER)
    def label(self,parent,text="",size=10,fg=WHITE,bg=PANEL,bold=False,**kw):
        return tk.Label(parent,text=text,fg=fg,bg=bg,font=("Segoe UI",size,"bold" if bold else "normal"),anchor="w",**kw)
    def btn(self,parent,text,command,primary=False):
        return tk.Button(parent,text=text,command=command,bg=BLUE if primary else INSET,fg=BG if primary else WHITE,activebackground="#a0f4e3" if primary else BORDER,activeforeground=BG if primary else WHITE,font=("Segoe UI",10,"bold"),relief="flat",bd=0,padx=12,pady=9,cursor="hand2")
    def section(self,parent,title):
        f=tk.Frame(parent,bg=PANEL,highlightthickness=1,highlightbackground=BORDER)
        self.label(f,title,12,BLUE,bold=True).pack(anchor="w",padx=16,pady=(13,9))
        return f
    def combo(self,p,v,options):
        c=ttk.Combobox(p,textvariable=v,values=options,state="readonly")
        c.pack(fill="x",pady=(4,10))
        return c
    def _ui(self):
        header=tk.Frame(self.root,bg=BG); header.pack(fill="x",padx=24,pady=(20,15))
        self.label(header,"GameLingo",25,WHITE,BG,True).pack(side="left")
        self.label(header,"   /   SCREEN TRANSLATOR",11,BLUE,BG,True).pack(side="left",pady=(7,0))
        self.label(header,"WERSJA 0.9 TRANSLATE AI  •  WINDOWS",9,MUTED,BG).pack(side="right",pady=(6,0))
        controls=tk.Frame(self.root,bg=PANEL,highlightbackground=BORDER,highlightthickness=1); controls.pack(fill="x",padx=24,pady=(0,12))
        row=tk.Frame(controls,bg=PANEL); row.pack(fill="x",padx=14,pady=12)
        self.start_button=self.btn(row,"▶  Uruchom OCR",self.toggle,True); self.start_button.pack(side="left",padx=(0,8))
        self.btn(row,"Zaznacz obszar",self.choose_region).pack(side="left",padx=(0,8))
        self.btn(row,"Cały monitor",lambda:self.choose_region(full=True)).pack(side="left",padx=(0,8))
        self.demo_button=self.btn(row,"Odtwórz demo",self.start_demo); self.demo_button.pack(side="left")
        self.label(row,fg=BLUE,bold=True,textvariable=self.status,wraplength=250,justify="right").pack(side="right",padx=(8,0))
        mode_row=tk.Frame(controls,bg=PANEL); mode_row.pack(fill="x",padx=14,pady=(0,10))
        self.label(mode_row,"Tryb:",10,BLUE,bold=True).pack(side="left",padx=(0,8))
        ttk.Combobox(mode_row,textvariable=self.capture_mode,values=["Interfejs gry (w miejscu)","Dialogi i napisy"],state="readonly",width=28).pack(side="left",padx=(0,12))
        self.label(mode_row,"OCR:",10,BLUE,bold=True).pack(side="left",padx=(0,5))
        profile=ttk.Combobox(mode_row,textvariable=self.ocr_profile,values=list(OCR_PROFILES),state="readonly",width=18)
        profile.pack(side="left",padx=(0,8))
        profile.bind("<<ComboboxSelected>>",self.profile_changed)
        self.label(mode_row,fg=MUTED,textvariable=self.region_text,wraplength=230).pack(side="left",fill="x",expand=True)
        body=tk.Frame(self.root,bg=BG); body.pack(fill="both",expand=True,padx=24)
        body.columnconfigure(0,weight=0,minsize=295); body.columnconfigure(1,weight=1); body.rowconfigure(0,weight=1)
        left=tk.Frame(body,bg=BG); left.grid(row=0,column=0,sticky="nsew",padx=(0,12))
        right=tk.Frame(body,bg=BG); right.grid(row=0,column=1,sticky="nsew")
        settings=self.section(left,"Tłumaczenie"); settings.pack(fill="x",pady=(0,10))
        p=tk.Frame(settings,bg=PANEL); p.pack(fill="x",padx=16,pady=(0,12))
        self.label(p,"Język gry",9,MUTED).pack(anchor="w"); self.combo(p,self.source,list(LANG))
        self.label(p,"Język tłumaczenia",9,MUTED).pack(anchor="w"); self.combo(p,self.target,list(LANG))
        self.label(p,"Silnik",9,MUTED).pack(anchor="w"); self.combo(p,self.backend,list(BACKENDS))
        self.label(p,"Odstęp OCR (sekundy)",9,MUTED).pack(anchor="w"); self.combo(p,self.interval,["0.02","0.03","0.05","0.10","0.15","0.20","0.30","0.45","0.65","1.00","1.50","2.00"])
        ttk.Checkbutton(p,text="Stabilizacja nowych etykiet",variable=self.stable).pack(anchor="w",pady=(0,4))
        ttk.Checkbutton(p,text="Turbo: skanuj zmienione fragmenty",variable=self.incremental).pack(anchor="w",pady=(0,4))
        ttk.Checkbutton(p,text="Powiększ małe napisy × 1.5",variable=self.upscale).pack(anchor="w")
        overlay=self.section(left,"Nakładka i głos"); overlay.pack(fill="x",pady=(0,10))
        p=tk.Frame(overlay,bg=PANEL); p.pack(fill="x",padx=16,pady=(0,12))
        ttk.Checkbutton(p,text="Pokaż nakładkę",variable=self.overlay_on,command=self.refresh_overlay).pack(anchor="w",pady=2)
        ttk.Checkbutton(p,text="Pokaż także oryginał",variable=self.original_on,command=self.refresh_overlay).pack(anchor="w",pady=2)
        ttk.Checkbutton(p,text="Lektor (głos systemowy)",variable=self.tts,command=lambda: None if self.tts.get() else self.voice.stop_pending()).pack(anchor="w",pady=2)
        self.label(p,"Wielkość napisów",9,MUTED).pack(anchor="w",pady=(8,0))
        tk.Scale(p,from_=14,to=34,variable=self.overlay_size,orient="horizontal",bg=PANEL,fg=WHITE,highlightthickness=0,troughcolor=INSET,activebackground=BLUE,resolution=1,command=lambda _:self.refresh_overlay()).pack(fill="x")
        self.label(p,"Głośność lektora",9,MUTED).pack(anchor="w")
        tk.Scale(p,from_=0,to=100,variable=self.volume,orient="horizontal",bg=PANEL,fg=WHITE,highlightthickness=0,troughcolor=INSET,activebackground=BLUE,resolution=5).pack(fill="x")
        preview=self.section(right,"Ostatni odczyt"); preview.pack(fill="x",pady=(0,10))
        self.label(preview,"ORYGINAŁ",9,MUTED,bold=True).pack(anchor="w",padx=16)
        self.original=tk.Label(preview,text="Wybierz obszar gry lub uruchom demo.",bg=INSET,fg=MUTED,font=("Segoe UI",13),anchor="nw",justify="left",padx=12,pady=12,wraplength=460)
        self.original.pack(fill="x",padx=16,pady=(5,12))
        self.label(preview,"TŁUMACZENIE",9,BLUE,bold=True).pack(anchor="w",padx=16)
        self.output=tk.Label(preview,text="—",bg=INSET,fg=WHITE,font=("Segoe UI",19,"bold"),anchor="nw",justify="left",padx=12,pady=13,wraplength=460)
        self.output.pack(fill="x",padx=16,pady=(5,12))
        preview.bind("<Configure>",lambda e:(self.original.configure(wraplength=max(200,e.width-58)),self.output.configure(wraplength=max(200,e.width-58))))
        prow=tk.Frame(preview,bg=PANEL); prow.pack(fill="x",padx=16,pady=(0,12))
        self.btn(prow,"Kopiuj",self.copy).pack(side="left",padx=(0,8))
        self.btn(prow,"Cały tekst",self.show_full_text).pack(side="left")
        self.btn(prow,"Okno testowe OCR",self.test_window).pack(side="right")
        manual=self.section(right,"Sprawdź własny tekst"); manual.pack(fill="x",pady=(0,10))
        self.manual=tk.Entry(manual,font=("Segoe UI",11),bg=INSET,fg=WHITE,insertbackground=WHITE,relief="flat")
        self.manual.insert(0,SAMPLES[0][0]); self.manual.pack(fill="x",padx=16,ipady=8,pady=(0,9))
        manual_row=tk.Frame(manual,bg=PANEL);manual_row.pack(fill="x",padx=16,pady=(0,8))
        self.btn(manual_row,"Przetłumacz",self.manual_translate).pack(side="left")
        self.btn(manual_row,"Sprawdź model offline",self.check_model).pack(side="right")
        opts=tk.Frame(manual,bg=PANEL);opts.pack(fill="x",padx=16,pady=(0,6))
        ttk.Checkbutton(opts,text="CUDA (jeśli dostępna)",variable=self.gpu).pack(side="left",padx=(0,10))
        ttk.Checkbutton(opts,text="Zapisuj tłumaczenia lokalnie",variable=self.disk_cache).pack(side="left")
        repeats=tk.Frame(manual,bg=PANEL);repeats.pack(fill="x",padx=16,pady=(0,4))
        ttk.Checkbutton(repeats,text="Rozpoznawaj powtórzenia OCR",variable=self.suppress_repeats).pack(side="left")
        airow=tk.Frame(manual,bg=PANEL);airow.pack(fill="x",padx=16,pady=(0,12))
        ttk.Checkbutton(airow,text="Korekta lokalna AI",variable=self.ai_enabled).pack(side="left")
        ttk.Combobox(airow,textvariable=self.ai_model,values=("translategemma:4b","translategemma:12b","qwen3:0.6b","qwen3:1.7b"),state="readonly",width=19).pack(side="right")
        logbox=self.section(right,"Historia sesji"); logbox.pack(fill="both",expand=True,pady=(0,10))
        frame=tk.Frame(logbox,bg=PANEL); frame.pack(fill="both",expand=True,padx=16,pady=(0,13))
        self.history=tk.Text(frame,height=5,bg=INSET,fg=MUTED,insertbackground=WHITE,font=("Segoe UI",10),wrap="word",relief="flat",padx=10,pady=8,state="disabled")
        scrollbar=ttk.Scrollbar(frame,orient="vertical",command=self.history.yview)
        self.history.configure(yscrollcommand=scrollbar.set); scrollbar.pack(side="right",fill="y"); self.history.pack(side="left",fill="both",expand=True)
        footer=tk.Frame(self.root,bg=BG); footer.pack(fill="x",padx=24,pady=(0,11))
        self.label(footer,fg=MUTED,bg=BG,textvariable=self.hotkey_hint).pack(side="left")
        self.btn(footer,"Baza tłumaczeń",self.open_memory_manager).pack(side="right")
        self.label(footer,"Tryb gry: bez ramek / okno",9,MUTED,BG).pack(side="right",padx=(0,12))
    def open_memory_manager(self):
        if not messagebox.askyesno("Baza tłumaczeń","Otworzyć menedżer pamięci? GameLingo zakończy obecną sesję, aby bezpiecznie wykonać import lub eksport.",parent=self.root):
            return
        try:
            base=Path(__file__).resolve().parent
            subprocess.Popen([sys.executable,str(base/"memory_manager.py")],cwd=str(base))
        except Exception as exc:
            messagebox.showerror("Baza tłumaczeń",str(exc),parent=self.root)
            return
        self.close()
    def log(self,text):
        self.history.configure(state="normal"); self.history.insert("end",text+"\n"); self.history.see("end")
        if int(self.history.index("end-1c").split(".")[0])>150:
            self.history.delete("1.0","31.0")
        self.history.configure(state="disabled")
    def profile_changed(self,event=None):
        if OCR_PROFILES[self.ocr_profile.get()]:
            self.interval.set("0.02")
            self.stable.set(False)
            self.upscale.set(False)
            self.incremental.set(True)
        else:
            self.interval.set("0.10")
            self.stable.set(True)
        if self.running:self.log("Nowy profil OCR zacznie działać po ponownym uruchomieniu sesji.")
    def config(self):
        return Settings(self.region or (0,0,200,100),LANG[self.source.get()],LANG[self.target.get()],BACKENDS[self.backend.get()],float(self.interval.get()),.36,2 if self.stable.get() else 1,1.5 if self.upscale.get() else 1,self.incremental.get(),.65,"gpu" if self.gpu.get() else "cpu",self.disk_cache.get(),self.ai_enabled.get(),self.ai_model.get(),OCR_PROFILES[self.ocr_profile.get()],self.suppress_repeats.get())
    def confirm_online(self,backend):
        if backend!="online": return True
        return messagebox.askyesno("Tłumaczenie online","Rozpoznany tekst zostanie przesłany do usługi Google Translate. Obraz ekranu pozostaje lokalnie. Tryb online wymaga internetu i może mieć ograniczenia. Kontynuować?",parent=self.root)
    def choose_region(self,full=False):
        if self.selector: return
        self.stop()
        try:
            import mss
            from PIL import Image,ImageTk
            with mss.mss() as sct:
                monitors=list(sct.monitors[1:])
            if not monitors: raise RuntimeError("Brak dostępnych monitorów.")
        except Exception as exc:
            messagebox.showerror("Wybór obszaru",f"Uruchom Zainstaluj.bat, aby zainstalować OCR i przechwytywanie ekranu.\n\n{exc}",parent=self.root)
            return
        if len(monitors)>1:
            win=tk.Toplevel(self.root); win.title("Wybierz monitor"); win.configure(bg=PANEL)
            win.transient(self.root); win.grab_set()
            self.label(win,"Na którym monitorze działa gra?",12,WHITE,bold=True).pack(padx=18,pady=12)
            for i,mon in enumerate(monitors,1):
                self.btn(win,f"Monitor {i} · {mon['width']} × {mon['height']}",lambda m=mon:(win.destroy(),self.set_full_monitor(m) if full else self.select_on_monitor(m))).pack(fill="x",padx=18,pady=4)
            self.btn(win,"Anuluj",win.destroy).pack(fill="x",padx=18,pady=8)
        else:
            if full: self.set_full_monitor(monitors[0])
            else: self.select_on_monitor(monitors[0])
    def set_full_monitor(self,mon):
        self.region=(mon["left"],mon["top"],mon["width"],mon["height"])
        self.monitor=mon
        self.region_text.set(f"Cały monitor: {mon['width']} × {mon['height']} px")
        self.status.set("Uruchom OCR, następnie przejdź do gry")
    def select_on_monitor(self,mon):
        self.root.withdraw()
        self.hide_overlay()
        def create():
            try:
                import mss
                from PIL import Image,ImageTk
                with mss.mss() as sct:
                    shot=sct.grab(mon)
                    img=Image.frombytes("RGB",shot.size,shot.rgb)
                w=tk.Toplevel(); self.selector=w
                w.overrideredirect(True); w.attributes("-topmost",True)
                place_window(w,mon["left"],mon["top"],mon["width"],mon["height"])
                canvas=tk.Canvas(w,bg="#111",highlightthickness=0,cursor="cross"); canvas.pack(fill="both",expand=True)
                w.photo=ImageTk.PhotoImage(img); canvas.create_image(0,0,image=w.photo,anchor="nw")
                canvas.create_rectangle(12,12,min(mon["width"]-12,710),66,fill="#0b1626",outline=BLUE,width=2)
                canvas.create_text(28,38,text="Zaznacz menu, HUD lub obszar napisów.  ESC = Anuluj",fill=WHITE,anchor="w",font=("Segoe UI",14,"bold"))
                data={"start":None,"rect":None}
                def close():
                    self.selector=None; w.destroy(); self.root.deiconify(); self.root.lift()
                def start(e):
                    data["start"]=(e.x,e.y)
                    if data["rect"]: canvas.delete(data["rect"])
                    data["rect"]=canvas.create_rectangle(e.x,e.y,e.x,e.y,outline=BLUE,width=3)
                def move(e):
                    if data["start"]: canvas.coords(data["rect"],*data["start"],e.x,e.y)
                def done(e):
                    if not data["start"]: return
                    x0,y0=data["start"]; x1,y1=e.x,e.y
                    l=max(0,min(x0,x1)); t=max(0,min(y0,y1))
                    r=min(mon["width"],max(x0,x1)); b=min(mon["height"],max(y0,y1))
                    if r-l<60 or b-t<35: return
                    self.region=(mon["left"]+l,mon["top"]+t,r-l,b-t)
                    self.monitor=mon
                    self.region_text.set(f"Obszar OCR: {r-l} × {b-t} px   ·   X {self.region[0]}, Y {self.region[1]}")
                    close()
                canvas.bind("<ButtonPress-1>",start); canvas.bind("<B1-Motion>",move); canvas.bind("<ButtonRelease-1>",done)
                w.bind("<Escape>",lambda e:close()); w.focus_force()
            except Exception as exc:
                self.selector=None; self.root.deiconify()
                messagebox.showerror("Wybór obszaru",str(exc),parent=self.root)
        self.root.after(350,create)
    def toggle(self):
        if self.running: self.stop(); return
        if self.selector: return
        if not self.region:
            self.choose_region(full=self.capture_mode.get().startswith("Interfejs"))
            self.status.set("Wybierz obszar, potem uruchom OCR")
            return
        settings=self.config()
        if not self.confirm_online(settings.backend): return
        self.translator.configure_offline(settings.device,settings.disk_cache)
        is_menu=self.capture_mode.get().startswith("Interfejs")
        self.start_state("menu" if is_menu else "ocr")
        self.active_settings=settings
        self.status.set("Uruchamianie OCR…")
        if is_menu:
            if self.full_window is not None and self.full_window.winfo_exists():
                self.full_window.destroy();self.full_window=None;self.full_text=None
            # Hide the control panel to avoid translating our own controls.
            self.root.iconify()
            if self.overlay_on.get():
                self.ensure_menu_overlay()

        self.stop_event=threading.Event(); stop=self.stop_event; token=self.token
        def send(kind,payload):
            self.events.put(("worker",(token,kind,payload)))
        loop=capture_menu_loop if is_menu else capture_loop
        threading.Thread(target=loop,args=(settings,stop,send,self.translator),daemon=True).start()
    def start_state(self,mode):
        self.stop()
        self.token+=1; self.mode=mode; self.running=True
        self.last_spoken=""; self.last_result=""
        self.start_button.configure(text="■  Zatrzymaj")
        self.log("Rozpoczęto "+("OCR interfejsu" if mode=="menu" else "OCR" if mode=="ocr" else "demo"))
    def start_demo(self):
        if self.running and self.mode=="demo": self.stop(); return
        self.start_state("demo"); self.demo_counter=0
        self.status.set("Symulacja demo • bez OCR")
        self.demo_button.configure(text="■ Zatrzymaj demo")
        self.demo_tick(self.token)
    def demo_tick(self,token):
        if not self.running or self.mode!="demo" or self.token!=token: return
        row=SAMPLES[self.demo_counter%len(SAMPLES)]
        text=row[LANGS[LANG[self.source.get()]]]; result=row[LANGS[LANG[self.target.get()]]]
        self.show_result(text,result)
        self.demo_counter+=1
        self.root.after(4300,lambda:self.demo_tick(token))
    def stop(self):
        self.token+=1
        if self.stop_event: self.stop_event.set()
        self.stop_event=None
        was_running=self.running
        was_menu=self.mode=="menu"
        self.running=False; self.mode=None
        if self.menu_overlay is not None:
            self.menu_overlay.close(); self.menu_overlay=None
        self.menu_items=(); self.menu_boxes=(); self.menu_signature=None
        if was_menu:
            self.root.deiconify()
        self.start_button.configure(text="▶  Uruchom OCR"); self.demo_button.configure(text="Odtwórz demo")
        self.status.set("Gotowy")
        self.hide_overlay()
        if hasattr(self,"voice"): self.voice.stop_pending()
        if was_running: self.log("Zatrzymano.")
    def manual_translate(self):
        text=self.manual.get().strip()
        if not text: return
        if self.running: self.stop()
        cfg=self.config()
        if not self.confirm_online(cfg.backend): return
        self.translator.configure_offline(cfg.device,cfg.disk_cache)
        self.status.set("Tłumaczenie…")
        self.token+=1; token=self.token
        def run():
            from ai_engine import AICorrector,should_correct
            from engine import glossary_translate
            ai=AICorrector(cfg.ai_model,cfg.disk_cache) if cfg.ai_enabled and cfg.backend=="offline" and cfg.source!=cfg.target else None
            try:
                base=self.translator.fast(text,cfg.source,cfg.target,cfg.backend)
                fallback=ai.lookup(text,"",cfg.source,cfg.target) if ai and base is None else None
                if fallback is not None:
                    self.events.put(("manual_result",(token,text,fallback,None)))
                    return
                result=base if base is not None else self.translator.translate(text,cfg.source,cfg.target,cfg.backend)
                self.events.put(("manual_result",(token,text,result,None)))
            except Exception as exc:
                result=""
                self.events.put(("manual_result",(token,text,None,str(exc))))
            if ai and should_correct(text,result,cfg.ai_model) and glossary_translate(text,cfg.source,cfg.target) is None:
                value=ai.correct_batch([(text,result)],cfg.source,cfg.target)[0]
                if value and value!=result:self.events.put(("manual_refined",(token,text,value)))
                if ai.error:self.events.put(("manual_ai_warning",(token,ai.error)))
        threading.Thread(target=run,daemon=True).start()
    def check_model(self):
        if self.model_check_running:return
        cfg=self.config()
        self.translator.configure_offline(cfg.device,cfg.disk_cache)
        self.model_check_running=True
        self.status.set("Ładowanie lokalnego modelu…")
        def run():
            try:
                device=self.translator.warm_offline(cfg.source,cfg.target)
                self.events.put(("model_check",(True,"Model offline gotowy · "+device)))
            except Exception as exc:
                self.events.put(("model_check",(False,str(exc))))
        threading.Thread(target=run,daemon=True).start()

    def show_full_text(self):
        if self.full_window is None or not self.full_window.winfo_exists():
            win=tk.Toplevel(self.root);self.full_window=win
            win.title("GameLingo — wszystkie tłumaczenia");win.geometry("740x600");win.configure(bg=PANEL)
            tk.Label(win,text="Pełne wyniki ostatniego skanowania",font=("Segoe UI",13,"bold"),fg=WHITE,bg=PANEL).pack(anchor="w",padx=12,pady=10)
            frame=tk.Frame(win,bg=PANEL);frame.pack(fill="both",expand=True,padx=12,pady=(0,10))
            self.full_text=tk.Text(frame,bg=INSET,fg=WHITE,font=("Segoe UI",12),wrap="word",relief="flat",padx=9,pady=9,state="disabled")
            scroll=ttk.Scrollbar(frame,orient="vertical",command=self.full_text.yview);scroll.pack(side="right",fill="y")
            self.full_text.configure(yscrollcommand=scroll.set);self.full_text.pack(side="left",fill="both",expand=True)
            self.btn(win,"Kopiuj całość",self.copy,True).pack(anchor="e",padx=12,pady=(0,10))
            # The panel is intended for inspection after stopping OCR.
            win.protocol("WM_DELETE_WINDOW",lambda:(win.destroy(),setattr(self,"full_window",None),setattr(self,"full_text",None)))
        else:self.full_window.lift()
        self.update_full_text()

    def update_full_text(self):
        if self.full_text is None or not self.full_text.winfo_exists():return
        self.full_text.configure(state="normal");self.full_text.delete("1.0","end")
        self.full_text.insert("1.0",self.last_result or "Brak gotowego tłumaczenia.")
        self.full_text.configure(state="disabled")

    def show_result(self,original,translated):
        self.original.configure(text=original,fg=WHITE)
        self.output.configure(text=translated,fg=WHITE)
        self.last_original=original; self.last_result=translated
        self.update_full_text()
        self.log("▶ "+original+"\n  "+translated)
        if self.running: self.refresh_overlay()
        if self.tts.get() and translated!=self.last_spoken:
            self.last_spoken=translated; self.voice.say(translated,LANG[self.target.get()],self.volume.get())
    def show_refined(self,original,translated):
        # Do not repeat TTS for a correction or clear the existing overlay.
        self.original.configure(text=original,fg=WHITE)
        self.output.configure(text=translated,fg=WHITE)
        self.last_original=original; self.last_result=translated
        self.update_full_text()
        self.log("AI · "+translated)
        if self.running:self.refresh_overlay()
    def ensure_menu_overlay(self):
        if self.menu_overlay is not None:
            return True
        try:
            if not WIN:
                raise RuntimeError("Nakładka interfejsu jest dostępna na Windows.")
            self.menu_overlay=MenuOverlay(self.root,self.region,configure_overlay,place_window)
            return True
        except Exception as exc:
            self.overlay_on.set(False)
            self.log(str(exc))
            self.root.deiconify()
            messagebox.showwarning("Nakładka interfejsu",str(exc),parent=self.root)
            return False
    def show_menu(self,payload):
        items,boxes,missing=payload
        self.menu_items=items; self.menu_boxes=boxes
        ready={b:text for b,text in items}
        lines=[]
        cfg=self.active_settings
        cfg_backend=cfg.backend
        source,target=cfg.source,cfg.target
        for b in boxes:
            result=ready.get(b)
            if result is None:result=self.translator.fast(b.text,source,target,cfg_backend)
            if result is not None:lines.append(f"{b.text} → {result}")
            else:lines.append(f"{b.text} → [oczekuje na tłumaczenie]")
        self.last_result="\n".join(lines)
        self.update_full_text()
        self.original.configure(text="  ·  ".join(b.text for b in boxes[:4]) if boxes else "Czekam na menu lub HUD…",fg=WHITE)
        self.output.configure(text="  ·  ".join(t for b,t in items[:4]) if items else ("Brak tłumaczeń w słowniku / modelu." if missing else "—"),fg=WHITE)
        sig=tuple((b.text,t) for b,t in items)
        if sig!=self.menu_signature:
            old=set(self.menu_signature or ())
            for b,t in items:
                if (b.text,t) not in old: self.log(f"{b.text} → {t}")
            self.menu_signature=sig
        self.refresh_overlay()
    def refresh_overlay(self):
        if self.running and self.mode=="menu":
            if not self.overlay_on.get():
                if self.menu_overlay is not None:
                    self.menu_overlay.close(); self.menu_overlay=None
                return
            if self.ensure_menu_overlay():
                self.menu_overlay.draw(self.menu_items,self.menu_boxes,self.overlay_size.get()/22)
            return
        if not self.running or not self.overlay_on.get() or not self.last_result:
            self.hide_overlay(); return
        if self.overlay is None:
            self.overlay=tk.Toplevel(self.root)
            self.overlay.withdraw(); self.overlay.overrideredirect(True)
            self.overlay.configure(bg="#091522"); self.overlay.attributes("-topmost",True)
            try:self.overlay.attributes("-alpha",.94)
            except tk.TclError:pass
            self.overlay_original=tk.Label(self.overlay,bg="#091522",fg="#b3c0d0",font=("Segoe UI",11),justify="center",padx=10)
            self.overlay_translation=tk.Label(self.overlay,bg="#091522",fg="#f4fafb",font=("Segoe UI",22,"bold"),justify="center",padx=15,pady=10)
            self.overlay_translation.pack(fill="x",side="bottom")
        mon=self.monitor if self.mode=="ocr" and self.monitor else {"left":0,"top":0,"width":self.root.winfo_screenwidth(),"height":self.root.winfo_screenheight()}
        width=min(980,int(mon["width"]*.80))
        self.overlay_translation.configure(text=self.last_result,font=("Segoe UI",self.overlay_size.get(),"bold"),wraplength=width-35)
        self.overlay_original.configure(text=getattr(self,"last_original",""),wraplength=width-35)
        if self.original_on.get():
            self.overlay_original.pack(fill="x",side="top",pady=(6,0))
        else:
            self.overlay_original.pack_forget()
        self.overlay.update_idletasks()
        h=self.overlay.winfo_reqheight()
        x=mon["left"]+(mon["width"]-width)//2
        y=mon["top"]+mon["height"]-h-36
        if self.mode=="ocr" and self.region:
            rl,rt,rw,rh=self.region
            # Keep the overlay clear of the OCR region as far as the monitor permits.
            if y<rt+rh and y+h>rt:
                above=rt-h-16
                below=rt+rh+16
                if above>=mon["top"]: y=above
                elif below+h<=mon["top"]+mon["height"]: y=below
                else: y=mon["top"]+12
        self.overlay.deiconify()
        place_window(self.overlay,x,y,width,h)
        configure_overlay(self.overlay)
    def hide_overlay(self):
        if self.overlay: self.overlay.withdraw()
        if self.menu_overlay is not None:
            self.menu_overlay.close(); self.menu_overlay=None
    def copy(self):
        if self.last_result:
            self.root.clipboard_clear(); self.root.clipboard_append(self.last_result)
            self.status.set("Skopiowano tłumaczenie")
    def test_window(self):
        if self.demo_window and self.demo_window.winfo_exists():
            self.demo_window.lift(); return
        w=tk.Toplevel(self.root); self.demo_window=w
        w.title("GameLingo · scena testowa: Echo Północy")
        w.geometry("740x440"); w.configure(bg="#132332")
        c=tk.Canvas(w,bg="#132332",highlightthickness=0)
        c.pack(fill="both",expand=True)
        def draw(event=None):
            c.delete("all"); W=c.winfo_width(); H=c.winfo_height()
            c.create_rectangle(0,0,W,H,fill="#17394d",outline="")
            c.create_oval(W*.75,20,W*.88,100,fill="#e1dfbe",outline="")
            c.create_polygon(0,H*.68,W*.19,H*.17,W*.35,H*.59,W*.50,H*.23,W*.68,H*.68,W*.86,H*.31,W,H*.64,W,H,0,H,fill="#234e61",outline="")
            c.create_polygon(0,H*.68,W*.24,H*.49,W*.51,H*.73,W*.74,H*.56,W,H*.67,W,H,0,H,fill="#102a39",outline="")
            for i in range(10):
                x=(W*(i+.35)/10); y=H*.65-(i%3)*15
                c.create_polygon(x-14,y+38,x,y-40,x+14,y+38,fill="#0a222d",outline="")
            c.create_text(24,22,text="ECHO PÓŁNOCY",fill="#a6e9d8",font=("Segoe UI",12,"bold"),anchor="nw")
            words = ["New Game","Continue","Settings","Exit Game"] if self.demo_pos.get()%2==0 else ["Inventory","Skills","Map","Quests"]
            glossary={r[0]:r[LANGS[LANG[self.source.get()]]] for r in GLOSSARY}
            for i,word in enumerate(words):
                xx=25+(i%2)*(W*.48); yy=72+(i//2)*58
                c.create_rectangle(xx,yy,xx+W*.43,yy+44,fill="#102330",outline="#426171")
                c.create_text(xx+12,yy+22,text=glossary[word],fill=WHITE,font=("Segoe UI",16,"bold"),anchor="w")
            c.create_rectangle(15,H-98,W-15,H-15,fill="#071219",outline="#426171")
            sample=SAMPLES[self.demo_pos.get()%len(SAMPLES)][LANGS[LANG[self.source.get()]]]
            c.create_text(W/2,H-57,text=sample,fill="#ffffff",font=("Segoe UI",17,"bold"),width=max(100,W-65),justify="center")
        c.bind("<Configure>",draw)
        def next_line(): self.demo_pos.set(self.demo_pos.get()+1); draw()
        row=tk.Frame(w,bg=PANEL); row.pack(fill="x")
        self.btn(row,"Zmień menu / dialog",next_line,True).pack(side="right",padx=10,pady=8)
        self.label(row,"Zaznacz scenę z menu lub pasek dialogu.",9,MUTED).pack(side="left",padx=10)
        w.protocol("WM_DELETE_WINDOW",lambda:(w.destroy(),setattr(self,"demo_window",None)))
    def poll(self):
        latest_menu=None
        try:
            for _ in range(40):
                kind,payload=self.events.get_nowait()
                if kind=="worker":
                    token,event,data=payload
                    if token!=self.token: continue
                    if event=="status": self.status.set(data)
                    elif event=="ocr": self.original.configure(text=data,fg=WHITE)
                    elif event=="result": self.show_result(*data)
                    elif event=="refined":
                        if self.last_result and getattr(self,"last_original",None)==data[0]:self.show_refined(*data)
                    elif event=="menu": latest_menu=(token,data)
                    elif event=="menu_warning": self.log(data)
                    elif event=="clear":
                        self.last_result=""; self.history.see("end"); self.hide_overlay()
                        self.original.configure(text="Czekam na kolejny tekst…",fg=MUTED); self.output.configure(text="—")
                    elif event=="translation_error":
                        self.status.set("Brak tłumaczenia"); self.last_result=""; self.hide_overlay()
                        self.output.configure(text=data,fg=GOLD); self.log(data)
                    elif event=="fatal":
                        self.stop(); self.status.set("Błąd OCR"); self.log(data); messagebox.showerror("GameLingo",data,parent=self.root)
                    elif event=="finished":
                        if self.running: self.stop()
                elif kind=="manual_result":
                    token,text,result,error=payload
                    if token!=self.token: continue
                    if error:
                        self.output.configure(text=error,fg=GOLD); self.status.set("Brak tłumaczenia"); self.log(error)
                    else:
                        self.show_result(text,result); self.status.set("Gotowy")
                elif kind=="manual_refined":
                    token,text,value=payload
                    if token==self.token:self.show_refined(text,value);self.status.set("Gotowy · AI")
                elif kind=="manual_ai_warning":
                    token,message=payload
                    if token==self.token:self.log(message)
                elif kind=="model_check":
                    self.model_check_running=False
                    ok,message=payload;self.status.set(message if ok else "Brak modelu offline")
                    self.log(message)
                    if not ok:messagebox.showwarning("Model offline",message,parent=self.root)
                elif kind=="toggle": self.toggle()
                elif kind=="hotkey_status": self.hotkey_hint.set(payload)
                elif kind=="voice_error": self.log(payload); self.tts.set(False)
        except queue.Empty:
            pass
        if latest_menu is not None and latest_menu[0]==self.token and self.running and self.mode=="menu":
            self.show_menu(latest_menu[1])
        dynamic=self.running and self.mode in ("menu","ocr") and getattr(getattr(self,"active_settings",None),"motion_limit",0)
        self.root.after(15 if dynamic else 35,self.poll)
    def close(self):
        self.stop()
        self.voice.closed.set()
        self.hotkey.close()
        self.root.destroy()

if __name__=="__main__":
    root=tk.Tk(); app=App(root); root.mainloop()
