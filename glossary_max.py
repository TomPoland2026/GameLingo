"""Original multilingual gaming vocabulary, expanded for GameLingo 0.3.
Rows are EN | PL | ES. Entries are generic UI terms, not copied from games.
"""
def rows(raw):
    result=[]
    for line in raw.strip().splitlines():
        if line.strip() and not line.startswith("#"):
            fields=tuple(x.strip() for x in line.split("|"))
            if len(fields)!=3 or not all(fields):
                raise ValueError(f"Bad glossary entry: {line}")
            result.append(fields)
    return result

EXTRA = rows("""
# Main menu, session and controls
Start Game|Rozpocznij grę|Iniciar partida
Start New Game|Rozpocznij nową grę|Iniciar nueva partida
Load Last Save|Wczytaj ostatni zapis|Cargar última partida
Quick Save|Szybki zapis|Guardado rápido
Quick Load|Szybkie wczytanie|Carga rápida
Autosave|Automatyczny zapis|Guardado automático
Manual Save|Zapis ręczny|Guardado manual
Save Slot|Miejsce zapisu|Ranura de guardado
Select Save Slot|Wybierz miejsce zapisu|Elegir ranura
Overwrite Save|Nadpisz zapis|Sobrescribir partida
Delete Save|Usuń zapis|Eliminar partida
Save and Exit|Zapisz i wyjdź|Guardar y salir
Exit to Desktop|Wyjdź do pulpitu|Salir al escritorio
Return to Main Menu|Wróć do menu głównego|Volver al menú principal
Return to Game|Wróć do gry|Volver al juego
Restart|Uruchom ponownie|Reiniciar
Restart Mission|Uruchom misję ponownie|Reiniciar misión
Restart Checkpoint|Wróć do punktu kontrolnego|Reiniciar punto de control
Checkpoint|Punkt kontrolny|Punto de control
New Session|Nowa sesja|Nueva sesión
Create Game|Utwórz grę|Crear partida
Host Game|Hostuj grę|Alojar partida
Join Game|Dołącz do gry|Unirse a partida
Find Game|Znajdź grę|Buscar partida
Matchmaking|Dobieranie graczy|Emparejamiento
Lobby|Poczekalnia|Sala
Invite Friends|Zaproś znajomych|Invitar amigos
Ready|Gotowy|Listo
Not Ready|Nie gotowy|No listo
Waiting for Players|Oczekiwanie na graczy|Esperando jugadores
Server Browser|Przeglądarka serwerów|Navegador de servidores
Refresh List|Odśwież listę|Actualizar lista
Direct Connect|Połączenie bezpośrednie|Conexión directa
Favorite Servers|Ulubione serwery|Servidores favoritos
Public Game|Gra publiczna|Partida pública
Private Game|Gra prywatna|Partida privada
Local Game|Gra lokalna|Partida local
Co-op|Kooperacja|Cooperativo
Online Co-op|Kooperacja online|Cooperativo en línea
Local Co-op|Kooperacja lokalna|Cooperativo local
Split Screen|Podzielony ekran|Pantalla dividida
Dedicated Server|Serwer dedykowany|Servidor dedicado
Player List|Lista graczy|Lista de jugadores
Player Name|Nazwa gracza|Nombre del jugador
Username|Nazwa użytkownika|Nombre de usuario
Password|Hasło|Contraseña
Server Name|Nazwa serwera|Nombre del servidor
Server Password|Hasło serwera|Contraseña del servidor
Max Players|Maksymalna liczba graczy|Máximo de jugadores
Ping|Ping|Ping
Region|Region|Región
Latency|Opóźnienie|Latencia
Connection Status|Stan połączenia|Estado de conexión
Connected|Połączono|Conectado
Connecting|Łączenie|Conectando
Reconnecting|Ponowne łączenie|Reconectando
Connection Failed|Połączenie nieudane|Error de conexión
Network Error|Błąd sieci|Error de red
Server Full|Serwer pełny|Servidor lleno
Server Offline|Serwer niedostępny|Servidor desconectado
Version Mismatch|Niezgodna wersja|Versión incompatible
Loading Screen|Ekran wczytywania|Pantalla de carga
Please Wait|Proszę czekać|Espera
Press Start|Naciśnij Start|Pulsa Start
Press Enter|Naciśnij Enter|Pulsa Enter
Hold to Skip|Przytrzymaj, aby pominąć|Mantén para saltar
Skip|Pomiń|Saltar
Skip Cutscene|Pomiń przerywnik|Saltar escena
Skip Tutorial|Pomiń samouczek|Saltar tutorial
Show Tutorial|Pokaż samouczek|Mostrar tutorial
Are you sure?|Czy na pewno?|¿Estás seguro?
Unsaved Changes|Niezapisane zmiany|Cambios sin guardar
Changes Applied|Zastosowano zmiany|Cambios aplicados
Discard Changes|Odrzuć zmiany|Descartar cambios
Keep Changes|Zachowaj zmiany|Conservar cambios
Restore Defaults|Przywróć domyślne|Restaurar valores predeterminados
Apply Changes|Zastosuj zmiany|Aplicar cambios
Apply and Close|Zastosuj i zamknij|Aplicar y cerrar
Reset Settings|Resetuj ustawienia|Restablecer ajustes
Reset All|Resetuj wszystko|Restablecer todo
Default|Domyślne|Predeterminado
Recommended|Zalecane|Recomendado
Automatic|Automatycznie|Automático
Manual|Ręcznie|Manual
Custom Settings|Ustawienia własne|Ajustes personalizados
Game Settings|Ustawienia gry|Ajustes del juego
Difficulty Settings|Ustawienia trudności|Ajustes de dificultad
Control Settings|Ustawienia sterowania|Ajustes de controles
Graphics Settings|Ustawienia grafiki|Ajustes gráficos
Audio Settings|Ustawienia dźwięku|Ajustes de audio
Display Settings|Ustawienia ekranu|Ajustes de pantalla
Network Settings|Ustawienia sieci|Ajustes de red
Language Settings|Ustawienia języka|Ajustes de idioma
Interface Settings|Ustawienia interfejsu|Ajustes de interfaz
Accessibility Settings|Ustawienia dostępności|Ajustes de accesibilidad
Account Settings|Ustawienia konta|Ajustes de cuenta
Privacy Settings|Ustawienia prywatności|Ajustes de privacidad
Profile|Profil|Perfil
Edit Profile|Edytuj profil|Editar perfil
Download|Pobierz|Descargar
Downloading|Pobieranie|Descargando
Installing|Instalowanie|Instalando
Update Available|Dostępna aktualizacja|Actualización disponible
Checking for Updates|Sprawdzanie aktualizacji|Buscando actualizaciones
Mods|Mody|Mods
Mod Manager|Menedżer modów|Gestor de mods
Installed Mods|Zainstalowane mody|Mods instalados
Enable Mod|Włącz mod|Activar mod
Disable Mod|Wyłącz mod|Desactivar mod
Load Order|Kolejność ładowania|Orden de carga
Content|Zawartość|Contenido
Downloadable Content|Dodatkowa zawartość|Contenido descargable
Expansion|Rozszerzenie|Expansión
Add-ons|Dodatki|Complementos
# Graphics, audio and input
Display Mode|Tryb wyświetlania|Modo de pantalla
Screen Mode|Tryb ekranu|Modo de pantalla
Refresh Rate|Częstotliwość odświeżania|Frecuencia de actualización
Monitor|Monitor|Monitor
Screen|Ekran|Pantalla
Aspect Ratio|Proporcje ekranu|Relación de aspecto
Resolution Scale|Skala rozdzielczości|Escala de resolución
Render Scale|Skala renderowania|Escala de renderizado
Render Resolution|Rozdzielczość renderowania|Resolución de renderizado
Dynamic Resolution|Dynamiczna rozdzielczość|Resolución dinámica
Target Frame Rate|Docelowa liczba klatek|Tasa de fotogramas objetivo
Frame Rate|Liczba klatek na sekundę|Tasa de fotogramas
Maximum FPS|Maksymalne FPS|FPS máximos
Unlimited|Bez limitu|Sin límite
Fidelity|Wierność obrazu|Fidelidad
Graphics Preset|Preset graficzny|Preajuste gráfico
Quality Preset|Preset jakości|Preajuste de calidad
Vertical Sync|Synchronizacja pionowa|Sincronización vertical
VSync|Synchronizacja pionowa|Sincronización vertical
Anti-Aliasing|Wygładzanie krawędzi|Suavizado de bordes
Anisotropic Filtering|Filtrowanie anizotropowe|Filtrado anisotrópico
Ambient Occlusion|Okluzja otoczenia|Oclusión ambiental
Screen Space Reflections|Odbicia przestrzeni ekranu|Reflejos en espacio de pantalla
Ray Tracing|Śledzenie promieni|Trazado de rayos
Path Tracing|Śledzenie ścieżek|Trazado de trayectorias
Global Illumination|Globalne oświetlenie|Iluminación global
Volumetric Lighting|Oświetlenie wolumetryczne|Iluminación volumétrica
Volumetric Fog|Mgła wolumetryczna|Niebla volumétrica
Fog|Mgła|Niebla
Bloom|Poświata|Resplandor
Lens Flare|Flara obiektywu|Destello de lente
Film Grain|Ziarno filmowe|Grano de película
Depth of Field|Głębia ostrości|Profundidad de campo
Chromatic Aberration|Aberracja chromatyczna|Aberración cromática
Vignette|Winieta|Viñeta
Sharpening|Wyostrzanie|Nitidez
Screen Shake|Drgania ekranu|Sacudida de pantalla
Camera Shake|Drgania kamery|Sacudida de cámara
Camera Sensitivity|Czułość kamery|Sensibilidad de cámara
Camera Distance|Odległość kamery|Distancia de cámara
Camera Mode|Tryb kamery|Modo de cámara
First Person|Pierwsza osoba|Primera persona
Third Person|Trzecia osoba|Tercera persona
Free Camera|Swobodna kamera|Cámara libre
Photo Mode|Tryb fotograficzny|Modo foto
Hide HUD|Ukryj HUD|Ocultar HUD
HUD Scale|Skala HUD|Escala de HUD
HUD Opacity|Przezroczystość HUD|Opacidad del HUD
UI Scale|Skala interfejsu|Escala de interfaz
UI Opacity|Przezroczystość interfejsu|Opacidad de interfaz
Safe Area|Bezpieczny obszar|Área segura
Color Blind Mode|Tryb dla daltonistów|Modo daltónico
Color Correction|Korekcja kolorów|Corrección de color
Gamma|Gamma|Gamma
HDR|HDR|HDR
Max Luminance|Maksymalna luminancja|Luminancia máxima
Black Level|Poziom czerni|Nivel de negro
Upscaling|Skalowanie obrazu|Escalado de imagen
Frame Generation|Generowanie klatek|Generación de fotogramas
Super Resolution|Superrozdzielczość|Superresolución
Balanced|Zrównoważony|Equilibrado
Ultra Performance|Ultra wydajność|Rendimiento ultra
Native|Natywny|Nativo
Texture Streaming|Strumieniowanie tekstur|Transmisión de texturas
Level of Detail|Poziom szczegółowości|Nivel de detalle
Object Detail|Szczegółowość obiektów|Detalle de objetos
Grass Density|Gęstość trawy|Densidad de hierba
Crowd Density|Gęstość tłumu|Densidad de multitudes
Particle Effects|Efekty cząsteczkowe|Efectos de partículas
Water Reflections|Odbicia w wodzie|Reflejos del agua
Shadow Distance|Zasięg cieni|Distancia de sombras
Streaming Budget|Budżet strumieniowania|Presupuesto de transmisión
Video Memory|Pamięć wideo|Memoria de vídeo
VRAM Usage|Użycie VRAM|Uso de VRAM
GPU Usage|Użycie GPU|Uso de GPU
CPU Usage|Użycie CPU|Uso de CPU
Music|Muzyka|Música
Voice|Głos|Voz
Dialogue|Dialogi|Diálogos
Voice Chat|Czat głosowy|Chat de voz
Text Chat|Czat tekstowy|Chat de texto
Sound Device|Urządzenie audio|Dispositivo de sonido
Output Device|Urządzenie wyjściowe|Dispositivo de salida
Input Device|Urządzenie wejściowe|Dispositivo de entrada
Microphone|Mikrofon|Micrófono
Microphone Volume|Głośność mikrofonu|Volumen del micrófono
Voice Chat Volume|Głośność czatu głosowego|Volumen del chat de voz
Dialogue Volume|Głośność dialogów|Volumen de diálogos
Ambient Volume|Głośność otoczenia|Volumen ambiental
Audio Mix|Miks dźwięku|Mezcla de audio
Headphones|Słuchawki|Auriculares
Speakers|Głośniki|Altavoces
Mute|Wycisz|Silenciar
Unmute|Wyłącz wyciszenie|Activar sonido
Push to Talk|Naciśnij, aby mówić|Pulsar para hablar
Open Microphone|Otwarty mikrofon|Micrófono abierto
Subtitle Size|Rozmiar napisów|Tamaño de subtítulos
Subtitle Background|Tło napisów|Fondo de subtítulos
Subtitle Language|Język napisów|Idioma de subtítulos
Audio Language|Język dźwięku|Idioma de audio
Text Language|Język tekstu|Idioma de texto
Voice Language|Język głosów|Idioma de voces
Invert Mouse|Odwróć mysz|Invertir ratón
Invert Y Axis|Odwróć oś Y|Invertir eje Y
Invert X Axis|Odwróć oś X|Invertir eje X
Mouse Acceleration|Akceleracja myszy|Aceleración del ratón
Mouse Smoothing|Wygładzanie myszy|Suavizado del ratón
Raw Input|Surowe wejście|Entrada directa
Aim Sensitivity|Czułość celowania|Sensibilidad de apuntado
Look Sensitivity|Czułość rozglądania|Sensibilidad de vista
Controller Sensitivity|Czułość kontrolera|Sensibilidad del mando
Controller Layout|Układ kontrolera|Diseño del mando
Deadzone|Martwa strefa|Zona muerta
Vibration|Wibracje|Vibración
Force Feedback|Sprzężenie zwrotne|Retroalimentación de fuerza
Steering Sensitivity|Czułość kierownicy|Sensibilidad de dirección
Steering Nonlinearity|Nieliniowość kierowania|No linealidad de dirección
Keybinds|Przypisania klawiszy|Asignaciones de teclas
Rebind|Zmień przypisanie|Reasignar
Unassigned|Nieprzypisany|Sin asignar
Primary Key|Klawisz główny|Tecla principal
Secondary Key|Klawisz dodatkowy|Tecla secundaria
Hold|Przytrzymaj|Mantener
Toggle|Przełącz|Alternar
Move Forward|Idź do przodu|Avanzar
Move Backward|Idź do tyłu|Retroceder
Move Left|Idź w lewo|Mover a la izquierda
Move Right|Idź w prawo|Mover a la derecha
Look Up|Spójrz w górę|Mirar arriba
Look Down|Spójrz w dół|Mirar abajo
Look Left|Spójrz w lewo|Mirar a la izquierda
Look Right|Spójrz w prawo|Mirar a la derecha
Walk|Idź|Caminar
Run|Biegnij|Correr
Sprint|Sprint|Esprintar
Jump|Skocz|Saltar
Crouch|Kucnij|Agacharse
Prone|Połóż się|Tumbarse
Climb|Wspinaj się|Escalar
Swim|Płyń|Nadar
Dodge|Unik|Esquivar
Roll|Przetoczenie|Rodar
Block|Blokuj|Bloquear
Aim|Celuj|Apuntar
Primary Attack|Atak podstawowy|Ataque principal
Secondary Attack|Atak dodatkowy|Ataque secundario
Melee Attack|Atak wręcz|Ataque cuerpo a cuerpo
Special Attack|Atak specjalny|Ataque especial
Switch Weapon|Zmień broń|Cambiar arma
Next Weapon|Następna broń|Arma siguiente
Previous Weapon|Poprzednia broń|Arma anterior
Quick Slot|Szybkie miejsce|Ranura rápida
Quick Access|Szybki dostęp|Acceso rápido
Quick Menu|Szybkie menu|Menú rápido
Toggle Inventory|Przełącz ekwipunek|Alternar inventario
Open Map|Otwórz mapę|Abrir mapa
Pause Game|Wstrzymaj grę|Pausar partida
# Character, skills, quests and HUD
Character Sheet|Karta postaci|Ficha de personaje
Character Level|Poziom postaci|Nivel del personaje
Class|Klasa|Clase
Race|Rasa|Raza
Origin|Pochodzenie|Origen
Background|Tło postaci|Trasfondo
Appearance|Wygląd|Apariencia
Gender|Płeć|Género
Male|Mężczyzna|Masculino
Female|Kobieta|Femenino
Hair|Włosy|Cabello
Hair Color|Kolor włosów|Color de cabello
Eye Color|Kolor oczu|Color de ojos
Skin Color|Kolor skóry|Color de piel
Body Type|Typ sylwetki|Tipo de cuerpo
Randomize|Losuj|Aleatorizar
Attributes|Atrybuty|Atributos
Strength|Siła|Fuerza
Dexterity|Zręczność|Destreza
Intelligence|Inteligencja|Inteligencia
Endurance|Wytrzymałość|Aguante
Constitution|Kondycja|Constitución
Agility|Zwinność|Agilidad
Perception|Spostrzegawczość|Percepción
Charisma|Charyzma|Carisma
Luck|Szczęście|Suerte
Wisdom|Mądrość|Sabiduría
Vitality|Witalność|Vitalidad
Willpower|Siła woli|Fuerza de voluntad
Armor Rating|Wartość pancerza|Valor de armadura
Critical Chance|Szansa na trafienie krytyczne|Probabilidad de crítico
Critical Damage|Obrażenia krytyczne|Daño crítico
Attack Speed|Szybkość ataku|Velocidad de ataque
Movement Speed|Szybkość ruchu|Velocidad de movimiento
Cast Speed|Szybkość rzucania zaklęć|Velocidad de lanzamiento
Melee Damage|Obrażenia wręcz|Daño cuerpo a cuerpo
Ranged Damage|Obrażenia dystansowe|Daño a distancia
Magic Damage|Obrażenia magiczne|Daño mágico
Fire Damage|Obrażenia od ognia|Daño de fuego
Cold Damage|Obrażenia od zimna|Daño de frío
Poison Damage|Obrażenia od trucizny|Daño de veneno
Lightning Damage|Obrażenia od błyskawic|Daño de rayo
Physical Damage|Obrażenia fizyczne|Daño físico
Damage Resistance|Odporność na obrażenia|Resistencia al daño
Fire Resistance|Odporność na ogień|Resistencia al fuego
Cold Resistance|Odporność na zimno|Resistencia al frío
Poison Resistance|Odporność na truciznę|Resistencia al veneno
Magic Resistance|Odporność na magię|Resistencia mágica
Health Regeneration|Regeneracja zdrowia|Regeneración de salud
Stamina Regeneration|Regeneracja wytrzymałości|Regeneración de resistencia
Mana Regeneration|Regeneracja many|Regeneración de maná
Max Health|Maksymalne zdrowie|Salud máxima
Max Stamina|Maksymalna wytrzymałość|Resistencia máxima
Max Mana|Maksymalna mana|Maná máximo
Hit Points|Punkty życia|Puntos de salud
Skill Tree|Drzewko umiejętności|Árbol de habilidades
Talent Points|Punkty talentów|Puntos de talento
Perks|Talenty|Ventajas
Abilities|Zdolności|Habilidades
Spells|Zaklęcia|Hechizos
Magic|Magia|Magia
Passive Skills|Umiejętności pasywne|Habilidades pasivas
Active Skills|Umiejętności aktywne|Habilidades activas
Skill Level|Poziom umiejętności|Nivel de habilidad
Unlock Skill|Odblokuj umiejętność|Desbloquear habilidad
Learn Skill|Naucz się umiejętności|Aprender habilidad
Reset Skills|Resetuj umiejętności|Restablecer habilidades
Cooldown|Czas odnowienia|Tiempo de reutilización
Duration|Czas trwania|Duración
Range|Zasięg|Alcance
Radius|Promień|Radio
Cost|Koszt|Coste
Requires|Wymaga|Requiere
Requirements|Wymagania|Requisitos
Level Required|Wymagany poziom|Nivel requerido
Not Enough Points|Za mało punktów|Puntos insuficientes
Not Enough Experience|Za mało doświadczenia|Experiencia insuficiente
Level Up|Awans na wyższy poziom|Subir de nivel
New Level|Nowy poziom|Nuevo nivel
Experience Points|Punkty doświadczenia|Puntos de experiencia
Experience Gained|Zdobyte doświadczenie|Experiencia obtenida
Progress|Postęp|Progreso
Progression|Rozwój|Progresión
Rank|Ranga|Rango
Status Effects|Efekty statusu|Efectos de estado
Buffs|Wzmocnienia|Mejoras
Debuffs|Osłabienia|Penalizaciones
Poisoned|Zatruty|Envenenado
Burning|Podpalony|Ardiendo
Frozen|Zamrożony|Congelado
Bleeding|Krwawiący|Sangrando
Stunned|Ogłuszony|Aturdido
Exhausted|Wyczerpany|Agotado
Overencumbered|Przeciążony|Sobrecargado
Injured|Ranny|Herido
Hungry|Głodny|Hambriento
Thirsty|Spragniony|Sediento
Fatigue|Zmęczenie|Fatiga
Temperature|Temperatura|Temperatura
Body Temperature|Temperatura ciała|Temperatura corporal
Oxygen|Tlen|Oxígeno
Radiation|Promieniowanie|Radiación
Sanity|Poczytalność|Cordura
Morale|Morale|Moral
Hydration|Nawodnienie|Hidratación
Quest|Zadanie|Misión
Main Quest|Zadanie główne|Misión principal
Side Quest|Zadanie poboczne|Misión secundaria
Daily Quest|Zadanie dzienne|Misión diaria
Weekly Quest|Zadanie tygodniowe|Misión semanal
Active Quest|Aktywne zadanie|Misión activa
Track Quest|Śledź zadanie|Seguir misión
Untrack Quest|Przestań śledzić zadanie|Dejar de seguir misión
Accept Quest|Przyjmij zadanie|Aceptar misión
Decline Quest|Odrzuć zadanie|Rechazar misión
Abandon Quest|Porzuć zadanie|Abandonar misión
Quest Updated|Zaktualizowano zadanie|Misión actualizada
Quest Failed|Zadanie nieudane|Misión fallida
Mission Started|Rozpoczęto misję|Misión iniciada
Mission Complete|Misja ukończona|Misión completada
Mission Failed|Misja nieudana|Misión fallida
Mission Objectives|Cele misji|Objetivos de misión
Optional Objectives|Cele opcjonalne|Objetivos opcionales
Current Objective|Aktualny cel|Objetivo actual
Objective Complete|Cel ukończony|Objetivo completado
New Objective|Nowy cel|Nuevo objetivo
Optional|Opcjonalne|Opcional
Bonus Objective|Cel dodatkowy|Objetivo adicional
Destination|Cel podróży|Destino
Location|Lokalizacja|Ubicación
Current Location|Aktualna lokalizacja|Ubicación actual
World Map|Mapa świata|Mapa del mundo
Mini Map|Minimapa|Minimapa
Minimap|Minimapa|Minimapa
Compass|Kompas|Brújula
Map Marker|Znacznik mapy|Marcador de mapa
Place Marker|Umieść znacznik|Colocar marcador
Remove Marker|Usuń znacznik|Eliminar marcador
Set Waypoint|Ustaw punkt trasy|Establecer punto de ruta
Clear Waypoint|Usuń punkt trasy|Borrar punto de ruta
Travel|Podróżuj|Viajar
Travel to Location|Podróżuj do lokalizacji|Viajar a la ubicación
Discovered|Odkryto|Descubierto
Undiscovered|Nieodkryte|Sin descubrir
Explore|Eksploruj|Explorar
Exploration|Eksploracja|Exploración
Dungeon|Loch|Mazmorra
Settlement|Osada|Asentamiento
Village|Wioska|Aldea
Town|Miasteczko|Pueblo
City|Miasto|Ciudad
Camp|Obóz|Campamento
Safe Zone|Bezpieczna strefa|Zona segura
Danger Zone|Strefa zagrożenia|Zona de peligro
Restricted Area|Strefa zamknięta|Zona restringida
Talk|Rozmawiaj|Hablar
Talk to|Porozmawiaj z|Hablar con
Ask|Zapytaj|Preguntar
Leave|Odejdź|Marcharse
Investigate|Zbadaj|Investigar
Collect|Zbierz|Recoger
Deliver|Dostarcz|Entregar
Defeat|Pokonaj|Derrotar
Find|Znajdź|Encontrar
Follow|Podążaj|Seguir
Return to|Wróć do|Volver a
# Inventory, crafting, loot and commerce
Inventory Full|Pełny ekwipunek|Inventario lleno
Inventory Space|Miejsce w ekwipunku|Espacio de inventario
Inventory Slots|Miejsca w ekwipunku|Ranuras de inventario
Carry Weight|Udźwig|Peso transportable
Max Carry Weight|Maksymalny udźwig|Peso máximo
Backpack|Plecak|Mochila
Bag|Torba|Bolsa
Pouch|Sakiewka|Bolsa pequeña
Chest|Skrzynia|Cofre
Container|Pojemnik|Contenedor
Warehouse|Magazyn|Almacén
Loot|Łup|Botín
Loot All|Zbierz cały łup|Recoger todo el botín
Loot Container|Przeszukaj pojemnik|Saquear contenedor
Loot Chest|Przeszukaj skrzynię|Saquear cofre
Pick Up|Podnieś|Recoger
Pick Up All|Podnieś wszystko|Recoger todo
Drop Item|Upuść przedmiot|Soltar objeto
Destroy Item|Zniszcz przedmiot|Destruir objeto
Discard Item|Odrzuć przedmiot|Descartar objeto
Move Item|Przenieś przedmiot|Mover objeto
Move All|Przenieś wszystko|Mover todo
Transfer|Przenieś|Transferir
Transfer All|Przenieś wszystko|Transferir todo
Stack|Stos|Pila
Split Stack|Podziel stos|Dividir pila
Combine|Połącz|Combinar
Sort by Name|Sortuj według nazwy|Ordenar por nombre
Sort by Type|Sortuj według typu|Ordenar por tipo
Sort by Weight|Sortuj według wagi|Ordenar por peso
Sort by Value|Sortuj według wartości|Ordenar por valor
Sort by Rarity|Sortuj według rzadkości|Ordenar por rareza
Filter|Filtruj|Filtrar
All Items|Wszystkie przedmioty|Todos los objetos
Consumables|Przedmioty zużywalne|Consumibles
Materials|Materiały|Materiales
Quest Items|Przedmioty zadania|Objetos de misión
Miscellaneous|Różne|Varios
Favorites|Ulubione|Favoritos
Add to Favorites|Dodaj do ulubionych|Añadir a favoritos
Remove from Favorites|Usuń z ulubionych|Quitar de favoritos
Item Details|Szczegóły przedmiotu|Detalles del objeto
Item Description|Opis przedmiotu|Descripción del objeto
Item Level|Poziom przedmiotu|Nivel del objeto
Item Type|Typ przedmiotu|Tipo de objeto
Item Condition|Stan przedmiotu|Estado del objeto
Rarity|Rzadkość|Rareza
Common|Pospolity|Común
Uncommon|Niepospolity|Poco común
Rare|Rzadki|Raro
Epic|Epicki|Épico
Legendary|Legendarny|Legendario
Mythic|Mityczny|Mítico
Unique|Unikatowy|Único
Broken|Zniszczony|Roto
Damaged|Uszkodzony|Dañado
Worn|Zużyty|Desgastado
Condition|Stan|Estado
Value|Wartość|Valor
Quantity|Ilość|Cantidad
Amount|Ilość|Cantidad
Total|Razem|Total
Available Quantity|Dostępna ilość|Cantidad disponible
Cost to Repair|Koszt naprawy|Coste de reparación
Repair All|Napraw wszystko|Reparar todo
Upgrade Item|Ulepsz przedmiot|Mejorar objeto
Salvage|Odzyskaj materiały|Reciclar
Dismantle|Rozmontuj|Desmontar
Recycle|Przetwórz|Reciclar
Enchant|Zaklnij|Encantar
Enchanting|Zaklinanie|Encantamiento
Socket|Gniazdo|Ranura
Gem|Klejnot|Gema
Rune|Runa|Runa
Blueprint|Schemat|Plano
Blueprints|Schematy|Planos
Recipe|Przepis|Receta
Recipes|Przepisy|Recetas
Craft|Wytwórz|Fabricar
Craft All|Wytwórz wszystko|Fabricar todo
Crafting Station|Stanowisko rzemieślnicze|Estación de fabricación
Workbench|Stół warsztatowy|Banco de trabajo
Forge|Kuźnia|Forja
Furnace|Piec|Horno
Smelter|Huta|Fundición
Anvil|Kowadło|Yunque
Cooking|Gotowanie|Cocina
Brewing|Warzenie|Elaboración
Alchemy|Alchemia|Alquimia
Blacksmithing|Kowalstwo|Herrería
Woodworking|Obróbka drewna|Carpintería
Tailoring|Krawiectwo|Sastrería
Mining|Górnictwo|Minería
Fishing|Wędkarstwo|Pesca
Farming|Rolnictwo|Agricultura
Hunting|Polowanie|Caza
Gathering|Zbieractwo|Recolección
Crafting Queue|Kolejka tworzenia|Cola de fabricación
Crafting Time|Czas tworzenia|Tiempo de fabricación
Materials Required|Wymagane materiały|Materiales necesarios
Missing Materials|Brakujące materiały|Materiales faltantes
Not Enough Resources|Za mało zasobów|Recursos insuficientes
Not Enough Materials|Za mało materiałów|Materiales insuficientes
Not Enough Space|Za mało miejsca|Espacio insuficiente
Already Owned|Już posiadasz|Ya adquirido
Required Tools|Wymagane narzędzia|Herramientas necesarias
Build|Buduj|Construir
Demolish|Rozbierz|Demoler
Rotate|Obróć|Girar
Place|Umieść|Colocar
Move|Przenieś|Mover
Structure|Konstrukcja|Estructura
Foundation|Fundament|Cimiento
Wall|Ściana|Pared
Roof|Dach|Tejado
Floor|Podłoga|Suelo
Door|Drzwi|Puerta
Window|Okno|Ventana
Stairs|Schody|Escaleras
Fence|Ogrodzenie|Valla
Gate|Brama|Puerta
Bridge|Most|Puente
Watchtower|Wieża strażnicza|Torre de vigilancia
Barracks|Koszary|Cuartel
Workshop|Warsztat|Taller
Food|Żywność|Comida
Drink|Napój|Bebida
Water|Woda|Agua
Wood|Drewno|Madera
Stone|Kamień|Piedra
Iron|Żelazo|Hierro
Copper|Miedź|Cobre
Coal|Węgiel|Carbón
Steel|Stal|Acero
Silver|Srebro|Plata
Tin|Cyna|Estaño
Bronze|Brąz|Bronce
Leather|Skóra|Cuero
Cloth|Tkanina|Tela
Fiber|Włókno|Fibra
Rope|Lina|Cuerda
Planks|Deski|Tablones
Logs|Kłody|Troncos
Ore|Ruda|Mineral
Iron Ore|Ruda żelaza|Mineral de hierro
Copper Ore|Ruda miedzi|Mineral de cobre
Scrap Metal|Złom|Chatarra
Plastic|Plastik|Plástico
Glass|Szkło|Vidrio
Clay|Glina|Arcilla
Sand|Piasek|Arena
Cement|Cement|Cemento
Concrete|Beton|Hormigón
Tools|Narzędzia|Herramientas
Pickaxe|Kilof|Pico
Axe|Topór|Hacha
Hammer|Młot|Martillo
Shovel|Łopata|Pala
Saw|Piła|Sierra
Sickle|Sierp|Hoz
Fishing Rod|Wędka|Caña de pescar
Torch|Pochodnia|Antorcha
Lantern|Latarnia|Farol
Bandage|Bandaż|Vendaje
First Aid Kit|Apteczka|Botiquín
Health Potion|Mikstura zdrowia|Poción de salud
Mana Potion|Mikstura many|Poción de maná
Stamina Potion|Mikstura wytrzymałości|Poción de resistencia
Antidote|Antidotum|Antídoto
Potion|Mikstura|Poción
Medicine|Lek|Medicina
Raw Meat|Surowe mięso|Carne cruda
Cooked Meat|Pieczone mięso|Carne cocida
Berries|Jagody|Bayas
Mushrooms|Grzyby|Setas
Herbs|Zioła|Hierbas
Seeds|Nasiona|Semillas
Wheat|Pszenica|Trigo
Flour|Mąka|Harina
Bread|Chleb|Pan
Fish|Ryba|Pez
Armor Pieces|Części pancerza|Piezas de armadura
Helmet|Hełm|Casco
Chestplate|Napierśnik|Peto
Gloves|Rękawice|Guantes
Boots|Buty|Botas
Pants|Spodnie|Pantalones
Cloak|Płaszcz|Capa
Shield|Tarcza|Escudo
Ring|Pierścień|Anillo
Amulet|Amulet|Amuleto
Necklace|Naszyjnik|Collar
Belt|Pas|Cinturón
Sword|Miecz|Espada
Longsword|Długi miecz|Espada larga
Shortsword|Krótki miecz|Espada corta
Dagger|Sztylet|Daga
Mace|Buzdygan|Maza
Spear|Włócznia|Lanza
Bow|Łuk|Arco
Crossbow|Kusza|Ballesta
Staff|Kostur|Bastón
Wand|Różdżka|Varita
Arrows|Strzały|Flechas
Bolts|Bełty|Virotes
Main Hand|Główna ręka|Mano principal
Off Hand|Druga ręka|Mano secundaria
Two Handed|Dwuręczne|A dos manos
One Handed|Jednoręczne|A una mano
Light Armor|Lekki pancerz|Armadura ligera
Heavy Armor|Ciężki pancerz|Armadura pesada
Weapon Slot|Miejsce na broń|Ranura de arma
Armor Slot|Miejsce na pancerz|Ranura de armadura
Merchant|Kupiec|Mercader
Vendor|Sprzedawca|Vendedor
Trader|Handlarz|Comerciante
Buy All|Kup wszystko|Comprar todo
Sell All|Sprzedaj wszystko|Vender todo
Buy Back|Odkup|Recomprar
Trade Goods|Towary handlowe|Mercancías
Shopping Cart|Koszyk|Carrito
Total Price|Cena łączna|Precio total
Sell Price|Cena sprzedaży|Precio de venta
Buy Price|Cena zakupu|Precio de compra
Not Enough Money|Za mało pieniędzy|Dinero insuficiente
Insufficient Funds|Niewystarczające środki|Fondos insuficientes
Out of Stock|Brak w magazynie|Agotado
In Stock|Na stanie|Disponible
Currency|Waluta|Moneda
Coins|Monety|Monedas
Credits Balance|Saldo kredytów|Saldo de créditos
Bank|Bank|Banco
Deposit|Wpłać|Depositar
Withdraw|Wypłać|Retirar
Offer|Oferta|Oferta
# simulation, racing, driving, aviation, space, strategy
Vehicle|Pojazd|Vehículo
Vehicles|Pojazdy|Vehículos
Garage|Garaż|Garaje
Truck|Ciężarówka|Camión
Trailer|Naczepa|Remolque
Cargo|Ładunek|Carga
Cargo Market|Rynek ładunków|Mercado de cargas
Freight Market|Rynek przewozów|Mercado de transporte
Job Market|Rynek zleceń|Mercado de trabajos
External Contracts|Zlecenia zewnętrzne|Contratos externos
Job Details|Szczegóły zlecenia|Detalles del trabajo
Delivery|Dostawa|Entrega
Pickup Location|Miejsce odbioru|Lugar de recogida
Delivery Location|Miejsce dostawy|Lugar de entrega
Delivery Time|Czas dostawy|Hora de entrega
Delivery Completed|Dostawa zakończona|Entrega completada
Cargo Damage|Uszkodzenie ładunku|Daños a la carga
Vehicle Damage|Uszkodzenie pojazdu|Daños al vehículo
Trailer Damage|Uszkodzenie naczepy|Daños al remolque
Distance Remaining|Pozostały dystans|Distancia restante
Estimated Arrival|Przewidywany przyjazd|Llegada estimada
Estimated Time|Przewidywany czas|Tiempo estimado
Speed Limit|Ograniczenie prędkości|Límite de velocidad
Cruise Control|Tempomat|Control de crucero
Parking Brake|Hamulec postojowy|Freno de estacionamiento
Handbrake|Hamulec ręczny|Freno de mano
Engine Brake|Hamulec silnikowy|Freno motor
Retarder|Retarder|Retardador
Gear|Bieg|Marcha
Gearbox|Skrzynia biegów|Caja de cambios
Automatic Transmission|Automatyczna skrzynia biegów|Transmisión automática
Manual Transmission|Ręczna skrzynia biegów|Transmisión manual
Reverse|Wsteczny|Marcha atrás
Neutral|Luz|Punto muerto
Engine|Silnik|Motor
Engine Power|Moc silnika|Potencia del motor
Engine Temperature|Temperatura silnika|Temperatura del motor
Engine Start|Uruchom silnik|Arrancar motor
Engine Stop|Wyłącz silnik|Apagar motor
Ignition|Zapłon|Encendido
Throttle|Gaz|Acelerador
Accelerate|Przyspiesz|Acelerar
Brake|Hamulec|Freno
Clutch|Sprzęgło|Embrague
Steering|Kierowanie|Dirección
Steer Left|Skręć w lewo|Girar a la izquierda
Steer Right|Skręć w prawo|Girar a la derecha
Shift Up|Zmień bieg w górę|Subir marcha
Shift Down|Zmień bieg w dół|Reducir marcha
Fuel Tank|Zbiornik paliwa|Depósito de combustible
Fuel Level|Poziom paliwa|Nivel de combustible
Fuel Consumption|Zużycie paliwa|Consumo de combustible
Fuel Economy|Oszczędność paliwa|Economía de combustible
Low Fuel|Mało paliwa|Poco combustible
Refuel|Zatankuj|Repostar
Fuel Station|Stacja paliw|Gasolinera
Oil Pressure|Ciśnienie oleju|Presión de aceite
Battery|Akumulator|Batería
Battery Level|Poziom akumulatora|Nivel de batería
Tire Pressure|Ciśnienie w oponach|Presión de neumáticos
Tire Wear|Zużycie opon|Desgaste de neumáticos
Tires|Opony|Neumáticos
Wheels|Koła|Ruedas
Suspension|Zawieszenie|Suspensión
Headlights|Reflektory|Faros
High Beams|Światła drogowe|Luces largas
Low Beams|Światła mijania|Luces de cruce
Turn Signals|Kierunkowskazy|Intermitentes
Hazard Lights|Światła awaryjne|Luces de emergencia
Wipers|Wycieraczki|Limpiaparabrisas
Horn|Klakson|Claxon
Attach Trailer|Podłącz naczepę|Acoplar remolque
Detach Trailer|Odłącz naczepę|Desacoplar remolque
Couple Trailer|Sprzęgnij naczepę|Enganchar remolque
Uncouple Trailer|Rozprzęgnij naczepę|Desenganchar remolque
Parking|Parkowanie|Estacionamiento
Service Station|Warsztat serwisowy|Taller de servicio
Repair Vehicle|Napraw pojazd|Reparar vehículo
Rest Area|Miejsce odpoczynku|Área de descanso
Driver|Kierowca|Conductor
Drivers|Kierowcy|Conductores
Hire Driver|Zatrudnij kierowcę|Contratar conductor
Company|Firma|Empresa
Company Management|Zarządzanie firmą|Gestión de empresa
Fleet|Flota|Flota
Fleet Management|Zarządzanie flotą|Gestión de flota
Garage Manager|Menedżer garażu|Gestor de garaje
Bank Loan|Kredyt bankowy|Préstamo bancario
Route|Trasa|Ruta
Navigation|Nawigacja|Navegación
GPS|GPS|GPS
Route Advisor|Asystent trasy|Asesor de ruta
Recalculate Route|Przelicz trasę|Recalcular ruta
Next Turn|Następny skręt|Próximo giro
Traffic|Ruch drogowy|Tráfico
Traffic Density|Natężenie ruchu|Densidad de tráfico
Traffic Offense|Wykroczenie drogowe|Infracción de tráfico
Fine|Mandat|Multa
Toll|Opłata drogowa|Peaje
Ferry|Prom|Ferry
Train|Pociąg|Tren
Race|Wyścig|Carrera
Race Start|Start wyścigu|Inicio de carrera
Lap|Okrążenie|Vuelta
Laps|Okrążenia|Vueltas
Lap Time|Czas okrążenia|Tiempo de vuelta
Best Lap|Najlepsze okrążenie|Mejor vuelta
Position|Pozycja|Posición
Race Position|Pozycja w wyścigu|Posición en carrera
Pit Lane|Aleja serwisowa|Calle de boxes
Pit Stop|Postój w boksie|Parada en boxes
Qualifying|Kwalifikacje|Clasificación
Time Trial|Próba czasowa|Contrarreloj
Track|Tor|Circuito
Traction Control|Kontrola trakcji|Control de tracción
Stability Control|Kontrola stabilności|Control de estabilidad
Brake Balance|Balans hamulców|Reparto de frenada
Downforce|Docisk aerodynamiczny|Carga aerodinámica
Aerodynamics|Aerodynamika|Aerodinámica
Flight Controls|Sterowanie lotem|Controles de vuelo
Flight Assist|Wspomaganie lotu|Asistencia de vuelo
Autopilot|Autopilot|Piloto automático
Altitude|Wysokość|Altitud
Heading|Kurs|Rumbo
Pitch|Pochylenie|Cabeceo
Yaw|Odchylenie|Guiñada
Roll Rate|Prędkość przechyłu|Velocidad de alabeo
Landing Gear|Podwozie|Tren de aterrizaje
Landing|Lądowanie|Aterrizaje
Takeoff|Start|Despegue
Docking|Dokowanie|Acoplamiento
Dock|Zadokuj|Acoplar
Undock|Oddokuj|Desacoplar
Launch|Startuj|Despegar
Request Docking|Poproś o dokowanie|Solicitar atraque
Docking Permission|Zezwolenie na dokowanie|Permiso de atraque
Landing Pad|Lądowisko|Plataforma de aterrizaje
Space Station|Stacja kosmiczna|Estación espacial
Ship|Statek|Nave
Spaceship|Statek kosmiczny|Nave espacial
Shipyard|Stocznia|Astillero
Ship Systems|Systemy statku|Sistemas de nave
Ship Modules|Moduły statku|Módulos de nave
Hull|Kadłub|Casco
Hull Integrity|Integralność kadłuba|Integridad del casco
Shields|Osłony|Escudos
Shield Strength|Siła osłon|Fuerza de escudos
Power|Zasilanie|Energía
Power Plant|Elektrownia|Central eléctrica
Power Distribution|Rozdział mocy|Distribución de energía
Thrusters|Silniki manewrowe|Propulsores
Jump Drive|Napęd skokowy|Motor de salto
Jump Range|Zasięg skoku|Alcance de salto
Hyperdrive|Hipernapęd|Hiperimpulsor
Hyperspace|Nadprzestrzeń|Hiperespacio
Warp|Skok nadświetlny|Salto de curvatura
Fuel Scoop|Czerpak paliwa|Recolector de combustible
Cargo Hold|Ładownia|Bodega de carga
Cargo Capacity|Pojemność ładowni|Capacidad de carga
Scanner|Skaner|Escáner
Scan|Skanuj|Escanear
Scanning|Skanowanie|Escaneando
Target|Cel|Objetivo
Target Locked|Cel namierzony|Objetivo fijado
Select Target|Wybierz cel|Seleccionar objetivo
System Map|Mapa układu|Mapa del sistema
Galaxy Map|Mapa galaktyki|Mapa galáctico
Star System|Układ gwiezdny|Sistema estelar
Planet|Planeta|Planeta
Moon|Księżyc|Luna
Orbit|Orbita|Órbita
Asteroid|Asteroida|Asteroide
Asteroid Field|Pole asteroid|Campo de asteroides
Waypoint Marker|Znacznik nawigacji|Marcador de ruta
Distance to Target|Odległość do celu|Distancia al objetivo
Life Support|Podtrzymywanie życia|Soporte vital
Oxygen Level|Poziom tlenu|Nivel de oxígeno
Fuel Reserve|Rezerwa paliwa|Reserva de combustible
Landing Request|Prośba o lądowanie|Solicitud de aterrizaje
Access Denied|Odmowa dostępu|Acceso denegado
Access Granted|Dostęp przyznany|Acceso concedido
Emergency|Awaria|Emergencia
Warning|Ostrzeżenie|Advertencia
Alert|Alarm|Alerta
Navigation Computer|Komputer nawigacyjny|Computadora de navegación
Research|Badania|Investigación
Research Tree|Drzewko badań|Árbol de investigación
Technology|Technologia|Tecnología
Research Points|Punkty badań|Puntos de investigación
Population|Populacja|Población
Population Limit|Limit populacji|Límite de población
Population Growth|Wzrost populacji|Crecimiento demográfico
Citizens|Obywatele|Ciudadanos
Workers|Pracownicy|Trabajadores
Assign Worker|Przydziel pracownika|Asignar trabajador
Unassign Worker|Odłącz pracownika|Desasignar trabajador
Idle Workers|Bezczynni pracownicy|Trabajadores inactivos
Housing|Mieszkalnictwo|Vivienda
Food Production|Produkcja żywności|Producción de alimentos
Production|Produkcja|Producción
Production Queue|Kolejka produkcji|Cola de producción
Production Rate|Tempo produkcji|Tasa de producción
Resource Production|Produkcja zasobów|Producción de recursos
Resource Consumption|Zużycie zasobów|Consumo de recursos
Income|Przychód|Ingresos
Expenses|Wydatki|Gastos
Budget|Budżet|Presupuesto
Taxes|Podatki|Impuestos
Tax Rate|Stawka podatkowa|Tasa impositiva
Treasury|Skarbiec|Tesorería
Economy|Gospodarka|Economía
Happiness|Zadowolenie|Felicidad
Public Order|Porządek publiczny|Orden público
Rebellion|Bunt|Rebelión
Diplomacy|Dyplomacja|Diplomacia
Alliance|Sojusz|Alianza
Peace|Pokój|Paz
War|Wojna|Guerra
Declare War|Wypowiedz wojnę|Declarar la guerra
Peace Treaty|Traktat pokojowy|Tratado de paz
Trade Agreement|Umowa handlowa|Acuerdo comercial
Faction|Frakcja|Facción
Factions|Frakcje|Facciones
Kingdom|Królestwo|Reino
Empire|Imperium|Imperio
Territory|Terytorium|Territorio
Region Control|Kontrola regionu|Control de región
Unit|Jednostka|Unidad
Units|Jednostki|Unidades
Recruit|Rekrutuj|Reclutar
Recruitment|Rekrutacja|Reclutamiento
Recruit Unit|Rekrutuj jednostkę|Reclutar unidad
Dismiss Unit|Zwolnij jednostkę|Despedir unidad
Unit Upkeep|Utrzymanie jednostki|Mantenimiento de unidad
Army|Armia|Ejército
Army Management|Zarządzanie armią|Gestión del ejército
Garrison|Garnizon|Guarnición
Formation|Formacja|Formación
Patrol|Patroluj|Patrullar
Guard|Pilnuj|Vigilar
Hold Position|Utrzymaj pozycję|Mantener posición
Retreat|Wycofaj się|Retirarse
Advance|Nacieraj|Avanzar
Rally Point|Punkt zbiórki|Punto de reunión
End Turn|Zakończ turę|Terminar turno
Next Turn|Następna tura|Siguiente turno
Turn|Tura|Turno
Game Speed|Szybkość gry|Velocidad de juego
Pause Simulation|Wstrzymaj symulację|Pausar simulación
Resume Simulation|Wznów symulację|Reanudar simulación
Settlement Overview|Przegląd osady|Resumen del asentamiento
Building Menu|Menu budowania|Menú de construcción
Construction Queue|Kolejka budowy|Cola de construcción
Construction Complete|Budowa ukończona|Construcción completada
Upgrade Building|Ulepsz budynek|Mejorar edificio
Demolish Building|Rozbierz budynek|Demoler edificio
Road|Droga|Carretera
Roads|Drogi|Carreteras
Power Grid|Sieć energetyczna|Red eléctrica
Water Supply|Zaopatrzenie w wodę|Suministro de agua
Sewage|Ścieki|Aguas residuales
Education|Edukacja|Educación
Healthcare|Opieka zdrowotna|Sanidad
Fire Department|Straż pożarna|Bomberos
Police|Policja|Policía
Public Transport|Transport publiczny|Transporte público
Industrial Zone|Strefa przemysłowa|Zona industrial
Residential Zone|Strefa mieszkalna|Zona residencial
Commercial Zone|Strefa handlowa|Zona comercial
Unemployment|Bezrobocie|Desempleo
Pollution|Zanieczyszczenie|Contaminación
Weather|Pogoda|Tiempo
Season|Pora roku|Estación
Spring|Wiosna|Primavera
Summer|Lato|Verano
Autumn|Jesień|Otoño
Winter|Zima|Invierno
Rain|Deszcz|Lluvia
Snow|Śnieg|Nieve
Storm|Burza|Tormenta
Day|Dzień|Día
Night|Noc|Noche
Sunrise|Wschód słońca|Amanecer
Sunset|Zachód słońca|Atardecer
# general game state and notifications
Victory|Zwycięstwo|Victoria
Defeat|Porażka|Derrota
Draw|Remis|Empate
Score|Wynik|Puntuación
High Score|Najlepszy wynik|Puntuación máxima
Leaderboard|Ranking|Tabla de clasificación
Personal Best|Rekord osobisty|Récord personal
Match Results|Wyniki meczu|Resultados de partida
Round|Runda|Ronda
Round Complete|Runda ukończona|Ronda completada
Round Failed|Runda nieudana|Ronda fallida
Next Round|Następna runda|Ronda siguiente
Wave|Fala|Oleada
Wave Complete|Fala ukończona|Oleada completada
Team|Drużyna|Equipo
Teammates|Członkowie drużyny|Compañeros
Party|Grupa|Grupo
Party Leader|Lider grupy|Líder del grupo
Guild|Gildia|Gremio
Spectator|Obserwator|Espectador
Spectate|Obserwuj|Espectar
Eliminated|Wyeliminowano|Eliminado
You Died|Nie żyjesz|Has muerto
You Won|Wygrałeś|Has ganado
You Lost|Przegrałeś|Has perdido
Respawn Available|Odrodzenie dostępne|Reaparición disponible
Respawn Point|Punkt odrodzenia|Punto de reaparición
Respawn Timer|Czas do odrodzenia|Temporizador de reaparición
Game Paused|Gra wstrzymana|Juego en pausa
Game Resumed|Gra wznowiona|Juego reanudado
Saving Game|Zapisywanie gry|Guardando partida
Loading Game|Wczytywanie gry|Cargando partida
Screenshot Saved|Zrzut ekranu zapisany|Captura guardada
Achievement Unlocked|Osiągnięcie odblokowane|Logro desbloqueado
New Item|Nowy przedmiot|Nuevo objeto
Item Acquired|Zdobyto przedmiot|Objeto adquirido
Item Lost|Utracono przedmiot|Objeto perdido
Item Equipped|Przedmiot założony|Objeto equipado
Item Unequipped|Przedmiot zdjęty|Objeto desequipado
Not Available|Niedostępne|No disponible
Out of Range|Poza zasięgiem|Fuera de alcance
Cannot Use|Nie można użyć|No se puede usar
Cannot Craft|Nie można wytworzyć|No se puede fabricar
Cannot Build|Nie można budować|No se puede construir
Cannot Place Here|Nie można umieścić tutaj|No se puede colocar aquí
Blocked|Zablokowane|Bloqueado
Invalid Location|Nieprawidłowa lokalizacja|Ubicación no válida
Occupied|Zajęte|Ocupado
Empty|Puste|Vacío
Full|Pełne|Lleno
No Items|Brak przedmiotów|Sin objetos
No Results|Brak wyników|Sin resultados
No Connection|Brak połączenia|Sin conexión
Offline|Offline|Sin conexión
Online|Online|En línea
Expired|Wygasło|Caducado
Pending|Oczekujące|Pendiente
In Progress|W trakcie|En progreso
Paused|Wstrzymano|En pausa
Finished|Zakończono|Finalizado
Active|Aktywny|Activo
Inactive|Nieaktywny|Inactivo
Required|Wymagane|Obligatorio
Unlocked at Level|Odblokowanie na poziomie|Se desbloquea en el nivel
Unlock Level|Poziom odblokowania|Nivel de desbloqueo
Level Requirement|Wymagany poziom|Requisito de nivel
Achievement Progress|Postęp osiągnięcia|Progreso del logro
Total Time Played|Łączny czas gry|Tiempo total jugado
Play Time|Czas gry|Tiempo de juego
Completed Quests|Ukończone zadania|Misiones completadas
Enemies Defeated|Pokonani przeciwnicy|Enemigos derrotados
Deaths|Zgony|Muertes
Kills|Eliminacje|Eliminaciones
Assists|Asysty|Asistencias
Accuracy|Celność|Precisión
Win Rate|Odsetek zwycięstw|Tasa de victorias
# More common contextual actions
Inspect|Obejrzyj|Inspeccionar
Examine|Zbadaj|Examinar
Read|Przeczytaj|Leer
Write|Napisz|Escribir
Sit|Usiądź|Sentarse
Sleep|Śpij|Dormir
Rest|Odpocznij|Descansar
Wait|Czekaj|Esperar
Eat|Zjedz|Comer
Drink|Wypij|Beber
Harvest|Zbierz plony|Cosechar
Plant|Posadź|Plantar
Chop Wood|Rąb drewno|Cortar madera
Mine|Wydobywaj|Extraer
Dig|Kop|Cavar
Fill|Napełnij|Llenar
Empty Container|Opróżnij pojemnik|Vaciar contenedor
Light Fire|Rozpal ogień|Encender fuego
Extinguish Fire|Zgaś ogień|Apagar fuego
Open Door|Otwórz drzwi|Abrir puerta
Close Door|Zamknij drzwi|Cerrar puerta
Unlock Door|Odblokuj drzwi|Desbloquear puerta
Lock Door|Zamknij drzwi na klucz|Cerrar con llave
Open Chest|Otwórz skrzynię|Abrir cofre
Open Container|Otwórz pojemnik|Abrir contenedor
Open Inventory|Otwórz ekwipunek|Abrir inventario
Open Journal|Otwórz dziennik|Abrir diario
Open Settings|Otwórz ustawienia|Abrir ajustes
Enter Vehicle|Wsiądź do pojazdu|Entrar en vehículo
Exit Vehicle|Wysiądź z pojazdu|Salir del vehículo
Mount|Wsiądź|Montar
Dismount|Zsiądź|Desmontar
Ride|Jedź|Cabalgar
Call Mount|Przywołaj wierzchowca|Llamar montura
Pet|Pogłaszcz|Acariciar
Feed|Nakarm|Alimentar
Tame|Oswój|Domesticar
Catch|Złap|Atrapar
Release|Wypuść|Liberar
Recruit Companion|Zrekrutuj towarzysza|Reclutar compañero
Follow Me|Podążaj za mną|Sígueme
Stay Here|Zostań tutaj|Quédate aquí
Dismiss Companion|Odeślij towarzysza|Despedir compañero
Fast Travel Unavailable|Szybka podróż niedostępna|Viaje rápido no disponible
Cannot Fast Travel|Nie można szybko podróżować|No se puede viajar rápido
Quest Reward|Nagroda za zadanie|Recompensa de misión
Claim Reward|Odbierz nagrodę|Reclamar recompensa
Claim All|Odbierz wszystko|Reclamar todo
Rewards Available|Dostępne nagrody|Recompensas disponibles
""")

