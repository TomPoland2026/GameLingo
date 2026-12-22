"""Direct local CTranslate2 inference for installed Argos language packages.

Use pre-trained local weights/tokenizers, with a single batched inference call
for separate OCR labels. No sentence-splitter downloads or network calls here.
"""
from pathlib import Path
import os
import re
import collections
import sqlite3
import threading
import time

class OfflineError(RuntimeError):
    pass

def language_route(packages, source, target):
    """Direct model first, otherwise use installed two-hop routes (prefer EN)."""
    edges={}
    for p in packages:
        if getattr(p,"type","translate")!="translate": continue
        a,b=getattr(p,"from_code",None),getattr(p,"to_code",None)
        if a and b: edges.setdefault((a,b),p)
    if source==target: return []
    if (source,target) in edges: return [edges[source,target]]
    intermediates=sorted({b for a,b in edges if a==source},key=lambda c:(c!="en",c))
    for via in intermediates:
        if (via,target) in edges:
            return [edges[source,via],edges[via,target]]
    raise OfflineError(f"Brak lokalnego modelu {source.upper()} → {target.upper()}. Uruchom Zainstaluj_modele_offline.bat i wybierz modele językowe.")

class SentencePieceAdapter:
    def __init__(self,path):
        import sentencepiece as spm
        self.sp=spm.SentencePieceProcessor(model_file=str(path))
    def encode(self,text):
        return self.sp.encode(text,out_type=str)
    def decode(self,tokens):
        return self.sp.decode(tokens)

def split_tokens(tokens,limit=192):
    """Keep every token; prefer a word boundary near a chunk limit."""
    result=[]
    start=0
    while start<len(tokens):
        end=min(start+limit,len(tokens))
        if end<len(tokens):
            for i in range(end,max(start+1,end-32),-1):
                if str(tokens[i]).startswith("▁"):
                    end=i;break
        result.append(tokens[start:end])
        start=end
    return result

def _package_provider():
    try:
        from argostranslate import package
    except ImportError as exc:
        raise OfflineError("Brak lokalnego silnika. Uruchom Zainstaluj_modele_offline.bat (jednorazowa instalacja z internetem).") from exc
    return package.get_installed_packages()

