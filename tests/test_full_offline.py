import os,sys,types,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
from offline_engine import OfflineBatchEngine, OfflineError, language_route, split_tokens, LocalTranslationCache
from engine import Translator, LatestBatchQueue, Settings, parse_regions, TextBox, OCR, capture_menu_loop
from menu_overlay import wrap_words,room_for_full_text
from types import SimpleNamespace
import numpy as np

def pkg(a,b,prefix=""):
    return SimpleNamespace(type="translate",from_code=a,to_code=b,target_prefix=prefix,package_path="unused")

class FakeTokenizer:
    def encode(self,text): return text.split()
    def decode(self,tokens): return " ".join(tokens)

class FakeCT2:
    def __init__(self,fail=False): self.calls=[];self.fail=fail
    def translate_batch(self,items,**kwargs):
        self.calls.append((items,kwargs))
        if self.fail:raise RuntimeError("CUDA library unavailable")
        prefix=(kwargs.get("target_prefix") or [[]])[0]
        return [SimpleNamespace(hypotheses=[prefix+[f"PL:{t}" for t in seq]]) for seq in items]

class FakeEngine:
    def __init__(self,preference="cpu"):
        self.preference=preference;self.device_label="FAKE";self.calls=[]
    def translate(self,texts,source,target):
        self.calls.append(list(texts))
        return ["Przetłumaczono "+t for t in texts]
    def warm(self,*args):return self.device_label