# Menus offer these options with quality levels. Generate realistic complete
# labels, including explicit colon variants (normalization accepts punctuation).
QUALITY_TOPICS = rows("""
Texture Quality|Jakość tekstur|Calidad de texturas
Shadow Quality|Jakość cieni|Calidad de sombras
Lighting Quality|Jakość oświetlenia|Calidad de iluminación
Effects Quality|Jakość efektów|Calidad de efectos
Reflection Quality|Jakość odbić|Calidad de reflejos
Water Quality|Jakość wody|Calidad del agua
Fog Quality|Jakość mgły|Calidad de niebla
Cloud Quality|Jakość chmur|Calidad de nubes
Terrain Quality|Jakość terenu|Calidad del terreno
Vegetation Quality|Jakość roślinności|Calidad de vegetación
Grass Quality|Jakość trawy|Calidad de hierba
Object Quality|Jakość obiektów|Calidad de objetos
Model Quality|Jakość modeli|Calidad de modelos
Geometry Quality|Jakość geometrii|Calidad de geometría
Particle Quality|Jakość cząsteczek|Calidad de partículas
Post Processing Quality|Jakość postprocessingu|Calidad de posprocesado
Ambient Occlusion Quality|Jakość okluzji otoczenia|Calidad de oclusión ambiental
Volumetric Fog Quality|Jakość mgły wolumetrycznej|Calidad de niebla volumétrica
Volumetric Lighting Quality|Jakość oświetlenia wolumetrycznego|Calidad de iluminación volumétrica
Global Illumination Quality|Jakość globalnego oświetlenia|Calidad de iluminación global
Ray Tracing Quality|Jakość śledzenia promieni|Calidad de trazado de rayos
Water Reflection Quality|Jakość odbić w wodzie|Calidad de reflejos del agua
Screen Space Reflection Quality|Jakość odbić przestrzeni ekranu|Calidad de reflejos en pantalla
Decal Quality|Jakość detali powierzchni|Calidad de calcomanías
Animation Quality|Jakość animacji|Calidad de animación
Hair Quality|Jakość włosów|Calidad del cabello
Character Quality|Jakość postaci|Calidad de personajes
Environmental Detail|Szczegółowość otoczenia|Detalle del entorno
World Detail|Szczegółowość świata|Detalle del mundo
Mesh Quality|Jakość siatki modeli|Calidad de mallas
Sound Quality|Jakość dźwięku|Calidad de sonido
Graphics Quality|Jakość grafiki|Calidad gráfica
""")
QUALITY_VALUES = rows("""
Very Low|Bardzo niska|Muy baja
Low|Niska|Baja
Medium|Średnia|Media
High|Wysoka|Alta
Very High|Bardzo wysoka|Muy alta
Ultra|Ultra|Ultra
Epic|Epicka|Épica
""")
# Neutral phrase form avoids awkward gender for all quality names.
GENERATED=[]
for topic in QUALITY_TOPICS:
    for value in QUALITY_VALUES:
        # The value is rendered separately, so title and value remain clear.
        GENERATED.append(tuple(f"{a}: {b}" for a,b in zip(topic,value)))
