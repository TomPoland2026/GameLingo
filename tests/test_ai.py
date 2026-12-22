import os,sys,types,tempfile,threading,unittest,time,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
from ai_engine import AICorrector,OllamaLocal,AIError,safe_candidate,should_correct
from engine import Settings,Translator,capture_menu_loop,TextBox
import numpy as np

ORIGINAL="Recover 3 ancient relics before the storm arrives."
DRAFT="Odzyskaj 3 stare relikwie zanim nadejdzie burza."
CORRECT="Odzyskaj 3 pradawne relikwie, zanim nadejdzie burza."
class FakeClient:
    def __init__(self,result=CORRECT):self.n=0;self.result=result
    def generate(self,pairs,source,target):
        self.n+=1
        if isinstance(self.result,Exception):raise self.result
        return [self.result for _ in pairs]

class AITests(unittest.TestCase):
    def test_candidate_constraints(self):
        self.assertEqual(safe_candidate(ORIGINAL,DRAFT,CORRECT),CORRECT)
        self.assertIsNone(safe_candidate(ORIGINAL,DRAFT,CORRECT.replace("3","4")))
        self.assertIsNone(safe_candidate("Press E to retrieve {item}.","Naciśnij E, aby zabrać {item}.","Naciśnij F, aby zabrać {item}."))
        self.assertIsNone(safe_candidate("Use [F2] to open {menu}.","","Otwórz menu"))
        self.assertIsNone(safe_candidate(ORIGINAL,DRAFT,""))
        self.assertIsNone(safe_candidate(ORIGINAL,DRAFT,"Tłumaczenie: "+CORRECT))
    def test_skip_short_and_too_long(self):
        self.assertFalse(should_correct("Settings","Ustawienia"))
        self.assertTrue(should_correct(ORIGINAL,DRAFT))
        self.assertTrue(should_correct("Unfamiliar",""))
        self.assertFalse(should_correct("long "*500,""))
    def test_cache_survives_restart_and_model_isolated(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"ai.sqlite3"
            client=FakeClient();a=AICorrector(client=client,path=path)
            self.assertIsNone(a.lookup(ORIGINAL,DRAFT,"en","pl"))
            self.assertEqual(a.correct_batch([(ORIGINAL,DRAFT)],"en","pl"),[CORRECT])
            self.assertEqual(a.correct_batch([(ORIGINAL,DRAFT)],"en","pl"),[CORRECT])
            self.assertEqual(client.n,1);a.disk.close()
            absent=FakeClient(AIError("offline"));b=AICorrector(client=absent,path=path)
            self.assertEqual(b.lookup(ORIGINAL,DRAFT,"en","pl"),CORRECT)
            self.assertEqual(b.correct_batch([(ORIGINAL,DRAFT)],"en","pl"),[CORRECT])
            self.assertEqual(absent.n,0);b.disk.close()
            c=AICorrector("qwen3:1.7b",client=absent,path=path)
            self.assertIsNone(c.lookup(ORIGINAL,DRAFT,"en","pl"))
            c.disk.close()
    def test_invalid_revision_keeps_base(self):
        a=AICorrector(persist=False,client=FakeClient("Odzyskaj 4 relikwie."))
        self.assertEqual(a.correct_batch([(ORIGINAL,DRAFT)],"en","pl"),[DRAFT])
        self.assertEqual(a.lookup(ORIGINAL,DRAFT,"en","pl"),DRAFT)
    def test_network_failure_does_not_cache(self):
        client=FakeClient(AIError("model missing"))
        a=AICorrector(persist=False,client=client)
        self.assertEqual(a.correct_batch([(ORIGINAL,DRAFT)],"en","pl"),[None])
        self.assertIn("model missing",a.error)
        client.result=CORRECT
        self.assertEqual(a.correct_batch([(ORIGINAL,DRAFT)],"en","pl"),[CORRECT])
    def test_fallback_with_no_draft(self):
        a=AICorrector(persist=False,client=FakeClient())
        self.assertEqual(a.correct_batch([(ORIGINAL,"")],"en","pl"),[CORRECT])
    def test_json_request_and_no_thinking(self):
        client=OllamaLocal()
        with patch.object(client,"request",side_effect=[
          {"models":[{"name":"qwen3:0.6b"}]},
          {"response":json.dumps({"translations":[{"i":0,"text":CORRECT}]})}]) as req:
            self.assertEqual(client.generate([(ORIGINAL,DRAFT)],"en","pl"),[CORRECT])
            self.assertEqual(req.call_args_list[0].args[0],"/api/tags")
            payload=req.call_args_list[1].args[1]
            self.assertFalse(payload["think"]);self.assertFalse(payload["stream"])
            self.assertEqual(payload["keep_alive"],"10m")
    def test_malformed_and_duplicate_results(self):
        client=OllamaLocal()
        client.checked=time.monotonic()
        with patch.object(client,"request",return_value={"response":json.dumps({"translations":[{"i":0,"text":"a"},{"i":0,"text":"b"}]})}):
            self.assertEqual(client.generate([(ORIGINAL,DRAFT)],"en","pl"),[None])
        with patch.object(client,"request",return_value={"response":"not json"}):
            with self.assertRaises(AIError):client.generate([(ORIGINAL,DRAFT)],"en","pl")
    def test_menu_shows_base_before_background_correction(self):
        stop=threading.Event()
        base_seen=threading.Event()
        events=[]
        class Screen:
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def grab(self,_):return np.zeros((300,640,4),dtype=np.uint8)
        class StubOCR:
            def read_regions(self,*args):return [TextBox(ORIGINAL,5,5,300,18),TextBox("Settings",5,40,90,18)]
        class LocalModel:
            preference="cpu";device_label="FAKE"
            def translate(self,texts,*args):return [DRAFT for _ in texts]
        class Delayed(FakeClient):
            def generate(self,pairs,*args):
                base_seen.wait(1)
                time.sleep(.04)
                return super().generate(pairs,*args)
        fake=Delayed()
        def send(kind,payload):
            events.append((kind,payload))
            if kind=="menu":
                visible=dict((b.text,t) for b,t in payload[0])
                if visible.get(ORIGINAL)==DRAFT:base_seen.set()
                if visible.get(ORIGINAL)==CORRECT:stop.set()
        timer=threading.Timer(3,stop.set);timer.start()
        try:
            with patch.dict(sys.modules,{"mss":types.SimpleNamespace(mss=Screen)}),patch("engine.OCR",StubOCR),patch("engine.AICorrector",side_effect=lambda *a:AICorrector(persist=False,client=fake)):
                capture_menu_loop(Settings((0,0,640,300),backend="offline",interval=.03,stable_frames=1,ai_enabled=True),stop,send,Translator(offline_factory=lambda _:LocalModel()))
        finally:timer.cancel()
        results=[dict((b.text,t) for b,t in payload[0]) for kind,payload in events if kind=="menu"]
        self.assertTrue(base_seen.is_set())
        self.assertEqual(results[-1][ORIGINAL],CORRECT)
        self.assertEqual(results[-1]["Settings"],"Ustawienia")
        self.assertEqual(fake.n,1)
        self.assertFalse(any(k=="fatal" for k,p in events))
    def test_opt_in_required(self):
        from engine import make_review
        self.assertIsNone(make_review(Settings((0,0,100,100),backend="offline"),threading.Event()))
        self.assertIsNone(make_review(Settings((0,0,100,100),backend="online",ai_enabled=True),threading.Event()))

if __name__=="__main__":unittest.main()
