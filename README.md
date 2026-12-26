# Gothic3 Beliar Mod Studio

[English manual](README.en.md) · [Edytor terenu](#siatka-tekstury-i-przejścia) · [Zadania](#pierwsze-zadanie) · [Eksport](#zapis-i-wydania)

Lokalny warsztat do Gothica 3 na Windows. Otwiera dane własnej instalacji gry i wybranych paczek z Mods. Pozwala tworzyć projekty z zadaniami, dialogami, NPC, przedmiotami, tłumaczeniami, zmianami świata i teksturami. Repozytorium zawiera kod źródłowy, dokumentację i projekt przykładowy. Dane gry i biblioteki silnika muszą pochodzić z Twojej instalacji.

## Instalacja ze źródeł

1. Przygotuj Windows, Python 3.13 w PATH, przeglądarkę z WebGL 2 i Gothic 3 z Community Patch 1.75. Zapisz projekt na dysku z prawem zapisu.
2. Otwórz PowerShell w katalogu źródeł i wykonaj poniższe polecenia. Zastąp ścieżkę przykładową folderem zawierającym `Data` i `Gothic3.exe`.

```powershell
python -m pip install -r requirements.txt
$env:GOTHIC3_DIR = 'D:\Steam\steamapps\common\Gothic 3'
& '.\Gothic3 Beliar Mod Studio.cmd'
```

3. Do eksportowania zmian geometrii potrzebujesz dodatkowo Visual Studio Build Tools z narzędziami C++ dla x86 i Windows SDK. W katalogu źródeł uruchom `.\build_terrain.cmd`. Sprawdź obecność `build\terrain_cook.exe` i oryginalnego `NxCooking.dll` w katalogu gry. Podstawowe formularze, mapa i przeglądanie tekstur działają bez kompilacji.
4. Przeglądarka otwiera adres na 127.0.0.1. Zostaw konsolę otwartą. W przypadku zatrzymania po zaznaczeniu tekstu naciśnij Esc w konsoli. Ctrl+C kończy sesję.
5. Przycisk **EN / PL** przełącza język interfejsu. W menu projektu ustaw osobno język tekstów gry i kontroli tłumaczeń. Nazwy pól silnika i identyfikatory pozostają oryginalne. Zapisz zmiany przed przełączeniem języka.

Zacznij od **Projekt → Przyklad_Ardea → Otwórz**. Zapisz pod własnym ID i przetestuj składanie paczki lokalnie. Podczas pracy Studio zapisuje UTF-8 w katalogu `Projekty`. Do testu w grze używaj osobnej instalacji i osobnego zapisu.

## Katalog i sterowanie

![Wybór wzorca 3D](docs/catalog-pl.png)

W **Edytorze świata 3D** kliknij **+ Katalog modeli 3D**. Wyszukaj np. „chata”, „beczka”, „jabłko” lub nazwę pliku. Filtry pozwalają wybrać typ i ograniczyć wyniki do okolicy. Katalog grupuje obsługiwane wzorce przedmiotów według nazwy, a otoczenie według modelu. Preferuje sektor środka sceny i bliskie obiekty. Drobne elementy z siatek roślinności są dostępne w obrębie wczytanego obszaru.

Kliknij miniaturę. Duży podgląd można obracać przeciągnięciem i przybliżać kółkiem. Sprawdź obrys i warstwę wzorca. **Wskaż miejsce** włącza podgląd pod kursorem. Kliknij teren, aby wstawić obiekt. **Na środku** od razu tworzy kopię w środku widoku. Wzorzec pozostaje w źródłowym pliku świata, także po przesunięciu kopii poza jego sektor.

| Sterowanie | Działanie |
|---|---|
| G | Przesuwanie. Przeciągnij zaznaczony model w poziomie albo kolorowy uchwyt osi X, Y lub Z. |
| R | Wybierz oś i przeciągnij pierścień lub model. Postacie można obracać tylko wokół Y. |
| Shift i przeciągnięcie lewym przyciskiem | Obrót wokół Y |
| Ctrl i przeciągnięcie lewym przyciskiem | Wysokość |
| T i przeciągnięcie w pionie lub Alt i kółko | Skala |
| Esc | Anulowanie ustawiania lub przeciągania |
| Ctrl+Z, Ctrl+Y, Ctrl+S | Cofnięcie, ponowienie, zapis w projekcie |

Na pasku sceny wybierz krok siatki od 10 cm do 5 m lub krok obrotu od 5° do 90°. Opcja **Po przesunięciu ustaw na terenie** dopasowuje wysokość do najwyższej powierzchni. Przy schodach, jaskiniach i obiektach ustawianych na sobie lepiej pozostawić ją wyłączoną.

## Edytor świata 3D

![Obiekty i uchwyty sceny](docs/objects-pl.png)

1. Otwórz **Mapa świata**, wyszukaj **Hamlar** i wybierz konkretną pozycję. Kliknij **Edytor świata 3D** na górnym pasku. Pierwsze otwarcie odczytuje geometrię lokalnej gry. Widok wymaga WebGL 2.
2. Przeciągnij tło lewym przyciskiem, żeby obrócić kamerę, lub prawym, żeby przesunąć widok. Kółko przybliża i oddala. **WASD** przesuwa kamerę, **Q/E** zmienia wysokość, **Shift** przyspiesza. **F** zbliża wybrany obiekt. Po przesunięciu kamery kliknij **Wczytaj tutaj**. Dostępne są obszary o boku 60, 120 i 200 metrów.
3. Wybierz model lub wpis z lewej listy. Zaznaczony obiekt ma pomarańczowe podświetlenie. Możesz wpisać współrzędne w centymetrach, obrót w stopniach i skalę od 0,1 do 5. Obrót i skala są względne wobec oryginału. **Zastosuj** lub **Enter** przenosi wartości z pól do podglądu.
4. **Na teren** ustawia dolną krawędź obrysu na najwyższej powierzchni krajobrazu. Dla budynków, roślin i pozostałych modeli statycznych ustawia punkt odniesienia modelu, aby fundamenty lub korzenie mogły sięgać pod ziemię. **Ustaw kliknięciem** pozwala wybrać miejsce na terenie. Sprawdź wysokość ręcznie w jaskiniach, na piętrach i meblach. Przesunięcie NPC obejmuje elementy podrzędne. Punkty pracy i snu pozostają w dotychczasowych miejscach.
5. Przy obsługiwanym przedmiocie użyj **Kopia** lub wybierz wzorzec z katalogu, np. `It_Apple`, i kliknij **Na środku**. Program nadaje nowy GUID instancji, zachowuje szablon wzorca i dodaje obiekt do jego warstwy. Kopiowanie obejmuje proste przedmioty bez dzieci, z rozpoznanym zestawem komponentów.
6. **Sieć AI** wyświetla połączenia stref z danych nawigacji. **Kontrola zmian** sygnalizuje przecięcia obrysów wczytanych obiektów i wyjście poza sektor wzorca. **Sprawdź wysokości** porównuje spód obrysu lub punkt odniesienia z terenem i zgłasza różnice powyżej 20 cm. Kontrole są orientacyjne i nie sprawdzają fizyki budynków ani rzeczywistej dostępności dla AI.
7. **Cofnij** i **Ponów** obejmują ostatnie 80 operacji podczas sesji. Filtr **Zmiany projektu** pokazuje zmienione obiekty. **Przywróć oryginał** lub **Wycofaj kopię** działa na pojedynczy wpis. Kliknij **Zapisz w projekcie**, aby zachować bieżące zmiany w JSON. Wróć do mapy, żeby zobaczyć nowe pozycje.

**Ważne przy eksporcie.** Zmiany położenia i kopie trafiają do istniejących warstw .lrentdat lub _CStat.node w Projects_compiled.m0x lub Projects_compiled.n0x. Eksport zastępuje cały plik danej warstwy. Wspólna warstwa SysDyn może zawierać wiele tysięcy obiektów. Przed aktywacją sprawdź kolejność modów i przetestuj paczkę na osobnym zapisie gry.

### Jak dodać chatę z plików gry

1. W **Mapa świata** wpisz `85031 / 2245 / -18749`, wybierz wynik i otwórz **Edytor świata 3D**. To pozycja istniejącej chaty w badanym zestawie warstw.
2. W **Katalogu modeli 3D** wpisz `G3_Myrtana_House_Hut_02`, kliknij miniaturę i wybierz **Wskaż miejsce**.
3. Wskaż wolny teren w tym samym sektorze. Dla tego wzorca mieści się on w przedziałach X od 80000 do 90000 i Z od −20000 do −10000. Możesz też wpisać X i Z i kliknąć **Na teren**.
4. Obróć chatę z wciśniętym Shift i sprawdź wejście, fundamenty oraz **Sieć AI**. Kopia zawiera komponenty modelu. Osobne meble, drzwi, punkty rutyn i trasy wymagają oddzielnej pracy.
5. Kliknij **Zapisz w projekcie**, wróć do mapy, zamknij ją i wybierz **Eksportuj**. Sprawdź, który plik _CStat.node zostanie zastąpiony i wybierz miejsce zapisu.

### Drzewa, krzewy i skały

Na mapie 2D zaznacz odpowiednie warstwy. Powiększ okolicę, aby rozdzielić pobliskie znaczniki i wczytać drobne elementy siatki roślinności. Kliknij znacznik i otwórz edytor 3D lub użyj filtra typu po lewej. Przesuwanie, obrót, skala, kopiowanie i cofanie działają tak samo jak przy chacie. Zmiany drobnej roślinności i kamieni wymagają tej samej wersji siatki źródłowej.

Scena korzysta z pełnych trójkątów krajobrazu XCMSH, w tym pionowych ścian i spodów skał. Kolory, sylwetki SpeedTree i kępy traw są poglądowe. Eksport zachowuje odniesienia do oryginalnych zasobów. NPC i nierozpoznane modele mają znaczniki zastępcze. Listę nieodczytanych siatek znajdziesz w **Widok → Brak modeli**. Osobny przycisk **Spawn 3D** edytuje komendy dialogów.

## Rzeźbienie gruntu głównego świata

1. Aby wydać sam grunt, zacznij od **Projekt → Nowy projekt**. W istniejącym projekcie wydanie zachowuje też wcześniejsze zmiany. **Zapisz jako…** kopiuje cały projekt.
2. Na mapie wskaż punkt i otwórz **Edytor świata → Teren**. Opcja **Pokaż tylko grunt** ukrywa obiekty. Po jej wyłączeniu zobaczysz zabudowania, ale nadal nie da się ich przesunąć pędzlem. **Siatka trójkątów** pokazuje, gdzie leżą wierzchołki. Puste miejsca między modelami mogą być wycięciami w źródłowej siatce. Pędzel nie dodaje nowych trójkątów.
3. Wybierz **Podnieś** lub **Obniż**, ustaw promień i siłę w cm. Maluj lewym przyciskiem. Zacznij od 8 m i 10–25 cm. Jeśli nic się nie zmienia, obejmij pędzlem więcej wierzchołków. Zewnętrzny okrąg pokazuje zasięg, wewnętrzny obszar pełnej siły.
4. Pod płaski plac użyj **Alt + kliknięcie** na wysokości odniesienia. Studio wybierze **Wyrównaj**. Przy 100% środek osiąga zadaną wysokość na płytkich nierównościach. Różnica między wskazanym punktem a celem nie może przekraczać 5 m. **Odtwórz** przywraca wysokości ze źródła. Pędzel słabnie powyżej 5 m różnicy w pionie i przestaje działać od 10 m. Uważaj na jaskinie i nawisy.
5. **Shift + lewy przycisk** obraca kamerę, prawy przycisk przesuwa widok, kółko przybliża. **Esc** w trakcie malowania anuluje ruch. **Ctrl+Z** i **Ctrl+Y** cofają i ponawiają całe pociągnięcia osobno w obu trybach. **Wycofaj cały teren** obejmuje wszystkie obszary projektu.
6. Kliknij **Zapisz w projekcie**, potem **Zbuduj paczkę**. Projekt zapisuje parametry pędzla (do 2000 odbić). Paczka zawiera w `_compiledMesh.m0x` pełne pary zmienionych modeli XCMSH i kolizji XNVMSH. Sprawdź listę plików pod kątem innych modów zmieniających ten sam fragment. Studio używa lokalnego `NxCooking.dll` gry przez `build/terrain_cook.exe`. Do ponownego zbudowania pomocnika x86 służy `build_terrain.cmd`. Test eksportu w pamięci uruchom poleceniem `python -B test_sculpt.py`.

Podkład 2D pokazuje pierwotny krajobraz. Po zmianie wysokości sprawdź w 3D fundamenty, roślinność i przebieg dróg. W grze sprawdź chodzenie po zmienionym obszarze i na jego brzegach. Obiekty, poziom wody i sieć AI pozostają na dotychczasowych wysokościach.

## Siatka, tekstury i przejścia

W trybie **Teren** przyciski po lewej zmieniają narzędzie. Do pracy na wierzchołkach przybliż widok kółkiem i wybierz **Z góry**. Widoczne przerwy pod budynkami mogą pochodzić z oryginalnego modelu. Najpierw wyłącz **Pokaż tylko grunt** i obejrzyj miejsce z kilku stron.

![Pędzel terenu](docs/brush-pl.png)

**Wygładź** zbliża wysokości do średniej sąsiadów. **Erozja** obniża lokalne wypukłości. To filtr geometrii bez symulacji przepływu. Przy małym promieniu może nie objąć żadnego punktu.

### Precyzyjna edycja siatki

![Tryb siatki](docs/mesh-pl.png)

1. Wybierz **Siatka → Wierzchołek**, **Krawędź** albo **Trójkąt**. Kliknij blisko docelowego punktu. Ctrl dodaje do zaznaczenia. **Prostokąt** obejmuje także punkty ukryte pod widoczną powierzchnią.
2. Przeciągnij punkt w pionie lub wpisz pozycję środka zaznaczenia w cm i wybierz **Przesuń XYZ**. **Wyrównaj Y** ustawia wspólny poziom. Miękki wpływ uwzględnia też punkty w promieniu pędzla.
3. **Podziel** zastępuje wybraną ścianę trzema trójkątami ze wspólnym środkiem. Przy krawędzi wczytanego widoku użyj najpierw **Wczytaj tutaj**. Edycja działa na trójkątach wczytanego obszaru.
4. **Scal** przesuwa zaznaczone punkty do środka i pomija powstałe ściany o zbieżnych wierzchołkach. **Wypełnij** tworzy jeden trójkąt z trzech wybranych punktów. Wybierz po kolei trzy narożniki otworu. Sprawdź spód, kolizję i kierunek normalnej. Cofnij operację, która utworzyła nakładające się powierzchnie.
5. Zapisz projekt i sprawdź raport eksportu. Podziały i malowanie korzystają z indeksów źródłowych trójkątów. Przy zmianie wersji źródła porównaj siatkę przed dalszą edycją. Limit wynosi 256 ścian potomnych na jeden trójkąt źródłowy.

### Biblioteka i edycja tekstur

![Katalog z miniaturami, mapami materiału i filtrami](docs/textures-pl.png)

1. Otwórz **Tekstury → Baza tekstur**. **Materiały terenu** to szablony używane przez świat. **Wszystkie obrazy** obejmują też inne zasoby XIMG. **Materiały gry** pokazują odniesienia do obrazów, a **W projekcie** własne tekstury.
2. Wyszukaj `grass`, `rock` lub `path`. Kliknij miniaturę. Sprawdź archiwum, wymiary, kompresję i listę map. **Użyj materiału** wybiera istniejący materiał gruntu bez zapisywania filtrów.
3. Do własnej wersji wybierz obraz lub użyj **Import PNG / JPG**. Ustaw kwadratowy rozmiar 128–2048 px. Ustaw obrót, jasność, kontrast i nasycenie. Aby połączyć dwa obrazy, wybierz pierwszy, kliknij **Zachowaj jako domieszkę**, wybierz drugi i przesuń suwak **Domieszka**.
4. Dobierz kolor i rozmiar pędzla, maluj na podglądzie po ustawieniu filtrów. Zmiana filtrów odtwarza źródło. **PNG ↓** pobiera aktualny obraz. **Nowa tekstura** tworzy w projekcie prywatną kopię materiału z własną mapą koloru. Zapisz projekt przed zamknięciem.
5. Nowy materiał korzysta z szablonu trawy i kompresji DXT1 z poziomami szczegółowości. Własny obraz jest traktowany jako nieprzezroczysty kolor. Program nie generuje odrębnej mapy normalnych, przezroczystości ani dowolnego grafu shaderów. Przy imporcie obrazu prostokątnego podgląd rozciąga go do kwadratu.

![Malowanie materiału i wybór rodzaju podłoża](docs/paint-pl.png)

6. Wybierz **Podłoże** według numeru i przykładowego materiału. Ustaw rozmiar powtórzenia i obrót UV. Włącz **Jeden trójkąt** do prób. Kliknij powierzchnię, wyłącz tę opcję i przeciągnij, aby pomalować większy obszar. **Alt + klik** pobiera materiał. Minimalne nachylenie pozwala ograniczyć malowanie do zboczy.
7. Materiał przypisywany jest całym ścianom. Malowanie stosuje płaskie rzutowanie w osiach X/Z. Na pionowej ścianie tekstura może się rozciągnąć. Podgląd używa pierwszej dostępnej mapy materiału. Wynik w grze może mieć dodatkowe warstwy i efekty. Sprawdź, czy podłoże i dźwięk kroków pasują do otoczenia.
8. Własne obrazy i materiały trafiają do `_compiledImage.m0x` i `_compiledMaterial.m0x`. Kolizje i geometria trafiają do `_compiledMesh.m0x`. Przywrócenie całego terenu usuwa także własne obrazy z bieżącego podglądu. Możesz to cofnąć.

### Drogi, światło i przejścia

![Linia drogi](docs/roads-pl.png)

W **Drogi i rzeki** wybierz drogę, koryto lub skarpę. Kliknij przynajmniej dwa punkty osi i ustaw promień równy połowie szerokości. Wskaż głębokość koryta lub wysokość nasypu. Aby zachować pierwotną powierzchnię, wyłącz materiał z zakładki Tekstury. Kliknij **Zastosuj linię**. Koryto wymaga osobnego rozwiązania dla wody. Na rzadkiej siatce najpierw podziel trójkąty.

![Podgląd oświetlenia](docs/lighting-pl.png)

**Światło** zmienia porę dnia podglądu. Wyłącz **Pokaż tylko grunt** i obejrzyj cienie budynków. **Kierunki normalnych** pokazują orientację widocznych ścian kolorami. Zacienienie zależy od nachylenia powierzchni. Ustawienia podglądu nie zmieniają oświetlenia gry.

![Kolory nachylenia i próbna trasa](docs/paths-pl.png)

W **Przejściach** ustaw próbny limit nachylenia i kliknij początek oraz koniec trasy. Zielony oznacza łagodny grunt, żółty i pomarańczowy rosnące nachylenie, a czerwony przekroczenie limitu. Niebieska linia łączy środki sąsiednich trójkątów. Ctrl + klik wyklucza trójkąt z próby lub go przywraca. **Wyczyść trasę** usuwa też wykluczenia. Po zmianie geometrii wybierz punkty ponownie.

To analiza lokalnej siatki gruntu. Nie uwzględnia szerokości postaci, kolizji obiektów ani skryptów. Próg 45° jest ustawieniem testowym. Osobna opcja **Sieć AI** wyświetla połączenia odczytane z gry. Eksport nie przebudowuje `NavigationMap.xnav` ani pamięci nawigacji Adanosa. Sprawdź przejścia w grze z towarzyszem.

### Pamięć nawigacji Adanosa

W **Teren → Przejścia → Adanos · cache** kliknij **Sprawdź cache**. Studio odczytuje folder `Adanos` obok `Data`. Dla osobnej instalacji ustaw przed uruchomieniem programu `$env:BELIAR_ADANOS_DIR = 'V:\RisenDev\Gothic 3\Adanos'`. Sprawdź wyświetloną ścieżkę. Sama kontrola niczego nie przenosi.

Po zainstalowaniu zmian w kopii testowej zamknij Adanosa. **Przygotuj odbudowę** po potwierdzeniu przenosi znany folder `cache/navmesh` do `cache/navmesh.beliar-backup` i zostawia pusty folder. Uruchom grę i odwiedź zmieniony obszar. Zamknij grę, sprawdź ponownie liczbę plików BIN i przejście NPC. To eksperymentalna próba wymuszenia odświeżenia przez silnik. Studio nie zapisuje formatu Recast i nie gwarantuje odbudowy. **Przywróć poprzedni cache** zachowuje bieżącą sesję w osobnym folderze i przywraca poprzedni stan. Przy nieznanym układzie plików Studio przerywa operację.

### Diagnostyka źródeł

W **Źródła → Odczytane warstwy i uwagi** rozwiń komunikat. Znajdziesz jego znaczenie, możliwe skutki, zalecane działanie i ścieżki plików. Informacja o pustej warstwie nie wymaga zmiany numeracji. Ograniczenie odczytu oznacza, że indeks Studio może być niepełny. Ograniczenie edycji informuje, że program nie może bezpiecznie zapisać przekształceń wskazanej warstwy. Przed zmianą danych porównaj kopię pliku z właściwą wersją moda.

Test **python -B test_world.py** sprawdza odczyt siatek, diagnostykę, położenie NPC z elementami podrzędnymi, kopiowanie przedmiotu i chaty oraz zmiany roślin i kamieni. Opcja **--g3dit** uruchamia dodatkowo niezależny odczyt obu warstw przez lokalne g3dit w Javie 8. Test działa w pamięci.

## Mapa świata i nawigacja

![Mapa i nawigacja](docs/map-pl.png)

1. Kliknij **Mapa świata** w bocznym menu albo **Na mapie** przy zapisanym zadaniu, dialogu, postaci lub przedmiocie. Pierwsze otwarcie generuje cieniowaną mapę z siatki terenu. Kolejne korzystają z wyniku w pamięci. Przy zmianie źródeł lub zapisaniu projektu program odświeża punkty.
2. Wyszukaj miasto, nazwę, ID lub wklej współrzędne, np. `89151/5159/-10641`. Działa również zapis `wposg=89151/5159/-10641`. Kliknij wynik, żeby wyśrodkować mapę. Warstwy pozwalają wyświetlić miejsca, NPC, przedmioty, obiekty, bezwzględne pozycje Spawn i sieć AI. Zbliż widok, aby rozdzielić gęste skupiska. Lista wyszukiwania pokazuje maksymalnie 200 wyników naraz.
3. Przeciągaj mapę i używaj kółka myszy. Po ustawieniu fokusu na mapie możesz też korzystać ze strzałek, plusa, minusa, Home i Enter. **Shift + kliknięcie** wybiera powierzchnię terenu nawet pod znacznikiem. **Zapisz PNG** pobiera bieżący widok z wybranymi warstwami i trasą.
4. Wybierz na przykład Hamlara i kliknij **Ustaw A**. Wyszukaj Monterę i kliknij **Ustaw B**. Trasa pokazuje odległość w sieci i liczbę przejść. Ewentualny odcinek do najbliższej strefy jest przerywany i ma osobno podaną długość. Gdy strefy są rozłączone albo punkt leży ponad 100 m od sieci, program zgłasza brak trasy.
5. Z poziomu przedmiotu lub postaci wybierz punkt i **Spawn tutaj**. Sprawdź wartości X, Y, Z oraz warunek uruchomienia dialogu. Zapisz dialog w projekcie. **Kopiuj XYZ** kopiuje współrzędne w centymetrach. Przycisk **Otwórz wpis** prowadzi do odpowiedniego edytora, a dla znacznika Spawn do źródłowego dialogu.

Podkład 2000 × 2000 obejmuje obszar 4 × 4 km z bazowego _compiledMesh.pak. Kolory są umowne. Mapa pobiera pozycje z wczytanych warstw świata, obszary ruchu z plików .node i połączenia z NavigationMap.xnav. Etykiety miejsc odnoszą się do środków obszarów. Dla punktu terenu program wybiera najwyższą powierzchnię krajobrazu. Piętra, jaskinie, obszary bez geometrii i woda wymagają osobnej kontroli. Współrzędne obiektów mogą być dokładniejsze niż odczyt podkładu.

Nawigacja wyszukuje połączenia algorytmem A* i prowadzi trasę wewnątrz wielokątów stref. Wynik jest orientacyjny. Bramy, przeszkody, obszary zakazane, rutyny i bieżący stan gry mogą zmienić rzeczywistą drogę. Znacznik Spawn informuje o komendzie w dialogu, a nie o tym, że została już wykonana. Test mapy uruchom poleceniem **python -B test_map.py**.

## Pierwsze zadanie

![Formularz zadania](docs/quest-pl.png)

1. Kliknij nazwę projektu w górnym pasku. Wybierz **Przyklad_Ardea** i kliknij **Otwórz**. Ustaw zakres biblioteki na **Zmiany projektu**.
2. Otwórz **Jabłko dla Hamlara**. Zobacz typ dostawy 0, odbiorcę Hamlar, jedną sztukę It_Apple oraz nagrodę 100 XP. Zakładka **Graf zadania** pokazuje oba dialogi. Włącz szczegóły, teksty lub źródła obiektów. Możesz powiększyć graf, kliknąć węzeł i pobrać SVG.
3. W dialogu rozpoczynającym zadanie zobacz warunek 6 i dwie komendy Say. Dialog oddania ma warunek 8. Otwórz klucz wypowiedzi przez **Powiązania**, aby zmienić tłumaczenie. Przykład zawiera polskie i angielskie teksty, bez nagrań głosowych.
4. Aby pracować na własnej wersji, nadaj projektowi nowe ID i zapisz. **Ctrl+S** lub **Zapisz w projekcie** zatwierdza formularz. Zapisany wpis możesz wycofać przyciskiem **Cofnij wpis**. Powiązane teksty są osobnymi wpisami.
5. Przy nowym zadaniu użyj **Dodaj** albo **Duplikuj**. Nazwa techniczna powinna być unikalna. Nazwę dziennika wpisz w polu nazwy w grze. Listy celów i liczebności rozdzielaj średnikami i zachowaj tę samą kolejność. Zapisz zadanie, potem dodaj powiązane dialogi przyciskiem **+ Dialog**. Ustaw właściciela, warunki i działania dla każdego etapu. Numery warunków i typów w podpowiedziach odpowiadają wzorcom w lokalnych plikach.

![Graf i powiązania zadania](docs/graph-pl.png)

## Przedmioty i postacie

![Edycja przedmiotu](docs/items-pl.png)

**Dodaj** w sekcji przedmiotów lub postaci wymaga wzorca. Nowy szablon zachowa zasoby, wyposażenie, odwołania do rutyn i model wzorca. Dostanie własne dwa GUID, nazwę pliku, nazwę obiektu i wpis w rejestrze szablonów. Ustaw nazwę wyświetlaną w grze. Sprawdź również pozostałe właściwości, zwłaszcza głos, statystyki, ekwipunek, frakcję i zachowanie. Zwykła edycja istniejącego szablonu zachowuje jego identyfikatory.

Sam szablon nie ustawia obiektu na mapie. Wybierz **Dodaj Spawn** na dole formularza zapisanego obiektu. Współrzędne możesz pobrać z istniejącej postaci. Proponowana pozycja jest przesunięta o 150 jednostek w osi X. Popraw X, Y i Z oraz warunki nowego dialogu World_MCP i zapisz go. Jeśli przedmiot ma być nagrodą, w dialogu użyj **Give** z przekazaniem od npc do player. Pierwszy argument to ID przedmiotu, drugi to liczba sztuk. Sprawdź wyposażenie dawcy i dostępność dialogu.

## Narzędzia warsztatu

![Formularz NPC](docs/npc-pl.png)

Zapisz formularz przed otwarciem dodatkowego narzędzia. Przyciski znajdują się pod tytułem wybranego wpisu.

1. **Postacie → Rutyny i patrole**. Wybierz szablon lub konkretną postać według pozycji. Powiel rutynę, nadaj jej nazwę i przypisz punkty pracy, odpoczynku oraz snu. Lista punktów podaje odległość od postaci. Punkty typu Pace mogą służyć do patrolowania. Zaznacz aktywną rutynę lub przełącz ją później komendą SetRoutine. Godziny aktywności i trasę między punktami ustala silnik.
2. **Zadania → Symulator**. W projekcie Przyklad_Ardea uruchom rozmowę początkową, sprawdź blokadę oddania i wpisz `It_Apple=1` w ekwipunku. Użyj **Powtórz kroki**, po czym oddaj jabłko. Powinno zniknąć z ekwipunku, a wynik powinien wzrosnąć o 100 XP. Symulacja korzysta z podanych warunków początkowych. Ostrzega o pominiętych komendach i warunkach silnika.
3. **Mapa świata → Spawn 3D**. Wyszukaj miejsce, otwórz widok i przeciągnij, aby obrócić teren. Kliknięcie ustawia pozycję na najwyższej powierzchni. Wybierz obiekt, sprawdź wysokość, ustaw obrót i zapisz. Wybranie znacznika Spawn przed wejściem do 3D pozwala zmienić konkretną komendę. W pozostałych przypadkach powstaje nowy dialog World_MCP. Istniejące obiekty warstwy świata pozostają na swoich pozycjach.
4. **Łupy i handel → Zawartość**. Edytuj przedmiot, ilość i jakość każdego stosu. W głównym formularzu wybierz sposób losowania oraz limity. Zmiana wspólnego zestawu wpływa na wszystkich jego użytkowników. Dla jednego sprzedawcy zduplikuj zestaw i wybierz kopię w **Postacie → Handel i łupy**. Cenę bazową zmienisz w przedmiocie. **Powiązania** pokazują odniesienia do przedmiotów i szablonów NPC. **Graf zadania → Źródła obiektów** uwzględnia możliwe łupy. Losowanie nie gwarantuje uzyskania przedmiotu.
5. **Frakcja i reputacja**. W postaciach ustaw frakcję i nastawienie, a dla obsługiwanej instancji także enklawę. W sekcji **Enklawy** zmienisz reputację gracza, frakcję, stan rewolucji i najazdu. Przed zapisem sprawdź zakres zmiany.
6. **Konflikty**. Wczytaj paczki w **Źródłach**, a następnie porównaj je między sobą lub z Data. Wyszukaj nazwę moda, plik, pole lub wartość. Rozwiń wynik, żeby odczytać różnice. Kolizje ID i GUID dotyczą także plików pod różnymi ścieżkami. Dla nierozpoznanych danych binarnych dostępna jest informacja o różnicy i rozmiarze. Kolejność dotyczy wczytania w Studio. Analiza nie obejmuje niezapisanej paczki projektu ani nie scala automatycznie cudzych zmian.
7. **Dialogi → Drzewo rozmowy**. Wybierz węzeł, żeby zobaczyć kwestie w języku projektu, warunki i działania. Kliknij klucz tekstu, aby otworzyć tłumaczenia. **+ Odpowiedź** zapisuje razem nowy dialog i tekst. Pole dialogu nadrzędnego pozwala przenieść gałąź lub odłączyć ją przez wyczyszczenie pola. Drzewo pokazuje relacje Parent. Zależności zdarzeń i zadania sprawdzisz też w powiązaniach.

**Ważne przy zmianach świata.** Szablon określa ustawienia początkowe. Postacie i enklawy już umieszczone w świecie mogą mieć inne wartości. Edycja instancji powoduje eksport całego odpowiedniego pliku .lrentdat w Projects_compiled.m0x lub Projects_compiled.n0x. Może zastąpić zmiany innego moda w tej samej warstwie. Ścieżkę widać przed zapisem oraz w oknie eksportu. Cofnięcie zmian instancji obejmuje wszystkie jej ustawienia w projekcie.

## Skąd zdobyć przedmiot

Wybierz **Zadania → Abe_BringBread → Skąd zdobyć?** albo otwórz panel przy dowolnym przedmiocie. W zadaniach dostawy typu 0 i 11 możesz przełączać wymagane przedmioty i wybierać pozycję odbiorcy. Wyniki są uporządkowane według odległości w linii prostej. **Trasa** prowadzi od wybranego źródła do odbiorcy po sieci AI. Zamknięcie mapy przywraca listę z filtrami.

- **W świecie** pokazuje pozycje obiektów. **Ekwipunek** podaje liczbę sztuk zapisaną bezpośrednio u postaci lub w pojemniku. Sprawdź dostęp do skrzyni i możliwość odebrania przedmiotu.
- **Handel** i **Zestaw łupów** pokazują przypisania zestawów do konkretnych obiektów. Liczba sztuk w zestawie nie gwarantuje wyniku losowania. Wybierz nazwę zestawu, żeby zmienić jego zasady lub zawartość.
- **Give**, **Create** i **Spawn** prowadzą do dialogów źródłowych. Gdy rozmówca występuje w jednym miejscu, mapa pokazuje tę pozycję. Dla Spawn używa współrzędnych bezwzględnych. **Ograniczenia** obejmują m.in. wyłączony handel, brak przypisania zestawu w świecie i dialogi wymagające wcześniejszego zdobycia przedmiotu lub ukończenia zadania.
- **Kontrola** sprawdza również liczbę sztuk w stałych ekwipunkach i przekazaniach przy jednokrotnym wykonaniu dialogów. Pomija przekazania wymagające posiadania tego przedmiotu lub oddania zadania, także przez dialog nadrzędny. Jeżeli istnieją inne źródła o niepewnej ilości, takie jak losowy zestaw, sprawdź je w panelu. Skrypty, odradzanie, warunki AI i stan konkretnego zapisu gry mogą zmienić dostępność.

### Dodawanie przedmiotu do skrzyni lub postaci

Otwórz przedmiot, wybierz **Mapa świata**, wyszukaj np. `G3_Object_Interact_Animated_Chest_01` i wybierz konkretną pozycję. Kliknij **Ekwipunek obiektu**, dodaj bieżący przedmiot, ustaw ilość i zapisz. Możesz również wejść do tego edytora przez **Ekwipunek** w wierszu źródła. Zmiany dotyczą stałych stosów konkretnego obiektu w obsługiwanej warstwie .lrentdat. Po ponownym otwarciu okna przycisk **Cofnij zmiany stosów tego obiektu** zachowuje pozostałe zmiany NPC. Przed eksportem sprawdź ostrzeżenie o zastępowaniu całej warstwy świata.

W lokalnym Data odczytano 9014 ekwipunków, w tym 202 bezpośrednio zapisane stosy. Pięć stosów ma GUID spoza indeksu przedmiotów. Pozostają w odczytanych danych i można je zobaczyć w edytowalnym ekwipunku, ale wyszukiwarka nie przypisuje ich do przedmiotów. Podczas testu eksportu biblioteka g3dit rozpoznała 285 obiektów w warstwie Silden i odczytała cztery sztuki w zmodyfikowanej skrzyni.

## Mody i języki

![Języki i klucze tekstów](docs/translations-pl.png)

- **Źródła** pokazują archiwa Data oraz paczki Mods. Na liście **Zgodne z Data** widać archiwa o identycznej zawartości. Potwierdza to zgodność poszczególnych plików. Sposób instalacji i aktywność całej paczki mogą być inne.
- Wybierz paczki, użyj **Zaznacz zależności**, sprawdź konflikty i wczytaj nowy projekt. Późniejsze warstwy zastępują wcześniejsze pliki o tej samej ścieżce. Włącz alternatywny balans, jeżeli chcesz czytać również warstwy n i eksportować szablony w Templates.n0x. Domyślna wersja zapisuje Templates.m0x.
- Z listy zakresów wybierz nazwę paczki. Zobaczysz wpisy pochodzące z niej po nałożeniu warstw. Dla modów zawierających tylko tekstury, audio lub skrypty dostępny jest spis plików i manifest. Program nie edytuje tych zasobów.
- Ustaw język kontroli w projekcie. **Tłumaczenia** pokazują dziesięć kolumn tekstowych. Pola dodatkowe, w tym odwołania do głosu, są zachowywane. Przy braku klucza kliknij go w powiązaniach wpisu i dodaj tekst. Wartości puste, myślniki i samotne P są traktowane jako możliwe braki. Średniki i nowe wiersze są zarezerwowane przez format.
- W **Kontroli** wybierz zakres projektu, zaznaczonych modów albo wszystkich danych. Kliknij uwagę, aby otworzyć wpis. Program sprawdza m.in. konflikty nazw, brakujące odwołania, liczby sztuk, źródła obiektów, sprzeczne flagi, pętle zależności i warunki uruchomienia. Dla zduplikowanych nazw wewnętrznych na liście widoczny jest ostatni odczytany wpis. Raport podaje konflikt.



## Zapis i wydania

![Weryfikacja paczki](docs/export-pl.png)

**Zapisz w projekcie** aktualizuje bieżący JSON. **Zapisz jako…** w edytorze świata zachowuje dotychczasowy plik i przełącza na kopię pod nowym ID. Jeśli plik został zmieniony w innej sesji od otwarcia, Studio ostrzega przed nadpisaniem. Przy pierwszym zapisie starszego projektu Studio zapamiętuje wersje edytowanych warstw świata, aby przy kolejnym otwarciu móc wskazać zmienione źródła.

**Eksportuj** buduje archiwa w pamięci, sprawdza ich odczyt i pokazuje rozmiary, zastępowane warstwy i ostrzeżenia. Wybierz jedno z dwóch miejsc zapisu.

- **Wydanie lokalne** tworzy kolejny katalog `Wydania\ID\v001`, `v002` itd. Zawiera plik `projekt.json`, raport z sumami SHA-256 i katalog paczki `ZZ_G3S_ID`. Aby odtworzyć projekt, skopiuj plik JSON do `Projekty` pod wolną nazwą, otwórz go w menu projektu i zapisz pod nowym ID. Użyj tych samych warstw gry.
- **Mods** tworzy bezpośrednio katalog `Mods\ZZ_G3S_ID` w instalacji wskazanej w Studio. Istniejąca paczka nie zostanie nadpisana. W launcherze włącz paczkę po jej zależnościach.

Paczka zawiera mod.json, Readme/readme_pl.md i potrzebne archiwa G3V0 oraz stringtable.ini w UTF-16LE z BOM, jeśli zmieniono teksty. Oba warianty pozostawiają Data bez zmian. Testy sterowania uruchom poleceniem `node test_viewport.js`.

Przed przebudową zestawu przez launcher zabezpiecz używaną instalację i zapisy. Na osobnym zapisie sprawdź pojawienie się obiektów, dialog startowy, wpis w dzienniku, dostawę, nagrodę i ponowną rozmowę. Edycja szablonu nie gwarantuje zmiany obiektu utrwalonego już w świecie lub zapisie.

## Zakres weryfikacji

Badana instalacja Gothic3.exe 1.75.20108.14, Sefaris Mod Manager 1.1.2, g3dit 1.13.1. W podstawowym widoku odczytano 685 zadań, 7073 unikalne nazwy dialogów, 2562 przedmioty, 1252 postacie i 40832 klucze tekstowe. Na dysku znaleziono 174 katalogi modów. Zweryfikowano katalogi 196 archiwów z obsługiwanymi danymi. G3Pak.exe launchera rozpakował testowe Quests, Infos i Templates z identyczną zawartością. Czytnik g3dit rozpoznał oba utworzone szablony. Nie przeprowadzono aktywacji ani rozgrywki.

Analiza statyczna wykorzystuje nazwy i pozycje z obsługiwanych warstw dynamicznych świata, zestawy przedmiotów oraz komendy dialogowe. Nie symuluje AI, kodu DLL, wszystkich reguł handlu i łupów, stanów zapisu ani faktycznego wykonania skryptów. W badanym Data brak Templates.m09, a pominięte archiwum Templates.m10 jest puste. W Projects_compiled.pak 10 plików nie ma oczekiwanego nagłówka, a 8 ma zerowy adres tabeli nazw. W warstwie NPC Montery z Projects_compiled.m03 nie potwierdzono rodzica wpisu RebNovice_07. Studio pomija przekształcenia tej warstwy. Edytor modyfikuje obsługiwane właściwości szablonów TPLE v62 z dwoma nagłówkami oraz wybrane komponenty instancji świata.

W podstawowym widoku odczytano również 433 zestawy, 22 szablony enklaw, 7550 instancji postaci i enklaw oraz 10 673 punkty świata. Test **python -B test_workshop.py** sprawdza rutyny, zapis warstwy świata, stosy, frakcje, symulator, porównanie pól i drzewo dialogu. **python -B test_map.py** sprawdza m.in. wycinek terenu 3D i trasy. Oba testy używają pamięci i danych lokalnej instalacji.

Test lokalny uruchom w katalogu narzędzia poleceniem **python -B test_studio.py**. Wymaga tej instalacji i paczki P_ThiefQuests. Opcja **--fixture** dodatkowo sprawdza odczyt paczki w Test\Mods poza grą. Nie modyfikuje instalacji.
