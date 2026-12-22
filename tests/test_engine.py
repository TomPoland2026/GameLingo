import os
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from engine import Translator, StableText, TranslationError, SAMPLES, LANGS, demo_translate, OCR, clean, key

class CoreTests(unittest.TestCase):
    def test_all_demo_pairs(self):
        for sample in SAMPLES:
            for l1,n1 in LANGS.items():
                for l2,n2 in LANGS.items():
                    self.assertEqual(demo_translate(sample[n1],l1,l2),sample[n2])
    def test_cache(self):
        t=Translator()
        with patch("engine.demo_translate", wraps=demo_translate) as fake:
            original = SAMPLES[0][0]
            self.assertEqual(t.translate(original,"en","pl","demo"),SAMPLES[0][1])
            self.assertEqual(t.translate(" "+original+"   ","en","pl","demo"),SAMPLES[0][1])
            self.assertEqual(fake.call_count,1)
    def test_unknown_not_faked(self):
        with self.assertRaises(TranslationError):
            Translator().translate("A sentence that was never included.", "en","pl","demo")
    def test_identity(self):
        self.assertEqual(Translator().translate("  A test   phrase. ","en","en","demo"),"A test phrase.")
    def test_ocr_typo(self):
        self.assertEqual(demo_translate("Find the missing scout near the old watcht0wer.","en","pl"),SAMPLES[0][1])
    def test_stability(self):
        s=StableText(2)
        self.assertIsNone(s.push("Your inventory is full.",0))
        self.assertEqual(s.push("Your inventory is full.",.6),"new")
        self.assertIsNone(s.push("Your inventory is full.",1))
        self.assertIsNone(s.push("",2))
        self.assertIsNone(s.push("",3))
        self.assertEqual(s.push("",4),"clear")
        self.assertIsNone(s.push("Your inventory is full.",5))
        self.assertEqual(s.push("Your inventory is full.",6),"new")
    def test_flicker_does_not_clear(self):
        s=StableText(1)
        self.assertEqual(s.push("Hello world",0),"new")
        self.assertIsNone(s.push("",.5))
        self.assertIsNone(s.push("Hello world",.9))
    def test_order_and_confidence(self):
        o=OCR.__new__(OCR)
        def rect(x,y): return [[x,y],[x+10,y],[x+10,y+9],[x,y+9]]
        o.model=lambda image: ([[rect(20,1),"world",.9],[rect(1,1),"Hello",.9],[rect(1,31),"again",.9],[rect(1,60),"noise",.2]],0.1)
        self.assertEqual(o.read(None,.45,1),"Hello world again")
    def test_clean(self):
        self.assertEqual(clean("Hello\n world  "),"Hello world")
        self.assertEqual(key("Cześć!   Świat."),"cześć świat")
if __name__=="__main__":
    unittest.main()
