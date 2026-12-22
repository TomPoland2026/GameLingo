# GameLingo 0.9 TRANSLATE AI • Windows 10/11

Prywatny tłumacz ekranowy menu, HUD, opisów, zadań i dialogów w grach.
Nie ingeruje w pamięć gry, nie wstrzykuje DLL i nie modyfikuje plików lokalizacji.
Prywatne bazy i własne wpisy słownika pozostają lokalne.

## Szybki start / aktualizacja

1. Rozpakuj ZIP do zwykłego folderu. Jeśli aktualizujesz działającą wersję 0.1–0.8,
   możesz skopiować zawartość nowego folderu do starego folderu aplikacji, pozostawiając
   istniejące środowisko .venv oraz swój glossary_user.tsv. Nie przenoś samego .venv.
2. Przy nowej instalacji uruchom **Zainstaluj.bat**. Używa Pythona 3.11/3.12 x64.
   Jeżeli masz tylko Python 3.15, możesz doinstalować 3.12 obok niego:
   `winget install -e --id Python.Python.3.12`
3. Uruchom **Zainstaluj_modele_offline.bat** — jednorazowa instalacja biblioteki i
   modeli EN↔PL, opcjonalnie EN↔ES. Modele już zainstalowane nie są pobierane ponownie.
   Skrypt sprawdza realne tłumaczenie po instalacji. Potrzebny jest internet podczas
   instalowania bibliotek lub brakujących modeli.
4. Uruchom **GameLingo.bat**.

Jeśli masz już zainstalowane modele Argos, spróbuj od razu uruchomić nową wersję.
W razie błędu skorzystaj z przycisku „Sprawdź model offline” albo instalatora modeli.

## Nowość 0.9 — TranslateGemma EN → PL

Model wyspecjalizowany w tłumaczeniach, dostępny lokalnie w Ollama:
- **translategemma:4b** (~3,3 GB pobierania) — zalecany podczas gry; domyślnie wybrany
  w menu modelu AI.
- **translategemma:12b** (~8,1 GB pobierania) — opcja z większym potencjałem jakości,
  ale większym zapotrzebowaniem na RAM/VRAM i czas. Nie pobiera się automatycznie.
- Dotychczasowe **qwen3:0.6b** i **qwen3:1.7b** pozostają dostępne.

1. Uruchom Zainstaluj_AI.bat i wybierz **1** (TranslateGemma 4B) albo **2** (12B).
   Jeśli jednorazowe pobranie nie działa, zaktualizuj Ollama z oficjalnej strony.
2. Uruchom Sprawdz_AI.bat i wybierz ten sam model — wykona rzeczywistą próbę EN→PL.
3. Uruchom GameLingo, wybierz język angielski → polski, silnik **Pełne offline · MAX + model**,
   zaznacz **Korekta lokalna AI** i wybierz `translategemma:4b`. Zacznij OCR.

TranslateGemma tłumaczy oryginał, korzystając z przewidzianego przez producenta
formatu polecenia. Nie jest to model konwersacyjny ani korekta JSON. Może poprawiać
także krótsze nieznane etykiety, nie tylko długie dialogi; działa dla tekstów do
800 znaków. Gotowe wpisy słownikowe nie są wysyłane do AI (ochrona terminologii).
Bazowe tłumaczenie z Argos lub pamięci pojawia się bez oczekiwania na TranslateGemma.
Zadania AI działają osobno i priorytetowo dotyczą aktualnie widocznego tekstu.
Niepoprawna/pusta lub ucięta odpowiedź nie usuwa wyniku podstawowego. Ochrona
liczb oraz placeholderów pozostaje aktywna.

Poprawki są zapamiętywane osobno dla każdego modelu i pary języków.
Wybranie nowego modelu może po raz pierwszy poprawić tekst już zapisany przez
Argos/Qwen3; następne odczyty tego samego tekstu i tłumaczenia bazowego używają pamięci.
Baza nie jest resetowana. Eksport/import pozostają zgodne.