EXTRA += QUALITY_TOPICS

TOGGLES=rows("""
Subtitles|Napisy|Subtítulos
Dialogue Subtitles|Napisy dialogów|Subtítulos de diálogo
Closed Captions|Napisy rozszerzone|Subtítulos descriptivos
HUD|HUD|HUD
Minimap|Minimapa|Minimapa
Quest Tracker|Śledzenie zadań|Seguimiento de misiones
Compass|Kompas|Brújula
Damage Numbers|Liczby obrażeń|Números de daño
Health Bars|Paski zdrowia|Barras de salud
Player Names|Nazwy graczy|Nombres de jugadores
Crosshair|Celownik|Mira
Aim Assist|Wspomaganie celowania|Asistencia de apuntado
Auto Aim|Automatyczne celowanie|Apuntado automático
Auto Sprint|Automatyczny sprint|Esprint automático
Auto Save|Automatyczny zapis|Guardado automático
Auto Reload|Automatyczne przeładowanie|Recarga automática
Auto Loot|Automatyczne zbieranie łupu|Botín automático
Auto Pickup|Automatyczne podnoszenie|Recogida automática
Auto Equip|Automatyczne zakładanie|Equipamiento automático
Auto Run|Automatyczny bieg|Carrera automática
Tutorial Hints|Podpowiedzi samouczka|Consejos del tutorial
Tooltips|Podpowiedzi|Información emergente
Notifications|Powiadomienia|Notificaciones
Voice Chat|Czat głosowy|Chat de voz
Text Chat|Czat tekstowy|Chat de texto
Motion Blur|Rozmycie ruchu|Desenfoque de movimiento
Bloom|Poświata|Resplandor
Film Grain|Ziarno filmowe|Grano de película
Depth of Field|Głębia ostrości|Profundidad de campo
Chromatic Aberration|Aberracja chromatyczna|Aberración cromática
Lens Flare|Flara obiektywu|Destello de lente
Vignette|Winieta|Viñeta
Screen Shake|Drgania ekranu|Sacudida de pantalla
Camera Shake|Drgania kamery|Sacudida de cámara
Vertical Sync|Synchronizacja pionowa|Sincronización vertical
Ray Tracing|Śledzenie promieni|Trazado de rayos
Frame Generation|Generowanie klatek|Generación de fotogramas
Dynamic Resolution|Dynamiczna rozdzielczość|Resolución dinámica
HDR|HDR|HDR
Vibration|Wibracje|Vibración
Force Feedback|Sprzężenie zwrotne|Retroalimentación de fuerza
Mouse Acceleration|Akceleracja myszy|Aceleración del ratón
Mouse Smoothing|Wygładzanie myszy|Suavizado del ratón
Invert Y Axis|Odwrócenie osi Y|Eje Y invertido
Invert X Axis|Odwrócenie osi X|Eje X invertido
Raw Input|Surowe wejście|Entrada directa
Traffic|Ruch drogowy|Tráfico
Traffic Offenses|Wykroczenia drogowe|Infracciones de tráfico
Fatigue Simulation|Symulacja zmęczenia|Simulación de fatiga
Fuel Simulation|Symulacja paliwa|Simulación de combustible
Automatic Parking|Automatyczne parkowanie|Estacionamiento automático
Automatic Engine Start|Automatyczny rozruch silnika|Arranque automático del motor
Automatic Gearbox|Automatyczna skrzynia biegów|Caja de cambios automática
Traction Control|Kontrola trakcji|Control de tracción
Stability Control|Kontrola stabilności|Control de estabilidad
Flight Assist|Wspomaganie lotu|Asistencia de vuelo
Autopilot|Autopilot|Piloto automático
Auto Docking|Automatyczne dokowanie|Acoplamiento automático
""")
EXTRA += TOGGLES
for en,pl,es in TOGGLES:
    for a,b,c in [("On","Wł.","Activado"),("Off","Wył.","Desactivado"),("Enabled","Włączone","Activado"),("Disabled","Wyłączone","Desactivado")]:
        GENERATED.append((f"{en}: {a}",f"{pl}: {b}",f"{es}: {c}"))

