"""Install/validate local packages; never access the index if all requested
models are already installed. An installed model is checked by actual inference.
"""
import sys,time
from argostranslate import package
from offline_engine import OfflineBatchEngine
pairs=[("en","pl"),("pl","en")]
if "--es" in sys.argv:pairs += [("en","es"),("es","en")]
installed={(p.from_code,p.to_code) for p in package.get_installed_packages()
           if getattr(p,"type","translate")=="translate"}
missing=[pair for pair in pairs if pair not in installed]
failed=False
if missing:
    print("Pobieram indeks pakietów Argos (wymaga internetu)...",flush=True)
    package.update_package_index()
    available=package.get_available_packages()
    for a,b in missing:
        candidates=[p for p in available if p.from_code==a and p.to_code==b and getattr(p,"type","translate")=="translate"]
        if not candidates:
            print(f"{a} → {b}: brak w indeksie!")
            failed=True;continue
        try:
            print(f"Pobieranie {a} → {b}...",flush=True)
            package.install_from_path(candidates[0].download())
            print("OK",flush=True)
        except Exception as exc:
            print(f"BŁĄD {a} → {b}: {exc}")
            failed=True
else:
    print("Wszystkie wybrane pakiety są już zainstalowane. Bez pobierania.")
if failed:sys.exit(1)
engine=OfflineBatchEngine()
samples={
"en":["A mysterious traveler left a note near the old lighthouse.","The damaged generator must be repaired before dawn."],
"pl":["Tajemniczy podróżnik zostawił notatkę obok starej latarni.","Uszkodzony generator trzeba naprawić przed świtem."],
"es":["Un viajero misterioso dejó una nota junto al viejo faro.","El generador dañado debe repararse antes del amanecer."]
}
for a,b in pairs:
    try:
        started=time.perf_counter()
        values=engine.translate(samples[a],a,b)
        assert len(values)==len(samples[a]) and all(values)
        print(f"{a} → {b}: OK · {engine.device_label} · {time.perf_counter()-started:.2f} s (ładowanie + 2 teksty)")
        for src,dst in zip(samples[a],values): print(f"  {src} → {dst}")
    except Exception as exc:
        print(f"BŁĄD testu {a} → {b}: {exc}");failed=True
sys.exit(1 if failed else 0)