Po pobraniu modelu połączenie z AI pozostaje wyłącznie na lokalnym 127.0.0.1:11434.
Rozmiar pobierania nie oznacza wymaganej VRAM. Ollama może korzystać z GPU i/lub RAM;
przy dużym obciążeniu gry 4B/12B mogą obniżyć FPS, a 12B może działać bardzo wolno.
W takim wypadku wybierz 4B, mniejszy Qwen3 lub wyłącz korektę AI.
Model 12B osiągnął wyższą jakość na zbiorczych testach wielojęzycznych producenta,
ale nie przeprowadziliśmy porównawczego testu EN→PL w konkretnej grze ani na RTX 5060.

Dokumentacja i modele: https://ollama.com/library/translategemma oraz
https://huggingface.co/google/translategemma-4b-it .

## Nowość 0.8 — nie tłumacz ponownie zapisanych napisów

- Opcja **Zapisuj tłumaczenia lokalnie** pozostaje domyślnie włączona. Identyczny tekst
  (ta sama para języków, silnik i dla korekty także model AI) korzysta z istniejącej
  pamięci. Wyniki podstawowe są publikowane w pamięci przed zwolnieniem blokady
  modelu, więc równoległe zapytania nie uruchamiają ponownej inferencji.
- Nowa opcja **Rozpoznawaj powtórzenia OCR**, domyślnie włączona, pozwala rozpoznać
  drobne optyczne pomyłki, np. „Inventory” i „lnventory”, kiedy poprzedni napis
  jest już znany i nadal znajduje się praktycznie w tym samym miejscu.
  Nie jest to dowolne dopasowanie podobnych zdań: tylko jedna typowa zamiana
  liter, ograniczony czas (2 s od faktycznego odczytu oryginału), jednoznaczne
  dopasowanie położenia. Gdy nowy tekst ma własne znane tłumaczenie, jest używany.
  Przypuszczalny wariant OCR nie zostaje zapisany w bazie jako prawdziwy tekst.
- Liczby, znaki, skróty klawiszowe i placeholdery nie są rozpoznawane przez
  przybliżony mechanizm. Przykładowo 1.5 i 1/5 albo amunicja 30 i 29 są
  odrębnymi tekstami. Zmiany wartości znanych etykiet HUD nadal korzystają
  z reguł słownikowych, jeśli to możliwe.
- Jeśli fallback AI już przetłumaczył napis, którego Argos nie był w stanie
  przetłumaczyć, przy włączonym AI program odczyta ten gotowy wynik zamiast
  ponawiać co kilka sekund nieudane zapytanie Argos.
- OCR wciąż musi sprawdzać ekran, aby wykrywać nowe teksty. Wyłącz rozpoznawanie
  powtórzeń, jeśli dwie podobne etykiety są w danej grze mylone. Dokładna pamięć
  tłumaczeń działa także przy wyłączonej opcji. Zmiany ustawień obowiązują od
  następnej sesji OCR.

Bazy z wersji 0.6/0.7 pozostają w tym samym folderze i mają ten sam format.
Eksport/import, profile dynamiczne i opcjonalny lokalny Qwen3 pozostają dostępne.

## Nowość 0.7 — dynamiczne gry / Motion AI

W górnej części aplikacji wybierz profil OCR przed rozpoczęciem sesji:
- **Dokładny** — dotychczasowe pełne OCR; lepszy do gęstych menu i drobnych napisów.
- **Dynamiczny 1280** — zalecany tryb podczas gry; ogranicza dłuższy bok obrazu
  do 1280 pikseli, zachowuje proporcje i przelicza pozycje nakładki na pełny ekran.
- **Dynamiczny 960** — najmniej pikseli do analizy, może przeoczyć mały tekst.

Profile dynamiczne ustawiają odstęp 0,02 s, nie wymagają drugiego odczytu do
potwierdzenia etykiety, skracają podtrzymywanie zanikającego tekstu i wyłączają
powiększenie obrazu. Turbo nadal skanuje tylko zmiany, gdy to możliwe.
Przy dużym ruchu skanowany jest mniejszy obraz, a nie pełny obraz monitora.
Jeśli zaznaczony obszar jest już mniejszy niż docelowy limit, pozostaje w natywnej
rozdzielczości. Na ekranie 1920×1080 profil 1280 analizuje 1280×720 pikseli,
a profil 960 analizuje 960×540. To odpowiednio ~56% i 75% mniej pikseli, nie
gwarancja proporcjonalnego przyspieszenia modelu.

