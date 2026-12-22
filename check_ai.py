"""One real smoke test with the selected, already installed local AI model."""
import sys
import time
from ai_engine import OllamaLocal, MODELS, safe_candidate, RECOMMENDED_MODEL

model=sys.argv[1] if len(sys.argv)>1 else RECOMMENDED_MODEL
if model not in MODELS:
    print("Wybierz model:",", ".join(MODELS))
    sys.exit(2)
try:
    start=time.monotonic()
    client=OllamaLocal(model)
    client.check()
    original="Repair your shield before entering the dungeon. Required level: 15."
    draft="Napraw swoją tarczę przed wejściem do podziemi. Wymagany poziom: 15."
    out=client.generate([(original,draft)],"en","pl")[0]
    if not safe_candidate(original,draft,out):
        raise RuntimeError("AI odpowiedzialo, ale wynik nie przeszedl kontroli formatu.")
    print("OK:",model)
    print("Wynik:",out)
    print("Czas pierwszego wywolania: %.2f s"%(time.monotonic()-start))
except Exception as exc:
    print("BLAD:",exc)
    sys.exit(1)
