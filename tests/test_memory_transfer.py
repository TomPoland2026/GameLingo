import os
import sys
import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
from offline_engine import LocalTranslationCache
from memory_transfer import DATABASES,MANIFEST,export_memory,import_memory,stats
from engine import Translator
from ai_engine import AICorrector

class MemoryTransferTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.source=self.root/"source"
        self.target=self.root/"target"
        self.backup=self.root/"memory.zip"
    def tearDown(self):
        self.temp.cleanup()
    def cache(self,directory,name=DATABASES[0]):
        cache=LocalTranslationCache(directory/name)
        self.addCleanup(cache.close)
        return cache
    def test_no_pruning_above_previous_250k_limit(self):
        db=LocalTranslationCache(self.source/DATABASES[0])
        try:
            # Exceed the previous threshold by more than one pruning cycle.
            for start in range(0,251000,1000):
                db.put_many("en","pl",[(f"text {i}",f"tekst {i}") for i in range(start,start+1000)])
            self.assertEqual(stats(self.source)[DATABASES[0]]["count"],251000)
            self.assertEqual(db.get("en","pl","text 0"),"tekst 0")
            self.assertEqual(db.get("en","pl","text 250999"),"tekst 250999")
        finally:db.close()
    def test_export_both_databases_with_live_wal_then_merge(self):
        a=LocalTranslationCache(self.source/DATABASES[0])
        b=LocalTranslationCache(self.source/DATABASES[1])
        try:
            a.put_many("en","pl",[("one","jeden"),("two","dwa")])
            b.put_many("qwen3:0.6b:en","pl",[("key","korekta")])
            # Both databases are still open; backup must capture committed WAL state.
            counts=export_memory(self.backup,self.source)
            self.assertEqual(counts,{DATABASES[0]:2,DATABASES[1]:1})
        finally:a.close();b.close()
        dest=LocalTranslationCache(self.target/DATABASES[0])
        try:
            dest.put_many("en","pl",[("one","mój jeden"),("three","trzy")])
            report=import_memory(self.backup,self.target)
            self.assertEqual(report[DATABASES[0]],{"added":1,"duplicates":1})
            self.assertEqual(report[DATABASES[1]],{"added":1,"duplicates":0})
            self.assertEqual(dest.get("en","pl","one"),"mój jeden")
            self.assertEqual(dest.get("en","pl","two"),"dwa")
            self.assertEqual(dest.get("en","pl","three"),"trzy")
            self.assertEqual(import_memory(self.backup,self.target)[DATABASES[0]],{"added":0,"duplicates":2})
        finally:dest.close()
        self.assertEqual(stats(self.target)[DATABASES[0]]["count"],3)
    def test_imported_entries_bypass_real_models(self):
        original="An unfamiliar fictional task for the player."
        draft="Nieznane fikcyjne zadanie dla gracza."
        corrected="Nieznana fikcyjna misja dla gracza."
        a=LocalTranslationCache(self.source/DATABASES[0])
        b=LocalTranslationCache(self.source/DATABASES[1])
        try:
            a.put_many("en","pl",[(original.casefold(),draft)])
            b.put_many("qwen3:0.6b:en","pl",[(AICorrector.cache_key(original,draft),corrected)])
        finally:a.close();b.close()
        export_memory(self.backup,self.source)
        import_memory(self.backup,self.target/"GameLingo")
        def no_model(_):raise AssertionError("Should not initialize Argos")
        class NoAI:
            def generate(self,*args):raise AssertionError("Should not run AI")
        with patch.dict(os.environ,{"LOCALAPPDATA":str(self.target)}):
            translator=Translator(offline_factory=no_model)
            translator.configure_offline("cpu",True)
            ai=AICorrector(client=NoAI())
            try:
                self.assertEqual(translator.translate(original,"en","pl","offline"),draft)
                self.assertEqual(ai.correct_batch([(original,draft)],"en","pl"),[corrected])
                self.assertIsNone(translator.fast(original,"en","es","offline"))
            finally:translator.disk.close();ai.disk.close()
    def test_nonexistent_source_export_empty_valid_backup(self):
        self.assertEqual(export_memory(self.backup,self.source),{name:0 for name in DATABASES})
        self.assertFalse(self.source.exists())
        self.assertEqual(import_memory(self.backup,self.target),{name:{"added":0,"duplicates":0} for name in DATABASES})
    def test_corrupt_second_database_changes_neither_target(self):
        a=LocalTranslationCache(self.source/DATABASES[0])
        try:a.put_many("en","pl",[("new","nowy")])
        finally:a.close()
        export_memory(self.backup,self.source)
        bad=self.root/"bad.zip"
        with zipfile.ZipFile(self.backup) as z,zipfile.ZipFile(bad,"w") as out:
            for name in z.namelist():
                out.writestr(name,b"not sqlite" if name==DATABASES[1] else z.read(name))
        dest=LocalTranslationCache(self.target/DATABASES[0])
        try:dest.put_many("en","pl",[("existing","istniejący")])
        finally:dest.close()
        with self.assertRaises((ValueError,sqlite3.Error)):import_memory(bad,self.target)
        self.assertEqual(stats(self.target)[DATABASES[0]]["count"],1)
        self.assertFalse((self.target/DATABASES[1]).exists())
    def test_reject_archive_with_path_traversal(self):
        export_memory(self.backup,self.source)
        with zipfile.ZipFile(self.backup,"a") as out:out.writestr("../outside.txt","bad")
        with self.assertRaises(ValueError):import_memory(self.backup,self.target)
        self.assertFalse((self.root/"outside.txt").exists())
    def test_export_preserves_original_zip_if_source_is_invalid(self):
        self.backup.write_bytes(b"existing backup")
        self.source.mkdir()
        (self.source/DATABASES[0]).write_bytes(b"corrupt")
        with self.assertRaises((ValueError,sqlite3.Error)):export_memory(self.backup,self.source)
        self.assertEqual(self.backup.read_bytes(),b"existing backup")
    def test_existing_old_schema_is_reused(self):
        self.source.mkdir()
        with sqlite3.connect(self.source/DATABASES[0]) as db:
            db.execute("CREATE TABLE translations (source TEXT NOT NULL,target TEXT NOT NULL,txt TEXT NOT NULL,result TEXT NOT NULL,ts INTEGER NOT NULL,PRIMARY KEY(source,target,txt))")
            db.execute("INSERT INTO translations VALUES (?,?,?,?,?)",("en","pl","legacy","stary",1))
        cache=LocalTranslationCache(self.source/DATABASES[0])
        try:
            self.assertEqual(cache.get("en","pl","legacy"),"stary")
            cache.put_many("en","pl",[("new","nowy")])
            self.assertEqual(stats(self.source)[DATABASES[0]]["count"],2)
        finally:cache.close()

if __name__=="__main__":unittest.main()