W trybie **Interfejs gry (w miejscu)** skanowanie działa w oddzielnym wątku.
Gotowe tłumaczenia mogą się pojawić w nakładce także podczas następnego
skanowania. Nie ma kolejki starych klatek: następny odczyt pobiera najnowszy
obraz. Pasek stanu pokazuje orientacyjny czas ostatniego pojedynczego odczytu OCR,
nie pełne opóźnienie tłumaczenia. Profil dynamiczny skraca czas oczekiwania,
ale OCR i nowe tłumaczenia nadal wymagają obliczeń. Nie gwarantuje 50 klatek/s
ani natychmiastowego odczytu błyskawicznie znikającego tekstu.

Jeśli małe czcionki znikają, wybierz Dynamiczny 1280 zamiast 960,
albo zaznacz tylko obszar HUD/dialogów, ewentualnie powróć do trybu Dokładny.
W razie spadków FPS zwiększ odstęp do 0,05–0,10 s albo wyłącz korektę AI.
W trybie **Dialogi i napisy** odczyt i tłumaczenie również pracują niezależnie;
spóźnione tłumaczenie poprzedniego napisu nie zastępuje nowego.
Baza pamięci z 0.6, jej eksport/import i model Qwen3 pozostają bez zmian.

## Alternatywa — małe modele Qwen3 (opcjonalne)

1. Uruchom **Zainstaluj_AI.bat**. Jeśli nie masz Ollama, skrypt otworzy oficjalną
   stronę instalatora. Zainstaluj Ollama, uruchom ją i ponownie wykonaj skrypt.
2. W instalatorze wybierz 3 dla **qwen3:0.6b** (ok. 523 MB) albo 4 dla **qwen3:1.7b**
   (ok. 1,4 GB). To rozmiar modeli, bez aplikacji i pamięci roboczej.
3. Uruchom **Sprawdz_AI.bat**, wybierając ten sam model — test faktycznego wnioskowania.
4. W GameLingo wybierz **Pełne offline · MAX + model**, zaznacz **Korekta lokalna AI**
   i wybierz qwen3:0.6b. Opcja jest domyślnie wyłączona, więc nie wymaga instalacji
   Ollama, jeśli nie chcesz jej używać. Włącz przed rozpoczęciem sesji OCR.

GameLingo wyświetla tłumaczenie ze słownika/pamięci/Argos, nie czekając na AI.
Osobna, ograniczona kolejka AI poprawia dłuższe fragmenty w tle; krótkie znane
etykiety i słownik pozostają bez zmian. W razie błędu Argos AI może spróbować
przetłumaczyć nieznany fragment do 420 znaków. Korekta nie blokuje OCR i nie
uruchamia lektora po raz drugi. Aplikacja nie wysyła zapytań do zewnętrznego API
AI: łączy się wyłącznie z 127.0.0.1:11434, bez pośrednika i przekierowań.
Internet jest potrzebny podczas instalacji i pobierania modeli.

AI pracuje bez trybu myślenia; model pozostaje załadowany przez 10 minut po
zapytaniu. Ollama automatycznie wybiera dostępne urządzenie. Jeśli gra wykorzystuje
całą pamięć VRAM, AI może działać wolniej albo powodować spadek FPS; wyłącz korektę,
jeśli tak się dzieje. Model 0.6B jest mały i nie gwarantuje lepszej jakości;
1.7B może lepiej rozumieć kontekst, ale potrzebuje więcej zasobów. Sprawdzane są
liczby, popularne placeholdery i format wyniku, lecz błędy znaczeniowe są możliwe.
Brak odpowiedzi/nieprawidłowy wynik nie usuwa podstawowego tłumaczenia.

Poprawki zapisują się w osobnej lokalnej pamięci SQLite
`%LOCALAPPDATA%\GameLingo\ai_cache_v1.sqlite3` (jeśli włączony jest zapis).
Ponowny odczyt dokładnie tego samego tekstu, tłumaczenia bazowego, modelu i pary
języków nie wymaga kolejnej inferencji. Możesz usunąć ten plik oraz jego -wal i -shm
po zamknięciu GameLingo. Nie są to zmienione wagi modelu, tylko pamięć wyników.

