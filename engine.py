"""GameLingo core. All screen capture and OCR happen on the user's computer."""
from dataclasses import dataclass, replace
from contextlib import nullcontext
import re
import difflib
import time
import threading
from collections import OrderedDict
from glossary import GLOSSARY
from glossary_max import ACTIONS
from pathlib import Path
import queue
import math
import os
from offline_engine import OfflineBatchEngine, LocalTranslationCache, memory_directory
from ai_engine import AICorrector, should_correct, TRANSLATION_MODELS
from repeat_memory import exact_text, RecentLabelMemory, RecentSubtitleMemory

SAMPLES = [
    ("Find the missing scout near the old watchtower.", "Odnajdź zaginionego zwiadowcę w pobliżu starej wieży strażniczej.", "Encuentra al explorador desaparecido cerca de la antigua torre de vigilancia."),
    ("Your inventory is full.", "Twój ekwipunek jest pełny.", "Tu inventario está lleno."),
    ("Press E to open the gate.", "Naciśnij E, aby otworzyć bramę.", "Pulsa E para abrir la puerta."),
    ("We must reach the harbor before nightfall.", "Musimy dotrzeć do portu przed zmrokiem.", "Debemos llegar al puerto antes del anochecer."),
    ("Quest completed. Return to the village.", "Zadanie ukończone. Wróć do wioski.", "Misión completada. Regresa a la aldea."),
    ("Not enough stamina to sprint.", "Za mało wytrzymałości, aby sprintować.", "No tienes suficiente resistencia para esprintar."),
    ("The bridge is blocked. Find another route.", "Most jest zablokowany. Znajdź inną drogę.", "El puente está bloqueado. Busca otra ruta."),
    ("You have discovered a new location.", "Odkryto nową lokalizację.", "Has descubierto una nueva ubicación."),
]
LANGS = {"en": 0, "pl": 1, "es": 2}

def clean(text):
    return re.sub(r"\s+", " ", str(text)).strip()

def key(text):
    return re.sub(r"[^\w]+", " ", clean(text).casefold()).strip()

# User entries are optional, local, and override matching labels.
def user_rows():
    try:
        lines=Path(__file__).with_name("glossary_user.tsv").read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return []
    out=[]
    for line in lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        fields=tuple(x.strip() for x in line.split("\t"))
        if len(fields)==3 and all(fields):
            out.append(fields)
    return out

_GLOSSARY_LOOKUP={}
for src,si in LANGS.items():
    for dst,di in LANGS.items():
        lookup={}
        for row in GLOSSARY:
            lookup.setdefault(key(row[si]),row[di])
        for row in user_rows():
            lookup[key(row[si])]=row[di]
        _GLOSSARY_LOOKUP[src,dst]=lookup

_ACTION_LOOKUP={key(a):(b,c) for a,b,c in ACTIONS}
HUD_NUMBER=re.compile(r"^[+−-]?[0-9][0-9., /:%+×x−–-]*(?:\s*(?:FPS|km/h|mph|km|m|kg|lb|ms|mm|cm|s|h|°C|°F))?$",re.I)
PROMPT=re.compile(r"^(Press|Hold|Tap)\s+(\[[^\]\n]{1,28}\]|.{1,28}?)\s+to\s+(.+)$",re.I)

def glossary_translate(text, source, target):
    if source == target:
        return clean(text)
    if source not in LANGS or target not in LANGS:
        return None
    original=clean(text)
    table=_GLOSSARY_LOOKUP[source,target]
    normalized=key(original)
    if normalized in table:
        return table[normalized]
    # Label + displayed value. Preserve numeric values, units and timers.
    m=re.fullmatch(r"(.+?)\s*([:=])\s*(.+)",original)
    if m:
        label,sep,value=m.groups()
        translated=table.get(key(label))
        if translated:
            if HUD_NUMBER.fullmatch(value):
                return f"{translated}{sep} {value}"
            rhs=table.get(key(value))
            if rhs:
                return f"{translated}{sep} {rhs}"
    m=re.fullmatch(r"(.+?)\s+([+−-]?\d.*)",original)
    if m and HUD_NUMBER.fullmatch(m[2]):
        translated=table.get(key(m[1]))
        if translated:
            return f"{translated} {m[2]}"
    # Procedural interaction prompts, including nonstandard keys and brackets.
    if source=="en" and target in ("pl","es"):
        m=PROMPT.fullmatch(original)
        if m:
            verb,button,action=m.groups()
            translated=_ACTION_LOOKUP.get(key(action)) or _ACTION_LOOKUP.get(key(re.sub(r"\bthe\b","",action,flags=re.I)))
            if translated:
                verbs={"press":("Naciśnij","Pulsa"),"hold":("Przytrzymaj","Mantén"),"tap":("Naciśnij","Toca")}
                idx=0 if target=="pl" else 1
                return f"{verbs[verb.lower()][idx]} {button}, aby {translated[idx]}" if idx==0 else f"{verbs[verb.lower()][idx]} {button} para {translated[idx]}"
    return None


def demo_translate(text, source, target):
    if source == target:
        return clean(text)
    if source not in LANGS or target not in LANGS:
        return None
    k = key(text)
    if not k:
        return None
    for sample in SAMPLES:
        if key(sample[LANGS[source]]) == k:
            return sample[LANGS[target]]
    # Tolerate a small OCR typo in the original sample only.
    scored = sorted(((difflib.SequenceMatcher(None, key(s[LANGS[source]]), k).ratio(), s) for s in SAMPLES), reverse=True, key=lambda x:x[0])
    if len(k) >= 15 and scored[0][0] >= .94 and scored[0][0] - scored[1][0] >= .035:
        return scored[0][1][LANGS[target]]
    return None

