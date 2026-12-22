import os
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
import numpy as np
from glossary import GLOSSARY
from engine import (TextBox, SmoothBoxTracker, DirtyRegionOCR, Settings,
                    Translator, glossary_translate, key)
from menu_overlay import MenuOverlay

class TurboTests(unittest.TestCase):
    def test_dictionary_size_and_uniqueness(self):
        self.assertGreaterEqual(len(GLOSSARY),3000)
        self.assertEqual(len({key(row[0]) for row in GLOSSARY}),len(GLOSSARY))
        self.assertTrue(all(len(row)==3 and all(row) for row in GLOSSARY))
    def test_gaming_terms(self):
        samples={
            "Cargo Market":"Rynek ładunków",
            "Hull Integrity":"Integralność kadłuba",
            "Texture Quality: High":"Jakość tekstur: Wysoka",
            "Quest Tracker: Off":"Śledzenie zadań: Wył.",
            "Press Tab to open inventory":"Naciśnij Tab, aby otworzyć ekwipunek",
            "Main Quest":"Zadanie główne",
            "Skill Tree":"Drzewko umiejętności",
            "Crafting Queue":"Kolejka tworzenia",
            "Fuel Consumption":"Zużycie paliwa",
            "Landing Gear":"Podwozie",
            "End Turn":"Zakończ turę",
            "Population Growth":"Wzrost populacji",
            "Health: 95/100":"Zdrowie: 95/100",
        }
        for en,pl in samples.items():
            self.assertEqual(glossary_translate(en,"en","pl"),pl,en)
    def test_generated_and_arbitrary_key_prompts(self):
        self.assertEqual(glossary_translate("Hold [Mouse 4] to open the inventory","en","pl"),"Przytrzymaj [Mouse 4], aby otworzyć ekwipunek")
        self.assertEqual(glossary_translate("Fuel 75%","en","pl"),"Paliwo 75%")
        self.assertEqual(glossary_translate("Speed: 123 km/h","en","pl"),"Prędkość: 123 km/h")
        self.assertEqual(glossary_translate("Weapon Damage: Unexpected words","en","pl"),None)
    def test_cache_distinguishes_numeric_punctuation(self):
        t=Translator()
        self.assertEqual(t.translate("Health: 1.5","en","pl","demo"),"Zdrowie: 1.5")
        self.assertEqual(t.translate("Health: 1/5","en","pl","demo"),"Zdrowie: 1/5")
    def test_negative_cache(self):
        t=Translator()
        with patch("engine.glossary_translate",return_value=None) as g, patch("engine.demo_translate",return_value=None):
            self.assertIsNone(t.fast("not a menu label","en","pl","demo"))
            self.assertIsNone(t.fast("not a menu label","en","pl","demo"))
            self.assertEqual(g.call_count,1)
    def test_known_labels_instant_and_dropout_held(self):
        t=SmoothBoxTracker(2,.65,known=lambda _ : True)
        box=TextBox("Settings",10,10,90,20)
        self.assertEqual(t.push([box],0),[box])
        self.assertEqual(t.push([],0.2),[box])
        self.assertEqual(t.push([box],0.3),[box])
        self.assertEqual(t.push([],0.5),[box])
        self.assertEqual(t.push([],1.1),[])
    def test_unknown_ocr_glitch_preserves_confirmed_label(self):
        t=SmoothBoxTracker(2,.65,known=lambda text: text=="Settings")
        a=TextBox("Settings",10,10,90,20)
        b=TextBox("Settxngs",11,10,90,20)
        self.assertEqual(t.push([a],0),[a])
        self.assertEqual(t.push([b],.1),[a])
        self.assertEqual(t.push([a],.2),[a])
    def test_replaced_label_does_not_ghost(self):
        t=SmoothBoxTracker(2,.65,known=lambda _:True)
        a=TextBox("Settings",10,10,90,20)
        b=TextBox("Inventory",10,10,100,20)
        self.assertEqual(t.push([a],0),[a])
        self.assertEqual(t.push([b],.1),[b])
    def test_whole_menu_change(self):
        t=SmoothBoxTracker(2,.65,known=lambda _:True)
        a=TextBox("Settings",10,10,90,20)
        b=TextBox("Inventory",10,60,90,20)
        c=TextBox("Back",350,350,48,20)
        self.assertEqual(len(t.push([a,b],0)),2)
        self.assertEqual(t.push([c],.1),[c])
    def test_duplicate_labels_remain_distinct(self):
        t=SmoothBoxTracker(2,.65,known=lambda _:True)
        boxes=[TextBox("Back",10,10,70,20),TextBox("Back",210,10,70,20)]
        self.assertEqual(t.push(boxes,0),boxes)
        self.assertEqual(t.push(boxes,.1),boxes)
    def test_dirty_scan_uses_smaller_crop_and_retains_other_labels(self):
        class OCR:
            def __init__(self):self.shapes=[]
            def read_regions(self,frame,*args):
                self.shapes.append(frame.shape[:2])
                if frame.shape[:2]==(900,1500):
                    return [TextBox("Health: 100",40,40,100,22),TextBox("Settings",1100,700,140,26)]
                return [TextBox("Health: 99",40,40,100,22)]
        o=OCR(); scanner=DirtyRegionOCR(o,Settings((0,0,1500,900)))
        old=np.zeros((900,1500,3),np.uint8)
        f=old.copy(); f[35:62,40:140]=255
        first=scanner.update(old,0)
        same=scanner.update(old.copy(),.1)
        self.assertEqual(first,same); self.assertEqual(len(o.shapes),1)
        changed=scanner.update(f,.2)
        self.assertEqual(scanner.mode,"fragment")
        self.assertLess(o.shapes[1][0]*o.shapes[1][1],.64*1500*900)
        self.assertEqual({b.text for b in changed},{"Health: 99","Settings"})
    def test_full_scan_when_large_scene_changes(self):
        class OCR:
            def __init__(self): self.calls=[]
            def read_regions(self,frame,*args):
                self.calls.append(frame.shape[:2]);return []
        o=OCR(); sc=DirtyRegionOCR(o,Settings((0,0,1200,900)))
        a=np.zeros((900,1200,3),np.uint8); b=np.full_like(a,255)
        sc.update(a,0);sc.update(b,.1)
        self.assertEqual(o.calls,[(900,1200),(900,1200)])
        self.assertEqual(sc.mode,"pełny")
    def test_periodic_full_scan_catches_subtle_edits(self):
        class OCR:
            def __init__(self): self.calls=[]
            def read_regions(self,frame,*args):
                self.calls.append(frame.shape[:2]);return []
        o=OCR(); sc=DirtyRegionOCR(o,Settings((0,0,1200,900)),full_every=2)
        a=np.zeros((900,1200,3),np.uint8); b=a.copy();b[30,30]=1
        sc.update(a,0);sc.update(b,.1)
        self.assertEqual(len(o.calls),1)
        sc.update(b,2.1)
        self.assertEqual(o.calls,[(900,1200),(900,1200)])
    def test_no_turbo_full_scan(self):
        class OCR:
            def __init__(self):self.calls=[]
            def read_regions(self,frame,*args):self.calls.append(frame.shape[:2]);return []
        a=np.zeros((600,1000,3),np.uint8); b=a.copy();b[10:20,10:20]=200
        o=OCR();sc=DirtyRegionOCR(o,Settings((0,0,1000,600),incremental=False))
        sc.update(a,0); sc.update(b,.1)
        self.assertEqual(o.calls,[(600,1000),(600,1000)])
    def test_canvas_unchanged_labels_not_redrawn(self):
        class Canvas:
            def __init__(self):self.ops=[];self.n=0
            def create_rectangle(self,*args,**kwargs):self.n+=1;self.ops.append(("new",self.n));return self.n
            def create_text(self,*args,**kwargs):self.n+=1;self.ops.append(("new",self.n));return self.n
            def coords(self,id,*args): self.ops.append(("move",id))
            def itemconfigure(self,id,**kwargs):self.ops.append(("config",id))
            def delete(self,id):self.ops.append(("delete",id))
        o=MenuOverlay.__new__(MenuOverlay)
        o.canvas=Canvas();o.labels=[];o.fonts={12:"fake"}
        o._layout=lambda b,t,all_boxes,scale:(b.x,b.y,b.w,b.h,t,12)
        a=TextBox("Settings",0,10,90,20)
        b=TextBox("Health: 99",200,10,90,20)
        c=TextBox("Health: 98",200,10,90,20)
        o.draw([(a,"Ustawienia"),(b,"Zdrowie: 99")],[a,b])
        self.assertEqual(len(o.canvas.ops),4)
        o.canvas.ops.clear()
        o.draw([(a,"Ustawienia"),(b,"Zdrowie: 99")],[a,b])
        self.assertEqual(o.canvas.ops,[])
        o.draw([(a,"Ustawienia"),(c,"Zdrowie: 98")],[a,c])
        self.assertTrue(o.canvas.ops)
        self.assertTrue(all(op[0] in ("move","config") for op in o.canvas.ops))
        self.assertTrue(all(op[1] in (3,4) for op in o.canvas.ops))
        o.canvas.ops.clear()
        o.draw([(a,"Ustawienia")],[a])
        self.assertEqual(o.canvas.ops,[("delete",3),("delete",4)])

if __name__=="__main__": unittest.main()