Pierwsza paczka Argos to do 8 krótszych fragmentów, następne do 24; pamięć
tłumaczeń jest sprawdzana tylko raz dla identycznego tekstu w danej klatce.
Ustaw OCR na 0,05–0,10 s i zostaw Turbo włączone. Nie jest to gwarantowany czas
tłumaczenia nowego tekstu ani generacji modelu.

Dokumentacja modeli i instalacji: https://ollama.com/library/qwen3 ,
https://ollama.com/download/windows , https://docs.ollama.com/api/generate .

## Pełne tłumaczenie interfejsu

- Uruchom grę w oknie bez ramek albo zwykłym oknie.
- Wybierz **Interfejs gry (w miejscu)** i **Cały monitor**.
- Domyślny silnik **Pełne offline · MAX + model** korzysta kolejno ze słownika,
  pamięci wyników i lokalnego modelu. Nie ogranicza się do wbudowanego słownika.
- Wybierz język gry i tłumaczenia; domyślnie angielski → polski.
- Kliknij **Uruchom OCR**. Panel zostanie zminimalizowany, przejdź do gry.
- Zatrzymaj OCR globalnym skrótem **Ctrl+Alt+G**. Gdy skrót jest zajęty,
  przywróć panel z paska zadań i wybierz Zatrzymaj.

Znane etykiety są tłumaczone od razu. Teksty wymagające inferencji są tłumaczone w tle
w paczkach do 24 oddzielnych fragmentów. Po zmianie ekranu kolejka porzuca nieaktualne
zadania, które jeszcze nie trafiły do modelu. OCR nadal działa podczas tłumaczenia.

Dłuższe napisy próbują zmieścić się przez poszerzenie, zawinięcie i dopasowanie
czcionki. W bardzo ciasnym interfejsie część etykiety może być skrócona; po zatrzymaniu
OCR użyj **Cały tekst**, aby obejrzeć pełne wyniki ostatniego skanowania wraz z oznaczeniem
jeszcze niewykonanych tłumaczeń, lub **Kopiuj**. To nakładka, nie modyfikacja gry.

## Pamięć tłumaczeń — zapamiętywanie wyniku modelu

Zgodnie z założeniem nowej wersji, wynik nowego tłumaczenia przez lokalny model zostaje
automatycznie zapisany w bazie SQLite na dysku. Przy ponownym odczycie identycznego
tekstu program wykorzystuje gotowe tłumaczenie, bez ponownej inferencji modelu.
Wczytuje wyniki również po zamknięciu i ponownym uruchomieniu programu.

- Pamięć w trakcie sesji: do 40 000 wyników.
- Pamięć trwała Argos i AI: bez limitu liczby wpisów w aplikacji, bez automatycznego kasowania najstarszych rekordów. Ograniczenia fizyczne to wolne miejsce i możliwości SQLite. Bufor RAM pozostaje do 40 000 wyników na silnik.
- Zapis jest oddzielny dla każdej pary języków. Nie łączy wyników różnych języków.
- Lokalizacja: `%LOCALAPPDATA%\GameLingo\model_cache_v1.sqlite3`.
- Opcja **Zapisuj tłumaczenia lokalnie** jest domyślnie włączona. Wyłącz ją przed
  rozpoczęciem sesji, jeśli nie chcesz odczytywać ani zapisywać trwałej pamięci.
  Istniejące dane pozostaną na dysku. Aby je usunąć, zamknij wszystkie okna GameLingo
  i usuń wymieniony plik oraz ewentualne pliki `-wal` i `-shm` o tej samej nazwie.
- Zapisywany jest rozpoznany i przetłumaczony tekst lokalnego modelu, nie obraz ekranu.
  Może zawierać tekst czatu gry. Nie używaj zapisu podczas pracy z informacjami poufnymi.
- Tryb online nie korzysta z tej trwałej pamięci.
- Jest to pamięć wyników, nie ponowne trenowanie wag modelu. Jeśli OCR odczyta ten sam
  tekst z inną literą lub zmienioną liczbą, może potraktować go jako nowy.

## Nowość 0.6 — przenoszenie pamięci na inny komputer