# Realistic interaction prompts with actual common keys. The longer template
# handles arbitrary displayed key names without storing all possible variants.
ACTIONS = rows("""
interact|wejść w interakcję|interactuar
open|otworzyć|abrir
close|zamknąć|cerrar
pick up|podnieść|recoger
take|wziąć|coger
take all|wziąć wszystko|coger todo
loot|przeszukać|saquear
use|użyć|usar
equip|założyć|equipar
unequip|zdjąć|desequipar
drop|upuścić|soltar
inspect|obejrzeć|inspeccionar
examine|zbadać|examinar
read|przeczytać|leer
talk|porozmawiać|hablar
enter|wejść|entrar
exit|wyjść|salir
sit|usiąść|sentarse
sleep|zasnąć|dormir
rest|odpocząć|descansar
eat|zjeść|comer
drink|wypić|beber
jump|skoczyć|saltar
sprint|biec sprintem|esprintar
crouch|kucnąć|agacharse
climb|wspiąć się|escalar
swim|płynąć|nadar
reload|przeładować|recargar
aim|celować|apuntar
block|blokować|bloquear
attack|zaatakować|atacar
dodge|wykonać unik|esquivar
repair|naprawić|reparar
build|zbudować|construir
craft|wytworzyć|fabricar
rotate|obrócić|girar
place|umieścić|colocar
cancel|anulować|cancelar
confirm|potwierdzić|confirmar
apply|zastosować|aplicar
select|wybrać|seleccionar
continue|kontynuować|continuar
skip|pominąć|saltar
pause|wstrzymać grę|pausar
resume|wznowić|reanudar
open inventory|otworzyć ekwipunek|abrir inventario
open map|otworzyć mapę|abrir mapa
open menu|otworzyć menu|abrir menú
open door|otworzyć drzwi|abrir la puerta
close door|zamknąć drzwi|cerrar la puerta
open chest|otworzyć skrzynię|abrir el cofre
enter vehicle|wsiąść do pojazdu|entrar en el vehículo
exit vehicle|wysiąść z pojazdu|salir del vehículo
start engine|uruchomić silnik|arrancar el motor
stop engine|wyłączyć silnik|apagar el motor
attach trailer|podłączyć naczepę|acoplar el remolque
detach trailer|odłączyć naczepę|desacoplar el remolque
refuel|zatankować|repostar
dock|zadokować|acoplar
undock|oddokować|desacoplar
scan|skanować|escanear
trade|handlować|comerciar
buy|kupić|comprar
sell|sprzedać|vender
harvest|zebrać plony|cosechar
collect|zebrać|recoger
search|przeszukać|buscar
save|zapisać|guardar
load|wczytać|cargar
respawn|odrodzić się|reaparecer
revive|ożywić|reanimar
""")
for en,pl,es in ACTIONS:
    for k in ("E","F","Space","Enter","Left Shift","Tab","R","Q","Esc","X"):
        key_pl={"Space":"Spację","Left Shift":"lewy Shift"}.get(k,k)
        key_es={"Space":"Espacio","Left Shift":"Mayús izquierda"}.get(k,k)
        GENERATED.append((f"Press {k} to {en}", f"Naciśnij {key_pl}, aby {pl}", f"Pulsa {key_es} para {es}"))
        GENERATED.append((f"Hold {k} to {en}", f"Przytrzymaj {key_pl}, aby {pl}", f"Mantén {key_es} para {es}"))

# Typical quantity/stat labels with familiar percentage/status text are also
# handled by runtime rules, preserving arbitrary user data.
EXPANDED=EXTRA+GENERATED