class TranslationError(RuntimeError):
    pass

class Translator:
    def __init__(self,offline_factory=OfflineBatchEngine):
        self.cache = OrderedDict()
        self.misses = OrderedDict()
        self.lock = threading.Lock()
        self.max_cache = 40000
        self.model_lock=threading.RLock()
        self.offline_factory=offline_factory
        self.offline=None
        self.preference="cpu"
        self.disk=None
        self.disk_enabled=False
        self.model_errors={}
        self.device_label="CPU INT8"

    def configure_offline(self,preference="cpu",disk_enabled=False):
        # Called before a capture session. A loaded model is reused unless the
        # requested CPU/GPU preference changes.
        with self.lock:
            if preference!=self.preference:
                self.preference=preference
            if disk_enabled!=self.disk_enabled:
                self.disk_enabled=disk_enabled
                self.misses.clear()
            if disk_enabled and self.disk is None:
                self.disk=LocalTranslationCache(memory_directory()/"model_cache_v1.sqlite3")

    def _local_engine(self):
        if self.offline is None or self.offline.preference!=self.preference:
            self.offline=self.offline_factory(self.preference)
            self.model_errors.clear()
        return self.offline

    def warm_offline(self,source,target):
        with self.model_lock:
            try:
                self.device_label=self._local_engine().warm(source,target)
                self.model_errors.pop((source,target),None)
                return self.device_label
            except Exception as exc:
                message=str(exc)[:240]
                self.model_errors[source,target]=(time.monotonic(),message)
                raise TranslationError(message) from exc

    def _remember(self,ck,value):
        with self.lock:
            self.cache[ck]=value
            self.misses.pop(ck,None)
            while len(self.cache)>self.max_cache:
                self.cache.popitem(last=False)

    def translate_many(self,texts,source,target,backend):
        """One output per input. Local known strings bypass model inference."""
        texts=[clean(t) for t in texts]
        if backend!="offline":
            return [self.translate(t,source,target,backend) for t in texts]
        results=[None]*len(texts)
        unknown=OrderedDict()
        for i,t in enumerate(texts):
            if not t:
                results[i]="";continue
            val=self.fast(t,source,target,backend)
            if val is not None:
                results[i]=val;continue
            ck=(source,target,backend,t.casefold())
            if ck not in unknown: unknown[ck]=(t,[])
            unknown[ck][1].append(i)
        if not unknown:
            return results
        pair=(source,target)
        with self.model_lock:
            # Recheck shared cache after obtaining the model lock.
            for ck in list(unknown):
                t,indices=unknown[ck]
                found=self.fast(t,source,target,backend)
                if found is not None:
                    for i in indices: results[i]=found
                    unknown.pop(ck)
            if not unknown:return results
            engine=self._local_engine()
            failure=self.model_errors.get(pair)
            if failure and time.monotonic()-failure[0]<15:
                raise TranslationError(failure[1])
            try:
                values=engine.translate([t for t,_ in unknown.values()],source,target)
                self.device_label=engine.device_label
                if len(values)!=len(unknown): raise TranslationError("Niepełna paczka wyników modelu.")
                self.model_errors.pop(pair,None)
            except Exception as exc:
                message=str(exc)[:240]
                self.model_errors[pair]=(time.monotonic(),message)
                raise TranslationError(message) from exc
            persisted=[]
            for (ck,(t,indices)),val in zip(unknown.items(),values):
                if val and clean(val):
                    val=clean(val)
                    self._remember(ck,val)
                    persisted.append((ck[3],val))
                    for i in indices: results[i]=val
            if self.disk_enabled and self.disk:
                self.disk.put_many(source,target,persisted)
        return results

    def fast(self, text, source, target, backend):
        """Cache and built-in translations only; never network or a large model."""
        if source == target:
            return clean(text)
        ck = (source,target,backend,clean(text).casefold())
        with self.lock:
            if ck in self.cache:
                self.cache.move_to_end(ck)
                return self.cache[ck]
            if ck in self.misses:
                self.misses.move_to_end(ck)
                return None
        result = glossary_translate(text,source,target)
        if result is None and backend=="offline" and self.disk_enabled and self.disk is not None:
            result=self.disk.get(source,target,ck[3])
        if result is None and backend == "demo":
            result = demo_translate(text,source,target)
        with self.lock:
            if result is not None:
                self.cache[ck] = result
                while len(self.cache) > self.max_cache:
                    self.cache.popitem(last=False)
            else:
                self.misses[ck]=True
                while len(self.misses)>self.max_cache:
                    self.misses.popitem(last=False)
        return result

    def translate(self, text, source, target, backend):
        text = clean(text)
        if not text:
            return ""
        if source == target:
            return text
        ck = (source, target, backend, clean(text).casefold())
        with self.lock:
            if ck in self.cache:
                self.cache.move_to_end(ck)
                return self.cache[ck]
        result = self.fast(text, source, target, backend)
        if result is not None:
            return result
        if backend == "demo":
            raise TranslationError("Brak tego tekstu w słowniku menu i dialogach demo. Wybierz Argos offline lub Google online.")
        elif backend == "offline":
            result=self.translate_many([text],source,target,backend)[0]
        elif backend == "online":
            # Use explicit HTTPS timeout. This optional mode sends recognized text only.
            import json
            import urllib.parse
            import urllib.request
            params = urllib.parse.urlencode({"client":"gtx", "sl":source, "tl":target, "dt":"t", "q":text})
            req = urllib.request.Request("https://translate.googleapis.com/translate_a/single?" + params, headers={"User-Agent":"Mozilla/5.0"})
            try:
                with urllib.request.urlopen(req, timeout=7) as reply:
                    payload = json.load(reply)
                result = "".join(str(row[0]) for row in payload[0] if row and row[0])
            except Exception as exc:
                raise TranslationError(f"Tłumaczenie online niedostępne ({type(exc).__name__}). Sprawdź internet lub wybierz model offline.") from exc
        else:
            raise TranslationError("Nieznany silnik tłumaczenia.")
        if not result or not clean(result):
            raise TranslationError("Silnik zwrócił pustą odpowiedź.")
        result = clean(result)
        with self.lock:
            self.cache[ck] = result
            while len(self.cache) > self.max_cache:
                self.cache.popitem(last=False)
        return result