Bazy z wersji 0.4/0.5 są zgodne z 0.6, więc po aktualizacji odczytują się z tego samego
folderu użytkownika. Aktualizacja nie odzyskuje wpisów skasowanych przez dawne limity.
Nie zmieniaj nazw plików. Włącz opcję **Zapisuj tłumaczenia lokalnie**.

1. Zakończ sesję OCR. Kliknij **Baza tłumaczeń** w dolnej części GameLingo (potwierdzenie
   zamknie główną aplikację) albo po zamknięciu GameLingo uruchom **Baza_tlumaczen.bat**.
2. **Eksportuj ZIP** tworzy jedną kopię obydwu baz (Argos i korekty AI).
   Używa mechanizmu kopii SQLite, uwzględniając zatwierdzone wpisy w dzienniku WAL.
3. Przenieś ten ZIP na inny komputer np. pendrive'em. Zainstaluj GameLingo w wersji 0.6 lub nowszej.
4. Zamknij GameLingo na docelowym komputerze i uruchom Baza_tlumaczen.bat.
   Kliknij **Importuj ZIP**. Istniejące wpisy są zachowywane, a brakujące dodawane.
   Powtórzenie importu nie tworzy duplikatów.
5. Kliknij **Uruchom GameLingo**. W pamięci zostaną wykorzystane zgodne pary języków,
   teksty oraz właściwy model AI (i tłumaczenie podstawowe). Wagi modeli nie są
   częścią kopii — zainstaluj Argos/Ollama osobno, aby tłumaczyć nowe teksty.

Menedżer pokazuje faktyczną liczbę i rozmiar zapisanych wpisów oraz otwiera folder
`%LOCALAPPDATA%\GameLingo`. Liczenie, import i eksport odbywają się w tle menedżera.
Kopie ZIP przechowują tekst gry, nie obrazy ani modele. Nie są szyfrowane.
Zachowaj je prywatnie — mogą obejmować rozpoznany czat gry. Importuj tylko własne
zaufane kopie. Przed przeniesieniem dużych baz zapewnij miejsce na pliki tymczasowe.
Eksport nie kasuje danych, import nie nadpisuje istniejących tłumaczeń.
Nie ograniczamy bazy liczbą 250 000 wpisów; jeśli dysk się zapełni, zapis kolejnych
wyników nie będzie możliwy. Własny plik glossary_user.tsv jest osobnym słownikiem;
jeśli był przez Ciebie zmieniany, skopiuj go osobno.

## Prędkość i tryby

**Pełne offline · MAX + model (domyślny):**
- Wbudowany słownik 3194 unikalnych angielskich wpisów EN/PL/ES, w tym warianty
  ustawień i komend klawiszowych, oraz reguły dynamicznych wartości HUD.
- Lokalny model Argos wykorzystany bezpośrednio przez CTranslate2, z inferencją
  grupową, beam_size=1, INT8 CPU i ponownym użyciem załadowanych modeli.
- Jeżeli wszystkie widoczne etykiety są w pamięci, model nie jest ładowany w ogóle.
  Model ładuje się na pierwszej nowej paczce lub po kliknięciu Sprawdź model offline.
- **CUDA (jeśli dostępna)** — opcjonalna próba akceleracji INT8/FP16 NVIDIA, wymaga
  zgodnego CTranslate2, sterownika i bibliotek CUDA. Nie instaluje sterowników.
  Jeśli GPU jest niedostępne lub zgłosi błąd, użyje CPU. Domyślnie CPU, by nie konkurować
  o zasoby GPU z grą. Faktycznie używane urządzenie pokazuje status.
- PL↔ES używa bezpośredniego zainstalowanego modelu albo dwóch modeli przez EN.

**Tylko słownik MAX (offline):** działa bez instalowania modelu, ale pomija nieznane
teksty. Nie wybieraj go, jeśli oczekujesz tłumaczenia dowolnego opisu przedmiotu.

**Google (online, tekst):** eksperymentalna usługa publiczna, nieoficjalny endpoint;
po zgodzie wysyła rozpoznany tekst i kody języków. Nie wysyła obrazu i może nie działać.