class OfflineBatchEngine:
    def __init__(self,preference="cpu",package_provider=None,model_factory=None):
        self.preference=preference
        self.package_provider=package_provider or _package_provider
        self.factory=model_factory or self._make
        self.models={}
        self.routes={}
        self.device_label="CPU INT8"
        self.lock=threading.RLock()
        self.warmed=set()

    def _make(self,p,preference):
        try:
            import ctranslate2
        except ImportError as exc:
            raise OfflineError("Brak CTranslate2. Uruchom instalator modeli offline.") from exc
        path=Path(p.package_path)
        model=str(path/"model")
        if not (path/"model").is_dir():
            raise OfflineError(f"Brak plików modelu {p.from_code} → {p.to_code}.")
        tok=getattr(p,"tokenizer",None)
        if tok is None and (path/"sentencepiece.model").is_file():
            tok=SentencePieceAdapter(path/"sentencepiece.model")
        if tok is None:
            raise OfflineError("Nieobsługiwany tokenizer pakietu Argos. Zainstaluj aktualny pakiet językowy.")
        if preference=="gpu":
            try:
                if ctranslate2.get_cuda_device_count()>0:
                    engine=ctranslate2.Translator(model,device="cuda",compute_type="int8_float16",inter_threads=1)
                    return engine,tok,"CUDA INT8/FP16"
            except Exception:
                # Missing CUDA libraries, unsupported GPU/driver or VRAM:
                # fallback to CPU and report the active mode.
                pass
        threads=max(1,min(6,(os.cpu_count() or 4)//2))
        try:
            engine=ctranslate2.Translator(model,device="cpu",compute_type="int8",intra_threads=threads,inter_threads=1)
            label="CPU INT8"
        except Exception:
            engine=ctranslate2.Translator(model,device="cpu",compute_type="auto",intra_threads=threads,inter_threads=1)
            label="CPU AUTO"
        return engine,tok,label

    def _route(self,source,target):
        pair=source,target
        if pair not in self.routes:
            self.routes[pair]=language_route(self.package_provider(),source,target)
        return self.routes[pair]

    def _get(self,p,force_cpu=False):
        code=(p.from_code,p.to_code)
        if code not in self.models or (force_cpu and self.models[code][2].startswith("CUDA")):
            self.models[code]=self.factory(p,"cpu" if force_cpu else self.preference)
        value=self.models[code]
        self.device_label=value[2]
        return value

    def _step(self,p,texts,beam=1):
        model,tok,label=self._get(p)
        # One OCR text per sequence; no concatenation with ambiguous separators.
        flat=[]; owners=[]
        for i,text in enumerate(texts):
            if not text.strip(): continue
            # Preserve all words and punctuation; split only long token sequences.
            for part in split_tokens(list(tok.encode(text)),192):
                flat.append(part); owners.append(i)
        if not flat:
            return [""]*len(texts)
        prefix=getattr(p,"target_prefix","") or ""
        kwargs=dict(beam_size=beam,num_hypotheses=1,return_scores=False,
                    replace_unknowns=True,max_batch_size=512,batch_type="tokens",
                    max_input_length=256,max_decoding_length=512)
        if prefix: kwargs["target_prefix"]=[[prefix] for _ in flat]
        try:
            results=model.translate_batch(flat,**kwargs)
        except Exception:
            if not label.startswith("CUDA"):
                raise
            model,tok,_=self._get(p,force_cpu=True)
            results=model.translate_batch(flat,**kwargs)
        if len(results)!=len(flat):
            raise OfflineError("Model zwrócił niekompletną paczkę wyników.")
        parts=[[] for _ in texts]
        for i,reply in zip(owners,results):
            hypotheses=reply.hypotheses
            tokens=list(hypotheses[0]) if hypotheses else []
            if prefix and tokens and tokens[0]==prefix:
                tokens=tokens[1:]
            decoded=tok.decode(tokens).strip() if tokens else ""
            parts[i].append(decoded)
        return [" ".join(parts[i]).strip() if parts[i] and all(parts[i]) else "" for i in range(len(texts))]

    def translate(self,texts,source,target):
        if source==target: return list(texts)
        with self.lock:
            route=self._route(source,target)
            out=list(texts)
            # Direct path where possible; both hops are batched for PL<->ES.
            for p in route:
                valid=[i for i,t in enumerate(out) if t.strip()]
                values=self._step(p,[out[i] for i in valid])
                # If greedy decoding returned an empty output, retry only this
                # item with a somewhat broader beam. Never silently omit a line.
                failed=[j for j,v in enumerate(values) if not v]
                if failed:
                    retried=self._step(p,[out[valid[j]] for j in failed],beam=2)
                    for j,v in zip(failed,retried): values[j]=v
                for i,v in zip(valid,values): out[i]=v
            return out

    def warm(self,source,target):
        if source==target:return self.device_label
        with self.lock:
            route=self._route(source,target)
            for p in route: self._get(p)
            # Warm first inference so the first real OCR label avoids lazy startup.
            pair=source,target
            if pair not in self.warmed:
                sample={"en":"Loading game.","pl":"Wczytywanie gry.","es":"Cargando partida."}.get(source,"Game.")
                self.translate([sample],source,target)
                self.warmed.add(pair)
            return self.device_label

# Shared schema; compatible with the 0.4/0.5 caches.
TRANSLATION_SCHEMA = """CREATE TABLE IF NOT EXISTS translations (
    source TEXT NOT NULL, target TEXT NOT NULL, txt TEXT NOT NULL,
    result TEXT NOT NULL, ts INTEGER NOT NULL,
    PRIMARY KEY(source,target,txt))"""

def memory_directory():
    return Path(os.environ.get("LOCALAPPDATA",str(Path.home()/".cache")))/"GameLingo"

class LocalTranslationCache:
    """Optional persistent cache without an application-imposed row limit."""
    def __init__(self,path):
        self.path=Path(path)
        self.lock=threading.Lock()
        self.db=None
        self.last_error=""
    def _open(self):
        if self.db is None:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            db=sqlite3.connect(str(self.path),timeout=2,check_same_thread=False)
            try:
                db.execute("PRAGMA journal_mode=WAL")
                db.execute(TRANSLATION_SCHEMA)
                db.commit()
            except Exception:
                db.close()
                raise
            self.db=db
        return self.db
    def get(self,source,target,text):
        with self.lock:
            try:
                row=self._open().execute("SELECT result FROM translations WHERE source=? AND target=? AND txt=?",(source,target,text)).fetchone()
                return row[0] if row else None
            except (OSError,sqlite3.Error) as exc:
                self.last_error=str(exc)
                return None
    def put_many(self,source,target,pairs):
        if not pairs:return
        with self.lock:
            try:
                db=self._open()
                now=int(time.time())
                # No pruning: the SQLite index provides direct lookups as the file grows.
                with db:
                    db.executemany("INSERT OR REPLACE INTO translations VALUES (?,?,?,?,?)",[(source,target,a,b,now) for a,b in pairs])
                self.last_error=""
            except (OSError,sqlite3.Error) as exc:
                self.last_error=str(exc)
                # 'with db' rolls back incomplete writes. Keep in-memory translation usable.
    def close(self):
        with self.lock:
            if self.db is not None:
                self.db.close();self.db=None
