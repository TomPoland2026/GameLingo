"""Real local runtime check and cold/warm/cache benchmark; no network."""
import time,sys
from engine import Translator
from offline_engine import OfflineBatchEngine

sentences=[
    "A mysterious traveler left a note near the old lighthouse.",
    "The damaged generator must be repaired before dawn.",
    "Thermal exhaust vents are blocked by frozen debris.",
    "You will find the missing caravan beyond the northern ridge.",
    "The merchant refuses to sell this map until you restore his reputation.",
    "The pilot recorded an unusual signal in the distant nebula.",
    "All remaining resources have been transferred to the warehouse.",
    "Your companion has discovered a hidden passage beneath the bridge.",
    "The gate remains sealed until the ancient mechanism is activated.",
    "Collect three glowing crystals and return them to the abandoned laboratory.",
    "The shipment contains fragile equipment that must not be damaged.",
    "An unexpected storm has forced the expedition to turn back.",
]
def main():
    device="gpu" if "--gpu" in sys.argv else "cpu"
    translator=Translator()
    translator.configure_offline(device,False)
    print("Sprawdzam model EN → PL. Ten test niczego nie pobiera.",flush=True)
    start=time.perf_counter()
    first=translator.translate_many(sentences,"en","pl","offline")
    cold=time.perf_counter()-start
    assert len(first)==len(sentences) and all(first),"Niepełne wyniki modelu"
    engine=translator.offline
    print(f"Model: {engine.device_label} · pierwsza paczka {len(first)} tekstów: {cold:.3f}s")
    start=time.perf_counter();second=engine.translate(sentences,"en","pl");warm=time.perf_counter()-start
    print(f"Rozgrzany model, ta sama paczka: {warm:.3f}s")
    start=time.perf_counter();cached=translator.translate_many(sentences,"en","pl","offline");cache=time.perf_counter()-start
    assert cached==first
    print(f"Pamięć tłumaczeń (bez inferencji): {cache*1000:.2f} ms")
    for en,pl in zip(sentences,first):print(f"\n{en}\n→ {pl}")
    print("\nOK. Czasy dotyczą modelu, bez rozpoznawania obrazu.")
if __name__=="__main__":
    try:main()
    except Exception as exc:print("BŁĄD:",exc);sys.exit(1)
