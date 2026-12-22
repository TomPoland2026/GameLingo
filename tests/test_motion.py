import os,sys,types,time,threading,unittest
from unittest.mock import patch
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
import numpy as np
from engine import (MotionRegionOCR,motion_image,TextBox,Settings,Translator,
                    capture_menu_loop,capture_loop,StableText)

class MotionTests(unittest.TestCase):
    def test_downsample_and_native_mapping(self):
        class FakeOCR:
            def __init__(self):self.shapes=[]
            def read_regions(self,frame,confidence,upscale):
                self.shapes.append((frame.shape[:2],upscale))
                return [TextBox("Inventory",100,80,40,20)]
        o=FakeOCR()
        scanner=MotionRegionOCR(o,Settings((0,0,1920,1080),motion_limit=960,upscale=1.5))
        raw=np.zeros((1080,1920,3),np.uint8)
        self.assertEqual(scanner.update(raw,0),[TextBox("Inventory",200,160,80,40)])
        self.assertEqual(o.shapes,[((540,960),1.0)])
        self.assertEqual(scanner.update(raw.copy(),.05),[TextBox("Inventory",200,160,80,40)])
        self.assertEqual(len(o.shapes),1)
    def test_small_selection_never_downscaled(self):
        frame=np.zeros((160,500,3),np.uint8)
        self.assertIs(motion_image(frame,960),frame)
    def test_portrait_dimensions(self):
        frame=np.zeros((1600,900,3),np.uint8)
        self.assertEqual(motion_image(frame,1280).shape,(1280,720,3))
    def test_global_motion_still_reduced(self):
        class FakeOCR:
            def __init__(self):self.calls=[]
            def read_regions(self,img,*args):
                self.calls.append(img.shape[:2]);return []
        o=FakeOCR();scanner=MotionRegionOCR(o,Settings((0,0,1920,1080),motion_limit=1280))
        a=np.zeros((1080,1920,3),np.uint8)
        scanner.update(a,0);scanner.update(np.full_like(a,255),.1)
        self.assertEqual(o.calls,[(720,1280),(720,1280)])
    def test_translation_published_before_next_ocr_finishes(self):
        stop=threading.Event()
        second_scan=threading.Event()
        release=threading.Event()
        events=[]
        unknown="A fictional and unfamiliar mission objective."
        class Screen:
            def __init__(self):self.n=0
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def grab(self,_):
                self.n+=1;return np.full((300,640,4),self.n%2*255,np.uint8)
        class StubOCR:
            def __init__(self):self.n=0
            def read_regions(self,*args):
                self.n+=1
                if self.n>=2:
                    second_scan.set();release.wait(2)
                return [TextBox(unknown,5,5,250,18)]
        class LocalModel:
            preference="cpu";device_label="FAKE"
            def translate(self,texts,*args):
                second_scan.wait(1)
                return ["Nieznane zadanie."]*len(texts)
        def send(kind,payload):
            events.append((kind,payload))
            if kind=="menu" and payload[0]:
                if payload[0][0][1]=="Nieznane zadanie.":stop.set()
        timer=threading.Timer(3,stop.set);timer.start()
        try:
            with patch.dict(sys.modules,{"mss":types.SimpleNamespace(mss=Screen)}),patch("engine.OCR",StubOCR):
                capture_menu_loop(Settings((0,0,640,300),backend="offline",interval=.02,motion_limit=960),stop,send,Translator(offline_factory=lambda _:LocalModel()))
            self.assertTrue(second_scan.is_set())
            self.assertTrue(any(k=="menu" and p[0] and p[0][0][1]=="Nieznane zadanie." for k,p in events))
            self.assertFalse(release.is_set())
            self.assertFalse(any(k=="fatal" for k,p in events))
        finally:release.set();timer.cancel()
    def test_subtitle_late_result_does_not_replace_current(self):
        stop=threading.Event(); second=threading.Event(); model_started=threading.Event()
        first="An unfamiliar story from the remote foothills."
        current="Settings"
        events=[]
        class Screen:
            def __init__(self):self.n=0
            def __enter__(self):return self
            def __exit__(self,*args):return False
            def grab(self,_):
                self.n+=1
                return np.full((100,300,4),min(self.n,2)*100,np.uint8)
        class OCR:
            def read(self,img,*args):
                if img[0,0,0]==100:return first
                model_started.wait(1)
                return current
        class LocalModel:
            preference="cpu";device_label="FAKE"
            def translate(self,texts,*args):
                model_started.set()
                second.wait(1)
                return ["Nieaktualne zdanie."]*len(texts)
        def send(kind,payload):
            events.append((kind,payload))
            if kind=="result" and payload[0]==current:second.set()
        timer=threading.Timer(.55,stop.set);timer.start()
        try:
            with patch.dict(sys.modules,{"mss":types.SimpleNamespace(mss=Screen)}),patch("engine.OCR",OCR):
                capture_loop(Settings((0,0,300,100),backend="offline",interval=.05,motion_limit=960),stop,send,Translator(offline_factory=lambda _:LocalModel()))
            self.assertTrue(model_started.is_set())
            self.assertTrue(second.is_set())
            self.assertFalse(any(k=="result" and p[0]==first for k,p in events))
            self.assertFalse(any(k=="fatal" for k,p in events))
        finally:second.set();timer.cancel()
    def test_motion_blank_hold_and_changed_numeric_subtitle(self):
        t=StableText(1,blank_hold=.35,similarity=1.0)
        self.assertEqual(t.push("Collect 10 ancient relics before noon",0),"new")
        self.assertEqual(t.push("Collect 11 ancient relics before noon",.1),"new")
        self.assertIsNone(t.push("",.2))
        self.assertEqual(t.push("",.6),"clear")

if __name__=="__main__":unittest.main()
