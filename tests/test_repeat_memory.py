import os,sys,types,threading,time,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
import numpy as np
from repeat_memory import optical_repeat, RecentLabelMemory, RecentSubtitleMemory
from engine import (TextBox, Translator, Settings, StableText, SmoothBoxTracker,
                    capture_menu_loop)
from offline_engine import LocalTranslationCache
from ai_engine import AICorrector

class RepeatTests(unittest.TestCase):
    def test_only_optical_confusions(self):
        self.assertTrue(optical_repeat("Inventory","lnventory"))
        self.assertTrue(optical_repeat("Return to the ancient shrine.","Retum to the ancient shrine."))
        self.assertFalse(optical_repeat("Open the northern gate.","Close the northern gate."))
        self.assertFalse(optical_repeat("Ammo: 30","Ammo: 29"))
        self.assertFalse(optical_repeat("Health: 1.5","Health: 1/5"))
        self.assertFalse(optical_repeat("Press I to open inventory","Press L to open inventory"))
        self.assertFalse(optical_repeat("Collect 4 ancient relics.","Coliect 4 ancient relics."))
        self.assertFalse(optical_repeat("Use {item} now","Use {ltem} now"))
    def test_label_alias_requires_same_location_and_existing_translation(self):
        a=TextBox("Inventory",30,30,100,20)
        b=TextBox("lnventory",32,30,100,20)
        memory=RecentLabelMemory(lambda t:t=="Inventory")
        self.assertEqual(memory.resolve([a],0),[a])
        self.assertEqual(memory.resolve([b],.1)[0].text,"Inventory")
        self.assertEqual(memory.reused,1)
        distant=TextBox("lnventory",330,30,100,20)
        self.assertEqual(memory.resolve([distant],.2),[distant])
        memory=RecentLabelMemory(lambda _:False)
        memory.resolve([a],0)
        self.assertEqual(memory.resolve([b],.1),[b])
    def test_real_known_variant_and_timeout_are_not_suppressed(self):
        a=TextBox("Inventory",30,30,100,20)
        b=TextBox("lnventory",30,30,100,20)
        memory=RecentLabelMemory(lambda _:True)
        memory.resolve([a],0)
        self.assertEqual(memory.resolve([b],.1),[b])
        memory=RecentLabelMemory(lambda t:t=="Inventory")
        memory.resolve([a],0)
        self.assertEqual(memory.resolve([b],1)[0].text,"Inventory")
        self.assertEqual(memory.resolve([b],1.9)[0].text,"Inventory")
        self.assertEqual(memory.resolve([b],2.1),[b])
    def test_subtitle_reuses_only_recent_known_original(self):
        s=RecentSubtitleMemory(lambda t:t=="Return to the ancient shrine.")
        a="Return to the ancient shrine."
        b="Retum to the ancient shrine."
        self.assertEqual(s.resolve(a,0),a)
        self.assertEqual(s.resolve(b,.1),a)
        self.assertEqual(s.resolve(b,2.1),b)
        self.assertEqual(s.resolve("",2.2),"")
        self.assertEqual(s.resolve(b,2.3),b)
    def test_numeric_punctuation_is_not_stale(self):
        a=TextBox("Health: 1.5",5,5,100,20)
        b=TextBox("Health: 1/5",5,5,100,20)
        t=SmoothBoxTracker(1,.65,known=lambda _:True)
        self.assertEqual(t.push([a],0),[a])
        self.assertEqual(t.push([b],.1),[b])
        stable=StableText(1)
        self.assertEqual(stable.push(a.text,0),"new")
        self.assertEqual(stable.push(b.text,.1),"new")
        self.assertEqual(stable.push("Health: 2/5",.2),"new")
    def test_parallel_translation_calls_use_model_once(self):
        started=threading.Event()
        release=threading.Event()
        calls=[]
        results=[]
        class LocalModel:
            preference="cpu";device_label="FAKE"
            def translate(self,texts,*args):
                calls.extend(texts);started.set();release.wait(1)
                return ["Fikcyjna misja."]*len(texts)
        t=Translator(offline_factory=lambda _:LocalModel())
        text="An unfamiliar story from the remote foothills."
        def go():results.append(t.translate(text,"en","pl","offline"))
        first=threading.Thread(target=go);second=threading.Thread(target=go)
        first.start();self.assertTrue(started.wait(1));second.start()
        time.sleep(.025);release.set()
        first.join(1);second.join(1)
        self.assertEqual(results,["Fikcyjna misja."]*2)
        self.assertEqual(calls,[text])
    def test_translated_ocr_variant_never_sent_to_model_or_database(self):
        stop=threading.Event()
        first_done=threading.Event()
        variant_seen=threading.Event()
        calls=[];events=[]
        a="Return to the unknown ancient shrine."
        b="Retum to the unknown ancient shrine."
        class Screen:
            def __init__(self):self.n=0
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def grab(self,_):
                self.n+=1;return np.full((300,640,4),self.n%2*255,np.uint8)
        class StubOCR:
            def read_regions(self,*args):
                if first_done.is_set():
                    variant_seen.set()
                    return [TextBox(b,10,10,240,20)]
                return [TextBox(a,10,10,240,20)]
        class LocalModel:
            preference="cpu";device_label="FAKE"
            def translate(self,texts,*args):
                calls.extend(texts)
                return ["Wróć do nieznanej pradawnej świątyni."]*len(texts)
        def send(kind,payload):
            events.append((kind,payload))
            if kind=="menu" and payload[0]:first_done.set()
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{"LOCALAPPDATA":d}):
            translator=Translator(offline_factory=lambda _:LocalModel())
            translator.configure_offline("cpu",True)
            timer=threading.Timer(.5,stop.set);timer.start()
            try:
                with patch.dict(sys.modules,{"mss":types.SimpleNamespace(mss=Screen)}),patch("engine.OCR",StubOCR):
                    capture_menu_loop(Settings((0,0,640,300),backend="offline",interval=.02,motion_limit=960,disk_cache=True),stop,send,translator)
                self.assertTrue(first_done.is_set());self.assertTrue(variant_seen.is_set())
                self.assertEqual(calls,[a])
                self.assertIsNotNone(translator.disk.get("en","pl",a.casefold()))
                self.assertIsNone(translator.disk.get("en","pl",b.casefold()))
                self.assertFalse(any(k=="fatal" for k,p in events))
            finally:timer.cancel();translator.disk.close()
    def test_two_ai_sessions_recheck_shared_disk_before_inference(self):
        started=threading.Event();release=threading.Event();calls=[];results=[]
        original="An unfamiliar story from the remote foothills."
        draft="Nieznana historia z odległych wzgórz."
        corrected="Nieznana opowieść z odległych wzgórz."
        class Client:
            def generate(self,pairs,*args):
                calls.extend(pairs);started.set();release.wait(1)
                return [corrected for _ in pairs]
        with tempfile.TemporaryDirectory() as d:
            path=os.path.join(d,"db.sqlite3")
            first=AICorrector(client=Client(),path=path)
            second=AICorrector(client=Client(),path=path)
            # Prime a negative memo in the second session: after the first request,
            # it must check the actual database before starting another generation.
            self.assertIsNone(second.lookup(original,draft,"en","pl"))
            def go(ai):results.append(ai.correct_batch([(original,draft)],"en","pl"))
            a=threading.Thread(target=go,args=(first,));b=threading.Thread(target=go,args=(second,))
            a.start();self.assertTrue(started.wait(1));b.start()
            time.sleep(.025);release.set()
            a.join(1);b.join(1)
            self.assertEqual(calls,[(original,draft)])
            self.assertEqual(results,[[corrected],[corrected]])
            first.disk.close();second.disk.close()

    def test_exact_ai_fallback_skips_argos_from_existing_database(self):
        stop=threading.Event();calls=[];events=[]
        original="An unfamiliar story from the remote foothills."
        fallback="Nieznana historia z odległych wzgórz."
        class Screen:
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def grab(self,_):return np.zeros((300,640,4),np.uint8)
        class OCR:
            def read_regions(self,*args):return [TextBox(original,10,10,240,20)]
        class NoAI:
            def generate(self,*args):calls.append("AI");raise AssertionError()
        def factory(_):calls.append("Argos");raise AssertionError()
        def send(kind,payload):
            events.append((kind,payload))
            if kind=="menu" and payload[0] and payload[0][0][1]==fallback:stop.set()
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{"LOCALAPPDATA":d}):
            ai=AICorrector(client=NoAI())
            ai.disk.put_many("qwen3:0.6b:en","pl",[(ai.cache_key(original,""),fallback)])
            ai.disk.close()
            translator=Translator(offline_factory=factory)
            translator.configure_offline("cpu",True)
            timer=threading.Timer(1,stop.set);timer.start()
            try:
                with patch.dict(sys.modules,{"mss":types.SimpleNamespace(mss=Screen)}),patch("engine.OCR",OCR),patch("engine.AICorrector",side_effect=lambda *a:AICorrector(persist=True,client=NoAI())):
                    capture_menu_loop(Settings((0,0,640,300),backend="offline",interval=.02,motion_limit=960,disk_cache=True,ai_enabled=True),stop,send,translator)
                self.assertTrue(any(k=="menu" and p[0] and p[0][0][1]==fallback for k,p in events))
                self.assertEqual(calls,[])
            finally:timer.cancel();translator.disk.close()

if __name__=="__main__":unittest.main()
