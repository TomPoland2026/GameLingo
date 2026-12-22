"""Small Windows GUI for offline GameLingo memory transfer."""
from datetime import datetime
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

from memory_transfer import DATABASES, export_memory, import_memory, stats
from offline_engine import memory_directory

BG="#0e1420"; PANEL="#182333"; INSET="#101b29"; BLUE="#62e6c6"; WHITE="#eaf2fa"; MUTED="#a1b2c7"

def count_format(n):
    return f"{n:,}".replace(","," ")

def size_format(n):
    for unit in ("B","KB","MB","GB","TB"):
        if n<1024 or unit=="TB":return f"{n:.1f} {unit}".replace(".",",") if unit!="B" else f"{int(n)} B"
        n/=1024

class MemoryManager:
    def __init__(self,root):
        self.root=root
        self.root.title("GameLingo 0.9 — Baza tłumaczeń")
        self.root.geometry("680x480")
        self.root.minsize(600,445)
        self.root.configure(bg=BG)
        self.root.protocol("WM_DELETE_WINDOW",self.close)
        self.events=queue.Queue()
        self.buttons=[]
        self.busy=False
        self.directory=memory_directory()
        self.status=tk.StringVar(value="Odczyt pamięci…")
        self.total=tk.StringVar(value="—")
        self.details=tk.StringVar(value="Odczytywanie baz…")
        self.label(root,"Pamięć tłumaczeń",23,WHITE,bold=True).pack(anchor="w",padx=24,pady=(22,4))
        self.label(root,"Bez limitu liczby wpisów • lokalnie na dysku",11,BLUE).pack(anchor="w",padx=24,pady=(0,15))
        card=tk.Frame(root,bg=PANEL);card.pack(fill="x",padx=24,pady=(0,16))
        self.label(card,"ZAPISANE TŁUMACZENIA I POPRAWKI",10,MUTED,bg=PANEL).pack(anchor="w",padx=16,pady=(12,2))
        tk.Label(card,textvariable=self.total,bg=PANEL,fg=WHITE,font=("Segoe UI",30,"bold"),anchor="w").pack(fill="x",padx=16)
        tk.Label(card,textvariable=self.details,bg=PANEL,fg=MUTED,font=("Segoe UI",11),justify="left",anchor="w").pack(fill="x",padx=16,pady=(2,14))
        actions=tk.Frame(root,bg=BG);actions.pack(fill="x",padx=24)
        self.button(actions,"Eksportuj ZIP",self.export,primary=True).pack(side="left",padx=(0,10),fill="x",expand=True)
        self.button(actions,"Importuj ZIP",self.import_).pack(side="left",fill="x",expand=True)
        self.label(root,"Import zachowuje istniejące wpisy i dodaje brakujące.\nPrzenieś ZIP na drugi komputer. Zamknij GameLingo przed importem.",10,MUTED,wraplength=620).pack(anchor="w",padx=24,pady=(10,14))
        folder=tk.Frame(root,bg=BG);folder.pack(fill="x",padx=24)
        self.button(folder,"Otwórz folder baz",self.open_folder).pack(side="left",padx=(0,8))
        self.button(folder,"Odśwież",self.refresh).pack(side="left")
        self.button(folder,"Uruchom GameLingo",self.launch_game).pack(side="right")
        tk.Label(root,textvariable=self.status,bg=BG,fg=BLUE,font=("Segoe UI",10),justify="left",wraplength=620,anchor="w").pack(fill="x",padx=24,pady=(16,8))
        self.root.after(70,self.poll)
        self.refresh()
    def label(self,parent,text,size,color,bold=False,bg=BG,**kw):
        return tk.Label(parent,text=text,fg=color,bg=bg,anchor="w",justify="left",font=("Segoe UI",size,"bold" if bold else "normal"),**kw)
    def button(self,parent,text,command,primary=False):
        btn=tk.Button(parent,text=text,command=command,bg=BLUE if primary else INSET,fg=BG if primary else WHITE,
            activebackground="#a0f4e3" if primary else PANEL,activeforeground=BG if primary else WHITE,
            disabledforeground=MUTED,font=("Segoe UI",11,"bold"),relief="flat",padx=12,pady=10,cursor="hand2")
        self.buttons.append(btn)
        return btn
    def run(self,kind,func,message):
        if self.busy:return
        self.busy=True
        for button in self.buttons:button.configure(state="disabled")
        self.status.set(message)
        def work():
            try:
                result=func()
                # Run counting in background as well. If it fails, don't misreport a successful transfer.
                try: amounts=result if kind=='stats' else stats(self.directory)
                except Exception: amounts=None
                self.events.put((kind,result,amounts,None))
            except Exception as exc:
                self.events.put((kind,None,None,str(exc)))
        threading.Thread(target=work,daemon=True).start()
    def refresh(self):
        self.run("stats",lambda:stats(self.directory),"Odczyt pamięci…")
    def export(self):
        if self.busy:return
        path=filedialog.asksaveasfilename(parent=self.root,title="Zapisz kopię pamięci",defaultextension=".zip",
            initialfile="GameLingo_Pamiec_"+datetime.now().strftime("%Y-%m-%d_%H-%M")+".zip",
            filetypes=[("Kopia pamięci GameLingo","*.zip")])
        if path:self.run("export",lambda:export_memory(path,self.directory),"Eksportuję obie bazy. Nie zamykaj okna…")
    def import_(self):
        if self.busy:return
        path=filedialog.askopenfilename(parent=self.root,title="Wybierz kopię pamięci GameLingo",filetypes=[("Kopia pamięci GameLingo","*.zip")])
        if not path:return
        if messagebox.askyesno("Import pamięci","Upewnij się, że GameLingo jest zamknięte. Import doda brakujące wpisy bez nadpisywania Twoich tłumaczeń. Kontynuować?",parent=self.root):
            self.run("import",lambda:import_memory(path,self.directory),"Sprawdzam kopię i łączę obie bazy. Nie zamykaj okna…")
    def poll(self):
        try:
            while True:
                kind,result,amounts,error=self.events.get_nowait()
                self.busy=False
                for button in self.buttons:button.configure(state="normal")
                if error:
                    self.status.set("Operacja nie powiodła się.")
                    messagebox.showerror("Pamięć tłumaczeń",error,parent=self.root)
                    continue
                if amounts is not None:
                    base,ai=(amounts[name] for name in DATABASES)
                    self.total.set(count_format(base["count"]+ai["count"]))
                    self.details.set("Argos: "+count_format(base["count"])+"  •  AI: "+count_format(ai["count"])+"\nRozmiar danych: "+size_format(base["bytes"]+ai["bytes"]))
                if kind=="export":
                    self.status.set("Eksport gotowy • "+count_format(sum(result.values()))+" wpisów")
                    messagebox.showinfo("Kopia zapisana","Gotowe! Skopiuj ZIP na inny komputer i użyj Importuj ZIP.",parent=self.root)
                elif kind=="import":
                    added=sum(v["added"] for v in result.values())
                    duplicates=sum(v["duplicates"] for v in result.values())
                    self.status.set("Import gotowy • dodano "+count_format(added)+" • zachowano "+count_format(duplicates)+" duplikatów")
                    messagebox.showinfo("Pamięć zaimportowana","Dodano: "+count_format(added)+"\nIstniejące wpisy: "+count_format(duplicates)+"\nUruchom ponownie GameLingo, aby używać pamięci.",parent=self.root)
                else:self.status.set("Gotowy • bez limitu aplikacji")
        except queue.Empty:pass
        self.root.after(70,self.poll)
    def open_folder(self):
        try:
            self.directory.mkdir(parents=True,exist_ok=True)
            if os.name=="nt":os.startfile(str(self.directory))
            else:subprocess.Popen(["xdg-open",str(self.directory)])
        except Exception as exc:messagebox.showerror("Folder baz",str(exc),parent=self.root)
    def launch_game(self):
        if self.busy:return
        try:
            base=Path(__file__).resolve().parent
            subprocess.Popen([sys.executable,str(base/"gamelingo.py")],cwd=str(base))
            self.close()
        except Exception as exc:messagebox.showerror("GameLingo",str(exc),parent=self.root)
    def close(self):
        if self.busy:
            messagebox.showinfo("Pamięć tłumaczeń","Poczekaj na zakończenie operacji.",parent=self.root)
        else:self.root.destroy()

if __name__=="__main__":
    root=tk.Tk()
    app=MemoryManager(root)
    root.mainloop()
