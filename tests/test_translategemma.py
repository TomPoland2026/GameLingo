import os,sys,tempfile,threading,unittest
from unittest.mock import patch
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
from ai_engine import AICorrector,OllamaLocal,MODELS,RECOMMENDED_MODEL,should_correct
from engine import BackgroundReview,Settings

ORIGINAL="Recover 3 ancient relics before the storm arrives."
DRAFT="Odzyskaj 3 stare relikwie zanim nadejdzie burza."
TRANSLATED="Odzyskaj 3 pradawne relikwie, zanim nadejdzie burza."

class TranslateGemmaTests(unittest.TestCase):
    def test_correct_dedicated_prompt_and_local_api_payload(self):
        client=OllamaLocal(RECOMMENDED_MODEL)
        with patch.object(client,"request",side_effect=[
          {"models":[{"name":RECOMMENDED_MODEL}]},
          {"message":{"role":"assistant","content":TRANSLATED},"done_reason":"stop"}]) as req:
            self.assertEqual(client.generate([(ORIGINAL,DRAFT)],"en","pl"),[TRANSLATED])
        self.assertEqual(req.call_args_list[0].args[0],"/api/tags")
        self.assertEqual(req.call_args_list[1].args[0],"/api/chat")
        payload=req.call_args_list[1].args[1]
        self.assertEqual(payload["model"],"translategemma:4b")
        self.assertFalse(payload["stream"])
        self.assertNotIn("format",payload)
        self.assertNotIn("think",payload)
        self.assertEqual(len(payload["messages"]),1)
        message=payload["messages"][0]
        self.assertEqual(message["role"],"user")
        self.assertIn("English (en) to Polish (pl)",message["content"])
        self.assertTrue(message["content"].endswith("\n\n\n"+ORIGINAL))
        self.assertNotIn(DRAFT,message["content"])
    def test_12b_uses_fixed_tag_and_bounded_options(self):
        client=OllamaLocal("translategemma:12b")
        with patch.object(client,"request",side_effect=[
          {"models":[{"model":"translategemma:12b"}]},
          {"message":{"content":"Przed startem zapisz grę."},"done_reason":"stop"}]) as req:
            self.assertEqual(client.generate([("Save before starting.","")],"en","pl"),["Przed startem zapisz grę."])
        self.assertEqual(req.call_args_list[1].args[1]["model"],"translategemma:12b")
        self.assertEqual(req.call_args_list[1].kwargs["timeout"],120)
        self.assertLessEqual(req.call_args_list[1].args[1]["options"]["num_ctx"],2048)
    def test_bad_output_preserves_base(self):
        class Fake:
            def generate(self,pairs,*args):
                return [TRANSLATED.replace("3","4") for _ in pairs]
        ai=AICorrector(RECOMMENDED_MODEL,persist=False,client=Fake())
        self.assertEqual(ai.correct_batch([(ORIGINAL,DRAFT)],"en","pl"),[DRAFT])
    def test_truncated_output_not_accepted(self):
        client=OllamaLocal(RECOMMENDED_MODEL)
        with patch.object(client,"request",side_effect=[
          {"models":[{"name":RECOMMENDED_MODEL}]},
          {"message":{"content":"Odzyskaj"},"done_reason":"length"}]):
            self.assertEqual(client.generate([(ORIGINAL,DRAFT)],"en","pl"),[None])
    def test_unknown_short_labels_supported(self):
        self.assertTrue(should_correct("Radiant shard","Promienisty odłamek",RECOMMENDED_MODEL))
        self.assertFalse(should_correct("Radiant shard","Promienisty odłamek","qwen3:0.6b"))
        self.assertFalse(should_correct("100/100","100/100",RECOMMENDED_MODEL))
        self.assertFalse(should_correct("A"*801,"",RECOMMENDED_MODEL))
    def test_background_skips_dictionary_and_schedules_short_unknown(self):
        stop=threading.Event()
        cfg=Settings((0,0,500,300),backend="offline",ai_enabled=True,ai_model=RECOMMENDED_MODEL)
        review=BackgroundReview(cfg,stop)
        try:
            self.assertEqual(review.get("Settings","Ustawienia"),"Ustawienia")
            self.assertEqual(len(review.candidates),0)
            self.assertEqual(review.get("Luminous spirit shard","Świetlisty odłamek ducha"),"Świetlisty odłamek ducha")
            self.assertEqual(len(review.candidates),1)
        finally:stop.set();review.close()
    def test_persistent_model_specific_cache(self):
        class Fake:
            def __init__(self):self.calls=0
            def generate(self,pairs,*args):
                self.calls+=1
                return [TRANSLATED for _ in pairs]
        with tempfile.TemporaryDirectory() as d:
            path=os.path.join(d,"db.sqlite3")
            fake=Fake()
            first=AICorrector(RECOMMENDED_MODEL,client=fake,path=path)
            try:self.assertEqual(first.correct_batch([(ORIGINAL,DRAFT)],"en","pl"),[TRANSLATED])
            finally:first.disk.close()
            second=AICorrector(RECOMMENDED_MODEL,client=fake,path=path)
            other=AICorrector("translategemma:12b",client=fake,path=path)
            try:
                self.assertEqual(second.correct_batch([(ORIGINAL,DRAFT)],"en","pl"),[TRANSLATED])
                self.assertEqual(fake.calls,1)
                self.assertIsNone(other.lookup(ORIGINAL,DRAFT,"en","pl"))
            finally:second.disk.close();other.disk.close()

if __name__=="__main__":unittest.main()