@dataclass(frozen=True)
class Settings:
    region: tuple
    source: str = "en"
    target: str = "pl"
    backend: str = "demo"
    interval: float = .10
    confidence: float = .45
    stable_frames: int = 2
    upscale: float = 1.0
    incremental: bool = True
    menu_hold: float = .65
    device: str = "cpu"
    disk_cache: bool = False
    ai_enabled: bool = False
    ai_model: str = "qwen3:0.6b"
    motion_limit: int = 0
    suppress_repeats: bool = True

def motion_image(frame,limit):
    """Resize wide capture to the selected maximum dimension, preserving aspect."""
    h,w=frame.shape[:2]
    if not limit or max(h,w)<=limit:return frame
    scale=limit/max(h,w)
    size=(max(1,round(w*scale)),max(1,round(h*scale)))
    try:
        import cv2
        return cv2.resize(frame,size,interpolation=cv2.INTER_AREA)
    except ImportError:
        # Pillow is also a bundled dependency; each color channel is resized
        # independently so the BGR ordering remains unchanged.
        import numpy as np
        from PIL import Image
        return np.asarray(Image.fromarray(frame).resize(size,Image.Resampling.BOX)).copy()

class OCR:
    def __init__(self):
        try:
            from rapidocr_onnxruntime import RapidOCR
        except ImportError as exc:
            raise RuntimeError("Brak OCR. Uruchom Zainstaluj.bat i ponownie uruchom program.") from exc
        # Limit engine CPU pools so OCR and local inference can coexist.
        threads=max(1,min(4,(os.cpu_count() or 4)//3))
        try:
            self.model=RapidOCR(text_score=.30,det_box_thresh=.42,
                                max_side_len=2400,intra_op_num_threads=threads,inter_op_num_threads=1)
        except TypeError:
            self.model=RapidOCR()

    def _regions(self,image,confidence,upscale):
        height, width = image.shape[:2]
        if upscale > 1:
            import cv2
            image = cv2.resize(image, None, fx=upscale, fy=upscale, interpolation=cv2.INTER_CUBIC)
        sh, sw = image.shape[:2]
        # Games normally draw upright text. Skip orientation classification;
        # old engine variants or simple test doubles may not support the option.
        try:
            result,_=self.model(image,use_cls=False)
        except TypeError:
            result,_=self.model(image)
        return parse_regions(result,confidence,width/sw,height/sh,width,height)

    def read_regions(self,image,confidence,upscale):
        height,width=image.shape[:2]
        if width<=2200 and height<=1450:
            return self._regions(image,confidence,upscale)
        # Native-sized overlapping tiles for dense 1440p/4K UI text.
        nx=max(1,math.ceil(width/1700));ny=max(1,math.ceil(height/1200))
        boxes=[]
        for iy in range(ny):
            for ix in range(nx):
                x1,x2=ix*width//nx,(ix+1)*width//nx
                y1,y2=iy*height//ny,(iy+1)*height//ny
                ax,ay=max(0,x1-160),max(0,y1-100)
                bx,by=min(width,x2+160),min(height,y2+100)
                crop=image[ay:by,ax:bx].copy()
                for b in self._regions(crop,confidence,upscale):
                    absolute=TextBox(b.text,b.x+ax,b.y+ay,b.w,b.h)
                    if x1<=absolute.x+absolute.w/2<x2 and y1<=absolute.y+absolute.h/2<y2:
                        boxes.append(absolute)
        return sorted(boxes,key=lambda b:(b.y,b.x))

    def read(self, image, confidence, upscale):
        if upscale > 1:
            import cv2
            image = cv2.resize(image, None, fx=upscale, fy=upscale, interpolation=cv2.INTER_CUBIC)
        try:result, _ = self.model(image,use_cls=False)
        except TypeError:result, _ = self.model(image)
        # RapidOCR returns [quadrilateral, recognized text, confidence].
        rows = []
        for box, value, score in (result or []):
            value = clean(value)
            if value and float(score) >= confidence:
                x = min(float(p[0]) for p in box)
                center = sum(float(p[1]) for p in box) / len(box)
                h = max(float(p[1]) for p in box) - min(float(p[1]) for p in box)
                rows.append((center, x, max(h, 1), value))
        rows.sort(key=lambda r:r[0])
        lines = []
        for row in rows:
            if not lines or abs(row[0]-lines[-1][0][0]) > max(row[2],lines[-1][0][2])*.55:
                lines.append([row])
            else:
                lines[-1].append(row)
        return clean(" ".join(" ".join(x[3] for x in sorted(line,key=lambda r:r[1])) for line in lines))

class StableText:
    """Suppress blank flicker and repeated OCR readings."""
    def __init__(self, min_frames=2, blank_hold=2.0, similarity=1.0):
        self.min_frames = max(1,min_frames)
        self.blank_hold=blank_hold
        self.similarity=similarity
        self.pending = ""
        self.count = 0
        self.last = ""
        self.blank_since = None
    def push(self, text, timestamp):
        k = exact_text(text)
        if not k:
            self.pending = ""
            self.count = 0
            if self.blank_since is None:
                self.blank_since = timestamp
            if self.last and timestamp - self.blank_since >= self.blank_hold:
                self.last = ""
                return "clear"
            return None
        self.blank_since = None
        if k == self.pending:
            self.count += 1
        else:
            self.pending, self.count = k, 1
        if self.count < self.min_frames or k == self.last:
            return None
        # No unrestricted fuzzy matching: even a one-character change may be meaningful.
        # RecentSubtitleMemory handles a very limited set of optical confusions instead.
        self.last = k
        return "new"

def capture_loop(settings, stop, send, translator):
    if settings.motion_limit:
        return capture_motion_subtitles(settings,stop,send,translator)
    review=make_review(settings,stop)
    active=None; displayed=None; warning=None
    try:
        import numpy as np
        import mss
        send("status", "Ładowanie silnika OCR…")
        ocr = OCR()
        stability = StableText(1 if settings.motion_limit else settings.stable_frames)
        recent=RecentSubtitleMemory(lambda text: translator.fast(text,settings.source,settings.target,settings.backend) is not None
            or (review is not None and review.cached_fallback(text) is not None)) if settings.suppress_repeats else None
        left, top, width, height = settings.region
        if width < 50 or height < 30:
            raise RuntimeError("Zaznacz większy obszar gry.")
        with mss.mss() as screen:
            send("status", "OCR aktywny · czekam na tekst")
            previous = ""
            previous_image = None
            while not stop.is_set():
                started = time.monotonic()
                frame = np.array(screen.grab({"left":left,"top":top,"width":width,"height":height}))[:,:,:3].copy()
                # Skip identical frames; reuse OCR result for stability checks.
                if previous_image is None or not np.array_equal(frame, previous_image):
                    previous = ocr.read(motion_image(frame,settings.motion_limit), settings.confidence, 1.0 if settings.motion_limit and max(frame.shape[:2])>settings.motion_limit else settings.upscale)
                    previous_image = frame
                current=recent.resolve(previous,time.monotonic()) if recent else previous
                event = stability.push(current, time.monotonic())
                if event == "clear":
                    active=None; displayed=None
                    send("clear", None)
                elif event == "new":
                    active=None; displayed=None
                    send("ocr", current)
                    try:
                        base=translator.fast(current,settings.source,settings.target,settings.backend)
                        cached_fallback=review.cached_fallback(current) if review and base is None else None
                        translated=base if base is not None else (cached_fallback if cached_fallback is not None else translator.translate(current,settings.source,settings.target,settings.backend))
                        if not stop.is_set():
                            active=(current,"" if cached_fallback is not None else translated)
                            displayed=review.get(*active) if review else translated
                            send("result", (current, displayed))
                            send("status", f"OCR aktywny · {time.monotonic()-started:.1f} s")
                    except TranslationError as exc:
                        send("translation_error", str(exc))
                        if review:active=(current,"")
                if review:
                    review.candidates.clear()
                    if active and exact_text(current)==exact_text(active[0]):
                        corrected=review.get(*active)
                        if corrected and corrected!=displayed:
                            send("refined" if displayed else "result",(active[0],corrected))
                            displayed=corrected
                    review.publish()
                    if review.error!=warning:
                        warning=review.error
                        if warning:send("menu_warning",warning)
                stop.wait(max(.005 if settings.motion_limit else .04, settings.interval-(time.monotonic()-started)))
    except Exception as exc:
        send("fatal", str(exc)[:400])
    finally:
        stop.set()
        if review:review.close()
        send("finished", None)

@dataclass(frozen=True)
class TextBox:
    text: str
    x: int
    y: int
    w: int
    h: int

def parse_regions(result, confidence, sx, sy, width, height):
    """Keep distinct OCR detections instead of flattening entire menus to one sentence."""
    boxes = []
    for polygon, value, score in (result or []):
        text = clean(value)
        if not text or not any(c.isalpha() for c in text) or float(score) < confidence:
            continue
        x1 = max(0, math.floor(min(float(p[0]) for p in polygon)*sx))
        y1 = max(0, math.floor(min(float(p[1]) for p in polygon)*sy))
        x2 = min(width, math.ceil(max(float(p[0]) for p in polygon)*sx))
        y2 = min(height, math.ceil(max(float(p[1]) for p in polygon)*sy))
        if x2-x1 >= 4 and y2-y1 >= 4:
            boxes.append(TextBox(text,x1,y1,x2-x1,y2-y1))
    return sorted(boxes,key=lambda b:(b.y,b.x))

class BoxTracker:
    """Track stable labels on screen; discard removed labels immediately.

    Nearby matches retain a stable coordinate for tiny OCR jitter. Equal text at
    two different positions stays separate (e.g. independent menu columns).
    """
    def __init__(self, min_frames=2):
        self.min_frames=max(1,min_frames)
        self.previous=[]
    def push(self, boxes):
        current=[]
        available=list(self.previous)
        for b in boxes:
            matches=[]
            for i,(old,count) in enumerate(available):
                if exact_text(old.text) != exact_text(b.text):
                    continue
                distance=abs(old.x-b.x)+abs(old.y-b.y)
                if distance <= max(12, b.h*.8):
                    matches.append((distance,i,old,count))
            if matches:
                _,i,old,count=min(matches,key=lambda m:m[0])
                available.pop(i)
                if abs(old.x-b.x)<=3 and abs(old.y-b.y)<=3 and abs(old.w-b.w)<=4 and abs(old.h-b.h)<=3:
                    b=old
                current.append((b,count+1))
            else:
                current.append((b,1))
        self.previous=current
        return [b for b,n in current if n>=self.min_frames]

def _overlap(a,b):
    return max(0,min(a.x+a.w,b.x+b.w)-max(a.x,b.x))*max(0,min(a.y+a.h,b.y+b.h)-max(a.y,b.y))

def _same_place(a,b):
    return _overlap(a,b)>=.38*min(a.w*a.h,b.w*b.h)

class SmoothBoxTracker:
    """Hold only previously confirmed labels across short OCR misses.
    Confirm known labels immediately; require two observations for unknowns.
    Any conflicting label at the same place invalidates old text.
    """
    def __init__(self,min_frames=2,hold=.65,known=lambda _:False):
        self.min_frames=max(1,min_frames)
        self.hold=max(0,hold)
        self.known=known
        self.tracks=[]
    def push(self,boxes,now=None):
        now=time.monotonic() if now is None else now
        previous=list(self.tracks)
        current=[]
        matches=0
        for b in boxes:
            k=exact_text(b.text)
            candidates=[]
            for i,(old,count,seen,confirmed) in enumerate(previous):
                if exact_text(old.text)==k:
                    distance=abs(old.x-b.x)+abs(old.y-b.y)
                    if distance<=max(14,b.h):
                        candidates.append((distance,i,old,count,confirmed))
            if candidates:
                _,i,old,count,confirmed=min(candidates,key=lambda v:v[0])
                previous.pop(i); matches+=1
                if abs(old.x-b.x)<=4 and abs(old.y-b.y)<=4 and abs(old.w-b.w)<=6 and abs(old.h-b.h)<=4:
                    b=old
                count+=1
            else:
                count=1; confirmed=False
            confirmed=confirmed or count>=self.min_frames or self.known(b.text)
            current.append((b,count,now,confirmed))
        # A wholly changed menu is not an OCR dropout; don't leave ghost labels.
        # With one isolated changed HUD label, overlap still removes the old text.
        confirmed_now=[b for b,_,seen,confirmed in current if confirmed]
        scene_replaced=bool(confirmed_now and len(self.tracks)>=2 and matches==0)
        if not scene_replaced:
            for old,count,seen,confirmed in previous:
                if not confirmed or now-seen>self.hold:
                    continue
                if any(_same_place(old,new) and (confirmed_new or re.search(r"\d",old.text) or re.search(r"\d",new.text))
                       for new,_,_,confirmed_new in current):
                    continue
                current.append((old,count,seen,True))
        self.tracks=current
        return sorted([b for b,_,_,ok in current if ok],key=lambda b:(b.y,b.x))

class DirtyRegionOCR:
    """Refresh only changed screen regions; full scans remain the fallback.
    Compare a small sampled image, keep old detections outside the dirty core,
    and pad partial crops to avoid cutting text across tile boundaries.
    """
    def __init__(self,ocr,settings,full_every=2.0):
        self.ocr=ocr; self.settings=settings; self.full_every=full_every
        self.previous=None; self.sample=None; self.boxes=[]; self.last_full=-1e9
        self.mode="pełny"
    def _read(self,frame):
        return self.ocr.read_regions(frame,self.settings.confidence,self.settings.upscale)
    def _full(self,frame,sample,now):
        self.boxes=self._read(frame)
        self.last_full=now
        self.mode="pełny"
        return self._finish(frame,sample)
    def _finish(self,frame,sample):
        self.previous=frame
        self.sample=sample.copy()
        return self.boxes
    def update(self,frame,now=None):
        import numpy as np
        now=time.monotonic() if now is None else now
        h,w=frame.shape[:2]
        step=3 if max(h,w)>=900 else 2 if max(h,w)>=500 else 1
        sample=frame[::step,::step,:]
        if self.previous is None or self.previous.shape!=frame.shape:
            return self._full(frame,sample,now)
        # Exact identical frames incur no OCR work at all, even if a periodic
        # rescan is due. Exact check also catches changes between sampled pixels.
        if np.array_equal(frame,self.previous):
            self.mode="cache"
            return self.boxes
        if not self.settings.incremental or w<600 or h<300 or now-self.last_full>=self.full_every:
            return self._full(frame,sample,now)
        sh,sw=sample.shape[:2]
        nx=3 if w>=1100 else 2
        ny=3 if h>=850 else 2
        dirty=[]
        for iy in range(ny):
            for ix in range(nx):
                ax, bx=ix*sw//nx,(ix+1)*sw//nx
                ay, by=iy*sh//ny,(iy+1)*sh//ny
                cur=sample[ay:by,ax:bx]
                prev=self.sample[ay:by,ax:bx]
                # Detect localized text edits even if only a few sampled pixels
                # change. Ignore extremely slight color variation (periodic
                # full scan catches slow/subpixel changes).
                delta=np.abs(cur.astype(np.int16)-prev.astype(np.int16))
                if np.count_nonzero(np.max(delta,axis=2)>=6)>=2:
                    dirty.append((ax*step,ay*step,min(w,bx*step),min(h,by*step)))
        if not dirty:
            self.mode="cache"
            # Keep the older reference so multiple small changes accumulate.
            return self.boxes
        x1=min(r[0] for r in dirty); y1=min(r[1] for r in dirty)
        x2=max(r[2] for r in dirty); y2=max(r[3] for r in dirty)
        # Include existing labels crossing the edited tile boundary.
        for b in self.boxes:
            if b.x<x2 and b.x+b.w>x1 and b.y<y2 and b.y+b.h>y1:
                x1=min(x1,b.x); y1=min(y1,b.y)
                x2=max(x2,b.x+b.w); y2=max(y2,b.y+b.h)
        pad=max(45,min(120,w//12))
        cx1=max(0,x1-pad); cy1=max(0,y1-pad)
        cx2=min(w,x2+pad); cy2=min(h,y2+pad)
        if (cx2-cx1)*(cy2-cy1) >= .64*w*h:
            return self._full(frame,sample,now)
        found=self._read(frame[cy1:cy2,cx1:cx2].copy())
        def inside(b):
            return x1<=b.x+b.w/2<x2 and y1<=b.y+b.h/2<y2
        result=[b for b in self.boxes if not inside(b)]
        for b in found:
            absolute=TextBox(b.text,b.x+cx1,b.y+cy1,b.w,b.h)
            if inside(absolute):
                # If a detected line touches a cropped edge (not a real screen
                # edge), it might be truncated. Prefer a full scan.
                if (b.x<=2 and cx1>0) or (b.x+b.w>=cx2-cx1-2 and cx2<w):
                    return self._full(frame,sample,now)
                result.append(absolute)
        self.boxes=sorted(result,key=lambda b:(b.y,b.x))
        self.mode="fragment"
        return self._finish(frame,sample)

class MotionRegionOCR:
    """Optional fast scan on downsampled imagery, returning native coordinates.
    A small selected region keeps native pixels. The dirty scanner inside still
    skips identical frames and localized changes. No change to the original mode.
    """
    def __init__(self,ocr,settings):
        self.limit=settings.motion_limit
        self.settings=settings
        self.ocr=ocr
        self.inner=None
        self.shape=None
        self.mode="dynamiczny"
    def update(self,frame,now=None):
        h,w=frame.shape[:2]
        compact=motion_image(frame,self.limit)
        rh,rw=compact.shape[:2]
        if self.shape!=(h,w,rh,rw):
            cfg=replace(self.settings,upscale=1.0 if (h,w)!=(rh,rw) else self.settings.upscale)
            self.inner=DirtyRegionOCR(self.ocr,cfg,full_every=1.0)
            self.shape=(h,w,rh,rw)
        boxes=self.inner.update(compact,now)
        self.mode=f"dynamiczny {self.limit} · {self.inner.mode}"
        if (h,w)==(rh,rw):return boxes
        mapped=[]
        for b in boxes:
            x1,y1=round(b.x*w/rw),round(b.y*h/rh)
            x2,y2=min(w,round((b.x+b.w)*w/rw)),min(h,round((b.y+b.h)*h/rh))
            mapped.append(TextBox(b.text,x1,y1,max(1,x2-x1),max(1,y2-y1)))
        return mapped

class LatestOCRFeed:
    """Independent OCR thread: retain only the newest completed scan, not frames."""
    def __init__(self,scanner,settings,stop):
        self.scanner=scanner;self.settings=settings;self.stop=stop
        self.lock=threading.Lock()
        self.latest=None
        self.error=None
        self.thread=threading.Thread(target=self._run,daemon=True)
        self.thread.start()
    def _run(self):
        try:
            import numpy as np
            import mss
            left,top,w,h=self.settings.region
            # mss capture must be opened in the capturing thread on Windows.
            with mss.mss() as screen:
                while not self.stop.is_set():
                    started=time.monotonic()
                    frame=np.asarray(screen.grab({"left":left,"top":top,"width":w,"height":h}))[:,:,:3].copy()
                    raw=tuple(self.scanner.update(frame,started))
                    elapsed=time.monotonic()-started
                    if self.stop.is_set():break
                    with self.lock:
                        self.latest=(raw,self.scanner.mode,elapsed)
                    # Always read the current screen next. Never process a backlog of frames.
                    self.stop.wait(max(.005,self.settings.interval-elapsed))
        except Exception as exc:
            with self.lock:self.error=str(exc)[:400]
    def poll(self):
        with self.lock:
            if self.error:raise RuntimeError(self.error)
            result=self.latest
            self.latest=None
            return result

class LatestBatchQueue:
    """A replaceable worklist containing only untranslated items on screen.
    Old menu entries are discarded before inference; in-flight work is bounded.
    """
    def __init__(self):
        self.cv=threading.Condition()
        self.waiting=OrderedDict()
        self.inflight=set()
    def publish(self,items):
        with self.cv:
            self.waiting=OrderedDict((k,t) for k,t in items if k not in self.inflight)
            self.cv.notify_all()
    def take(self,stop,size=24):
        with self.cv:
            if not self.waiting and not stop.is_set():self.cv.wait(.1)
            if stop.is_set():return []
            batch=[]
            while self.waiting and len(batch)<size:
                k,text=self.waiting.popitem(last=False)
                self.inflight.add(k);batch.append((k,text))
            return batch
    def done(self,keys):
        with self.cv:
            self.inflight.difference_update(keys)
    def close(self):
        with self.cv:
            self.waiting.clear();self.cv.notify_all()

class BackgroundReview:
    def __init__(self,settings,stop):
        self.settings=settings
        self.stop=stop
        self.work=LatestBatchQueue()
        self.candidates=OrderedDict()
        self.ai=AICorrector(settings.ai_model,settings.disk_cache)
        self.error=""
        self.pending=0
        threading.Thread(target=self.worker,daemon=True).start()
    def get(self,text,base="",allow_new=True):
        base=base or ""
        cfg=self.settings
        if not should_correct(text,base,cfg.ai_model) or glossary_translate(text,cfg.source,cfg.target) is not None:
            return base
        value=self.ai.lookup(text,base,cfg.source,cfg.target)
        if value is not None:return value
        if allow_new:
            self.candidates.setdefault((text,base),(text,base))
        return base
    def cached_fallback(self,text):
        cfg=self.settings
        return self.ai.lookup(text,"",cfg.source,cfg.target)
    def publish(self):
        # New screen replaces queued work. Short batches avoid long delays.
        self.pending=len(self.candidates)
        self.work.publish(list(self.candidates.items())[:80])
    def worker(self):
        failed={}
        while not self.stop.is_set():
            batch=self.work.take(self.stop,1 if self.settings.ai_model in TRANSLATION_MODELS else 2)
            if not batch:continue
            now=time.monotonic()
            keys=[k for k,_ in batch]
            pairs=[p for k,p in batch if now-failed.get(k,-100)>12]
            try:
                if pairs:
                    result=self.ai.correct_batch(pairs,self.settings.source,self.settings.target)
                    self.error=self.ai.error
                    for pair,value in zip(pairs,result):
                        if value is None:failed[pair]=time.monotonic()
                    if len(failed)>1000:failed={k:t for k,t in failed.items() if now-t<12}
            except Exception as exc:
                self.error=str(exc)[:240]
                for pair in pairs:failed[pair]=time.monotonic()
            finally:self.work.done(keys)
            if self.error:self.stop.wait(2)
            elif not pairs:self.stop.wait(.3)
    def close(self):
        self.work.close()

def make_review(settings,stop):
    if settings.ai_enabled and settings.backend=="offline" and settings.source!=settings.target:
        return BackgroundReview(settings,stop)
    return None

class MotionSubtitleReader:
    def __init__(self,ocr,settings):
        self.ocr=ocr;self.settings=settings
        self.previous=None;self.text=""
        self.mode="dynamiczny"
    def update(self,frame,now=None):
        import numpy as np
        image=motion_image(frame,self.settings.motion_limit)
        if self.previous is not None and np.array_equal(image,self.previous):
            self.mode="cache"
        else:
            self.text=self.ocr.read(image,self.settings.confidence,1.0 if image.shape!=frame.shape else self.settings.upscale)
            self.previous=image
            self.mode="dynamiczny"
        return (self.text,)

def capture_motion_subtitles(settings,stop,send,translator):
    """Newest subtitle only; neither OCR nor translation waits for the other."""
    review=make_review(settings,stop)
    work=LatestBatchQueue()
    results=queue.Queue()
    def worker():
        while not stop.is_set():
            batch=work.take(stop,1)
            if not batch:continue
            k,text=batch[0]
            try:
                value=translator.translate(text,settings.source,settings.target,settings.backend)
                results.put((k,text,value,None))
            except Exception as exc:
                results.put((k,text,None,str(exc)[:240]))
            finally:work.done([k])
    try:
        send("status","Ładowanie dynamicznego OCR…")
        feed=LatestOCRFeed(MotionSubtitleReader(OCR(),settings),settings,stop)
        threading.Thread(target=worker,daemon=True).start()
        stability=StableText(1,blank_hold=.35,similarity=1.0)
        recent=RecentSubtitleMemory(lambda text: translator.fast(text,settings.source,settings.target,settings.backend) is not None
            or (review is not None and review.cached_fallback(text) is not None)) if settings.suppress_repeats else None
        active=None;draft=None;shown=None;failure=None;last_warning=None;scan_ms=0
        while not stop.is_set():
            snapshot=feed.poll()
            if snapshot is not None:
                rows,mode,elapsed=snapshot
                scan_ms=round(elapsed*1000)
                text=rows[0]
                if recent:text=recent.resolve(text,time.monotonic())
                event=stability.push(text,time.monotonic())
                if event=="clear":
                    active=draft=shown=failure=None
                    send("clear",None)
                elif event=="new":
                    active=text;shown=failure=None
                    draft=translator.fast(active,settings.source,settings.target,settings.backend)
                    if draft is None:send("clear",None)
                    send("ocr",text)
            # Ignore a late result if a different subtitle has appeared in the meantime.
            while True:
                try:k,text,value,error=results.get_nowait()
                except queue.Empty:break
                if text!=active:continue
                if value:draft=value
                elif error:
                    failure=error
                    send("translation_error",error)
            if review:review.candidates.clear()
            if active:
                if draft is None and failure is None:
                    draft=translator.fast(active,settings.source,settings.target,settings.backend)
                cached_fallback=review.cached_fallback(active) if review and draft is None else None
                if draft is None and failure is None and cached_fallback is None:
                    work.publish([(active,active)])
                else:work.publish([])
                output=draft or cached_fallback
                if review and (draft or failure) and cached_fallback is None:
                    output=review.get(active,draft or "") or draft
                if output and output!=shown:
                    send("refined" if shown else "result",(active,output))
                    shown=output
                    send("status",f"Dynamiczny OCR · ~{scan_ms} ms")
            else:work.publish([])
            if review:
                review.publish()
                if review.error!=last_warning:
                    last_warning=review.error
                    if last_warning:send("menu_warning",last_warning)
            stop.wait(.015)
    except Exception as exc:
        send("fatal",str(exc)[:400])
    finally:
        stop.set();work.close()
        if review:review.close()
        send("finished",None)

def capture_menu_loop(settings,stop,send,translator):
    """Continuous spatial OCR plus current-screen neural translation batches."""
    work=LatestBatchQueue()
    outcomes=queue.Queue()
    errors={}
    review=make_review(settings,stop)
    def translate_worker():
        # No model initialization for a screen whose translations are all
        # cached. Load weights on the first truly unknown batch; OCR continues
        # in its own thread while the model initializes.
        first=True
        while not stop.is_set():
            batch=work.take(stop,(8 if first else 24) if settings.backend=="offline" else 1)
            if not batch:
                first=True
                continue
            first=False
            keys,texts=zip(*batch)
            try:
                if settings.backend=="offline":
                    results=translator.translate_many(texts,settings.source,settings.target,"offline")
                else:
                    results=[translator.translate(texts[0],settings.source,settings.target,settings.backend)]
                if len(results)!=len(keys): raise TranslationError("Niekompletna paczka modelu.")
                for k,value in zip(keys,results):
                    outcomes.put((k,None if value else "Model nie przetłumaczył tego fragmentu; spróbuję ponownie."))
            except Exception as exc:
                for k in keys:outcomes.put((k,str(exc)[:240]))
            finally:
                work.done(keys)

    try:
        import numpy as np
        import mss
        send("status","Ładowanie OCR i modelu interfejsu…")
        # Warm the model in parallel with OCR initialization.
        if settings.backend!="demo":
            threading.Thread(target=translate_worker,daemon=True).start()
        ocr=OCR()
        left,top,width,height=settings.region
        motion=bool(settings.motion_limit)
        tracker=SmoothBoxTracker(1 if motion else settings.stable_frames,min(.18,settings.menu_hold) if motion else settings.menu_hold,lambda text: translator.fast(text,settings.source,settings.target,settings.backend) is not None)
        recent=RecentLabelMemory(lambda text: translator.fast(text,settings.source,settings.target,settings.backend) is not None
            or (review is not None and review.cached_fallback(text) is not None)) if settings.suppress_repeats else None
        scanner=MotionRegionOCR(ocr,settings) if motion else DirtyRegionOCR(ocr,settings,full_every=1.5)
        feed=LatestOCRFeed(scanner,settings,stop) if motion else None
        last_payload=None;last_status=None
        raw=boxes=None; scan_mode="";scan_ms=0
        with (nullcontext(None) if feed else mss.mss()) as screen:
            while not stop.is_set():
                started=time.monotonic()
                if feed:
                    snapshot=feed.poll()
                    if snapshot is not None:
                        raw,scan_mode,elapsed=snapshot
                        scan_ms=round(elapsed*1000)
                        if recent:raw=recent.resolve(raw,time.monotonic())
                        boxes=tracker.push(raw,time.monotonic())
                    if raw is None:
                        stop.wait(.015)
                        continue
                else:
                    frame=np.array(screen.grab({"left":left,"top":top,"width":width,"height":height}))[:,:,:3].copy()
                    raw=scanner.update(frame,started)
                    if recent:raw=recent.resolve(raw,time.monotonic())
                    boxes=tracker.push(raw,time.monotonic())
                    scan_mode=scanner.mode
                if stop.is_set():break
                now=time.monotonic()
                while True:
                    try:k,error=outcomes.get_nowait()
                    except queue.Empty:break
                    if error:errors[k]=(now,error)
                    else:errors.pop(k,None)
                translations=[]; missing=0; finished=0
                needed=OrderedDict(); current_error=None
                memo={}
                if review:review.candidates.clear()
                def fast(text):
                    if text not in memo:
                        memo[text]=translator.fast(text,settings.source,settings.target,settings.backend)
                    return memo[text]
                # Put first detections directly into the model queue, even
                # before the overlay's two-frame visual confirmation.
                for b in raw:
                    k=clean(b.text).casefold()
                    translated=fast(b.text)
                    if translated is not None or settings.backend=="demo":continue
                    if review and review.cached_fallback(b.text) is not None:continue
                    if k in errors and now-errors[k][0]<8:
                        current_error=errors[k][1];continue
                    needed.setdefault(k,b.text)
                # Retain short OCR-dropout labels in the visible translation pass.
                for b in boxes:
                    k=clean(b.text).casefold()
                    translated=fast(b.text)
                    if review:
                        if translated is not None:
                            translated=review.get(b.text,translated)
                        else:
                            # Only ask AI for a missing base after a model failure.
                            translated=review.get(b.text,"",allow_new=k in errors) or None
                    if translated is not None:
                        finished+=1
                        if clean(translated).casefold()!=k:
                            translations.append((b,translated))
                        continue
                    missing+=1
                    if settings.backend=="demo":continue
                    if k in errors and now-errors[k][0]<8:
                        current_error=errors[k][1];continue
                    needed.setdefault(k,b.text)
                # Fast labels first, but still process every queued fragment.
                work.publish(sorted(needed.items(),key=lambda row:len(row[1])))
                if review:review.publish()
                # Do not keep errors forever when menus change.
                if len(errors)>2000:
                    errors={k:v for k,v in errors.items() if now-v[0]<15}
                payload=(tuple(translations),tuple(boxes),missing)
                if payload!=last_payload:
                    send("menu",payload);last_payload=payload
                status=f"Interfejs · {finished}/{len(boxes)} gotowe · {scan_mode}"
                if motion:status+=f" · OCR ~{int(round(scan_ms/10)*10)} ms"
                if recent and recent.reused:status+=f" · powt.: {recent.reused}"
                if settings.backend=="offline":
                    status+=f" · {translator.device_label}"
                if settings.backend=="demo" and missing:status+=f" · {missing} poza słownikiem"
                elif needed:status+=f" · {len(needed)} w kolejce"
                elif current_error:status+=" · sprawdź model offline"
                if review:
                    if review.error:
                        status+=" · AI niedostępne"
                        current_error=current_error or review.error
                    elif review.pending:status+=" · korekta AI w tle"
                    else:status+=" · AI włączone"
                if settings.disk_cache and settings.backend=="offline":
                    base_disk=getattr(translator,"disk",None)
                    ai_disk=getattr(review.ai,"disk",None) if review else None
                    storage_error=getattr(base_disk,"last_error","") or getattr(ai_disk,"last_error","")
                    if storage_error:
                        status+=" · błąd pamięci"
                        current_error=current_error or ("Błąd bazy tłumaczeń: "+storage_error)
                statusdata=(status,current_error)
                if statusdata!=last_status:
                    send("status",status)
                    if current_error:send("menu_warning",current_error)
                    last_status=statusdata
                # Fast result/UI tick while the independent OCR scan is running.
                stop.wait(.015 if feed else max(.015,settings.interval-(time.monotonic()-started)))
    except Exception as exc:
        send("fatal",str(exc)[:400])
    finally:
        stop.set();work.close()
        if review:review.close()
        send("finished",None)