**Turbo OCR:** analiza zmienionych regionów, użycie ostatnich wyników przy identycznej
klatce, pełne odczyty przy dużej zmianie lub okresowo przy zmienionym obrazie.
Dla ekranów o wysokiej rozdzielczości pełne skanowanie wykorzystuje nakładające
się wycinki, by nie zmniejszać nadmiernie drobnego tekstu. Obniżony próg OCR i brak
dawnych limitów 240 etykiet / 250 znaków zwiększają pokrycie odczytu. Małe liczby bez
tekstu nie muszą być tłumaczone i pozostają na ekranie w oryginale.

Domyślny odstęp OCR: 0,10 s; można wybrać 0,05 s, ale to nie jest gwarantowany czas
przetworzenia. Czas zależy od liczby etykiet, poruszającego się tła i sprzętu.
Jeżeli pojawia się mniej tekstu niż powinno, spróbuj włączyć powiększenie ×1,5,
zaznaczyć mniejszy region lub wyłączyć Turbo. Nakładka zachowuje istniejące etykiety
na krótko przy utracie OCR i aktualizuje tylko zmienione elementy.

Słownik można rozszerzyć własnymi wpisami: skopiuj `glossary_user.example.tsv`
do `glossary_user.tsv` (jeśli nie masz już własnego pliku). Kolumny EN, PL, ES
rozdziel tabulatorem, zapisz UTF-8 i uruchom aplikację ponownie.

## Pozostałe funkcje

- **Dialogi i napisy:** wybierz dolny fragment ekranu, opcjonalnie lektor i głośność.
  Zmiany języka, trybu, silnika, OCR, CUDA i zapisu działają po wznowieniu skanowania.
- **Odtwórz demo** — przykładowe dialogi bez OCR i bez modelu.
- **Okno testowe OCR** — autorska scena z menu i dialogami do rzeczywistego testu.
- **Sprawdź model offline** — sprawdza gotowość zainstalowanej pary językowej.
- **Sprawdz_offline.bat** — rzeczywisty test EN→PL na komputerze użytkownika;
  wypisuje czas pierwszej paczki, rozgrzanego modelu i odczytu wbudowanej pamięci.
  Nie pobiera danych ani nie wysyła tekstu. Test nie mierzy szybkości OCR.

## Ograniczenia i weryfikacja

Nie jest to gwarancja tłumaczenia 100% tekstu każdego ekranu. OCR może przeoczyć
bardzo małe, niewyraźne, ozdobne albo ruchome napisy. Tłumaczenie maszynowe może
pomylić specjalistyczną terminologię. Nakładka wymaga Windows 10 2004+ lub nowszego
i wykluczenia z przechwytywania; pełny ekran wyłączny może nie działać. Używaj tylko
w grach, które dopuszczają takie nakładki. Nie próbuj omijać anti-cheat.

Wykonano 88 testów logiki w Linuxie: rozpoznawanie współrzędnych symulowanym OCR,
deduplikacja, paczki z zastępczym modelem, kolejka, trwały SQLite po restarcie i
aktualizacja nakładki. Nie uruchomiono prawdziwego modelu Argos/CTranslate2 i OCR
w Windows w tym środowisku. Rzeczywista dokładność, prędkość i CUDA wymagają testu
na docelowym komputerze. Skrypt diagnostyczny służy do pomiaru lokalnego.

Nie ma gotowego exe ani APK. Pakiet zawiera kod Python i instalatory BAT.

## Źródła techniczne i pliki

- API CTranslate2: https://opennmt.net/CTranslate2/python/ctranslate2.Translator.html
- Wydajność CTranslate2: https://opennmt.net/CTranslate2/performance.html
- Format i tokenizer pakietów Argos: https://github.com/argosopentech/argos-translate
- RapidOCR 1.4.4: https://rapidai.github.io/RapidOCRDocs/v1.4.4/install_usage/api/RapidOCR/

`gamelingo.py` — GUI, `engine.py` — OCR i kolejka,
`offline_engine.py` — lokalna inferencja i baza wyników,
`menu_overlay.py` — nakładka, `glossary*.py` — słownik,
`install_models.py` — instalacja i weryfikacja, `check_offline.py` — diagnostyka,
`tests/` — testy (uruchom: `python -m unittest discover -s tests -v`).
