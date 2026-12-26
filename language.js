'use strict'
const englishLabels=new Map(`Projekt|Project
Skąd zdobyć?|Where to find it?
Pozostałe właściwości|Other properties
Położenie w świecie|World position
Współrzędne X / Y / Z w jednostkach gry. Wybierz pozycję jako punkt wyjścia dla nowego Spawn.|X / Y / Z coordinates in game units. Choose an existing position as a starting point for a new spawn.
Brak potwierdzonego położenia w odczytanych warstwach świata.|No confirmed position in the loaded world layers.
Kolejność od góry. Say używa kolumny Tekst. Give pobiera ID i liczbę sztuk z argumentów. Spawn pobiera ID i pozycję.|Commands run top to bottom. Say uses Text. Give reads an ID and amount from its arguments. Spawn uses an ID and position.
Dodatkowe pola nagrań zostaną zachowane. Nie używaj średników ani nowych wierszy.|Voice fields will be preserved. Avoid semicolons and line breaks.
bez zależności|no dependencies
wybierz na mapie|choose on map
Trasa orientacyjna po strefach ruchu NPC. Odcinki przerywane pokazują dojście poza siecią. Przeszkody, zamknięte bramy i stan gry mogą zmienić dostępność.|Approximate route through NPC zones. Dashed segments are outside the network. Obstacles, closed gates and game state affect access.
Przeciągnij mapę|Drag to pan
kliknij, aby wybrać punkt|click to select a point
Alt + klik|Alt-click
Shift + LPM|Shift + left mouse
Kliknij model na scenie albo wybierz nazwę z listy. Przeciągnij zaznaczony obiekt, aby przesunąć go w poziomie.|Click a model or select it from the list. Drag a selected object to move it horizontally.
Przywróć oryginał|Restore original
Wycofaj kopię|Remove copy
Eksport zastępuje cały plik|Export replaces the entire file
Brak przecięć znanych obrysów zmian w tym widoku. Sprawdź kolizje w grze.|No overlap detected in this view. Verify collisions in game.
W świecie|In the world
Zestaw łupów|Loot set
Rutyny i patrole|Routines and patrols
Handel i łupy|Trade and loot
Zawartość|Contents
Aktywna|Active
Amunicja|Ammunition
Nastawienie do gracza|Attitude towards the player
Najazd|Raid
Odpoczynek|Rest
Praca|Work
Sen|Sleep
Zapisz|Save
Odczytane warstwy i uwagi|Loaded layers and warnings
Nieprawidłowy nagłówek Genome|Invalid Genome header
Nieobsługiwana hierarchia obiektów|Unsupported object hierarchy
Nieobsługiwana tabela Genome|Unsupported Genome table
Pominięte archiwum jest puste. Nie tracisz żadnych wpisów.|The skipped archive is empty. No entries were lost.
Plik nie ma nagłówka GENOMFLE oczekiwanego przez czytnik. Może zawierać starszy format lub sam nagłówek innego typu.|The expected GENOMFLE header is missing. This may be an older format or a different type of header.
Studio pomija ten plik podczas indeksowania. Powiązane pozycje i obiekty mogą nie pojawić się na mapie. Nie przesądza to o działaniu gry.|Studio skips this file during indexing. Linked objects may be missing from the map. The game may still read it.
Porównaj rozmiar i format wskazanego pliku z oryginałem. Jeśli jest identyczny, pozostaw go bez zmian. Do edycji potrzebny będzie czytnik tego wariantu.|Compare its size and format with the original. If identical, keep it unchanged. Editing requires support for this variant.
Warstwa opisuje, które elementy należą do obiektu, np. głowa i pancerz do postaci. Lista tych powiązań jest niepełna lub niespójna.|The layer links an object with its parts, such as a character’s head and armour. The links are missing or inconsistent.
Odczytane wcześniej pozycje mogą być widoczne na mapie. Edytor 3D pomija przekształcenia tej warstwy, aby nie rozdzielić powiązanych obiektów.|Previously read positions may appear on the map. The 3D editor skips transforms for this layer to keep linked objects together.
Czytnik nie znalazł tabeli nazw we wskazanym miejscu pliku. Pozycja 0 oznacza brak standardowego adresu tabeli.|The name table was not found at its expected offset. Zero means no standard table offset.
Nazwy, odwołania i obiekty z tego pliku nie trafiły do indeksu. Kontrola dostępności może zgłaszać brak przedmiotów.|Names, links and objects in this file were not indexed. Availability checks may report missing items.
Sprawdź, czy kolejna paczka zastępuje ten sam plik. Porównaj z oryginałem lub otwórz kopię w g3dit. Nie wpisuj adresu tabeli ręcznie.|Check whether another mod replaces the file. Compare it with the original or inspect a copy in g3dit. Do not edit the table offset manually.
Anulowano operację.|Operation cancelled.
Cofnięto zmianę terenu.|Terrain change undone.
Przywrócono zmianę terenu.|Terrain change restored.
Wskaż powierzchnię gruntu.|Point at the terrain.
Poczekaj na odczyt materiałów.|Wait for the material library.
Zaznacz wierzchołki.|Select vertices.
Zaznacz przynajmniej dwa punkty.|Select at least two points.
Brak trójkątów do zmiany.|No triangles to modify.
Wybierz przynajmniej dwa punkty.|Select at least two points.
Osiągnięto limit podziału ściany.|Face subdivision limit reached.
Brak modeli w tym obszarze.|No models in this area.
Zaznacz trzy punkty obwodu otworu.|Select three points on the boundary of the opening.
Nie znaleziono szablonu.|Template not found.
Wybierz poziom do 5 m od gruntu. Alt + kliknięcie pobiera wysokość.|Choose a level within 5 m of the ground. Alt-click to sample a height.
Bez zmiany wysokości. Zwiększ promień, aby objąć więcej wierzchołków.|Height unchanged. Increase the radius to include more vertices.
Pokaż|Show
Zaznacz|Select
Podaj nowe ID projektu. Kopia zachowa również zadania, dialogi i inne zmiany.|Enter a new project ID. The copy keeps quests, dialogues and all other changes.
Zmieniono grunt i kolizje. Sprawdź w grze przejścia NPC i wysokość fundamentów. Obiekty i sieć AI pozostają na swoich pozycjach.|Terrain and collisions changed. Check NPC routes and foundations in game. Objects and the AI network stay in their original positions.
osobny katalog v001, v002… z projektem i raportem. Nie zmienia gry.|a separate v001, v002… folder with the project and report. Leaves the game unchanged.
Sprawdź cache|Inspect cache
Przywróć poprzedni cache|Restore previous cache
Przygotuj odbudowę|Prepare rebuild
Przywrócić kopię? Bieżące pliki pozostaną w osobnym folderze.|Restore the backup? Current files will be retained in a separate folder.
Zamknij Adanosa. Przenieść cache do kopii i pozostawić pusty folder? Po uruchomieniu sprawdź, czy silnik odbudował dane.|Close Adanos. Move the current cache aside and leave an empty folder? Check whether the engine recreates the files after launch.
Mały dom|Small house
Kuźnia|Smithy
Strażnica|Guardhouse
Piętrowy dom|Two-storey house
Wieża|Tower
Stodoła|Barn
Płot|Fence
Krzesło|Chair
Stół|Table
Ławka|Bench
Kamień|Stone
Skała|Rock
Jabłoń|Apple tree
Jodła|Fir
Dąb|Oak
Paproć|Fern
Zioło|Herb
Roślina|Plant
Gałąź|Branch
Źródła|Sources
Konflikty|Conflicts
Kontrola|Review
Eksportuj mod|Export mod
Eksportuj|Export
Pomoc|Help
Mapa świata|World map
Zadania|Quests
Dialogi|Dialogues
Postacie|NPCs
Przedmioty|Items
Łupy i handel|Loot and trade
Enklawy|Enclaves
Tłumaczenia|Translations
Biblioteka|Library
Dodaj|Add
Wszystkie źródła|All sources
Zmiany projektu|Project changes
Do sprawdzenia|Needs review
Szukaj nazwy lub ID…|Search by name or ID…
Szukaj w bibliotece|Search library
Zakres biblioteki|Library scope
Wczytywanie danych gry|Loading game data
Wczytywanie danych|Loading data
Otwieranie warsztatu…|Opening the workshop…
Otwieranie edytora…|Opening editor…
Pozostaw konsolę Studio otwartą podczas pracy.|Keep the Studio console open while you work.
Sprawdzanie folderów Data i Mods|Checking Data and Mods folders
Sprawdzanie powiązań i zadań|Checking links and quests
Indeksowanie plików|Indexing files
Przetwarzanie danych…|Processing…
Otwórz|Open
Projekt moda|Mod project
Nowy projekt|New project
Manifest launchera|Launcher manifest
Identyfikator|Identifier
Tytuł|Title
Kategoria|Category
Język kontroli i nazw|Game names and validation language
Autorzy|Authors
Zależności|Dependencies
ID modów|Mod IDs
Opis do Readme|Readme description
Listy rozdzielaj przecinkami. Inny identyfikator zapisze projekt osobno. Formularze zapisują zmiany w katalogu Projekty.|Separate entries with commas. A different ID saves a separate project. Forms save changes in the Projekty folder.
Zapisz projekt|Save project
Zapisz w projekcie|Save to project
Zapisz jako…|Save as…
Zapisano|Saved
Zapisano w projekcie|Saved to project
Kopiuj|Copy
Zamknij|Close
Anuluj|Cancel
Duplikuj|Duplicate
Zadanie|Quest
Dialog|Dialogue
Edycja|Edit
Edytuj|Edit
Powiązania|Links
Graf zadania|Quest graph
Szczegóły dialogów|Dialogue details
Źródła obiektów|Object sources
Teksty|Texts
Tekst|Text
Skala|Scale
Zapisz SVG|Save SVG
Wybierz węzeł, aby przejść do wpisu. Strzałki pokazują warunki i działania. Znak zapytania oznacza brak wpisu w bibliotece.|Select a node to open the record. Arrows show conditions and actions. A question mark indicates a missing library entry.
Cofnij wpis|Revert entry
Brak bezpośrednich powiązań.|No direct links.
Brak uwag w tym zakresie.|No issues in this scope.
Brak wyników w tym zakresie.|No results in this scope.
Wybierz inny zakres lub dodaj wpis.|Change the scope or add an entry.
Wszystkie typy|All types
Wszystkie uwagi|All findings
Wszystkie|All
Uwagi|Findings
Kontrola danych|Data review
Pokaż więcej|Show more
Co to oznacza|What this means
Możliwe skutki|Possible effects
Co zrobić|How to fix it
Dotyczy plików|Affected files
Przenieś wyżej|Move up
Wybrane mody|Selected mods
Wczytaj do nowego projektu|Load into a new project
Zaznacz zależności|Select dependencies
Odznacz wszystkie|Deselect all
Filtr modów|Mod filter
Filtr uwag|Issue filter
Filtruj po ID lub treści uwagi…|Filter by ID or message…
Szukaj w Mods…|Search Mods…
Wpisz nazwę…|Enter a name…
Zgodne z Data|Matches Data
Alternatywny balans|Alternative balancing
Standardowy balans|Standard balancing
dodatkowe warstwy n|additional n layers
Zbuduj paczkę|Build package
Zbuduj wydanie|Build locally
Sprawdzone pliki|Verified files
Zastępowane warstwy świata|Replaced world layers
Utwórz w Mods|Create in Mods
Gdzie zapisać paczkę|Package destination
Wydanie lokalne|Local build
kolejna wersja|next version
nowa paczka launchera|new launcher package
Paczka zapisana|Package saved
Uwagi do zmian|Changes to review
Brak w Mods|Missing in Mods
Każdy z tych plików zostanie zastąpiony w całości po aktywacji paczki. Sprawdź kolejność modów.|Activating the mod replaces each listed file in full. Check mod order.
przekształcenia|transforms
kopie|copies
zmiany instancji|instance changes
odbicia pędzla terenu|terrain operations
liczba plików|files
Źródło|Source
Nazwa w grze|In-game name
Nazwa|Name
Nazwa techniczna|Internal name
Nowy wpis|New record
Dziennik|Journal
Warunki i cel|Conditions and goal
Nagrody i reputacja|Rewards and reputation
Limit czasu i porażka|Time limit and failure
Klucz tytułu|Title key
Klucz opisu|Description key
Doświadczenie|Experience
Odbiorca lub cel|Recipient or target
Wymagane zadania|Required quests
Obiekty|Objects
Liczba sztuk|Quantity
Licznik|Counter
Typ|Type
Oddziel wartości średnikiem|Separate values with semicolons
0 dostawa|0 delivery
1 zadanie ogólne|1 general quest
2 zabicie|2 kill
5 arena|5 arena
11 skrzynia|11 chest
3 ogólny|3 general
7 w toku|7 active
8 oddanie|8 hand-in
10 ukończone|10 completed
Warunki|Conditions
Przebieg dialogu|Dialogue flow
Rozmówca|Speaker
Nadrzędny dialog|Parent dialogue
Typ dialogu|Dialogue type
Typ warunku|Condition type
Wymagane przedmioty|Required items
Wymagane ilości|Required amounts
Wymagane zdarzenia|Required events
Wykluczone zdarzenia|Excluded events
Polecenia InfoScript|InfoScript commands
Polecenie|Command
Poziom|Level
Maksymalny poziom|Maximum level
Głos|Voice
Frakcja|Faction
Klasa|Class
Gatunek|Species
Życie|Health
Maksymalne życie|Maximum health
Handel|Trade
Nauczanie|Teaching
Towarzysz|Companion
Cena w złocie|Gold value
Przedmiot zadania|Quest item
Ikona|Icon
Sposób użycia|Use type
Obrażenia|Damage
Typ obrażeń|Damage type
Jakość|Quality
Stały|Permanent
Model i fizyka|Model and physics
Wymagania i premie|Requirements and bonuses
Zachowanie i ekwipunek|Behaviour and inventory
Walka i statystyki|Combat and statistics
Frakcja i reputacja|Faction and reputation
Rodzaj zestawu|Set type
Minimum stosów|Minimum stacks
Maksimum stosów|Maximum stacks
Losowanie stosów|Random stacks
Drzewo rozmowy|Dialogue tree
Edytuj dialog|Edit dialogue
Dodaj do drzewa|Add to tree
Drzewo dialogu|Dialogue tree
Odpowiedź|Reply
Odpowiedzi|Replies
Mówi|Speaker
Pętla|Loop
Warunek|Condition
Przebieg|Sequence
Wstecz|Back
Dalej|Next
Zakres|Scope
Blokady|Blockers
Bohater|Hero
Cofnij krok|Undo step
Brak|None
Ograniczenia|Limitations
Dostępne rozmowy|Available conversations
Zdarzenia|Events
Odbiorca|Recipient
Wynik|Result
Szukaj w wynikach|Search results
Wszystkie wyniki|All results
Ekwipunek|Inventory
Rutyny|Routines
Rutyna|Routine
Zestaw|Set
Zapisz ekwipunek|Save inventory
Zapisz zestaw|Save set
Zapisz rutyny|Save routines
Zapisz ustawienia|Save settings
Wybierz punkt|Choose point
Przedmiot|Item
Dodaj Spawn|Add spawn
Ustawienia|Settings
Symulator|Simulator
Usuń wiersz|Remove row
Usuń stos|Remove stack
Sztuki|Quantity
Enklawa|Enclave
Wcześniej|Before
Porównanie|Comparison
Zakres zmiany|Scope of change
Żródła|Sources
Na mapie|On map
W projekcie|In project
Zmiana w świecie|World change
Jak zacząć|Getting started
Wybierz źródła|Choose sources
Utwórz zawartość|Create content
Uzupełnij teksty|Add translations
Sprawdź i wyeksportuj|Check and export
Data obejmuje zainstalowane warstwy. W Źródłach zaznacz opcjonalne paczki z Mods. W menu projektu ustaw ID, autora i język.|Data contains installed layers. Choose optional packages from Mods under Sources. Set an ID, author and game language under Project.
Dodaj zadanie, wpisz tytuł, cel i warunki. Zapisz je, następnie użyj + Dialog. Postać lub przedmiot utwórz z istniejącego wzorca. Dodaj Spawn albo komendę Give, aby zapewnić dostępność.|Enter a quest title, goal and conditions. Save it, then use + Dialogue. Create an NPC or item from a template and make it available via Spawn or Give.
W Powiązaniach wybierz klucz tekstu. Dla brakującego klucza otworzy się formularz tworzenia. W tłumaczeniach użyj zakresu Do sprawdzenia. Ctrl+S zapisuje formularz.|Choose a text key in Links. A missing key opens a creation form. In Translations, select Needs review. Ctrl+S saves the form.
Kontrola jest statyczna. Zweryfikuj warunki i pozycje w grze na osobnym zapisie. Eksport tworzy nową paczkę, bez instalowania jej i bez zmiany Data. Zamykanie konsoli kończy pracę programu.|Checks are static. Verify conditions and placements in a separate game save. Export creates a package and leaves Data unchanged. Closing the console stops Studio.
Przeszukaj świat|Search world
Edytor świata 3D|3D world editor
Edytor świata|World editor
Zapisz PNG|Save PNG
Wróć do edytora|Back to editor
Nazwa, ID lub X/Y/Z…|Name, ID or X/Y/Z…
Szukaj na mapie|Search map
Miejsca|Places
Inne obiekty|Other objects
Strefy AI|AI zones
Drzewa|Trees
Krzewy i rośliny|Shrubs and plants
Skały i kamienie|Rocks and stones
Budynki|Buildings
Pojemniki|Containers
Wyposażenie|Props
Dekoracje|Decorations
Powiązane z wpisem|Linked to record
Nawigacja|Navigation
Wyczyść|Clear
Ustaw A|Set A
Ustaw B|Set B
Cały świat|Whole world
Przybliż|Zoom in
Oddal|Zoom out
Otwórz wpis|Open record
Kopiuj XYZ|Copy XYZ
Punkt terenu|Terrain point
Spawn tutaj|Spawn here
Trasa|Route
Ekwipunek obiektu|Object inventory
Obszar|Area
Widok|View
Mapa|Map
Nachylenie|Slope
Obrót Y w stopniach|Y rotation in degrees
Szablon NPC lub przedmiotu|NPC or item template
Dodaj Spawn do projektu|Add spawn to project
Kliknij na modelu terenu.|Click the terrain model.
Model terenu. Kliknij, aby wybrać punkt.|Terrain model. Click to choose a point.
Obiekty w pobliżu|Nearby objects
Nazwa lub ID…|Name or ID…
Szukaj obiektów|Search objects
Rodzaj obiektu|Object type
Katalog modeli 3D|3D model catalog
Katalog obiektów 3D|3D object catalog
Wczytuję modele z archiwów gry…|Loading models from game archives…
Przygotowuję scenę…|Preparing scene…
Odczyt geometrii i obiektów…|Reading geometry and objects…
Cofnij|Undo
Ponów|Redo
Zmiany|Changes
niezapisane|unsaved
Teren|Terrain
Teren 3D|3D terrain
Obróć|Rotate
Przesuń|Move
Bez siatki|No snapping
Swobodnie|Free
Oś obrotu|Rotation axis
Krok obrotu|Rotation step
Przyciąganie do siatki|Grid snapping
Wybierz obiekt|Choose an object
Z góry|Top view
Wczytaj tutaj|Load here
Rozmiar obszaru|Area size
Budynki i dekoracje|Buildings and props
Drzewa i krzewy|Trees and shrubs
Trawy|Grass
Znaczniki zastępcze|Placeholders
Sieć AI|AI network
Kontrola zmian|Check changes
Kontrola terenu|Terrain checks
Sprawdź wysokości|Check heights
Po przesunięciu ustaw na terenie|Snap to terrain after moving
Brak modeli|Missing models
brak modeli|missing models
Kopia|Copy
Ustaw kliknięciem|Place by clicking
Na teren|Snap to ground
Zastosuj|Apply
Zbliż|Focus
Dane warstwy|Layer data
Następne|Next
Poprzednie|Previous
Wybierz model|Choose a model
Biblioteka świata|World library
Chata, beczka, It_Apple…|Hut, barrel, It_Apple…
Rodzaj wzorca|Template type
Tylko w okolicy|Nearby only
Na środku|At centre
Wskaż miejsce|Pick position
Wróć do sceny|Back to scene
Zamknij katalog|Close catalog
Obrys X × Y × Z|Bounds X × Y × Z
Przeciągnij, aby obrócić|Drag to rotate
kółko przybliża|wheel to zoom
Obracany podgląd modelu|Rotating model preview
Chata|Hut
Dom|House
Beczka|Barrel
Skrzynia|Chest
Zamek|Castle
Krzew|Shrub
Mur|Wall
Magazyn|Warehouse
Most|Bridge
Szopa|Shed
Palisada|Palisade
Sosna|Pine
Zrujnowana chata|Ruined hut
Trawa|Grass
Namiot|Tent
Kliknij nazwę, żeby zbliżyć widok. W katalogu obejrzysz model przed dodaniem.|Click a name to focus. Preview a model in the catalog before placing it.
Kolory i sylwetki SpeedTree są poglądowe. Turkusowe znaczniki oznaczają postacie. Wybrany obiekt pozostaje widoczny.|SpeedTree shapes and colours are approximate. Cyan markers represent NPCs. Selected objects remain visible.
Zmiany pozostają w podglądzie do chwili zapisu projektu. Przesunięcie NPC nie zmienia jego punktów rutyn.|Changes remain in preview until saved. Moving an NPC leaves its routine points in place.
Edytujesz wyłącznie grunt. Ctrl+Z cofa ostatnie pociągnięcie pędzla.|Editing terrain only. Ctrl+Z undoes a brush stroke.
Tryb obiektów. Teren jest zablokowany.|Object mode. Terrain is locked.
Zmiany gruntu w podglądzie. Ctrl+Z cofa ostatnią operację.|Previewing terrain edits. Ctrl+Z undoes the last operation.
Paczka zawiera model gruntu i kolizje. Sprawdź w grze, czy można przejść po zboczu. Ścieżki AI pozostają bez zmian. Przy jaskiniach pędzel może objąć też grunt powyżej lub poniżej, do 10 m w pionie.|The package includes terrain and collision meshes. Test slopes in game. AI paths stay unchanged. Near caves the brush may also affect terrain up to 10 m above or below.
Pędzel|Brush
Siatka|Mesh
Tekstury|Textures
Przejścia|Paths
Drogi i rzeki|Roads and rivers
Światło|Lighting
Podnieś|Raise
Obniż|Lower
Wyrównaj|Flatten
Odtwórz|Restore
Wygładź|Smooth
Erozja|Erosion
Promień|Radius
Siła|Strength
Poziom docelowy w cm|Target height in cm
Wskaż grunt|Point at the terrain
Wysokość|Height
Operacje|Operations
Tekstury gruntu|Terrain textures
Pokaż tylko grunt|Terrain only
Siatka trójkątów|Wireframe
Wycofaj cały teren|Reset all terrain
Najsilniej działa środek pędzla. Na krawędzi efekt łagodnie zanika. Na rzadkiej siatce zwiększ promień.|The effect is strongest in the centre and fades towards the edge. Increase the radius on sparse meshes.
Obiekty są zablokowane. Odsłoń je, aby sprawdzić fundamenty i ścieżki.|Objects are locked. Show them to check foundations and paths.
Alt + kliknięcie pobiera wysokość z terenu. Przy sile 100% środek pędzla osiągnie ten poziom.|Alt-click samples the terrain height. At 100% strength the brush centre reaches the target.
Przywraca pierwotną wysokość gruntu w obrębie pędzla.|Restore original terrain heights inside the brush.
Wybór|Selection
Wierzchołek|Vertex
Krawędź|Edge
Trójkąt|Triangle
Prostokąt|Rectangle
Ctrl dodaje do zaznaczenia. Przeciągnij punkt w pionie lub wpisz pozycję środka w cm.|Ctrl extends selection. Drag a vertex vertically or enter the centre in cm.
Punkty|Points
Miękki wpływ w promieniu|Soft selection within radius
Przesuń XYZ|Move XYZ
Wyrównaj Y|Flatten Y
Podziel|Subdivide
Scal|Merge
Wypełnij|Fill
Odznacz|Deselect
Wypełnienie łączy trzy wybrane wierzchołki. Podział dodaje punkt na środku ściany.|Fill joins three selected vertices. Subdivide adds a point at the centre of each face.
Baza tekstur|Texture library
Podłoże|Surface
Powtórzenie co (m)|Repeat every (m)
Obrót UV (°)|UV rotation (°)
Minimalne nachylenie (°)|Minimum slope (°)
Jeden trójkąt|Single triangle
Alt + klik pobiera materiał. Malowanie zmienia całe trójkąty.|Alt-click samples a material. Painting affects whole triangles.
Limit nachylenia (°)|Slope limit (°)
Kliknij początek i koniec trasy. Ctrl + klik wyklucza trójkąt z próby. Zielony oznacza łagodny grunt, czerwony przekroczenie limitu.|Click the start and end. Ctrl-click blocks a triangle for this test. Green indicates gentle terrain. Red exceeds the limit.
Test po siatce gruntu. Nie uwzględnia obiektów ani szerokości NPC. Nie zmienia pamięci nawigacji gry.|Terrain-only test. Ignores objects and NPC width. Leaves the game navigation cache untouched.
Wyczyść trasę|Clear path
Wskaż cel.|Pick a destination.
Brak przejścia w tym obszarze.|No path in the loaded area.
Droga|Road
Koryto rzeki|River bed
Skarpa|Embankment
Głębokość / wysokość (cm)|Depth / height (cm)
Materiał z zakładki Tekstury|Material from Textures
Klikaj punkty osi. Promień określa połowę szerokości. Koryto nie dodaje wody.|Click centreline points. Radius sets half the width. River beds do not add water.
Zastosuj linię|Apply line
Godzina|Time
Cienie słoneczne|Sun shadows
Kierunki normalnych|Surface normals
Zacienienie zagłębień|Slope shading
Symulacja w edytorze. Wyłącz widok samego gruntu, aby zobaczyć cienie obiektów.|Editor preview. Turn off Terrain only to see shadows from objects.
Materiały terenu|Terrain materials
Wszystkie obrazy|All images
Materiały gry|Game materials
Szukaj nazwy lub ścieżki…|Search name or path…
Mapy materiału|Material maps
Edycja obrazu|Image editor
Rozmiar|Size
Obrót|Rotation
Jasność|Brightness
Kontrast|Contrast
Nasycenie|Saturation
Domieszka|Blend
Zachowaj jako domieszkę|Set as blend layer
Maluj na podglądzie. Zmiana filtrów odtwarza obraz źródłowy.|Paint in the preview. Changing a filter restores the source image.
Użyj materiału|Use material
Nowa tekstura|New texture
Wybierz drugi obraz i ustaw domieszkę.|Choose another image and set the blend amount.
LPM|Left mouse
PPM|Right mouse
maluj|paint
pobierz poziom|sample height
anuluj|cancel
obrót kamery|orbit camera
obrót|rotate
wysokość|height
ruch|move
przesuń|pan
skala|scale
zbliż|focus
przeciągnij|drag
klik|click
użyj narzędzia|use tool
wybór wielu punktów|multi-select
pipeta|eyedropper
Odrzucić niezapisane zmiany terenu i obiektów?|Discard unsaved terrain and object changes?
Przywrócić pierwotny grunt we wszystkich obszarach projektu?|Reset the terrain in every project area?
Porzucić niezapisane zmiany formularza?|Discard unsaved form changes?`.split('\n').map(line=>line.split('|')))
// UI text only. Never rewrite a project value, game text or archive identifier.
function translateStudio(text){
 if(!text)return text
 if(text.includes('\n'))return text.split('\n').map(translateStudio).join('\n')
 if(text.includes('  '))return text.split(/ {2,}/).map(translateStudio).join('  ')
 if(text.includes('\u00a0')&&!/\d\u00a0\d/.test(text))return text.split('\u00a0').map(translateStudio).join('\u00a0')
 const value=text.trim()
 if(englishLabels.has(value))return text.replace(value,englishLabels.get(value))
 if(text.includes(' / ')&&englishLabels.has(text.split(' / ')[0].trim()))return text.split(' / ').map(translateStudio).join(' / ')
 if(/^\d/.test(value))return text.replace(' punktów',' points').replace(' stref',' zones').replace(' połączeń',' links').replace(' archiwów',' archives').replace(' pozycji w świecie',' world positions').replace(' paczek w Mods',' packages in Mods').replace(/(\d+) z (\d+) obiektów/g,'$1 of $2 objects').replace(' obiektów',' objects').replace(/wyników/g,'results')
 if(value.startsWith('Pozostałe właściwości'))return text.replace('Pozostałe właściwości','Other properties')
 if(value.startsWith('Zapisano zmiany świata'))return text.replace('Zapisano zmiany świata w projekcie','World changes saved to project').replace('Eksport moda jest osobnym krokiem.','Export the mod separately.')
 if(value.includes('Przerwa w numeracji. Pominięto'))return text.replace('Przerwa w numeracji. Pominięto','Gap in numbering. Skipped')
 if(text.includes(' · ')||text.includes(' • '))return text.split(/( [·•] )/).map(s=>s.length===3&&/^ [·•] $/.test(s)?s:translateStudio(s)).join('')
 return text.replace(/^([\s↑↻↶↷+＋←↓═⤢✥◆]*)(.*?)([ \t✕↓↑…]*)$/u,(all,a,b,c)=>{
  if(englishLabels.has(b))return a+englishLabels.get(b)+c
  return all.replace(/^(\s*)(Źródła|Eksportuj|Kontrola|Zmiany|Operacje|Wysokość|Punkty|Brak modeli|brak modeli|przekształcenia|kopie|zmiany instancji|odbicia pędzla terenu|liczba plików|Uwagi do zmian)(?= [\d(])/u,(_,space,word)=>space+englishLabels.get(word))
    .replace(/(\d+) z (\d+) obiektów/g,'$1 of $2 objects').replace(/(\d+) obiektów/g,'$1 objects').replace(/^Co (\d+)/,'Every $1')
 })
}
function initLanguage(){
 const button=document.getElementById('uiLanguage')
 const en=location.hash==='#en'||(location.hash!=='#pl'&&localStorage.getItem('beliar-language')==='en')
 button.textContent=en?'PL':'EN'
 button.onclick=()=>{
  if(typeof dirty!=='undefined'&&dirty&&!confirm(en?'Discard unsaved form changes?':'Porzucić niezapisane zmiany formularza?'))return
  const lang=en?'pl':'en'
  localStorage.setItem('beliar-language',lang)
  history.replaceState(null,'','#'+lang)
  location.reload()
 }
 if(!en)return
 document.documentElement.lang='en'
 for(const key of ['confirm','prompt','alert']){
  const native=window[key].bind(window)
  window[key]=(message,...rest)=>native(translateStudio(message),...rest)
 }
 function update(node){
  if(node.nodeType===3){
   const el=node.parentElement
   if(!el||el.closest('textarea,script,style,datalist,[contenteditable],#results .row,#texGrid,#texName,#texSource,#paintName,code,pre'))return
   if(el.tagName==='OPTION'&&!el.hasAttribute('value'))el.value=el.textContent
   const translated=translateStudio(node.data)
   if(translated!==node.data)node.data=translated
   return
  }
  if(node.nodeType!==1||node.matches('input[type=hidden],datalist,script,style,textarea'))return
  for(const name of ['title','placeholder','aria-label']){
   const value=node.getAttribute(name)
   if(value&&translateStudio(value)!==value)node.setAttribute(name,translateStudio(value))
  }
  for(const child of node.childNodes)update(child)
 }
 update(document.body)
 new MutationObserver(records=>{
  for(const record of records){
   if(record.type==='childList')record.addedNodes.forEach(update)
   else update(record.target)
  }
 }).observe(document.body,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['title','aria-label','placeholder']})
}
initLanguage()