class FullTests(unittest.TestCase):
    def test_direct_and_pivot_route(self):
        packages=[pkg("en","pl"),pkg("pl","en"),pkg("en","es")]
        self.assertEqual([(p.from_code,p.to_code) for p in language_route(packages,"en","pl")],[("en","pl")])
        self.assertEqual([(p.from_code,p.to_code) for p in language_route(packages,"pl","es")],[("pl","en"),("en","es")])
        with self.assertRaises(OfflineError):language_route(packages,"es","pl")
    def test_batch_and_prefix(self):
        p=pkg("en","pl","__pl__")
        model=FakeCT2()
        engine=OfflineBatchEngine(package_provider=lambda:[p],model_factory=lambda p,d:(model,FakeTokenizer(),"CPU INT8"))
        results=engine.translate(["first phrase","second phrase","third"],"en","pl")
        self.assertEqual(results,["PL:first PL:phrase","PL:second PL:phrase","PL:third"])
        self.assertEqual(len(model.calls),1)
        self.assertEqual(len(model.calls[0][0]),3)
        self.assertEqual(model.calls[0][1]["beam_size"],1)
        self.assertEqual(model.calls[0][1]["target_prefix"],[["__pl__"]]*3)
    def test_long_text_no_input_truncation(self):
        source=" ".join(f"word{i}" for i in range(650))
        model=FakeCT2()
        engine=OfflineBatchEngine(package_provider=lambda:[pkg("en","pl")],model_factory=lambda p,d:(model,FakeTokenizer(),"CPU INT8"))
        result=engine.translate([source],"en","pl")[0]
        self.assertEqual(result.split(),["PL:"+x for x in source.split()])
        self.assertGreater(len(model.calls[0][0]),1)
        self.assertEqual(sum(len(x) for x in model.calls[0][0]),650)
    def test_cuda_inference_failure_falls_back_cpu(self):
        models=[]
        def factory(p,device):
            m=FakeCT2(fail=device=="gpu");models.append((device,m))
            return m,FakeTokenizer(),"CUDA INT8/FP16" if device=="gpu" else "CPU INT8"
        e=OfflineBatchEngine("gpu",package_provider=lambda:[pkg("en","pl")],model_factory=factory)
        self.assertEqual(e.translate(["hello"],"en","pl"),["PL:hello"])
        self.assertEqual([x[0] for x in models],["gpu","cpu"])
        self.assertEqual(e.device_label,"CPU INT8")
    def test_dictionary_plus_neural_batch_and_repeat(self):
        model=FakeEngine()
        t=Translator(offline_factory=lambda p:model)
        words=["Settings","An entirely new line of story.","Inventory","An entirely new line of story.","A second unknown line."]
        result=t.translate_many(words,"en","pl","offline")
        self.assertEqual(result[0],"Ustawienia");self.assertEqual(result[2],"Ekwipunek")
        self.assertEqual(len(model.calls),1)
        self.assertEqual(model.calls[0],[words[1],words[4]])
        self.assertEqual(result,t.translate_many(words,"en","pl","offline"))
        self.assertEqual(len(model.calls),1)
    def test_persistent_cache_survives_restart_no_model_needed(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{"LOCALAPPDATA":d}):
            text="A completely new phrase from a fictional game."
            model=FakeEngine()
            t=Translator(offline_factory=lambda p:model)
            t.configure_offline("cpu",True)
            result=t.translate_many([text],"en","pl","offline")
            self.assertEqual(len(model.calls),1)
            t.disk.close()
            # A fresh instance, with no working model, can still translate.
            def forbidden(_):raise AssertionError("Model should not be loaded on a persistent cache hit")
            t2=Translator(offline_factory=forbidden)
            t2.configure_offline("cpu",True)
            self.assertEqual(result,t2.translate_many([text],"en","pl","offline"))
            self.assertEqual(result[0],t2.fast(text,"en","pl","offline"))
            self.assertIsNone(t2.fast(text,"en","es","offline"))
            t2.disk.close()
    def test_disk_disabled_no_file(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{"LOCALAPPDATA":d}):
            t=Translator(offline_factory=lambda _:FakeEngine())
            t.configure_offline("cpu",False)
            t.translate_many(["Unseen original description."],"en","pl","offline")
            self.assertFalse((Path(d)/"GameLingo").exists())
    def test_latest_queue_discards_old(self):
        q=LatestBatchQueue();stop=threading.Event()
        q.publish([("a","A"),("b","B"),("c","C")])
        self.assertEqual(q.take(stop,1),[("a","A")])
        q.publish([("a","A"),("d","D"),("e","E")])
        self.assertEqual(q.take(stop,24),[("d","D"),("e","E")])
        q.done(["a","d","e"])
        q.publish([("e","E")])
        self.assertEqual(q.take(stop,24),[("e","E")])
    def test_ocr_no_previous_caps(self):
        polygon=[[0,0],[100,0],[100,20],[0,20]]
        long_text="A very long interface description. "*30
        detections=[(polygon,long_text+str(i),.99) for i in range(301)]
        boxes=parse_regions(detections,.36,1,1,1920,1080)
        self.assertEqual(len(boxes),301)
        self.assertGreater(len(boxes[0].text),250)
        self.assertTrue(boxes[-1].text.endswith("300"))
    def test_high_resolution_tiles_preserve_coordinates(self):
        o=OCR.__new__(OCR)
        shapes=[]
        def regions(frame,confidence,upscale):
            shapes.append(frame.shape[:2]);return [TextBox("Setting",100,80,40,20)]
        o._regions=regions
        boxes=o.read_regions(np.zeros((1600,2400,3),np.uint8),.4,1)
        self.assertEqual(len(shapes),4)
        self.assertTrue(all(h<1600 and w<2400 for h,w in shapes))
        self.assertTrue(boxes)
        self.assertTrue(all(b.x>=0 and b.y>=0 for b in boxes))
    def test_wrap_full_sentence(self):
        sentence="To jest dłuższy opis przedmiotu w ekwipunku."
        rendered=wrap_words(sentence,len,15)
        self.assertEqual(" ".join(rendered),sentence)
        self.assertTrue(all(len(line)<=15 for line in rendered))
        b=TextBox("Text",10,10,40,18);neighbor=TextBox("Other",100,10,40,18)
        lower=TextBox("Below",10,80,60,18)
        x,y,w,h=room_for_full_text(b,[b,neighbor,lower],200,150)
        self.assertLessEqual(x+w,neighbor.x-3);self.assertLessEqual(y+h,lower.y-2)
    def test_full_interface_model_queue_many_unknown_labels(self):
        stop=threading.Event()
        class Screen:
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def grab(self,_):return np.zeros((600,800,4),dtype=np.uint8)
        class StubOCR:
            def read_regions(self,*args):
                return [TextBox(f"Fictional unknown narrative label number {i}.",3,5+i*14,230,12) for i in range(30)]
        model=FakeEngine();t=Translator(offline_factory=lambda _:model)
        events=[]
        def send(kind,payload):
            events.append((kind,payload))
            if kind=="menu" and len(payload[0])==30: stop.set()
        timer=threading.Timer(3,stop.set);timer.start()
        try:
            with patch.dict(sys.modules,{"mss":types.SimpleNamespace(mss=Screen)}),patch("engine.OCR",StubOCR):
                capture_menu_loop(Settings((0,0,800,600),backend="offline",interval=.04,stable_frames=1),stop,send,t)
        finally:timer.cancel()
        results=[value for event,value in events if event=="menu"]
        self.assertEqual(len(results[-1][0]),30)
        self.assertEqual(sum(len(x) for x in model.calls),30)
        self.assertLess(len(model.calls),30)
        self.assertFalse(any(event=="fatal" for event,_ in events))

if __name__=="__main__":unittest.main()
