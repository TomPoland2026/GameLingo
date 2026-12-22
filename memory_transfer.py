"""Portable, private SQLite translation memory backups (no model weights, no network)."""
from contextlib import closing, ExitStack
from pathlib import Path
import datetime
import json
import os
import shutil
import sqlite3
import tempfile
import zipfile

from offline_engine import TRANSLATION_SCHEMA, memory_directory

DATABASES = ("model_cache_v1.sqlite3", "ai_cache_v1.sqlite3")
MANIFEST = "gamelingo_memory.json"
FORMAT = "GameLingo translation memory"
EXPECTED_COLUMNS = [
    ("source", "TEXT", 1, 1, 0), ("target", "TEXT", 1, 2, 0),
    ("txt", "TEXT", 1, 3, 0), ("result", "TEXT", 1, 0, 0),
    ("ts", "INTEGER", 1, 0, 0),
]

def readonly(path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True, timeout=10)
    db.execute("PRAGMA query_only=ON")
    db.execute("PRAGMA trusted_schema=OFF")
    return db

def writable(path):
    db = sqlite3.connect(str(path), timeout=10)
    db.execute("PRAGMA trusted_schema=OFF")
    return db

def validate_schema(db):
    objects = db.execute("SELECT type,name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchall()
    if objects != [("table", "translations")]:
        raise ValueError("Nieprawidłowa struktura bazy tłumaczeń.")
    columns = [(r[1], r[2].upper(), r[3], r[5], r[6]) for r in db.execute("PRAGMA table_xinfo(translations)")]
    if columns != EXPECTED_COLUMNS:
        raise ValueError("Niezgodny format kolumn bazy tłumaczeń.")

def validate_database(db):
    validate_schema(db)
    if db.execute("PRAGMA quick_check(1)").fetchone() != ("ok",):
        raise ValueError("Baza tłumaczeń jest uszkodzona.")

def stats(directory=None):
    directory = Path(directory) if directory is not None else memory_directory()
    result = {}
    for filename in DATABASES:
        path = directory/filename
        count = size = 0
        if path.exists():
            with closing(readonly(path)) as db:
                validate_schema(db)
                count = db.execute("SELECT COUNT(*) FROM translations").fetchone()[0]
            size = path.stat().st_size
            wal = path.with_name(path.name+"-wal")
            if wal.exists():
                try: size += wal.stat().st_size
                except FileNotFoundError: pass
        result[filename] = {"count":count, "bytes":size}
    return result

def _snapshot(source, target):
    with closing(writable(target)) as dst:
        if source.exists():
            with closing(readonly(source)) as src:
                validate_schema(src)
                # The SQLite backup API includes committed WAL data, unlike a raw file copy.
                src.backup(dst, pages=512, sleep=.05)
        else:
            dst.execute(TRANSLATION_SCHEMA)
            dst.commit()
        dst.execute("PRAGMA journal_mode=DELETE")
        validate_database(dst)
        return dst.execute("SELECT COUNT(*) FROM translations").fetchone()[0]

def export_memory(destination, directory=None):
    directory = Path(directory) if directory is not None else memory_directory()
    destination = Path(destination).resolve()
    if destination.suffix.lower() != ".zip":
        raise ValueError("Kopia musi mieć rozszerzenie .zip.")
    if not destination.parent.is_dir():
        raise ValueError("Folder docelowy nie istnieje.")
    # Everything is built on the same volume; the selected ZIP is replaced only upon success.
    with tempfile.TemporaryDirectory(prefix=".gamelingo-export-", dir=destination.parent) as temp:
        temp = Path(temp)
        counts = {name:_snapshot(directory/name,temp/name) for name in DATABASES}
        manifest = {"format":FORMAT, "version":1, "created_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "databases":list(DATABASES), "counts":counts}
        ready = temp/"memory.zip"
        with zipfile.ZipFile(ready,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as archive:
            archive.writestr(MANIFEST,json.dumps(manifest,ensure_ascii=False,indent=2))
            for name in DATABASES:
                archive.write(temp/name,name)
        os.replace(ready,destination)
    return counts

def _unpack(archive_path, destination):
    with zipfile.ZipFile(archive_path,"r") as archive:
        # Fixed names only; never extract arbitrary paths, links or unrelated files.
        expected = set(DATABASES) | {MANIFEST}
        names = archive.namelist()
        if len(names) != len(expected) or set(names) != expected:
            raise ValueError("To nie jest pełna kopia pamięci GameLingo 0.6 lub nowszej zgodnej wersji.")
        if archive.getinfo(MANIFEST).file_size > 65536:
            raise ValueError("Nieprawidłowy opis archiwum.")
        manifest = json.loads(archive.read(MANIFEST))
        if (not isinstance(manifest,dict) or manifest.get("format") != FORMAT
                or manifest.get("version") != 1 or manifest.get("databases") != list(DATABASES)):
            raise ValueError("Nieobsługiwana wersja kopii GameLingo.")
        required = sum(archive.getinfo(name).file_size for name in DATABASES)
        if required > shutil.disk_usage(destination).free:
            raise OSError("Za mało wolnego miejsca na rozpakowanie kopii pamięci.")
        for name in DATABASES:
            with archive.open(name,"r") as src, open(destination/name,"wb") as dst:
                shutil.copyfileobj(src,dst,length=1024*1024)
            # ZipFile verifies the CRC while reading to EOF.
            with closing(readonly(destination/name)) as db:
                validate_database(db)

def import_memory(archive_path, directory=None):
    """Merge a trusted personal backup: local duplicates are retained, new rows inserted.
    Validates both input DBs before modifying either, then uses transactions.
    """
    directory = Path(directory) if directory is not None else memory_directory()
    directory.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".gamelingo-import-",dir=directory) as temp:
        temp = Path(temp)
        _unpack(archive_path,temp)
        report = {}
        committed = []
        with ExitStack() as stack:
            sources = [stack.enter_context(closing(readonly(temp/name))) for name in DATABASES]
            targets = [stack.enter_context(closing(writable(directory/name))) for name in DATABASES]
            try:
                for db in targets:
                    # Compatible with the same databases already written by 0.4/0.5.
                    db.execute("PRAGMA journal_mode=WAL")
                    db.execute("BEGIN IMMEDIATE")
                    db.execute(TRANSLATION_SCHEMA)
                    validate_schema(db)
                for name,src,dst in zip(DATABASES,sources,targets):
                    before = dst.total_changes
                    total = 0
                    cursor = src.execute("SELECT source,target,txt,result,ts FROM translations")
                    while True:
                        rows = cursor.fetchmany(2000)
                        if not rows: break
                        if any(not all(isinstance(v,str) for v in row[:4]) or not isinstance(row[4],int) for row in rows):
                            raise ValueError("Kopia zawiera nieprawidłowe dane tłumaczeń.")
                        total += len(rows)
                        dst.executemany("INSERT OR IGNORE INTO translations(source,target,txt,result,ts) VALUES(?,?,?,?,?)",rows)
                    inserted = dst.total_changes-before
                    report[name] = {"added":inserted,"duplicates":total-inserted}
                for name,db in zip(DATABASES,targets):
                    db.commit()
                    committed.append(name)
            except Exception as exc:
                for db in targets:
                    try: db.rollback()
                    except sqlite3.Error: pass
                if committed:
                    raise RuntimeError("Import częściowy: zapisano "+", ".join(committed)+". Pozostała baza nie została zatwierdzona. Możesz powtórzyć import bez duplikatów.") from exc
                raise
    return report
