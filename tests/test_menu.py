import os
import sys
import types
import threading
import unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from engine import (TextBox, BoxTracker, parse_regions, glossary_translate,
                    Translator, capture_menu_loop, Settings, TranslationError)
from menu_overlay import bounds_for, shorten

def rect(x,y,w,h):
    return [[x,y],[x+w,y],[x+w,y+h],[x,y+h]]

class MenuTests(unittest.TestCase):
    def test_dictionary_common_labels(self):
        for text,expected in [("Settings","Ustawienia"),("New Game","Nowa gra"),("Inventory","Ekwipunek"),("Health: 100","Zdrowie: 100"),("Level 5","Poziom 5"),("Fuel: 98%","Paliwo: 98%")]:
            self.assertEqual(glossary_translate(text,"en","pl"),expected)
        self.assertEqual(glossary_translate("Ekwipunek","pl","en"),"Inventory")
        self.assertEqual(glossary_translate("Settings","en","es"),"Ajustes")
        self.assertIsNone(glossary_translate("Unrelated unknown text","en","pl"))
    def test_glossary_before_model_or_network(self):
        t=Translator()
        self.assertEqual(t.translate("Settings","en","pl","offline"),"Ustawienia")
        self.assertEqual(t.translate("Inventory","en","pl","online"),"Ekwipunek")
        with self.assertRaises(TranslationError):
            t.translate("A previously unknown example.", "en","pl","demo")
    def test_parse_scaled_coordinates_and_columns(self):
        r=parse_regions([(rect(20,40,120,26),"Settings",.99),(rect(200,40,104,26),"Inventory",.95),(rect(1,2,4,4),"?",.99),(rect(1,1,18,18),"Noise",.20)],.45,.5,.5,640,480)
        self.assertEqual(r,[TextBox("Settings",10,20,60,13),TextBox("Inventory",100,20,52,13)])
    def test_parse_bounds_and_numbers(self):
        r=parse_regions([(rect(-4,0,20,40),"Health 99",1),(rect(50,50,5,5),"12",1)],.5,1,1,100,20)
        self.assertEqual(r,[TextBox("Health 99",0,0,16,20)])
    def test_track_stability_and_jitter(self):
        t=BoxTracker(2)
        a=TextBox("Settings",10,10,70,20)
        b=TextBox("Settings",12,11,71,20)
        self.assertEqual(t.push([a]),[])
        self.assertEqual(t.push([b]),[a])
        self.assertEqual(t.push([]),[])
        self.assertEqual(t.push([a]),[])
    def test_same_label_at_two_positions(self):
        t=BoxTracker(2)
        a=TextBox("Back",3,20,32,14)
        b=TextBox("Back",160,20,32,14)
        self.assertEqual(t.push([a,b]),[])
        self.assertEqual(t.push([a,b]),[a,b])
        self.assertEqual(t.push([b]),[b])
    def test_menu_change_removes_old_coordinates(self):
        t=BoxTracker(2)
        a=TextBox("Settings",10,10,70,20)
        b=TextBox("Inventory",10,10,70,20)
        t.push([a]); t.push([a])
        self.assertEqual(t.push([b]),[])
        self.assertEqual(t.push([b]),[b])
    def test_layout_avoids_next_column_and_screen_edge(self):
        a=TextBox("Settings",10,20,60,20)
        b=TextBox("Inventory",80,20,70,20)
        x,y,w,h=bounds_for(a,[a,b],200,100)
        self.assertLessEqual(x+w,b.x-3)
        c=TextBox("Exit",180,90,20,10)
        x,y,w,h=bounds_for(c,[c],200,100)
        self.assertLessEqual(x+w,200); self.assertLessEqual(y+h,100)
    def test_shorten(self):
        self.assertEqual(shorten("abc",len,3),"abc")
        self.assertEqual(shorten("abcdef",len,4),"abc…")
        self.assertEqual(shorten("abcdef",len,0),"")
    def test_capture_loop_fake_screen(self):
        # Integrates capture/tracking/dictionary/dispatch, with a fake screen and OCR.
        import numpy as np
        stop=threading.Event()
        frames=[np.zeros((60,180,4),dtype=np.uint8),np.ones((60,180,4),dtype=np.uint8)]
        class Screen:
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def grab(self,_): return frames.pop(0) if len(frames)>1 else frames[0]
        class FakeOCR:
            def read_regions(self,frame,*args):
                if int(frame[0,0,0])==0:
                    return [TextBox("Settings",3,5,60,20),TextBox("Inventory",90,5,75,20)]
                return [TextBox("Back",3,5,35,20)]
        events=[]
        def send(kind,payload):
            events.append((kind,payload))
            if kind=="menu" and payload[0] and payload[0][0][0].text=="Back":
                stop.set()
        timer=threading.Timer(2,stop.set); timer.start()
        try:
            with patch.dict(sys.modules,{"mss":types.SimpleNamespace(mss=Screen)}),patch("engine.OCR",FakeOCR):
                capture_menu_loop(Settings((0,0,180,60),interval=.04,stable_frames=1),stop,send,Translator())
        finally:
            timer.cancel()
        menus=[payload for event,payload in events if event=="menu"]
        self.assertGreaterEqual(len(menus),2)
        self.assertEqual([x[1] for x in menus[0][0]],["Ustawienia","Ekwipunek"])
        self.assertEqual([x[1] for x in menus[-1][0]],["Wstecz"])
        self.assertTrue(all(k!="fatal" for k,v in events))
    def test_unknown_text_does_not_remove_other_translation(self):
        import numpy as np
        stop=threading.Event()
        class Screen:
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def grab(self,_): return np.zeros((60,180,4),dtype=np.uint8)
        class FakeOCR:
            def read_regions(self,*args):
                return [TextBox("Settings",0,0,30,10),TextBox("Unknown phrase",0,15,30,10)]
        payloads=[]
        def send(kind,payload):
            if kind=="menu":
                payloads.append(payload); stop.set()
        timer=threading.Timer(2,stop.set); timer.start()
        try:
            with patch.dict(sys.modules,{"mss":types.SimpleNamespace(mss=Screen)}),patch("engine.OCR",FakeOCR):
                capture_menu_loop(Settings((0,0,180,60),interval=.04,stable_frames=1),stop,send,Translator())
        finally: timer.cancel()
        self.assertEqual(payloads[0][2],1)
        self.assertEqual(payloads[0][0][0][1],"Ustawienia")

if __name__=="__main__":
    unittest.main()
