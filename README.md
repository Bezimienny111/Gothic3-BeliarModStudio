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

## Instalacje, presety i bezpieczeństwo projektu

![Wybór gry i kolejności modów](docs/profiles-pl.png)

1. Po starcie wybierz wykrytą instalację Steam lub GOG albo wskaż folder gry, Data lub Gothic3.exe. Rozwiń **Zapisz profil i ustaw Adanos**, żeby nazwać konfigurację i podać osobny katalog Adanosa. Zaznacz **Kopia testowa** wyłącznie dla osobnej instalacji. **Sprawdź instalację** pokazuje wymagane archiwa i opcjonalne narzędzia. Profil zapisuje się po udanym wczytaniu w Local/profiles.json.
2. Wybierz preset Sefarisa lub zaznacz foldery. Studio rozpoznaje ID bez względu na wielkość liter, uzupełnia wymagane paczki i zgłasza brakujące lub wieloznaczne ID. Strzałki zmieniają kolejność. **Uporządkuj** przenosi zależności przed mody, które ich wymagają. Zmiana kolejności może zmienić wynik. Dodatkowe obsługiwane pliki z folderu presetu są nakładane na końcu. Skrypty DLL i ustawienia launchera pozostają poza edycją. **Wczytaj dane** tworzy pustą sesję. Anulowanie zachowuje poprzednią sesję.
3. Otwórz **Projekt**. Zapisany projekt odtwarza własne mody, balans i preset na wybranej instalacji. Nowy zapis przechowuje listę ścieżek, rozmiary i czasy zmian plików. Zmiana źródeł blokuje eksport. Porównaj listę w menu projektu i wróć do poprzedniego profilu lub zaakceptuj nowe źródła dla kopii z nowym ID. Dla edytowanych warstw świata Studio sprawdza też SHA-256. Starszy projekt bez sygnatury przyjmuje bieżące źródła przy pierwszym zapisie.
4. W **Kontroli** porównaj problemy zastane, nowe i naprawione. Zakres projektu obejmuje powiązane wpisy i obiekty. Na karcie wpisu otwórz **Kontrola**. Sprawdź ścieżkę, przyczynę i wskazówki. W grafie zadania filtruj nazwy i relacje.

![Warstwy i sektory](docs/sectors-pl.png)

**Narzędzia → Sektory** zestawia Sector.List z WRLDATASC i listy SECDAT. Tylko jednoznacznie wyłączone warstwy są pomijane. Gdy stan jest nieznany, potwierdź dostępność w grze. Wysokość mapy 2D pochodzi z podstawowego archiwum. Zmiany gruntu sprawdzaj w 3D. Brakujące modele mogą powodować błędy symulacji przejścia.

**Miasta z kilkoma wariantami.** Po zmianie zestawu modów wczytaj ponownie źródła. W Sektorach wyszukaj np. `CStat_Faring_Orc` i `CStat_Faring_Reb`. Sprawdź, który plik jest aktywny w konfiguracji. Studio nie odczytuje z zapisu gry, kto aktualnie włada miastem. Po edycji sprawdź nazwę pliku w podglądzie eksportu. Kopia chaty w warstwie orków pozostanie tylko w tym wariancie. Jeżeli przy otwieraniu projektu Studio zgłosi inną warstwę obiektu, przywróć ustawienia sektorów i modów użyte przy zapisie. Różne warianty mogą mieć te same identyfikatory obiektów.

### Narzędzia projektu

- **Wyszukaj** obejmuje wpisy, pliki świata, modele, tekstury i mody. W przedmiocie lub NPC wybierz **Podgląd 3D**. Siatki statyczne można obracać. Przy NPC sprawdź osobno możliwe zestawy i ekwipunek instancji. Podgląd nie animuje modeli XACT. W katalogu 3D gwiazdka oznacza ulubione, a wstawienie modelu dodaje go do ostatnich.
- **Historia** porównuje zapisane projekty i wcześniejsze zapisy z katalogu Historia. Odzyskanie tworzy kopię pod nowym ID. Po krótkiej bezczynności Studio zapisuje ostatni szkic głównego formularza lub sceny 3D w Local/Drafts. Po awarii otwórz tę samą wersję projektu z tymi samymi źródłami i wybierz **Odzyskaj szkic**. Formularze w dodatkowych oknach wymagają ręcznego zapisu.
- **Edycja grupowa** przyjmuje JSON zgodny z poleceniem apply. **CSV** eksportuje teksty bez dźwięków. Przy imporcie użyj UTF-8 i przecinków, zostaw ID oraz potrzebne języki. Puste komórki usuwają tekst. Sprawdź pierwsze 100 różnic i ostrzeżenia o znacznikach przed zapisem.
- **Sefaris · Mods** zapisuje nową paczkę w Mods na profilu testowym. Aktywuj ją osobno w launcherze. Przed wycofaniem wyłącz paczkę i zamknij grę. Studio sprawdza sumy plików, następnie przenosi własną paczkę do BeliarTest. Zmiana plików blokuje wycofanie. Funkcja nie przywraca Data przebudowanego przez launcher.

## Bezpośrednia instalacja w Gothic 3 i Adanosie

![Podgląd archiwów przed instalacją](docs/deployment-pl.png)

1. Wskaż katalog konkretnej kopii gry. Najpierw przygotuj w niej wymagane mody i właściwy balans. Wdrożenie dodaje wyłącznie zmiany zapisanego projektu. Sam wybór presetu w Studio nie instaluje jego modów, skryptów ani ustawień.
2. Zamknij grę. Zapisz projekt i sprawdź **Kontrolę** oraz raport eksportu. Wybierz **Narzędzia → Instalacja gry** albo **Eksportuj → Zainstaluj bez launchera**.
3. Wybierz **Gothic 3** lub **Adanos**. Sprawdź ścieżki EXE i Data. Gdy oba silniki należą do jednej instalacji, widzą te same archiwa. Aby testować je niezależnie, wybierz osobne katalogi gry. Zewnętrzny Adanos z innej instalacji nie jest tu uruchamiany.
4. Kliknij **Sprawdź przed instalacją**. Sprawdź numery nowych warstw i ostrzeżenia. **Zastosuj w grze** po potwierdzeniu dodaje archiwa do Data bez zastępowania plików na dysku. Dla tłumaczeń Studio scala zmiany z pełnym aktywnym stringtable.ini. Można mieć jedno aktywne wdrożenie Studio na katalog Data.
5. Kliknij **Uruchom grę**. Sprawdź na osobnym zapisie, czy gra wczytała zmiany. Kontrola SHA-256 sprawdza pliki. Działanie zadania, obecność obiektów na starym zapisie i zachowanie AI wymagają testu w grze.
6. Zamknij grę i kliknij **Wycofaj wdrożenie** przed kolejną instalacją, otwarciem tego projektu od nowa lub przebudową Data przez launcher. Opcja wycofania jest też dostępna przy wyborze instalacji. Studio zachowuje archiwa i projekt w `BeliarDeploy\ID`. Jeśli ktoś zmienił pliki lub dołożył późniejsze warstwy, porównaj je z raportem przed dalszą pracą. Studio nie cofa zmian w zapisach gry.

### Wdrożenie z PowerShell

**Sprawdź zapisy przed testem CP.** W panelu instalacji wybierz Gothic 3 i odczytaj ścieżkę pod nazwą programu. W CLI zwracają ją `doctor` i `deploy status` w polu `classicFolder`. CP 1.75 używa podkatalogu `gothic3` w Dokumentach konta Windows także dla `UserOptions.ini`. Osobne katalogi Data oraz profile Studio nadal mogą mieć wspólne zapisy.

Jeśli masz oddzielny profil Windows do testów, możesz podać jego oczekiwaną, pełną ścieżkę przy uruchamianiu, np. `python app.py cli --profile Test deploy launch --engine classic --expect-classic-folder 'C:\Users\G3QA\Documents\gothic3'`. Podaj wcześniej sprawdzony katalog testowy. Studio porówna go z katalogiem bieżącego konta tuż przed startem i odmówi przy braku zgodności, nierozpoznanej wersji CP lub nieznanym Game.dll. Opcja nie przełącza kont, nie tworzy katalogu i nie przekierowuje zapisów. Bez tej opcji uruchamianie działa jak wcześniej.

Przykład dla zapisanego profilu Test. Polecenia zwracają JSON. Przerwij, jeśli podgląd pokazuje niewłaściwy katalog. Dla Adanosa zamień `classic` na `adanos` przy planowaniu, instalacji i uruchomieniu.

```powershell
$plan = python app.py cli --profile Test -p Przyklad_Ardea deploy plan --engine classic | ConvertFrom-Json
$plan | Format-List
# Po sprawdzeniu planu
python app.py cli --profile Test -p Przyklad_Ardea deploy install --engine classic --ticket $plan.ticket
python app.py cli --profile Test deploy verify
python app.py cli --profile Test deploy launch --engine classic
# Po zamknięciu gry
$status = python app.py cli --profile Test deploy status | ConvertFrom-Json
python app.py cli --profile Test deploy restore --ticket $status.active.id
python app.py cli --profile Test deploy history
```

Weryfikacja zwraca kod 3 przy braku poprawnego aktywnego wdrożenia. Polecenia statusu i wycofania działają także bez otwierania projektu.

## Wiersz poleceń (CLI)

```powershell
python app.py cli profiles
python app.py cli --game 'V:\RisenDev\Gothic 3' doctor
python app.py cli --game 'V:\RisenDev\Gothic 3' profile-save Test --test
python app.py cli --profile Test --preset UltimateModPack plan
python app.py cli --profile Test --preset UltimateModPack init MojMod
python app.py cli -p MojMod find Hamlar
python app.py cli -p MojMod csv-export teksty.csv
python app.py cli -p MojMod csv-import teksty.csv
python app.py cli -p MojMod history
python app.py cli -p MojMod diff --other Przyklad_Ardea
python app.py cli -p MojMod test-package status
```

Wybierz własną ścieżkę i nazwę dostępnego presetu. Dodaj `--sort-deps` przed `plan` lub `init` dla sortowania. Import CSV zapisuje tylko z `--apply`. Użyj `diff --version ZNACZNIK`, `restore ZNACZNIK NOWE_ID`, `copy NOWE_ID --rebind`, `blender-import PLIK --preview` lub `test-package install` i `test-package restore` z wybranym projektem. Polecenia `query delta` i `query sectors` udostępniają diagnostykę GUI.

Studio działa również bez przeglądarki. W PowerShell w katalogu programu wpisz `python app.py cli --help` lub `& '.\Gothic3 Beliar Mod Studio.cmd' cli --help`. Uruchomienie programu bez argumentów otwiera edytor graficzny.

### Pierwsza praca na kopii

```powershell
python app.py cli projects
python app.py cli mods
python app.py cli -p Przyklad_Ardea copy ArdeaCLI
python app.py cli -p ArdeaCLI status
python app.py cli -p ArdeaCLI search quest Hamlar --changed
python app.py cli -p ArdeaCLI show quest G3S_HamlarApple
python app.py cli -p ArdeaCLI edit quest G3S_HamlarApple --set ExperiencePoints=250
python app.py cli -p ArdeaCLI check
python app.py cli -p ArdeaCLI report
```

Opcje wspólne umieszczaj przed poleceniem. `--game` wskazuje folder Gothica 3, `--projects-dir` katalog projektów. Przy tworzeniu projektu użyj np. `python app.py cli --mod P_ThiefQuests init MojaHistoria --title "Moja historia"`. Kolejne `--mod` określają kolejność folderów z Mods. `--alternative` włącza alternatywny balans. Istniejący projekt przywraca swoje źródła.

### Tworzenie i edycja

```powershell
python app.py cli -p ArdeaCLI create item It_CLI_Apple --base It_Apple --set GoldValue=25
python app.py cli -p ArdeaCLI create text FO_It_CLI_Apple --set "Polish=Złote jabłko" --set "English=Golden apple"
python app.py cli -p ArdeaCLI create npc CLI_Smith --base Hamlar --set Level=12
python app.py cli -p ArdeaCLI show npc CLI_Smith
```

Obsługiwane rodzaje wpisów to `quest`, `info`, `item`, `npc`, `treasure`, `enclave` i `text`. Przy tworzeniu szablonu podaj `--base` z gry lub wczytanego moda. `show` zwraca pola, powiązania grafu i lokalizacje. `edit` zachowuje pozostałe pola. `revert RODZAJ ID` wycofuje wszystkie zmiany danego wpisu, w tym utworzenie nowego wpisu. Każdy zapis od razu aktualizuje projekt. Ponownie otwórz go w GUI po zmianach w CLI.

### Wiele zmian w jednym zapisie

Zapisz poniższy plik jako `zmiany.json` w UTF-8 i wykonaj `python app.py cli -p ArdeaCLI apply zmiany.json`. Studio wczyta archiwa raz. W jednym pliku umieść wszystkie pola danego ID w jednym wpisie.

```json
{
  "edits": [
    {"kind":"quest","name":"G3S_HamlarApple","data":{"ExperiencePoints":"300"}},
    {"kind":"text","name":"QUEST_G3S_HamlarApple","data":{"Polish":"Jabłko dla Hamlara"}}
  ],
  "navPlan":{"height":180,"width":35,"climb":40,"slope":45}
}
```

`apply` obsługuje też `meta` z zachowaniem ID, `instances` i `moves` według UID, dopisywanie operacji `sculpt` oraz aktualizację `navPlan`. Przekazany ruch zastępuje cały ruch danego UID. Wartość `null` cofa ten ruch. Podana lista `strokes` zastępuje wszystkie maski. Przy nowych wpisach ustaw `"create":true`. Dla szablonów dodaj np. `"base":"It_Apple"`. Pola zadań i dialogów są tekstami. Wartość `-` zamiast pliku wczytuje JSON ze standardowego wejścia.

### Świat, Blender i automatyzacja

```powershell
python app.py cli map relief.png
python app.py cli -p ArdeaCLI blender-export 89151 -10641 ardea.beliar --size 120
python app.py cli -p ArdeaCLI blender-import ardea-po-edycji.beliar
python app.py cli -p ArdeaCLI navmesh 89151 -10641 --size 120
python app.py cli -p ArdeaCLI -o tekstury.json query textures
python app.py cli -p ArdeaCLI query --help
```

Do poleceń Blendera i NavMesh potrzebujesz Node.js 22 lub nowszego. NavMesh wymaga również `build/navmesh.exe`. Położenie podaj w cm, rozmiar boku w metrach. Dodaj `--start X Y Z --end X Y Z`, by zbadać przejście. `--geometry` zwraca trójkąty XYZ jako float32 little-endian w Base64. `map` zapisuje bazową mapę wysokości. `query` udostępnia odczyt danych edytora. Przykładowo `query supply parametry.json` przyjmuje `{"item":"it_apple"}`.

Wyniki to JSON UTF-8. Opcja `-o` zapisuje wynik odczytu do nowego pliku. Błędy i opcjonalny postęp `--progress` trafiają na stderr. Kod zakończenia 0 oznacza sukces, 1 błąd wykonania, 2 błąd argumentów i 3 nieudaną kontrolę. `check` sprawdza zmienione wpisy projektu, `--all` obejmuje wszystkie wpisy, a `--strict` uznaje ostrzeżenia za powód przerwania.

**Pakowanie** — `report` przygotowuje raport w pamięci, `build` zapisuje lokalne wydanie w `Wydania`, a `export` tworzy nowy katalog moda w `Mods` gry. Każde wymaga `-p ID`. Przy rozwijaniu Studio zachowuj wspólną obsługę operacji w GUI i CLI. Testy poleceń uruchom przez `python -B test_cli.py`.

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

**Ważne przy eksporcie.** Zmiany położenia i kopie trafiają do istniejących warstw `.lrentdat`, `_CStat.node` lub `_SHyb.node` w Projects_compiled.m0x lub Projects_compiled.n0x. Eksport zastępuje cały plik danej warstwy. Wspólna warstwa SysDyn może zawierać wiele tysięcy obiektów. Przed aktywacją sprawdź kolejność modów i przetestuj paczkę na osobnym zapisie gry.

### Dodawanie stanowiska dla NPC

1. W edytorze 3D otwórz **Katalog modeli 3D → Punkty rutyn NPC**. Wybierz `Stand` lub `Guard`. Fioletowy znacznik wskazuje miejsce postaci. Włącz widoczność znaczników, jeśli go nie widzisz.
2. Kliknij **Wskaż miejsce**, wybierz teren i dopasuj wysokość oraz obrót Y. Użyj wzorca z okolicy. Kopia zachowuje warstwę źródłową, a jej dostępność w grze zależy od aktywności tej warstwy. Przesunięcie oryginału może zmienić cel kilku postaci.
3. Kliknij **Zapisz w projekcie**. Wróć do **Postacie → Rutyny i patrole**. Wybierz konkretną postać, powiel rutynę i nadaj jej nazwę. Przy pracy, odpoczynku lub śnie kliknij **Wybierz punkt**. Zmienione stanowiska mają oznaczenie **Projekt** i są na początku listy. Sprawdź GUID i współrzędne.
4. Zapisz rutyny. Sprawdź przejście w obu kierunkach w podglądzie nawigacji. Przed wycofaniem używanej kopii przypisz inny punkt w rutynie i zapisz zmianę.

Studio edytuje samodzielne punkty `FreePoint` w obsługiwanych warstwach `_SHyb.node`. Pomija m.in. punkty związane z kotwicą lub skryptem. Stanowisko nie tworzy automatycznie ścieżki XNAV. Sprawdź działanie rutyny w grze.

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

Podkład 2D pokazuje pierwotny krajobraz. Po zmianie wysokości sprawdź w 3D fundamenty, roślinność i przebieg dróg. W grze sprawdź chodzenie po zmienionym obszarze i na jego brzegach. Wysokości obiektów i poziom wody pozostają bez zmian. Zapis zmian nawigacji jest opcjonalny.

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

### Wymiana terenu z Blenderem

1. W **Teren → Siatka** pobierz [blender_beliar.py](blender_beliar.py). W Blenderze otwórz **Edit → Preferences → Add-ons → Install from Disk**, wskaż plik Python i włącz dodatek **Gothic3 Beliar Mod Studio · Terrain**. Test wykonano na Blenderze 5.1.2.
2. W Studio ustaw środek i rozmiar obszaru, kliknij **Wczytaj tutaj** i zapisz projekt. **Do Blendera** pobiera plik `.beliar` z gruntem całego obszaru, także poza kadrem. Zawiera UV, identyfikatory materiałów i dostępne podglądy tekstur. Budynki i dekoracje pozostają w Studio.
3. W Blenderze użyj **File → Import → Gothic3 Beliar Terrain**. Włącz **Material Preview**. W **Edit Mode** zaznacz wewnętrzny punkt. Klawisze **G**, **Z**, wpisanie `0.35` i Enter podnoszą go o 35 cm. Jednostką jest metr. Pionowi Z odpowiada Y gry. Możesz edytować UV i przypisywać zaimportowane materiały.
4. Zachowaj liczbę i układ trójkątów, atrybuty narożników i wspólne wierzchołki. Pozostaw grupę `Beliar_Border` na miejscu. Jeśli musisz ruszyć brzeg, wybierz większy obszar w Studio. Podziały wykonaj przed eksportem w Studio.
5. Zaznacz obiekt w **Object Mode** i wybierz **File → Export → Gothic3 Beliar Terrain**. Zapisz wynik pod nową nazwą. W Studio kliknij **Z Blendera**. Studio otworzy właściwy obszar, sprawdzi zgodność ze stanem z chwili eksportu i wprowadzi różnice jako jedną operację do cofnięcia. Przy konflikcie wróć do zapisanej wersji projektu albo wykonaj świeży eksport.
6. Obejrzyj krawędzie, sprawdź przejścia i zapisz projekt. Aby sprawdzić wynik w grze, zbuduj paczkę z modelem i kolizją.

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

W **Drogi i rzeki** wybierz drogę, koryto lub skarpę. Kliknij przynajmniej dwa punkty osi i ustaw promień równy połowie szerokości. Wskaż głębokość koryta lub wysokość nasypu. Wybierz miniaturę z **Propozycji** lub kliknij **Cała baza tekstur**. Dostosuj podłoże, powtórzenie i obrót UV. Wyłącz **Maluj materiałem**, aby zachować pierwotny materiał. Kliknij **Zastosuj linię**. Koryto wymaga osobnej powierzchni wody. Na rzadkiej siatce najpierw podziel trójkąty.

![Podgląd oświetlenia](docs/lighting-pl.png)

**Światło** zmienia porę dnia podglądu. Wyłącz **Pokaż tylko grunt** i obejrzyj cienie budynków. **Kierunki normalnych** pokazują orientację widocznych ścian kolorami. Zacienienie zależy od nachylenia powierzchni. Ustawienia podglądu nie zmieniają oświetlenia gry.

### NavMesh i symulacja NPC

![Siatka Recast i próbna trasa](docs/paths-pl.png)

1. Przy instalacji ze źródeł zbuduj raz pomocnika przez `python -B build_navmesh.py`. Potrzebujesz narzędzi Visual Studio C++ x64 i Windows SDK. Pierwsze uruchomienie pobiera źródła Recast i Detour, sprawdza sumę SHA-256 i tworzy `build/navmesh.exe`. Test uruchom przez `python -B test_navmesh.py`.
2. **Teren → Przejścia** wyświetla na zielono przechodnie powierzchnie w obszarze 60, 120 lub 200 m. W **Profil NPC** ustaw wzrost, promień, wysokość stopnia i maksymalne nachylenie. Ukrycie budynków w podglądzie zachowuje ich wpływ na przejścia. Wyłącz **Obiekty i pnie drzew**, aby zbadać sam grunt.
3. Wybierz **Trasa** i kliknij na siatce dwa punkty. **▶ NPC** uruchamia symulację. Kolejne kliknięcie wstrzymuje ruch. Suwak zmienia tempo. Jeśli droga jest niedostępna, sprawdź przeszkody, promień NPC i granice obszaru. Szersze obejście może wymagać większego obszaru.
4. **Zabroń** zamyka teren pod pędzlem. **Zezwól** pozwala przekroczyć limit nachylenia z zachowaniem ograniczeń stopnia, wysokości i promienia. **Gumka** przywraca reguły automatyczne. Maluj lewym przyciskiem. Po zmianie gruntu, przeszkód lub masek Studio przelicza siatkę i trasę. Ctrl+Z cofa operację. **Wyczyść trasę** zachowuje maski. **Usuń maski** dotyczy całego projektu.
5. Zapisz projekt i kliknij **Mapa 2D**, aby przenieść siatkę i trasę. Na mapie możesz też włączyć warstwę **NavMesh**, przesunąć mapę i użyć **Przelicz tutaj**. **Pokaż siatkę** centruje ostatni wynik.

![NavMesh w Ardei](docs/navmesh-pl.png)

Studio uwzględnia dostępne siatki modeli jako przeszkody i przybliża pnie. Nie symuluje skryptów, otwierania bram ani chodzenia po mostach z osobnych modeli. **Sieć AI** pokazuje połączenia z wczytanych źródeł.

### Zapis nawigacji Gothic 3 (eksperymentalny)

![Zapis nawigacji w edytorze](docs/native-paths-pl.png)

1. Oprócz Recast przygotuj Node.js 22+, `jjs.exe` z Java 8 i `g3dit.jar` (testowano 1.13.1). Sprawdź ścieżki przez `python app.py cli navigation tools`. W razie potrzeby ustaw `BELIAR_JJS` i `BELIAR_G3DIT` na pełne ścieżki plików przed uruchomieniem Studio.
2. W **Teren → Przejścia** sprawdź trasę po zmianie gruntu lub użyj **Zabroń**. Zaznacz **Zapisz nawigację G3 w paczce**, zapisz projekt i kliknij **Eksportuj**. Domyślnie maski służą tylko do symulacji.
3. W raporcie **Gothic 3 · XNAV** sprawdź liczbę zmienionych ścieżek, blokad i listę plików. Studio porównuje dostępność przed i po zmianach, dopasowuje wysokości punktów i wejść istniejących ścieżek oraz dodaje blokady w istniejących strefach. Odczytuje ponownie `NavigationMap.xnav` i zmienione warstwy świata przed spakowaniem ich do `Projects_compiled`.
4. Przy brakujących modelach sprawdź źródła i kolejność modów. Przy przecięciu ścieżki zmniejsz maskę lub przesuń przeszkodę. Skontroluj piętra i jaskinie, bo porównanie powierzchni używa rzutu z góry. Dodatkowe m² w Recast i **Zezwól** nie tworzą nowych połączeń ani nie usuwają blokad gry. Sprawdź przejście w obu kierunkach z towarzyszem.

**Przesuwanie drzew i innych przeszkód.** Włącz **Obiekty i pnie drzew** oraz **Zapisz nawigację G3 w paczce**. Po przeniesieniu lub skopiowaniu obiektu zapisz projekt. Rozwiń **Przeszkody obiektów · NegCircle** w raporcie eksportu. Sprawdź nazwę, współrzędne i liczbę przypisanych stref lub ścieżek. Przy braku przypisania sprawdź wysokość, skalę i położenie względem stref AI. Porównaj obie trasy na mapie z włączonym omijaniem przeszkód kołowych. W CLI użyj `navigation preview` i sprawdź `circles`.

Studio przekształca istniejące koła o identyfikatorze obiektu. Kopia dostaje własny wpis. Obiekt bez źródłowego NegCircle, np. roślina z pędzla, nie dostanie automatycznie nowego koła. Blokady wielokątne są obliczane osobno. Po wyłączeniu którejkolwiek z obu opcji przesunięcie modelu może pozostawić koło w starym miejscu.

**Nowa ścieżka przy istniejącym obiekcie.** Przy włączonych obu opcjach Studio sprawdza także nieruchome przeszkody w pobliżu nowych stref i ścieżek. W raporcie **Przeszkody obiektów → Nowe przypisanie** odszukaj numer połączenia. **Strefa przy B #1** oznacza strefę docelową pierwszego połączenia, a **Ścieżka #1** oznacza samo przejście. W CLI sprawdź `navigation preview` i pole `circles[].addedAreas` z identyfikatorami dodanych obszarów. Obiekt zachowuje położenie, promienie i wcześniejsze przypisania. Przy wyłączonej opcji **Obiekty i pnie drzew** Studio nie dopisze powiązań istniejących kół z nowymi obszarami.

**Podniesienie lub obniżenie istniejącej ścieżki.** Włącz **Obiekty i pnie drzew** i sprawdź **Przeszkody obiektów**. Jeżeli po zmianie gruntu ścieżka przebiega na innym poziomie niż obiekt, Studio może odłączyć przeszkodę od ścieżki. Sam obiekt zostaje na miejscu. W CLI pola `addedAreas` i `removedAreas` w `circles[]` zawierają dodane i usunięte powiązania. Pole `preservedAreas` wskazuje ścieżki, dla których zapis XNAV odbiegał od obliczeń już przed edycją. Studio zachowuje wtedy ustawienie autora, także brak przypisania. Sprawdź wskazane XYZ i trasę w obu kierunkach. Wyłączenie opcji zachowuje stare powiązania mimo zmiany wysokości.

Jeśli raport wskazuje pełną blokadę strefy, odszukaj podane XYZ w 3D. Przesuń koniec trasy poza obrys lub przestaw obiekt. Przy braku dopasowania obiektu sprawdź, czy aktywna warstwa świata i XNAV pochodzą ze zgodnych wersji moda. Ponów porównanie w obu kierunkach z włączonym omijaniem przeszkód. Wariant bez przeszkód pomaga ustalić przyczynę różnicy.

W CLI `preview` wylicza wynik bez zapisu, a `enable` i `disable` zapisują wybór w projekcie.

```powershell
python app.py cli --profile Test -p ArdeaCLI navigation preview
python app.py cli --profile Test -p ArdeaCLI navigation enable
python app.py cli --profile Test navigation cache
```

### Nowe strefy i połączenia NPC

![Trasa A–B i lista połączeń w Ardei](docs/connections-pl.png)

1. W **Edytor świata → Teren → Przejścia** włącz **Sieć AI**. Wybierz **Trasa** i kliknij A wewnątrz strefy AI, z dala od jej krawędzi. Wybierz B w innej strefie lub na otwartym gruncie poza siecią. Zielona siatka pokazuje symulowaną dostępność. Granice stref gry sprawdzisz też na mapie 2D.
2. Przetestuj ruch przyciskiem **▶ NPC**. Kliknij **+ Dodaj trasę A–B**. Ta operacja włącza zapis nawigacji w paczce. Możesz dodać do 64 połączeń, każde o odległości między punktami 1–100 m. Kolejne połączenie możesz zacząć w B poprzedniego. Zachowaj kolejność odcinków.
3. **Sprawdź** ponownie wyznacza trasę na widocznej siatce. **Usuń** zdejmuje ją z listy. Zapisz projekt. Na mapie 2D włącz **Strefy AI**. Przerywana żółta linia łączy zapisane punkty i nie pokazuje zakrętów.
4. Kliknij **Eksportuj**. Studio ponownie wyznaczy trasę po zmianach terenu i przeszkód. W wolnym miejscu przy B utworzy ośmiokątną strefę o promieniu do 4 m. Wewnątrz istniejącej strefy wykorzysta jej identyfikator. Ścieżkę przytnie do wejść w strefach i zapisze w warstwie `.node` punktu A oraz w `NavigationMap.xnav`. Rozwiń numer połączenia w raporcie, by zobaczyć identyfikatory i punkty zapisanej ścieżki.
5. Jeśli pojawi się błąd **A–B #…**, popraw wskazany odcinek. Wybierz A w warstwie zawierającej wzorzec ścieżki. Przy braku miejsca przesuń B dalej od ścian i granic innych stref. Pomiń połączenia w obrębie jednej strefy i istniejące połączenia bezpośrednie. Sprawdź wielopoziomowe miejsca, blokady gry i działanie rutyn NPC w grze.

**Odchylenie dojścia od Recast** pokazuje w centymetrach, jak bardzo przewidywana droga w obrębie strefy do wejścia z XNAV różni się w poziomie od symulacji na siatce. Przy różnicy powyżej 10 cm Studio ostrzega. To próg diagnostyczny. Sprawdź, czy skrót nie prowadzi przez pień, mur lub uskok. Przesuń wskazany punkt bliżej wejścia, zachowując odstęp od krawędzi, i ponów test. W CLI sprawdź `navigation.connections[].approachOffsetCm`.

**Zapas nowej strefy do krawędzi Recast** pojawia się w szczegółach A–B, gdy Studio tworzy strefę wokół B. Po ponownym odczycie XNAV Studio porównuje cały wielokąt z lokalną siatką na wysokości celu. Para XZ wskazuje punkt strefy i najbliższą krawędź. Symbol ≥ oznacza ograniczenie pomiaru do badanego wycinka. Przy zapasie poniżej 10 cm przesuń B w głąb dostępnego terenu. Gdy strefa wystaje poza siatkę, raport wskazuje jedno miejsce poza nią. Sprawdź też piętro i przeszkody. W CLI zobacz `navigation.connections[].landing`. Wynik dotyczy lokalnej symulacji i nie potwierdza przejścia NPC w grze.

Po aktualizacji kodu przebuduj narzędzie poleceniem `python -B build_navmesh.py`. Studio sprawdza zapas w poziomie przed uproszczeniem konturu Recast (`rawMarginCm`, `rawEdgeXZ`) i na gotowej siatce (`marginCm`, `edgeXZ`). Przy nakładających się piętrach sprawdź wysokość ręcznie. Surowe krawędzie są dobierane w zakresie ±180 cm od celu. Studio może zmniejszyć promień nowej strefy z `initialRadiusCm` do `radiusCm`, aby zachować 10 cm zapasu. Gdy zabraknie miejsca, przesuń B. Ponowny eksport tego samego projektu może dać mniejszą strefę. Wcześniej zainstalowane pliki pozostają bez zmian.

Jeśli bezpośrednia ścieżka istnieje w XNAV lub w pliku `.node`, komunikat zawiera jej GUID. Sprawdź istniejącą trasę przed wyznaczeniem nowej. Przy niespójnych końcach Studio pomija automatyczną zmianę wysokości takiej ścieżki. Porównaj warstwy Projects_compiled i wczytaj zgodne wersje obu plików. Lista identyfikatorów jest dostępna w `navigation.inconsistent`.

**Pierwszy punkt poza Recast** wskazuje współrzędne XYZ w centymetrach. Sprawdź w 3D wskazane dojście A lub B, ścieżkę albo przejście między ścieżkami. Studio sprawdza próbki co najwyżej co 5 cm. Przy przeszkodzie przesuń koniec ścieżki lub wstaw punkt pośredni w wolnym miejscu. Ponów podgląd. Ostrzeżenie może wynikać z zapasu miejsca wokół przeszkody na siatce.

W `connections[].offMeshDetails` przyczyna `outsideXZ` oznacza brak powierzchni Recast w miejscu próbki. Przy `height` powierzchnia istnieje, ale różnica wysokości przekracza limit. Dodatnia ΔY oznacza, że ścieżka przebiega nad najbliższą powierzchnią, a ujemna, że pod nią. Sprawdź piętro, zwłaszcza w jaskiniach i na mostach. Na stoku spróbuj umieścić punkt pośredni przy zmianie nachylenia. Po zmianie sprawdź oba kierunki.

Po aktualizacji kodu przebuduj lokalny moduł poleceniem `python -B build_navmesh.py`. Przy ponownym podglądzie lub eksporcie Studio dobiera wspólny obszar Recast dla połączonych odcinków, jeśli się mieszczą. Przy dużej rozbieżności wysokości koryguje też punkty pośrednie na granicach wielokątów. W starszym projekcie sprawdź przebieg na zboczach przed wdrożeniem. Te obliczenia nie nadpisują zapisanych punktów projektu ani siatki Adanosa.

**Symulacja w pełnej sieci po eksporcie** sprawdza oba kierunki dla kolejnych połączeń ze wspólnym końcem i początkiem. Jeśli Studio wybiera inną drogę, porównaj identyfikatory ścieżek. Wcześniejsza trasa może być krótsza. Sprawdź też odległości końców od sieci.

1. Na mapie 2D włącz **Strefy AI**. Czerwone pola oznaczają blokady wielokątne XNAV. Najedź na statystyki mapy, aby sprawdzić liczbę przypisanych i pominiętych blokad.
2. Zapisz w projekcie zmianę z włączonym XNAV, np. maskę wykluczającą ruch. Ustaw A i B i kliknij **Porównaj z projektem**. Niebieska linia przerywana pokazuje obecną trasę, złota pokazuje trasę po eksporcie, a fioletowe obrysy oznaczają dodane blokady. W edytorze 3D włącz **Sieć AI**, aby zobaczyć obrysy i obie trasy z ostatniego porównania.
3. Jeśli A lub B leży w blokadzie, trasa kończy się na jej granicy. Sprawdź odległość w komunikacie i przenieś wskazany punkt na dostępny grunt. Zamień A i B, by sprawdzić powrót.

4. Zaznacz **Omijaj przeszkody kołowe** pod trasą A–B. Studio powtórzy obliczenia także w trybie porównania. Pomarańczowe obrysy na mapie i w **Sieci AI** w 3D pokazują przeszkody napotkane przy poszukiwaniu przejścia. Sprawdź przesunięcia A i B przed porównaniem długości. Przesunięcie może skrócić trasę.

5. Jeśli pojawi się **Obejście na ścieżce**, sprawdź wskazane XYZ w 3D. Studio znalazło miejsce obok przeszkody w granicach szerokości ścieżki. **Wybrano inne przejście** oznacza, że w wyniku wyszukiwania trasa prowadzi innym połączeniem. Gdy zabraknie obejścia, sprawdź wysokość obiektu, profil NPC i przebieg ścieżki przy podanych współrzędnych. Przesuń przeszkodę albo zmień połączenie i powtórz próbę.
6. W raporcie paczki rozwiń **Symulacja w pełnej sieci po eksporcie**. Porównaj **Tam** i **Powrót** z sekcją **Z przeszkodami kołowymi**. Wyniki obejmują ponownie odczytaną sieć. Obejście jest obliczane w podglądzie i nie zmienia punktów zapisanej ścieżki.
7. W sekcji **Odstęp od przeszkód dla NPC** porównaj wynik po powiększeniu obrysów NegCircle o wartość **Promień (cm)** z profilu. Jeśli droga przechodziła przez planowane ścieżki, a po dodaniu promienia korzysta z innych lub jest niedostępna, Studio rozwinie tę sekcję i pokaże ostrzeżenie. Sprawdź współrzędne przeszkody, odsuń obiekt albo ścieżkę i powtórz próbę. W CLI `routeChecks[].withClearance` zawiera `clearanceCm` oraz `forward.lostPlan` i `reverse.lostPlan`. Flaga oznacza utratę wcześniej drożnej trasy. Gdy już pierwsza próba nie powiodła się, sprawdź też `withCircles`.

8. Dla każdej zachowanej trasy sprawdź także powierzchnię Recast. Studio sprawdza próbki co najwyżej co 5 cm, łącznie z obejściami w strefach. W polu `surface.offMeshCm` znajdziesz pierwszy problematyczny punkt albo `null`, jeśli wszystkie próbki przeszły kontrolę. Przy `surface.skipped` sprawdź krótsze odcinki osobno. Kontrola wymaga jednego obszaru Recast, długości do 1 km i maksymalnie 10 000 punktów trasy.

9. Rozwiń **Lokalna siatka Recast**. Dla drożnej trasy XNAV z odstępem sprawdź **największy zmierzony odstęp od trasy Recast w XZ**. Studio podaje XYZ próbki XNAV i XZ najbliższego miejsca na trasie Recast. Przy obserwacji NPC porównaj te okolice. Odległość mierzymy poziomo od próbek XNAV co najwyżej co 10 cm, poza strefami startu i końca. Wynik zerowy oznacza pokrywanie się próbek w rzucie z góry. Sam wynik nie wskazuje, jaką nawigację wybrała gra.

Jeżeli NPC rusza z innego miejsca niż początek połączenia, użyj `navigation preview --chain 1 --start X Y Z --end X Y Z`. Podaj numer trasy od 1 oraz pozycje w cm oddalone o co najmniej 1 m. W `routeChecks[0].custom` otrzymasz porównanie dla tych pozycji, a obok zachowasz wynik dla punktów projektu. Sprawdź `recast.forward.observation` i `recast.reverse.observation`. Pole pojawia się po udanej kontroli powierzchni oraz porównaniu obu tras. Próba automatycznie uwzględnia NegCircle i promień NPC z projektu. Nie wymaga pamięci podręcznej Adanosa ani uruchamiania gry.

Jeżeli masz aktywne wdrożenie Studio, wybierz ten sam projekt. W wyniku z `installed: true` pole `custom` opisuje stan odczytany z aktywnych warstw gry. Do porównania ze stanem sprzed wdrożenia użyj osobnej instalacji źródłowej. Podgląd wdrożonej trasy wymaga jednego obszaru Recast.

Gdy XNAV przesuwa start lub cel, rozwiń ostrzeżenie o przesunięciu w XZ. W JSON odszukaj `blockedDetails` przy danym kierunku. A oznacza początek sprawdzanego przejścia, B jego koniec, również w próbie powrotnej. Porównaj `xyz` z `projected`. Przy `negZones` przenieś punkt poza wskazany obszar. Przy `negCircles` odsuń punkt od obiektu i sprawdź też wariant z promieniem NPC. Obie przyczyny mogą wystąpić równocześnie.

Gdy raport powierzchni zwraca `heightMismatch`, sprawdź `samples` i pozycję `xyz` największego odchylenia. Siatka w tym miejscu istnieje, ale różnica względem najbliższego piętra (`surfaceYcm`) przekracza tolerancję. Ujemne `deltaYcm` oznacza, że próbka leży poniżej siatki. Przy długim odcinku na zboczu sprawdź, czy linia między punktami przecina stok. Przy kilku piętrach porównaj wysokości początku i celu.

#### Czy NPC ma miejsce na ominięcie obiektu?

Włącz **Obiekty i pnie drzew**. Do polecenia `navigation preview --chain` z obiema pozycjami dodaj `--obstacle-id` oraz UUID obiektu albo jego identyfikator CP z NegCircle. Wybierz identyfikator dodanej kopii, jeśli to ona stoi na drodze. Studio liczy dwie wersje tego samego obszaru Recast. W jednej pomija wyłącznie wskazany obiekt. Zachowuje pozostałe zmiany terenu, maski i obiekty. Próba wymaga jednego obszaru.

W `custom.obstacleTrial.recastBoxResult` sprawdź osobno `forward` i `reverse`.

Przy wyniku `offMesh` sprawdź `custom.recast.forward.obstacle.surface` lub odpowiedni wpis dla `reverse`. Pole `offXZCm` mierzy długość trasy poza siatką, a `maxSampleOffsetXZCm` największą odległość próbki od siatki w poziomie, jeśli można ją wyznaczyć na zgodnej wysokości. Gdy najbliższy punkt na siatce po zapisie w formacie float32 daje te same X i Z co koniec trasy, Studio może dodatkowo pokazać `endpointRounding`. Zero przerw w tej próbie sugeruje wpływ zaokrąglenia. Wynik główny pozostaje bez zmian. Odsuń koniec trasy od krawędzi i ponów kontrolę.

| Wynik | Znaczenie i dalsza kontrola |
|---|---|
| `cleared` | Trasa kontrolna przechodzi przez wnętrze bryły na długości ponad 1 cm, a po dodaniu obiektu odstęp poziomy wynosi co najmniej promień NPC. Porównaj obie trasy z ruchem w grze. |
| `grazing` | Trasa po zmianie ma wymagany odstęp, ale kontrolna zahacza o bryłę na długości do 1 cm. Powtórz próbę z rzeczywistymi końcami przejścia z nagrania. Jeśli wynik się powtarza, przesuń przeszkodę bliżej środka trasy kontrolnej. |
| `noCrossing` | Droga bez obiektu już omijała bryłę lub tylko jej dotykała. Wybierz inne ustawienie do próby. |
| `intersects` lub `belowRadius` | Trasa przecina bryłę albo pozostawia zbyt mało miejsca. Sprawdź skalę, obrót i kolizję modelu. |
| `offMesh` | Któraś trasa nie przeszła ciągłej kontroli powierzchni. Sprawdź `surface.first` albo `surface.skipped`. |
| `noBox` lub `noRoute` | Brak odczytywalnej pojedynczej bryły pudełkowej albo porównywalnego przejścia. Sprawdź model, punkty i komunikaty obu symulacji. |

Przed próbą w grze sprawdź `custom.obstacleTrial.terrainSamples`. Studio porównuje z terenem środek, narożniki i środki krawędzi dolnej i górnej ściany bryły kolizji. Dodatnie `deltaYcm` oznacza odstęp podstawy nad gruntem, ujemne zagłębienie. Duże różnice między narożnikami sugerują, że warto zmienić nachylenie lub położenie obiektu. Wartość `null` oznacza brak gruntu w pionowym zasięgu 3,5 m. Pomiar pomija podłogi modeli i mosty.

Porównaj `topDeltaYcm` z wysokością stopnia NPC. Na zboczu górna ściana może leżeć blisko gruntu, choć cała bryła ma dużą rozpiętość w pionie. Każdy punkt `topXYZ` mierzymy nad jego własnym miejscem na terenie. Wynik `cleared` dotyczy obejścia w symulacji. Wejście na obiekt trzeba sprawdzić w grze.

W CLI `custom.obstacleTrial.stepClearance` podaje zakres zmierzonych wysokości (`minTopCm`, `maxTopCm`) i stopień bieżącego profilu (`climbCm`). Jeśli `atOrBelowClimb` jest większe od zera, sprawdź najniższe punkty. Do testu omijania wybierz wyższą przeszkodę lub zmień jej położenie. `unknown` liczy punkty bez pomiaru gruntu. Przy braku wszystkich pomiarów oba krańce zakresu mają wartość `null`.

Dla kierunku A → B porównaj `custom.obstacleTrial.without.forward.obstacle` z `custom.recast.forward.obstacle`. W obu wynikach `collisionBox.insideCm` mierzy długość odcinka w bryle 3D, a `clearanceXZCm` odległość od jej rzutu na ziemię. `custom.obstacleTrial.xnav.forward` opisuje przejście XNAV z odstępem, jeżeli przeszło kontrolę próbek. Sprawdź też `missingModels`. Te pomiary dotyczą symulacji.

Jeśli podczas tworzenia połączenia pojawi się komunikat o odciętym dojściu, sprawdź numer A–B i wskazaną stronę lub przejście między ścieżkami. Pierwsze XYZ oznacza początek badanego odcinka, drugie jego koniec. `NavZone` wskazuje strefę, a `NegZone` blokadę zawierającą któryś z tych punktów. Gdy blokada rozdziela punkty i oba są poza nią, sprawdź całą strefę.

W strefach obowiązują przypisania blokad XNAV. Między strefami Studio interpoluje promień i wysokość na każdym odcinku ścieżki. Przy znanej bryle ograniczającej obiektu uwzględnia wysokość NPC z profilu. Przy braku danych wysokościowych zachowuje cały obrys. Para kół ma jeden wspólny obrys.

Po włączeniu **Omijaj przeszkody kołowe** porównaj **Odstęp od przeszkód (cm)** ustawiony na 0 i na promień postaci, np. 35. Pomarańczowe obrysy powiększą się o zadany odstęp. Sprawdź, czy w obu kierunkach trasa nadal dociera do celu bez przesunięcia końców. W CLI użyj `--circles --clearance 35`, a w `query route` pól `"circles": true, "clearanceCm": 35`. Zakres wynosi 0–120 cm. Domyślne 0 zachowuje oryginalne obrysy.

Ręcznie ustawiony odstęp działa w podglądzie mapy i CLI. Raport paczki sam porównuje 0 cm z promieniem NPC z projektu. Obie próby zachowują dane XNAV, krawędzie ścieżek i kształt czerwonych blokad. Symulacja pomija ruchome obiekty. Sprawdź wąskie przejścia w grze.

W CLI dodaj `--circles` do `navigation preview --start … --end …`. W `query route` ustaw `"circles": true`. Pole `circleExclusions` zawiera uwzględnione obrysy. W `pathObstacles` sprawdź miejsce przecięcia z osią, identyfikatory obiektów i wynik szukania obejścia w obrębie ścieżki (`detour`). Ostateczny wybór połączeń jest w `pathIds`. W raporcie eksportu oba kierunki z przeszkodami znajdziesz w `routeChecks[].withCircles`. Liczniki `circleSkipped` i `circleTotal` dotyczą całej mapy. Studio pomija wpisy bez znanej strefy ani ścieżki, z niedodatnim promieniem lub nierozpoznaną flagą. Eksport bez zmian kół sprawdza tabelę NegCircle bajt po bajcie. Przy edycji kół sprawdza ich geometrię i przypisania, a także zgodność pozostałych rekordów.

Polecenie `navigation preview` zwraca `connections[].offMeshCm` i `routeChecks`. Z parą parametrów `--start` i `--end` dodaje `comparison.before` oraz `comparison.after` dla dowolnej trasy. Możesz zamienić punkty, aby sprawdzić powrót. Podgląd nie zapisuje projektu ani plików gry.

Przykład z Ardei w centymetrach. `link` sprawdza eksport i zapisuje połączenie w projekcie. `unlink` usuwa pozycję według numeru od 1. Przy innej kolejności modów lub zmianach terenu współrzędne mogą wymagać korekty.

```powershell
python app.py cli --profile Test -p ArdeaCLI navigation link --start 87969 5144 -10158 --end 87671 5110 -10002
python app.py cli --profile Test -p ArdeaCLI navigation link --start 87671 5110 -10002 --end 87375 5093 -9844
python app.py cli --profile Test -p ArdeaCLI navigation preview
python app.py cli --profile Test -p ArdeaCLI navigation preview --start 87969 5144 -10158 --end 87375 5093 -9844
python app.py cli --profile Test -p ArdeaCLI navigation preview --chain 1 --start 87990 5144 -10170 --end 87375 5093 -9844
python app.py cli --profile Test -p ArdeaCLI navigation preview --circles --start 88000 5123 -11081 --end 89395 5123 -11081
# Opcjonalne wycofanie drugiego odcinka
python app.py cli --profile Test -p ArdeaCLI navigation unlink --index 2
```

### Balans i wdrożenie do klasycznego G3

Ustaw balans zgodnie z grą. Przy balansie standardowym Studio czyta serie PAK/Pxx i MOD/Mxx. Przy alternatywnym kolejność to PAK/Pxx, CPT/Cxx, MOD/Mxx, NOD/Nxx. Reguły opisuje dodatek dla modderów do instrukcji CP 1.75 w rozdziale 1.1. Jeżeli starszy projekt sygnalizuje zmianę CPT, porównaj szablony. W menu **Projekt** możesz po weryfikacji utworzyć kopię pod nowym ID z aktualnymi źródłami.

Bezpośrednie wdrożenie tworzy nowe warstwy MOD/Mxx lub NOD/Nxx zależnie od balansu. Dla klasycznego G3 przy zmianach tekstu Studio scala podane wiersze z aktywnym `stringtable.ini` i aktualizuje istniejący `stringtable.bin` w nowej warstwie Projects_compiled. W planie sprawdź nazwę archiwum źródłowego. Przy zmianie dialogów Studio aktualizuje w tej samej warstwie istniejący `compiledinfos_G3_World_01.bin`. Gdy go brakuje, plan wyświetli ostrzeżenie. Wdrożenie do Adanosa i paczki launchera zachowują dialogi w formie tekstowej.

**Dlaczego przy standardowym balansie widzę też NOD?** Gra wczytuje MOD po CPT. Jeśli drugi balans korzysta z osobnych tabel dialogów lub tłumaczeń, Studio przygotuje dla niego dodatkową warstwę NOD/Nxx. Sprawdź sekcję **Osobne tabele dla alternatywnego balansu** w planie wdrożenia (w CLI pole `alternativeTables`). Może ona też obejmować pliki `.info` i `stringtable.ini`. Przykładowo zmiana kolejności dialogu FILLER433 zachowa jego ceny 5000 i 7500 sztuk złota w odpowiednich wariantach czystej gry. Wycofanie obejmie wszystkie dodane warstwy. Zgodność pozostałych zasobów, w tym szablonów i świata, sprawdź osobno. Projekt otwarty z alternatywnym balansem nadal wdrażasz tylko do NOD/Nxx.

Jeśli plan zgłasza dialogi poza aktywną tabelą BIN, wyszukaj przykładowe nazwy w edytorze i porównaj wersje warstw Infos i Projects_compiled. Klasyczna gra może pominąć te rozmowy i zablokować zadanie. Przywróć zgodny zestaw warstw w kopii testowej, ponów plan i sprawdź rozmowę w grze. Studio nie dodaje automatycznie wszystkich różnic z modpacka. W CLI sprawdź `compiledInfos` i `missingInfos`.

### Kontrola terenu przed eksportem

W podsumowaniu paczki lub planie wdrożenia rozwiń **Krawędzie i oświetlenie terenu**. Nowe otwarte krawędzie mogą oznaczać szczelinę. Sprawdź podane współrzędne XYZ w centymetrach i upewnij się, że obie strony styku zostały zmienione razem. Po przebudowie trójkątów ostrzeżenie może też dotyczyć celowo przesuniętej granicy.

Wiersze XLMP porównują pozycję, normalną i dostępny kanał alfa koloru wierzchołka z modelem źródłowym. **Inny indeks** oznacza, że istnieje pasująca próbka w innym miejscu tabeli. **Brak dopasowania** obejmuje m.in. nowe i przesunięte punkty. **Niejednoznaczne** oznacza różne próbki dla wierzchołków zgodnych we wszystkich porównywanych polach. Porównaj oryginalną siatkę, materiały i podział trójkątów. Przy zmianie materiału lub UV bez zmiany geometrii Studio może dodać warstwę `Lightmaps`. Komunikat **Przeniesiono istniejące próbki światła** oznacza, że Studio dopasowało ich kolejność do nowej siatki. W CLI taki wiersz ma status `remapped`. Po zmianie kształtu terenu lub przy niepewnym dopasowaniu oryginalny XLMP pozostaje bez zmian. Studio nie zapisuje symulowanego światła w paczce. Sprawdź cienie w grze, również na sąsiednich obiektach. W CLI szczegóły znajdziesz w `terrain.lighting` i `terrain.examplesCm`.

### Czy pliki oświetlenia pasują do wybranych modów?

1. Wczytaj profil gry i wybierz **Narzędzia → Oświetlenie → Sprawdź zgodność lamp z XLMP**. Test działa też w pustym projekcie. Porównuje zapisane kierunki oświetlenia terenu z lampami aktywnych warstw przed zmianami projektu. Pomija punkty bez światła z domyślną osią. Nie ocenia jasności, kolorów ani cieni.
2. Sprawdź **Pominięte dane**. Brak pliku, kilka XLMP dla jednej komórki lub niezgodna liczba wierzchołków ograniczają zakres kontroli. **Lampy o zerowym zasięgu** pokazują warstwę i położenie. Zasięg 0 może być zamierzony. Pozostałe lampy z tej samej warstwy nadal działają w symulacji.
3. Rozwiń komórkę i wybierz **Pokaż przykład na mapie**. Przy **Tylko w XLMP** sprawdź, czy w profilu są włączone dodatki z lampami. Przy **Tylko w scenie** sprawdź, czy autor dostarczył również aktualne Lightmaps. Przy **Inny kierunek** porównaj położenie lamp, zasięg i wersję siatki.
4. Jeśli kilka warstw dostarcza ten sam XLMP, Studio porównuje aktywną wersję z poprzednią różniącą się zawartością. Wynik **11 → 0 / 11** oznacza, że w 11 punktach o zmienionym kierunku wcześniejsza wersja pasuje do lamp, a bieżąca nie pasuje w żadnym. Zgodne liczby wierzchołków nie gwarantują tej samej kolejności po przebudowie terenu.
5. Rozwiń **Wpływ warstwy na cały sprawdzony teren**. Przykładowo 40 odzyskanych punktów i 90 nowych różnic oznacza, że pominięcie lamp pogorszyłoby zgodność w skali świata. Próby są niezależne. Studio zachowuje identyczne lampy dostarczane przez inne warstwy. Porównaj profile przed zmianą kolejności modów. Także w czystej grze występują różnice.

W CLI użyj `python app.py cli --game "V:\TestyG\Gothic 3" query lighting-profile`. Dla instalacji z modami możesz dodać np. `--sort-deps --mod N_Main --mod O_LivelyTownsMod` przed `query`. Raport zawiera `cells[].previous`, `cells[].lampLayers`, `layerTrials`, `zeroRange` i `skippedCells`. Test nie zmienia profilu ani plików gry.

#### Jak ustalić, która warstwa zmienia cienie

1. Po kontroli lamp rozwiń **Warstwy bez przypisania do sektora**. Studio pokazuje archiwum, w którym odczytało ostatnie znane przypisanie, i archiwum dostarczające obecny SECDAT. Stan sektora pochodzi z bieżącego WRLDATASC. Brak przypisania w odczytanych danych nie oznacza, że gra wyłączyła obiekt.
2. Rozwiń **Porównaj kolory i cienie jednej komórki**. Wybierz np. `g3_myrtana_landscape_cell_101.xcmsh`. Jeśli używasz Lively Towns, wpisz `ltm_objects.node`. Puste pole pozostawia tylko próby dotyczące przypisania do sektorów.
3. Kliknij **Porównaj z XLMP**. Studio liczy każdą próbę od tego samego stanu przed edycją. Dla wskazanej warstwy porównuje skutek pominięcia jej lamp, przeszkód rzucających cień i obu grup naraz. Lampa powtórzona w zachowanej warstwie nadal świeci.
4. Rozwiń wynik. **Pokaż przykład na mapie** prowadzi do poprawionej próbki lub nowego błędu. Za błąd uznajemy różnicę większą niż 1 w dowolnym kanale RGB. Przed zmianą kolejności modów sprawdź kilka komórek. Poprawa jednej może pogorszyć inną.

W PowerShell można porównać kilka komórek w jednym odczycie. Zastąp ścieżkę własnym katalogiem gry z tymi modami.

```powershell
'{"cells":["g3_myrtana_landscape_cell_101.xcmsh","g3_myrtana_landscape_cell_266.xcmsh"],"layer":"ltm_objects.node"}' | python app.py cli --game "V:\RisenDev\Gothic 3" --sort-deps --mod N_Main --mod O_LivelyTownsMod query lighting-profile -
```

Wynik zawiera historię `sectorHistory`, listy pominiętych warstw `omissions` i wyniki `cells[].trials`. Próby są niezależne, mogą dotyczyć tych samych warstw. Porównanie nie zapisuje XLMP i nie zmienia konfiguracji.

### Podgląd oświetlenia po zmianie terenu lub obiektu

W podglądzie cieni na gruncie Studio przepuszcza światło przez materiały AlphaBlend, Brighten i powierzchnie z rozpoznanym wejściem Opacity. Dotyczy to również modeli statycznych, np. pajęczyn w jaskiniach. Materiały nierozpoznane i maskowane nadal zasłaniają światło. W raporcie `query lighting` sprawdź `staticMaterials` dla modeli i `fixtureMaterials` dla wyposażenia. W próbie jednej komórki połączoną listę zawiera `terrainMaterials`. To przybliżenie może lokalnie rozjaśnić grunt za bardzo.

W raporcie otwórz **Modele w tym samym miejscu przed edycją** i wybierz **Pokaż przykład na mapie**. Lista dotyczy całego profilu. Pojawia się, gdy dwa różne modele statyczne rzucające cień mają identyczne XYZ, a tylko jedna z ich warstw ma potwierdzony stan aktywny. Studio uwzględnia oba modele. Jeśli podgląd jest zbyt ciemny, porównaj wpisy warstw w plikach SECDAT i ustawienia sektorów w WRLDATASC z wybranymi modami. Wspólny punkt początkowy modeli nie dowodzi błędu. Pole `shadowOverlaps` w wyniku `query lighting` podaje liczbę takich miejsc dla każdej pary i przykładowe XYZ.

1. Zapisz w projekcie edycję terenu, zmianę modelu CStat lub przesunięcie wyposażenia rzucającego cień statyczny. Wystarczy przesunięcie budynku albo łóżka. Otwórz projekt na źródłach sprzed wdrożenia jego zmian.
2. Wybierz **Narzędzia → Oświetlenie → Porównaj przed i po**. Obliczenia mogą potrwać kilka minut. W CLI użyj `python app.py cli --profile Test -p MojProjekt query lighting`.

   Po przesunięciu, obrocie lub skopiowaniu budynku rozwiń **Światło na modelach CStat**. Wybierz model po nazwie i GUID. **Pokaż zmianę na mapie** wskazuje największą prognozowaną zmianę RGB wierzchołka w nowej pozycji. Jeśli nie ma takiego punktu, **Pokaż model na mapie** wskazuje obiekt. W CLI odpowiednie dane są w `objects[]`.

   - Sprawdź **Zgodność RGB przed edycją** oraz **Zgodność RGB w punktach zmiany**. Przykładowo 1045 / 1192 oznacza, że w 147 ocenianych punktach prognoza różniła się od oryginału już przed przeniesieniem. Sprawdź te powierzchnie w grze. Pary czarnych próbek nie wchodzą do oceny.
   - Sprawdź **Warstwę modelu** i **Stan według konfiguracji**. W modach ten sam obiekt może występować w kilku wariantach miasta. Jeśli w Silden widzisz `CStat_Silden_Orc.node`, edycja dotyczy wariantu orków. Po zmianie kontroli nad miastem sprawdź wariant buntowników. CLI zwraca nazwę w `objects[].layer` oraz stan w `objects[].sectorState` (`active`, `disabled` lub `unknown`). Stan wynika z konfiguracji źródłowej. Zapis gry może wskazywać inny wariant.
   - **Punkty z mapą poza oceną RGB** mają współrzędne dodatkowej mapy światła. W tym miejscu zapisane RGB wierzchołka może być zerowe nawet przy jasnej powierzchni. Ich liczbę sprawdzisz osobno.
   - Rozwiń **Próbki z mapy światła**. Studio sprawdza do 4096 pikseli na obiekt. Do porównania trafiają tylko próbki z danymi wewnątrz jednego trójkąta. **Pokaż próbkę na mapie** wskazuje na przeniesionym modelu największą zmianę znalezioną w tej próbie. W CLI sprawdź `objects[].texels.peak`. Grupy, bloki i współrzędne pikseli XY są liczone od zera.
   - W sekcji **Puste bloki mapy światła** sprawdź, które powierzchnie po przesunięciu mogą pozostać zbyt ciemne. **Pokaż nowe światło na mapie** prowadzi do najjaśniejszego wykrytego punktu. W CLI sprawdź `objects[].emptyTiles` i pole `peak`. Numer trójkąta w grupie jest liczony od zera.
   - Studio bada do 4096 dodatkowych punktów na trójkątach bez zapisanych pikseli. Oznacza blok, gdy wartość przynajmniej jednego kanału RGB osiąga 11 dopiero po zmianie. Próg wynika z porównania plików. Symulacja może przeoczyć światło lub zgłosić fałszywy alarm. Jeśli widzisz ostrzeżenie, sprawdź powierzchnię w grze po zmroku przy włączonych lampach. Studio pozostawia oryginalną mapę światła.
   - **Prognozowane zmiany RGB** porównują dwie symulacje z tolerancją 1 na kanał. **Próbny zapis w pamięci** liczy każdą różnicę między prognozą po edycji a pikselem w pliku. Wyniki mogą się różnić, gdy już przed edycją symulacja nie odtworzyła koloru. Brak próbek lub niewielka zgodność wymagają sprawdzenia powierzchni w grze. Studio nie zapisuje tych zmian w paczce.
   - Kliknij **Przelicz bloki XLMP w pamięci** przy jednym modelu. Pełna próba obejmuje również puste bloki i obramowania. Może potrwać kilka minut. Najpierw porównaj **Plik XLMP** z **Przed zmianą**. Im bardziej różnią się kolory i obrys, tym mniej wiarygodna jest prognoza. Następnie porównaj **Przed zmianą** z **Po zmianie**. Trzy obrazy przedstawiają ten sam blok z największą prognozowaną zmianą kanału RGB. Pusty blok nie ma obrazu.
   - Wybierz **Pokaż punkt na mapie po edycji**. Znacznik wskazuje największą zmianę na powierzchni w tym bloku po przesunięciu modelu. Jeśli największa zmiana obrazu przypada na obramowanie, współrzędne XY próbki mogą się różnić od XY obrazu. Obramowanie nie ma własnej pozycji w świecie. CLI zwraca pozycję i kolory w `blockTrial.peak.sample`.
   - Jeśli tylko obramowanie zmieniło się o więcej niż 1 w dowolnym kanale RGB, Studio ukrywa przycisk mapy. W CLI `sample` ma wtedy wartość `null`.
   - Rozwiń **Skąd różnice maski alfa?**. W `blockTrial.baseline` pola `missingAlpha`, `extraAlpha` i `sharedAlpha` liczą piksele w brakujących, dodatkowych i wspólnych blokach. W pierwszych dwóch przypadkach sprawdź próg jasności i zasłanianie lamp. W ostatnim sprawdź UV i wypełnienie krawędzi.
   - W **Skąd dodatkowe bloki?** sprawdź, czy próg osiągają własne próbki (`extraDirect`), czy dopiero kolor sąsiedniego bloku (`extraSeam`). W drugim przypadku skontroluj szwy UV. `seamHits` liczy bloki zgodne z plikiem, które wypadłyby po wyłączeniu sąsiedztwa. Zgodność dotyczy obecności bloku.
   - W **Gdzie różni się kolor przed edycją** porównaj próbki w zasięgu lamp rzucających cień. Gdy przeważa `shadowBrighter`, sprawdź brakujące przeszkody. Przy `shadowDarker` sprawdź zasłanianie lamp przez przezroczyste materiały. `shadowMixed` oznacza, że w tej samej próbce jeden kanał jest za jasny, a inny za ciemny. Raport pomija odchylenia do 1 na kanał.
   - W **Brakujących blokach według materiału i liczby lamp** (`blockTrial.thresholdGroups`) porównaj bloki odzyskane i nadmiarowe po obniżeniu progu o jeden oraz po wyłączeniu cieni. Liczba lamp to maksimum dla pojedynczej próbki przed zasłonięciem. Przy zerze sprawdź zasięg (`noRange`) i kierunek normalnych. Gdy dominuje `edgeOnly`, próg jasności w pliku osiągają wyłącznie piksele pierwszego wiersza lub pierwszej kolumny. Sprawdź wtedy brzegi UV.
   - Rozwiń **Dlaczego brakuje bloków**, gdy symulacja pominęła bloki z pliku. Studio osobno obniża próg jasności z 11 do 10 i sprawdza widoczność wszystkich lamp bez przeszkód. W obu próbach porównaj liczbę odzyskanych bloków z liczbą nowych nadmiarowych. W CLI `blockTrial.sensitivity` podaje, co zadziałało dla brakujących bloków. Wyniki `thresholdOnly` i `shadowsOnly` dotyczą pojedynczej próby, `both` oznacza powodzenie każdej z osobna, a `neither` brak poprawy w obu. Jeśli wciąż brakuje bloków, sprawdź szwy, normalne i zasięg lamp. Próby nie zmieniają projektu.
   - Jeśli symulacja tworzy dodatkowe bloki, rozwiń **Czy wyższy próg usunie nadmiarowe bloki?** Porównaj dla 12 i 13/255 liczbę usuniętych nadmiarowych bloków (`removedExtra`) z liczbą utraconych bloków obecnych w pliku (`lost`). Oba wyniki w `blockTrial.higherThresholds` odnoszą się do progu 11/255 przed edycją. Gdy straty przeważają, sprawdź najpierw przezroczyste materiały między lampą a obiektem. Próba nie zmienia progu w projekcie.
   - **Próg jasności osiągnięty tylko na brzegu** wskazuje bloki, w których wyłącznie pierwszy wiersz lub pierwsza kolumna ma piksele o wartości co najmniej 11/255 w którymś kanale. W `blockTrial.baseline` sprawdź liczbę takich bloków w pliku (`edgeOnly`), liczbę pominiętych w symulacji (`edgeMissed`) oraz przyjęty próg (`brightnessThreshold`). Zanim przesuniesz lampę, sprawdź szwy. Studio szacuje układ bloków w każdej grupie na powierzchni 1024 × 1024 piksele. Górny i lewy brzeg oraz narożnik mogą pobierać światło z sąsiednich bloków. Rzeczywisty układ może być inny.
   - **Różnice maski alfa** liczą piksele obecne tylko w pliku albo tylko w symulacji sprzed edycji. Mianownik obejmuje wszystkie piksele obecne w co najmniej jednej z tych map. Do porównania RGB wchodzą piksele, dla których co najmniej jeden z dwóch kolorów jest niezerowy. Studio sprawdza zapis w pamięci, odczyt i przywrócenie pierwotnych bajtów. Symulowane bloki nie trafiają do paczki.
   - **Obrys powierzchni bez wpływu jasności** pozwala sprawdzić, czy kształt pochodzi z właściwego modelu. Studio odtwarza obrys z trójkątów i współrzędnych UV dla bloków z danymi w pliku, nawet jeśli symulacja pominęłaby je z powodu słabego światła. W CLI `blockTrial.baseline.chartPixels` liczy piksele obecne w co najmniej jednym obrysie, `chartMissing` tylko w pliku, a `chartExtra` tylko w obrysie z geometrii. Jeśli rozbieżności dotyczą głównie obrysu, sprawdź wersję XCMSH i układ UV. Jeśli obrys pasuje, a maska alfa się różni, zacznij od lamp, przeszkód i progu jasności.
   - Rozwiń **Gdzie różni się kolor przed edycją**. Gdy przeważają brakujące lub dodatkowe bloki, sprawdź, czy podgląd pokazuje wszystkie oświetlone części modelu. Różnice zasięgu maski dotyczą obrysu w blokach obecnych po obu stronach. Jeśli przeważają próbki na powierzchni, porównaj jasność i położenie cienia. Przy różnicach na obrzeżach zwróć uwagę na szwy między powierzchniami. Każdy piksel z błędem RGB trafia do jednej grupy.
   - **Gdzie symulacja daje zbyt ciemny cień** pojawia się, gdy pojedyncza lampa bez przeszkód odtwarza jaśniejszy kolor zapisany w XLMP z tolerancją 1 na kanał. Dla największej różnicy wybierz **Pokaż powierzchnię**, **Pokaż lampę** lub numer promienia. Mapa wskazuje pozycje sprzed edycji. Odległość jest liczona od lampy do pierwszej przeszkody. Sprawdź, czy ten model i materiał występują w używanej wersji świata.
   - Rozwiń **Materiały a cienie** (`blockTrial.shadowMaterials` w CLI). Dla modeli CStat Studio przepuszcza światło przez powierzchnie `AlphaBlend` i `Brighten`. Etykieta `Opacity` oznacza wykryte połączenie wejścia przezroczystości w materiale trybu 0, np. w szkle okna lub krysztale. Podgląd traktuje taką powierzchnię jako całkowicie przezroczystą. Jeśli obiekt jest za jasny, sprawdź stopień przezroczystości w grze. Lista obejmuje cały badany obszar przed i po edycji. Materiał może leżeć poza promieniem lampy. Przy `unknown` Studio zachowuje przeszkodę. Sprawdź wersję pliku XSHMAT lub XCMSH w aktywnych warstwach.
   - Jeśli przeszkoda ma rozpoznaną maskę przezroczystości, porównaj alfę piksela z progiem materiału. Przy alfie poniżej progu Studio sprawdza następne przeszkody na tej samej drodze. Próbne RGB dotyczy jednego punktu. Główna prognoza traktuje materiały z trybem `Masked` jako nieprzezroczyste. W CLI sprawdź `blockTrial.shadowProbe`, listę `hits` i opcjonalne `maskTrial`. Maska materiału przeszkody i maska obecności pikseli XLMP to dwie różne dane.
   - Rozwiń **Różnice także bez cienia** (`blockTrial.shadowResidual`), aby znaleźć największy błąd, który pozostaje po wyłączeniu cienia jednej lampy. Liczba przy nagłówku dotyczy całej grupy, a wskazówki i przyciski dotyczą jednego punktu przed edycją. Studio porównuje kolor z XLMP z pięcioma wariantami od 0 do 4 widocznych promieni. Tolerancja wynosi 1 na kanał RGB.
   - Porównaj `visibility.matchingRays` z zakresem `minRays`–`maxRays`. Zgodność zakresu jeszcze nie potwierdza koloru. Odczytaj `maskTrial.matchingLevels`, aby sprawdzić, które poziomy MIP odtwarzają kolor. Kliknij **Za maską**, aby zobaczyć kolejną przeszkodę, np. ścianę za siecią. Nieczytelne zasoby pozostają przeszkodami w symulacji.
   - Gdy symulacja jest zbyt jasna, rozwiń **Przecięcia pominięte blisko powierzchni**. Studio pokazuje pierwsze przecięcie w ostatnich 25 cm każdego promienia. Odstęp ogranicza samocieniowanie. Sprawdź, czy tuż nad badaną powierzchnią leży drugi model. To pomiar geometrii, który nie zmienia zapisanej mapy światła.
   - **Wierzchołki XCMSH** wskazują trójkąt wybrany przez symulację. Numery liczone są od zera w kolejnych grupach całego modelu. Po imporcie do Blendera mogą być inne. Odległość do krawędzi podano w pikselach mapy światła. Przy odległości do 1/64 piksela sprawdź, czy sąsiednie trójkąty mają różne normalne lub rozdzielone UV. Długość normalnej poniżej 0,5 przed normalizacją może wskazywać na przeciwne kierunki normalnych wierzchołków. Obie wskazówki pomagają znaleźć miejsce do kontroli, same nie dowodzą błędu modelu. W CLI sprawdź pola `triangle` i `modelNormalLength` w raporcie próbki.
   - Rozwiń **Poziomy szczegółowości maski**. MIP 0 oznacza obraz w pełnej rozdzielczości. Studio odczytuje z XIMG do czterech kolejnych, mniejszych obrazów i sprawdza ten sam punkt UV. Wiersz przy promieniu pokazuje alfę pierwszej maski. Wynik RGB uwzględnia kolejne przeszkody. Jeśli brakuje wspólnych poziomów, porównanie kończy się wcześniej. W CLI sprawdź `hits[].mask.mipAlpha` oraz `maskTrial.levels`. Mniejszy błąd dla jednego piksela nie wystarcza do ustalenia ustawień gry.
   - Jeśli brakuje próby maski, sprawdź w materiale XSHMAT połączenie wejścia **Diffuse** z obrazem. Studio rozpoznaje je po identyfikatorze węzła. Nazwa pliku może być dowolna. Próba wymaga statycznej tekstury z powtarzaniem, pierwszego zestawu UV bez przekształcenia i braku osobnego wejścia **Opacity**. Przy nieobsługiwanym połączeniu promień pozostaje zasłonięty. Porównanie nie zapisuje zmian w XLMP.
   - **Błędy próbek powierzchni** pokazują osobno miejsca, do których według geometrii może docierać światło lampy rzucającej cień. Wystarczy jedna taka lampa, nawet gdy ostatecznie światło jest zasłonięte. Mianowniki obejmują porównywane próbki o zgodnej masce. **Kontrola obrzeża** powtarza uśrednianie z kolorami sąsiednich próbek odczytanymi z pliku. Jeśli błąd pozostał, sprawdź kształt i wypełnienie krawędzi. Brak danych oznacza, że w masce pliku zabrakło sąsiedniej próbki. Ta kontrola nie wpływa na obraz po zmianie.
   - Rozwiń **Błędy według liczby lamp**. Studio liczy źródła przed sprawdzeniem przeszkód. W każdej grupie zobaczysz błędy RGB i liczbę porównanych próbek. Próba zmienia jedynie zaokrąglanie przy dodawaniu kolorów. Porównaj liczbę usuniętych i nowych błędów. Gdy oba wyniki są małe, sprawdź kierunek powierzchni, zasięg lamp i obiekty rzucające cień. W CLI `blockTrial.bySource` zawiera liczniki `samples`, `errors`, `fixed` i `regressed`. Pole `blendBits` określa wyjściowy wariant obliczeń (10 lub 8 bitów). Próba nie zmienia zapisanych kolorów.
   - W części **Czy cienie wystarczą do odtworzenia koloru?** sprawdź błędy przy kilku lampach, z których przynajmniej jedna rzuca cień. Studio zmienia liczbę widocznych promieni każdej takiej lampy od 0 do 4. W CLI `blockTrial.multiVisibility` podaje liczbę próbek z jednym dopasowaniem (`unique`), wieloma (`ambiguous`), bez dopasowania (`unmatched`) oraz pominiętych przy zbyt wielu kombinacjach (`skipped`). Nawet jeden pasujący układ nie identyfikuje obiektu rzucającego cień. Przy braku dopasowania sprawdź także barwę i zasięg lamp, kierunek powierzchni oraz położenie próbki.
   - W grupie **Kolory z pliku bez dopasowania** (`multiVisibility.residuals`) sprawdź, czy któryś kanał przekracza maksimum przy pełnym świetle (`above`) albo spada poniżej minimum przy zasłonięciu wszystkich lamp rzucających cień (`below`). Lampy bez cieni nadal świecą. Przy przekroczeniu obu granic w różnych kanałach (`mixed`) sprawdź barwę lamp. Przy `within` wszystkie kanały mieszczą się w granicach, ale żaden układ widocznych promieni nie odtwarza całego RGB. Same granice nie uwzględniają wszystkich możliwych źródeł błędu.
   - W CLI skopiuj `uid` modelu z `objects[]` z pierwszego porównania. W PowerShell zastąp `GUID_MODELU` tą wartością i wykonaj `'{"fullTiles":"GUID_MODELU"}' | python -B app.py cli --profile Test -p MojProjekt query lighting -`. Pole `objects[0].blockTrial` zawiera wyniki dla wybranego modelu. Obrazy w `peak` to pliki PNG zakodowane w Base64. W przypadku braku zmiany większej niż 1 na kanał `peak` ma wartość `null`.
   - Jeśli nie znaleziono pasującego XLMP, sprawdź wariant modelu oraz kolejność warstw Lightmaps. Kopia dostaje nowy GUID. Studio porównuje ją ze wzorcem i pozostawia mapy światła bez zmian. Po wdrożeniu obejrzyj budynek oraz cień na ziemi przy tej samej porze dnia.

3. Dla każdej komórki porównaj liczbę oświetlonych wierzchołków. Po użyciu pędzla sprawdź **Największą zmianę**. Współrzędne XYZ są podane w centymetrach. Dwie wartości RGB oznaczają symulację przed i po edycji. Wiersz XLMP pokazuje pierwotny zapis. Po przebudowie siatki kolejność wierzchołków może się zmienić, więc Studio pomija porównanie punkt po punkcie.
4. Sprawdź **Zgodność z XLMP**. Studio porównuje symulację przed edycją z oryginałem, dopuszczając różnicę 1 na każdym kanale. Pomija punkty czarne w obu wariantach. Drugi wskaźnik obejmuje wszystkie punkty, dla których zmiana przekroczyła 1 na dowolnym kanale. Niska zgodność sugeruje, że przewidywany cień może być błędny. Sprawdź miejsce w grze przed publikacją.

   Rozwiń **Filtr cienia**. Przykładowy wynik **199 → 150** oznacza, że w 199 punktach pierwszy filtr przekroczył tolerancję RGB przed edycją. Drugi filtr odtworzył 49 z nich. Pozostałe 150 wymaga ostrożności. Sprawdź lampy i przeszkody. Studio zachowuje wybrany filtr dla każdego wierzchołka po edycji. Dopasowanie wymaga zgodnych indeksów i oryginalnego XLMP. W CLI `cells[].shadowFilter` zawiera liczbę pierwotnych rozbieżności (`linearErrors`) i odzyskanych dopasowań (`recovered`). Teren zasłania światło z obu stron. Podgląd modeli CStat stosuje osobne ustawienie czterech promieni z obrotami o 22,5° wokół osi X i Y. W modelach statycznych liczy się kierunek ułożenia trójkątów, więc przy cienkich ścianach obejrzyj obie strony w grze.

   **Sumowanie światła** pokazuje, jak Studio zaokrągla jasność po dodaniu każdej lampy. Warianty 10 i 8 bitów opisują obliczenia podglądu. Studio porównuje dokładne trafienia tylko w punktach, gdzie warianty dają różne RGB. Wybiera jeden wariant dla całej komórki na podstawie XLMP sprzed edycji i zachowuje go po zmianie. Przy remisie lub bez danych do porównania stosuje 10 bitów. W CLI `shadowFilter.mode` ma wartość 0 dla 10 bitów, 1 dla 8 bitów. `distinct` podaje liczbę rozróżniających punktów, a `exact` oba wyniki w tej kolejności.

   **Różnica sumowania po edycji** pokazuje, ile zmienionych punktów różni się o więcej niż 1 na kanale przy tych samych promieniach w obu wariantach. Przy wyniku powyżej zera kliknij **Pokaż różnicę na mapie**. W CLI sprawdź `cells[].blendDifference`. Przy odtwarzaniu obcego moda autor mógł użyć innej metody niż ta dopasowana do podstawowej gry.

   Gdy pozostały rozbieżności, rozwiń **Dlaczego kolor różni się od XLMP przed edycją?**. Kliknij **Pokaż największy błąd** w wybranej grupie. Porównaj oryginalny kolor i symulację przy wskazanym punkcie na mapie. W CLI sprawdź `cells[].rgbErrors`.

   | Grupa | Co sprawdzić |
   |---|---|
   | `direction` | Kierunek również się różni. Sprawdź położenie lamp, aktywne sektory i kolejność modów. |
   | `fixed` | W tym punkcie żadna lampa z cieniem nie wnosi światła. Sprawdź kolor, zasięg i normalne gruntu. |
   | `energy` | Żadna kombinacja przesłonięcia lamp w tym modelu nie daje koloru z XLMP. Sprawdź źródła i zgodność wersji warstw. |
   | `visibility` | Inny stopień przesłonięcia może odtworzyć RGB. Sprawdź geometrię, cienkie ściany i CastShadows. To nie wskazuje jeszcze konkretnej przeszkody. |
   | `untested` | Ponad pięć lamp z cieniem. Studio pomija kosztowne sprawdzenie wszystkich kombinacji. |

5. Rozwiń **Zmiana światła poza edytowanymi komórkami**. Wynik 1 / 3 oznacza zmianę w jednej z trzech sprawdzonych komórek bez edycji gruntu. Studio wybiera je według zasięgu źródeł światła przy starej i nowej geometrii. Szczegóły pokazuje dla tych, w których zmiana przekroczyła próg. W CLI sprawdź `neighborsChecked` oraz `cells[].neighbor`.
6. Kliknij **Pokaż na mapie** pod największą zmianą. Zaznaczony punkt zawiera współrzędne i symulowane RGB. Otwórz edytor świata z mapy, żeby obejrzeć geometrię w tym miejscu.
7. Sprawdź **Zgodność kierunków przed edycją**. Studio porównuje obliczony kierunek światła z XLMP niezależnie od RGB. Pomija punkty bez obliczonego kierunku, gdy plik zawiera tam wektor zerowy lub zastępczy (1, 0, 0). Wysoka zgodność kierunków może wystąpić także przy błędnej jasności cienia.
8. Rozwiń **Próbny XLMP w pamięci**. Rozmiar, liczba grup i liczba wierzchołków dotyczą ponownie odczytanego pliku próbnego. Studio symuluje RGB i kierunki światła. Dane próbne pozostają poza eksportem.
9. Po użyciu pędzla wysokości sprawdź **Światło otoczenia**. Pierwszy wynik porównuje symulowaną alfę przed edycją z zapisanym XLMP. Kolejny pokazuje, ile wartości zmieniłoby dodanie przewidywanej różnicy do oryginału. Jeśli błąd jest większy niż przewidywana zmiana, zachowaj ostrożność przy ocenie efektu. W CLI znajdziesz te wyniki w `cells[].trialXLMP.ambient`.

   Obliczenia obejmują tylko teren i wierzchołki o zmienionej pozycji lub normalnej przy zachowanej kolejności indeksów. Model nie odtwarza wartości poniżej 178 na skali 0–255. Po przebudowie trójkątów, na sąsiednim terenie i przy samym przeniesieniu budynku Studio zachowuje alfę z XCMSH. Jeśli alfa w oryginalnym XCMSH różni się od XLMP, Studio pomija tę próbę i wyświetla ostrzeżenie.

10. Porównaj zmianę podstawową z **Drugim wariantem · mieszanym**. Druga próba uwzględnia dodatkowe obliczenie, które pomija przecięcia z terenem do 50 cm od początku promienia. Późniejsze trafienia nadal się liczą. Studio dobiera udział obu obliczeń na podstawie oryginalnej alfy i stosuje 75% otrzymanej zmiany. Duża rozbieżność wskazuje miejsce do sprawdzenia. Mała rozbieżność nie gwarantuje zgodności z grą.

    Jeśli warianty się różnią, kliknij **Pokaż różnicę na mapie**. Znacznik zawiera oryginalną alfę oraz obie prognozy po edycji. Otwórz edytor świata w tym punkcie i obejrzyj nachylenie, styk skał i powierzchnie nad głową. Porównaj wygląd w grze przy tej samej porze dnia. W `query lighting` pole `cells[].trialXLMP.ambient.blended.peak` wskazuje pierwsze miejsce największej rozbieżności w danej komórce. Pole `sensitive` liczy punkty, w których pominięcie bliskich przecięć zmieniło przewidywaną różnicę o więcej niż 1 przed mieszaniem. Obie próby XLMP są odczytywane w pamięci i pomijane przy eksporcie.

W Mora Sul Studio pomija w tej symulacji 91 lamp z oryginalnej warstwy świątyni. Ich udziału nie widać w kierunkach światła terenu. Reguła dotyczy tylko rozpoznanej sumy SHA-256. Po zmianie pliku przez mod Studio ponownie uwzględnia lampy. W CLI sprawdź `excludedFromBake` i `cells[].trialXLMP`.

W **Próbnym XLMP w pamięci** odczytaj wynik **Próba częściowa**. Studio sprawdza, czy przed edycją odtworzyło kolor z tolerancją ±1 i kierunek światła. Przy zgodnym wyniku i zachowanych indeksach wierzchołków podmienia próbnie RGB i kierunek tam, gdzie zmiana przekracza 1 na kanale. Jeśli zmienił się sam kierunek, Studio zachowuje oryginalne RGB i przelicza wektor. Widać to również w zacienionych punktach. Cała alfa pozostaje bez zmian.

W CLI `cells[].trialXLMP.local` podaje liczbę przeliczonych kolorów (`updated`), osobnych korekt kierunku (`directionOnly`) i pominiętych zmian koloru z powodu rozbieżności RGB (`skippedRGB`) lub kierunku (`skippedDirection`). Dobre dopasowanie przed edycją nie gwarantuje prawidłowego cienia po zmianie. Próba nie trafia do paczki.

**Światło bez rozpoznanego źródła.** Jeśli przed edycją XLMP zawiera kierunek światła w miejscu, w którym symulacja nie wykrywa żadnego, podgląd może być zbyt ciemny. Kliknij **Pokaż pierwszy punkt na mapie**. To pozycja na gruncie. Sprawdź, czy włączone sektory i mody dostarczające lampy pasują do wersji Lightmaps. Po zmianie profilu wczytaj źródła ponownie. W CLI pole `cells[].unexplainedLight` zawiera liczbę takich wierzchołków i współrzędne pierwszego z nich w cm. Ostrzeżenie może też wynikać z ograniczeń symulacji.

Model uwzględnia statyczne światła punktowe, teren oraz modele rzucające cień w CStat i osobnych warstwach statycznych modów (.node w wersji 83). Identyczne źródła liczy raz. Pomija SPG, LowPoly, SpeedTree i światło dzienne. Przezroczystość jest przybliżona. Podgląd nie zmienia projektu, plików XLMP ani instalacji gry.

**Cienie wyposażenia na gruncie i modelach CStat.** Studio sprawdza statyczne siatki z `_SHyb.node` oraz wyposażenie z `.lrentdat` z punktem interakcji NPC (`gCNavOffset_PS`). Obiekt musi mieć włączone `CastShadows` i `CastStaticShadows`. Obejmuje to m.in. ławki, łóżka i oprawy lamp. Postacie i przedmioty do podniesienia pozostają poza tym obliczeniem. Widoczność nieba jest liczona osobno.

**Próba z łóżkiem.** W edytorze świata przesuń łóżko pod lampę oświetlającą grunt. Zapisz zmianę w projekcie i wybierz **Narzędzia → Oświetlenie → Porównaj przed i po**. Rozwiń **Zmiana światła poza edytowanymi komórkami**. Studio sprawdza teren w zasięgu lamp przy poprzednim i nowym położeniu łóżka. Wynik 1 / 4 oznacza zmianę o ponad 1 w dowolnym kanale RGB w jednej z czterech sprawdzonych komórek. Przy 0 / 4 sprawdź, czy między lampą a gruntem leży już podłoga. W CLI `fixtureLayers` liczy zmienione warstwy z przesuniętymi przeszkodami, a `neighborsChecked` wymienia sprawdzone komórki. Raport modeli dotyczy tylko zmienionych modeli CStat. Projekt i pliki XLMP pozostają bez zmian podczas porównania.

Jeśli pojawi się sekcja **Materiały wyposażenia a cienie na gruncie** (CLI `fixtureMaterials`), sprawdź w niej, przez które części wyposażenia podgląd przepuszcza światło. Przy obliczaniu cieni na gruncie filtr przezroczystości obejmuje wyposażenie z SHyb i LRENTDAT. Budynki CStat zachowują pełną geometrię.

Gdy grunt lub obiekt wygląda za jasno, rozwiń **Niepełny odczyt warstw** i sprawdź wpisy **Pominięto przeszkodę** (CLI `skippedFixtures`). Lista obejmuje cały świat. Znaczenie ma przeszkoda na drodze od lampy do badanego punktu. Przy braku siatki sprawdź dokładną nazwę w `_compiledMesh` i kolejność modów. Przy błędzie hierarchii porównaj wskazaną warstwę Projects_compiled z jej wersją źródłową. Nie zmieniaj jasności lampy na podstawie samego ostrzeżenia.

### Czy budynek zasłania niebo?

1. Na mapie 2D kliknij ziemię przy budynku i wybierz **Sprawdź światło otoczenia**. Pierwszy pomiar możesz wykonać bez zmian w projekcie. Działa również z dala od lamp.
2. Przesuń budynek w edytorze 3D, zapisz zmiany w projekcie i powtórz pomiar. Studio porówna do 32 próbek oryginalnego gruntu w promieniu 10 m. **Pokaż największą zmianę** przenosi mapę do punktu o największej różnicy między symulacjami przed edycją i po niej. Brak różnicy dotyczy tylko sprawdzonych próbek.
3. Odczytaj zapisaną jasność otoczenia (XLMP α) i porównaj ją z symulacją. Większa wartość oznacza jaśniejszy punkt. Średni błąd dotyczy wszystkich próbek przed edycją. Jeżeli po uwzględnieniu budynków błąd rośnie, prognoza cienia jest mniej wiarygodna. Wartości poniżej 178 są poza zakresem symulacji. Porównaj wygląd w grze o tej samej porze dnia.

Studio sprawdza przesłonięcie przez teren do 200 m i lokalne modele statyczne z warstw .node do 10 m. Pomija edycję gruntu, SpeedTree, przezroczystość i obiekty ruchome. Pomiar nie zmienia XLMP. W PowerShell podaj XYZ w centymetrach. Pomiń `-p MojProjekt`, aby sprawdzić samą instalację.

```powershell
'{"xyz":[90581,4845,-14210]}' | python app.py cli --profile Test -p MojProjekt query sky -
```

Jeśli raport zgłasza niepełny odczyt warstw, otwórz **Narzędzia → Sektory**. Indeks nazwy w SECDAT liczy się od zera. Przy tabeli zawierającej jedną nazwę tylko indeks 0 jest poprawny. Porównaj plik z oryginałem moda. Studio zachowuje poprawne powiązania i pomija błędne odwołania.

### Pamięć nawigacji Adanosa

W **Teren → Przejścia → Adanos · cache** kliknij **Sprawdź cache**. Studio rozpoznaje wspólną pamięć Adanosa 1.3.1 po pliku README silnika. Katalog `%LOCALAPPDATA%\Adanos\NavmeshCache` pozostaje tylko do odczytu również podczas wdrożenia i wycofania zmian. Dla tej pamięci `cache.ready` wymaga jednej pasującej siatki NPC v5, poprawnych plików i zgodności instalacji z `Logs/viewer.log`. Jeśli dopasowania brakuje, wczytaj świat z wybranej instalacji i zamknij grę. Studio porównuje profil NPC, liczbę wielokątów podłoża i liczbę kafli. Przy kilku pasujących plikach wstrzymuje wybór.

Ustaw A i B na ziemi w odległości do 200 m i sprawdź oba kierunki. W CLI współrzędne świata podaj w centymetrach.

**Przesunięcie do siatki** pokazuje, jak daleko Detour przeniósł A i B na dostępną powierzchnię. ΔY to zmiana wysokości w cm. Jeśli odległość przekracza 65 cm, sprawdź piętro i ponownie wskaż oba punkty po edycji terenu. W CLI `forwardOffsetsCm` i `reverseOffsetsCm` zachowują oznaczenia A i B również przy powrocie.

```powershell
python app.py cli --profile Test navigation cache --start 90931 5130 -11765 --end 89898 5130 -12672
```

Detour symuluje trasę na pobliskich kaflach bez połączeń specjalnych. NPC w grze może zachować się inaczej. Po wdrożeniu zmian świata odwiedź obszar, zamknij grę i uruchom `deploy verify`. Pole `verified` dotyczy wdrożonych archiwów. `cache.logUpdated` oznacza późniejszą datę zapisu dziennika. `newFile` porównuje nazwy plików. `changedTiles` zawiera różnice w kaflach sprawdzanych punktów projektu. Wartość `null` oznacza brak porównania, a `[]` brak wykrytych różnic. Nawet przy zmienionych kaflach sprawdź przejście w grze.

**Porównanie po edycji terenu**

Po sprawdzeniu pamięci wybierz dwa dzienniki w kolejności od starszego do nowszego i kliknij **Porównaj powierzchnie NPC**. Potrzebujesz zapisanych zmian terenu w projekcie oraz obu siatek w pamięci. CLI odczytuje współrzędne bez ponownego nakładania zmian, także gdy kopie obiektów projektu są już w grze.

```powershell
python app.py cli --profile Test -p ArdeaCLI navigation compare --before viewer-4.log --after viewer-1.log
python app.py cli --profile Test -p ArdeaCLI navigation compare --before viewer-4.log --after viewer-1.log --start 79500 4707 -10000 --end 84500 4817 -10000
python app.py cli --profile Test navigation cache --log viewer-4.log
python app.py cli --profile Test navigation cache --log "V:\QA\Diego\viewer.log" --cache-dir "V:\QA\User\AppData\Local\Adanos\NavmeshCache"
```

Dla pojedynczego pomiaru z osobnego profilu Windows wskaż pełną ścieżkę do `NavmeshCache` przez `--cache-dir`. Studio sprawdza katalog gry i lokalizację pamięci podane przez silnik w dzienniku. Opcja działa także z `--start` i `--end` lub z `--chain`. W raporcie `session.finished` oznacza prawidłowe zakończenie sesji. Jeśli silnik wypisał liczniki, `session.navigationZones` i `session.dialogue` pokazują liczbę stref, wpisów dialogowych, zadań i tekstów. Same liczby nie potwierdzają przejścia NPC ani wykonania dialogu.

Opcja `navigation compare --before viewer-4.log --after viewer-1.log --daylight` porównuje zapisany przez Adanosa zasięg światła dziennego. Studio łączy bloki `reach-*.bin` według współrzędnych. Raport `daylight` podaje liczbę zmienionych, dodanych i usuniętych bloków oraz przykłady. Liczbę bloków i tryb odczytu widać też w porównaniu w edytorze 3D. Ta analiza nie zmienia oświetlenia XLMP.

Jeśli wcześniejsza sesja używała innej kopii gry, podaj jej katalog w `--before-game`. Bieżący profil lub `--game` dotyczy późniejszej sesji. Studio sprawdza każdą ścieżkę z odpowiednim dziennikiem. Jeśli do liczby bloków z dziennika pasuje kilka plików, użyj `--before-reach` lub `--after-reach` z samą nazwą pliku z właściwego `NavmeshCache`. Wskaż tylko plik, którego pochodzenie znasz z porównania katalogu przed sesją i po niej. Pole `daylight.selectedByName` oznacza ręczny wybór. Sam nagłówek i liczba bloków nie potwierdzają pochodzenia pliku. W razie wątpliwości pomiń `--daylight` i obie opcje wyboru pliku.

Dodaj `--all-tiles` do `navigation compare`, żeby sprawdzić także zmiany poza obszarem projektu. W JSON `wholeMesh.changedSurfaceTiles` zawiera kafle z inną geometrią oraz kafle dodane lub usunięte. `wholeMesh.otherChangedTiles` zawiera zmienione pliki danych kafli o takich samych trójkątach powierzchni. Same różnice binarne nie rozstrzygają, czy zmieniła się trasa.

Dla pomiarów z osobnych katalogów QA dodaj `--before-cache` i `--after-cache` z pełnymi ścieżkami do odpowiednich katalogów `NavmeshCache`. Każda ścieżka musi być zgodna z wpisem w swoim dzienniku. Bez tych opcji Studio korzysta z domyślnej pamięci. Wynik `sameCache` równy `false` oznacza niezależne katalogi, a `null` brak danych o ścieżce. W obu przypadkach można porównać geometrię. Do sprawdzenia automatycznej odbudowy pozostaw poprzednią siatkę w tym samym katalogu i sprawdź, czy kolejna sesja zgłosiła `built`.

Aby porównać trasy, w trybie **Trasa** ustaw A i B, następnie kliknij **Porównaj powierzchnie NPC**. Przerywana różowa linia pokazuje drogę przed zmianą, ciągła niebieska po zmianie. Żółta linia to bieżąca trasa Recast w edytorze. W polu **Linie na scenie** przełącz kierunek lub ukryj porównanie. Symulacja Detour obejmuje pobliskie kafle bez połączeń specjalnych. Sprawdź w grze, czy NPC przechodzi ten sam odcinek.

Wynik `built` wskazuje budowę siatki, a `cache` wczytanie istniejącej. W pierwszym trybie dziennik Adanosa 1.3.1 podaje pojemność siatki, w drugim liczbę zajętych kafli. Przy komunikacie o innym katalogu porównaj wiersz `Package` w obu dziennikach z katalogiem pamięci pokazanym w Studio. Sam wpis `navmesh on another core` nie potwierdza ukończenia budowy.

Wybierz nazwy z własnego katalogu Logs. Przy uruchomieniu Adanosa z `--output` w CLI możesz też wskazać pełne ścieżki do obu dzienników, np. `--before "V:\Test\Przed\viewer.log" --after "V:\Test\Po\viewer.log"`. Obie sesje muszą dotyczyć tej samej kopii i wersji silnika oraz korzystać z pamięci dostępnej dla Studio.

Studio porównuje trójkąty podłoża w kaflach projektu, pomijając kolejność wierzchołków i odsyłacze między kaflami. Mierzy wysokość najbliższego przejścia w zakresie ±5 m w maksymalnie 256 punktach. Przy kilku poziomach może wybrać inne piętro. Porównaj też listę zmian warstw i obserwuj NPC w grze.

**Starsze silniki z lokalną pamięcią**

Przy bezpośrednim wdrożeniu dla Adanosa z lokalnym `cache/navmesh` Studio przenosi ten folder do `BeliarDeploy/active/adanos-before` i przywraca go przy wycofaniu zmian. W tym układzie `ready` sprawdza jedynie nagłówki BIN. Sam eksport i wybór klasycznego G3 pozostawiają pamięć bez zmian.

W **Teren → Przejścia → Adanos · cache** kliknij **Sprawdź cache**. Studio odczytuje folder `Adanos` obok `Data`. Dla osobnej instalacji ustaw przed uruchomieniem programu `$env:BELIAR_ADANOS_DIR = 'V:\RisenDev\Gothic 3\Adanos'`. Sprawdź wyświetloną ścieżkę. Sama kontrola niczego nie przenosi.

Po zainstalowaniu zmian w kopii testowej zamknij Adanosa. **Przygotuj odbudowę** po potwierdzeniu przenosi znany folder `cache/navmesh` do `cache/navmesh.beliar-backup` i zostawia pusty folder. Uruchom grę i odwiedź zmieniony obszar. Zamknij grę, sprawdź ponownie liczbę plików BIN i przejście NPC. To eksperymentalna próba wymuszenia odświeżenia przez silnik. Studio nie zapisuje formatu Recast i nie gwarantuje odbudowy. **Przywróć poprzedni cache** zachowuje bieżącą sesję w osobnym folderze i przywraca poprzedni stan. Przy nieznanym układzie plików Studio przerywa operację.

### Porównanie zapisów gry

1. Wybierz w Studio instalację i balans używane w rozgrywce. Otwórz **Narzędzia → Zapisy gry**. Wpisz nazwę NPC, ID zadania lub obie wartości. Jeśli kilka postaci ma tę samą nazwę, podaj GUID konkretnej postaci ze świata.
2. Wybierz do 12 zapisów z jednej rozgrywki. Dla CP 1.75.20108.14 wskaż pliki danych `.g3savcpxdat`. Panel sortuje je według daty modyfikacji, więc po kopiowaniu sprawdź kolejność. Dla Adanosa wybierz `.json` lub `.json.previous` w wersji 3. Studio porządkuje je według czasu zapisu i wymaga zgodności rozgrywki, warstw i balansu. Limit wynosi 32 MiB na plik i 44 MiB łącznie w panelu.
3. Kliknij **Odczytaj zapisy**. Dla przykładu `Przyklad_Ardea` porównaj `G3S_HamlarApple` przed rozmową z Hamlarem, po przyjęciu zadania i po oddaniu jabłka. Porównaj kod stanu i liczniki z dziennikiem w grze. Kod 0 oznacza odczytaną wartość. Brak rekordu jest opisany osobno.
4. **Pokaż na mapie** wskazuje zapisaną pozycję. Odległość mierzy odcinek między kolejnymi pozycjami. Brak współrzędnych lub oznaczenie śmierci NPC przerywa pomiar. Takie punkty nie potwierdzają trasy ani omijania przeszkód.
   - **Odwołanie nawigacji CP** pokazuje rozpoznany w zapisie identyfikator strefy lub ścieżki, współrzędne nawigacji i odległość od pozycji postaci. Studio porównuje typ i ID z danymi źródłowymi i nowymi połączeniami projektu. Jeśli nie ma dopasowania, sprawdź profil i wersję moda. Wpis może wskazywać inny punkt niż pozycja NPC. Nie wiadomo, kiedy gra go aktualizuje. Odczyt jest eksperymentalny i pomija niejednoznaczne wpisy.
   - Aby sprawdzić nowe połączenie, otwórz zapisany projekt z włączonym eksportem XNAV i połączeniami A–B na źródłach sprzed wdrożenia. Studio przeliczy je w pamięci. Przy pierwszym odczycie może to potrwać. Porównaj obrysy stref źródłowych i nowych stref projektu. Przy dopasowaniu do pasa nowej ścieżki zobaczysz jej numer, odległość od osi i różnicę wysokości w cm. Dodatnia wartość oznacza pozycję nad osią. Rzut XZ może obejmować drogę pod mostem. Dotyczy to obu silników.
   - CLI zwraca te informacje w `observations[].npc`. Pola `zonesXZ`, `projectZonesXZ` i `projectPathsXZ` opisują położenie. Pole `navReference` pochodzi z CP. Jeżeli `navigationError` zawiera błąd, sprawdź podgląd eksportu XNAV. Dane źródłowe i odczyt zapisów pozostają dostępne.
5. Rozwiń **Dziennik zadania**. Dla CP pozycja zawiera klucz rozmówcy i klucz tekstu z zapisu. Obok etykiety **Studio** widzisz tłumaczenie z obecnego projektu. W Adanosie czytasz treść bezpośrednio z zapisu. Pusty dziennik może oznaczać, że rozmowa nie dodaje wpisów.
6. W CP porównaj **Definicję zadania w zapisie** z bieżącym projektem. Sprawdzane są typ, PD, klucz tytułu, odbiorca, wymagane zadania, cele i liczby sztuk. Jeśli np. zapis wymaga dwóch jabłek, a projekt jednego, sprawdź wersję zadania, profil i kolejność warstw. Przed kolejną próbą zachowaj wcześniejsze zapisy.
7. **Flagi dialogów CP** pokazują osobno 0, 1 i brak ID w tabeli. Adanos pokazuje przecięcie list `given_infos` i `logged_infos` z dialogami przypisanymi w Studio do zadania. Porównaj je z dziennikiem i stanem zadania. Pojedyncza flaga nie rozstrzyga, czy cała rozmowa się powiodła.
8. Przy zadaniu sprawdź **PD bohatera** i liczbę przedmiotów wymaganych przez bieżący projekt dla typów 0 i 11. W nawiasie zobaczysz zmianę od poprzedniego zapisu. Dla `G3S_HamlarApple` szukaj zmiany o −1 przy `It_Apple` i +100 PD. Inne czynności między zapisami mogą zmienić te wartości. W CP odczyt PD jest szacowany, a stosy są dopasowywane przez GUID szablonu ze Studio. Adanos udostępnia PD i nazwy przedmiotów bezpośrednio. Brak danych przerywa porównanie.

CLI zachowuje podaną kolejność zapisów CP. Podstaw własne ścieżki do plików. Opcja `-p` wybiera projekt odniesienia. Przy sprawdzaniu już wdrożonej wersji tego samego projektu pomiń tę opcję, aby ponownie nie nakładać zmian. Odczyt nie zmienia zapisów ani nie potwierdza, z której instalacji pochodzą.

```powershell
python -B app.py cli --game "V:\TestyG\Gothic 3" -p Przyklad_Ardea save-check --npc Hamlar --quest G3S_HamlarApple przed.g3savcpxdat przyjete.g3savcpxdat po.g3savcpxdat
python -B app.py cli --game "V:\RisenDev\Gothic 3" --alternative save-check --npc Hamlar --quest Hamlar_gotoReddock przed.json po.json
```

### Próba kontrolna na istniejącej ścieżce

1. Wybierz właściwy katalog gry i profil modów. Otwórz **Narzędzia → Zapisy gry → Próba kontrolna na istniejącej ścieżce**. Projekt z nowymi połączeniami nie jest potrzebny. Studio korzysta z rutyny i sieci XNAV w plikach źródłowych, pomijając niezainstalowane zmiany projektu.
2. Wpisz `Montera_Slave_02`, wybierz **Praca – sen** i kliknij **Sprawdź rutynę** bez pliku. Drugi przykład to `Tukash` i **Odpoczynek – sen**. W badanych instalacjach symulowane trasy miały odpowiednio 10,7 m i 31,7 m w każdym kierunku. Kliknij **A** lub **B**, aby zobaczyć punkt na mapie. Nazwy przycisków pochodzą z obiektów świata, więc punkt snu może mieć nazwę innej czynności.
3. Do próby z nagraniem użyj jednego z rejestratorów opisanych poniżej. W klasyku ustaw `BELIAR_NPC_NAME` na wybraną nazwę. W Adanosie zanotuj ID obserwowanej postaci w tej sesji. Zarejestruj przejście od jednego punktu do drugiego i powrót. Wybierz TSV w tej samej sekcji i ponownie kliknij **Sprawdź rutynę**. W Adanosie przy wielu postaciach podaj ID i niezależnie sprawdź tożsamość NPC.
4. Porównaj liczbę przejść z trafieniami we wszystkie punkty po kolei. **CP + ID** wymaga jednoczesnej zgodności pozycji i identyfikatora w każdym punkcie. Nawet przy niepełnym przejściu sprawdź, ile próbek z ID oczekiwanej ścieżki leży w jej pasie XZ i w granicach ±65 cm od wysokości osi. Dodatnia różnica oznacza pozycję powyżej osi. Duże odchylenia mogą wynikać z innego piętra, przesunięcia początku modelu lub nieaktualnego ID. Sprawdź również warstwy świata.

W nagraniu Adanosa z wieloma postaciami możesz zostawić ID puste. Studio pokaże maksymalnie osiem numerów z najmniejszą odległością od obu końców. Najpierw porównuje większą z dwóch odległości. Pomiary A i B mogą pochodzić z różnych chwil. Kliknij ID i ponownie wybierz **Sprawdź rutynę**. W CLI odczytaj `observation.candidates` i powtórz polecenie z `--actor`.

Jeśli gra zmieniła rutynę, cel NPC może być inny. Gdy punktu brakuje, końce są zablokowane albo powrót odbywa się innymi ścieżkami, wybierz inny odcinek. Do późniejszej próby z nowymi połączeniami służy osobne polecenie `npc-trace --chain`.

```powershell
python -B app.py cli npc-control Montera_Slave_02
python -B app.py cli npc-control Montera_Slave_02 --trace kontrola-cp.tsv
python -B app.py cli npc-control Tukash --leg rest-sleep --trace kontrola-adanos.tsv --actor 7
```

### Obserwacja trasy NPC w klasycznym G3 z CP 1.75.20108.14

Eksperymentalny moduł QA przeszedł testy kompilacji i zapisu sztucznych próbek. Pierwsze uruchomienie w silniku pozostaje do sprawdzenia. Użyj osobnej kopii testowej i profilu Windows z osobnymi zapisami i ustawieniami. Samo skopiowanie katalogu gry nie gwarantuje oddzielnego profilu. Do sprawdzenia istniejących zapisów wystarczy opisane wyżej porównanie.

1. Potrzebujesz CMake, Visual Studio 2022 z C++ Win32 oraz lokalnego `gothic3sdk` obok katalogu Studio. Przy innym położeniu dodaj `-DG3SDK_DIR=ścieżka` do pierwszego polecenia. W PowerShell w katalogu Studio wykonaj kolejno

   ```powershell
   cmake -S qa/ClassicNpcTrace -B qa/ClassicNpcTrace/build -G "Visual Studio 17 2022" -A Win32
   cmake --build qa/ClassicNpcTrace/build --config Release
   ctest --test-dir qa/ClassicNpcTrace/build -C Release --output-on-failure
   ```

2. Wyłącznie w kopii QA umieść `qa\ClassicNpcTrace\build\Release\Script_BeliarNpcTrace.dll` w `scripts`, obok `Script_Game.dll`. Pozostaw oryginalne pliki. W osobnym oknie PowerShell ustaw `$env:BELIAR_NPC_NAME = 'Hamlar'` oraz `$env:BELIAR_NPC_TRACE = 'V:\RisenDev\BeliarQA\cp-01.tsv'`. Podaj unikalną nazwę techniczną obserwowanego NPC i pełną ścieżkę do nowego TSV w istniejącym katalogu. Hamlar jest przykładem wyboru postaci. Moduł nie wyznacza jej trasy.

   Aby nagrać kilka postaci w tej samej sesji, dodaj kolejne pary zmiennych z końcówkami `_2`, `_3` i `_4`. Przykład dla drugiej postaci w Ardei

   ```powershell
   $env:BELIAR_NPC_NAME_2 = 'Gorn'
   $env:BELIAR_NPC_TRACE_2 = 'V:\RisenDev\BeliarQA\cp-01-gorn.tsv'
   ```

   Każda postać wymaga oddzielnego nowego pliku. Zajęta nazwa wyłącza zapis tylko dla tej pary. W każdym TSV numer sesyjny wynosi 1, a tożsamość rozróżnia pole `actor_id`. Otwieraj pliki osobno. Można równocześnie ustawić `BELIAR_ARDEA_TRACE` dla zadania, podając inną ścieżkę. Hamlar i Gorn nie mają w startowych rutynach przejścia przez obie testowe ścieżki. Samo ich nagranie nie potwierdzi działania nowych połączeń.

3. Uruchom kopię QA z tego okna. Obserwuj tę samą postać w aktywnym obszarze świata, bez przeładowywania. Zamknij grę po próbie. Domyślnie rejestrator zbiera do 10 próbek na sekundę przez maksymalnie 10 minut. Brak pliku może oznaczać niezgodną wersję lub zajętą nazwę pliku. Przy samym nagłówku sprawdź nazwę i dostępność żywego NPC. Zapis dotyczy pozycji obiektu NPC. Numer sesyjny to 1.
4. Wybierz TSV w **Narzędzia → Zapisy gry → Ślad NPC z rejestratora QA** lub użyj CLI z przykładu poniżej. W projekcie XNAV porównaj trafienia geometryczne z `cpCheckpoints`. Każde z nich wymaga pozycji i oczekiwanego ID ścieżki lub strefy w tej samej próbce. Przy rozbieżności sprawdź warstwę świata, numer trasy i przerwy w rejestracji. Przy podanym obrysie przeszkody `obstacle.initialId` to ostatnie ID zapamiętane w chwili wyjścia, a `changes` opisuje jego zmiany. ID może pochodzić z wcześniejszego ruchu. Sama zgodność nie dowodzi decyzji AI.

#### Jak rozpoznać zmianę rutyny w CP

Rozwiń **Rutyny i cele NPC w CP**. Rejestrator w wersji 2 zapisuje nazwę rutyny, punkt pracy, aktualny cel i flagę dotarcia. W CLI czasy i wartości są w `cpRoutines`, a dla nagrania kontrolnego w `comparison.beforeCpRoutines`. Kolejne identyczne odczyty są łączone. Po brakującej klatce lub przerwie ponad 350 ms zaczyna się nowy wpis. Studio nadal czyta pliki CP w wersji 1 i nagrania Adanosa, które nie zawierają tych pól.

1. Dla projektu z dwoma posterunkami sprawdź, czy po rozmowach pojawiają się kolejno `BeliarA`, `BeliarB`, `BeliarA`. Gdy zostaje `Start`, sprawdź polecenie `SetRoutine`, właściciela dialogu i aktywną warstwę świata.
2. W trybie trasy XNAV Studio porównuje punkty z rutynami zmienionymi w projekcie dla tego samego ID postaci. Pole `project.workMatches` dotyczy punktu pracy. Pole `project.destinationMatches` wskazuje, czy cel jest jednym z punktów pracy, odpoczynku lub snu wybranej rutyny. Inny cel może być przejściowy. Przy braku ID porównanie pozostaje nierozstrzygnięte. Jeśli nazwa rutyny przekracza 127 bajtów, rejestrator pomija nazwę.
3. Flaga dotarcia dotyczy aktualnego celu silnika. Sprawdź również położenie, ciągłość ruchu i identyfikatory XNAV. Widok pokazuje pierwszych 100 wpisów, a CLI zwraca cały przebieg.

### Próba zadania Hamlara w Ardei w klasycznym G3

Opcjonalny tryb skryptu QA dla CP 1.75.20108.14 dotyczy zadania `G3S_HamlarApple` z projektu `Przyklad_Ardea`. Sprawdzono kompilację i odczyt sztucznych danych. Działanie w grze wymaga potwierdzenia. W Adanosie użyj porównania zapisów gry.

1. Użyj odizolowanego profilu Windows i kopii testowej z tym modem oraz skryptem z poprzedniej sekcji. Kopia samego folderu gry może korzystać ze zwykłych zapisów użytkownika. Nie uruchamiaj próby na ważnym zapisie.
2. W PowerShell ustaw `$env:BELIAR_ARDEA_TRACE = 'V:\RisenDev\BeliarQA\hamlar-01.tsv'`. Podaj pełną ścieżkę do nowego pliku w istniejącym folderze. Uruchom kopię QA z tego okna. Pomiar zadania działa niezależnie od śladu NPC. Można włączyć oba naraz z różnymi nazwami plików. Skrypt nie nadpisuje istniejących plików.
3. W ciągu jednej sesji podejdź do Hamlara bez jabłek. Sprawdź treść, przyjmij zadanie i zobacz, czy pojawia się możliwość oddania bez jabłka. Zdobądź dwa jabłka, wybierz oddanie i zakończ rozmowę. Sprawdź ponownie menu Hamlara z pozostałym jabłkiem i zamknij rozmowę. Unikaj innych nagród podczas pomiaru. Skrypt obserwuje stan gry do 10 minut, z odstępem co najmniej 100 ms. Nie przeładowuj zapisu w trakcie.
4. Po zamknięciu gry wybierz **Narzędzia → Zapisy gry → Próba zadania Hamlara w Ardei** i załaduj TSV. Możesz też wywołać `python -B app.py cli ardea-trace "V:\RisenDev\BeliarQA\hamlar-01.tsv"` bez wczytywania projektu.
5. Poszukaj przejścia od stanu otwartego przez aktywny do sukcesu, ubytku jednego jabłka i przyrostu 100 PD. Po ponownej rozmowie oba liczniki powinny pozostać bez zmian. Jeśli danych brakuje, sprawdź wersję CP, aktywne warstwy i numer próby. Przerwa ponad 350 ms lub pominięta klatka pomiaru wewnątrz badanego odcinka wyklucza obliczenie różnicy.

Wystąpienie na liście pochodzi z menedżera dialogów. Sprawdź w grze, czy opcja jest widoczna, działa i wyświetla właściwy tekst. Pojedyncza próbka może pominąć krótką kwestię. Zmiana liczników obejmuje wszystkie zdarzenia w danym przedziale.

### Sprawdzenie rozmowy z nagrania Adanosa

Po zakończeniu sesji z opcją `--trace` wskaż plik `dialogue-frames.tsv` i projekt użyty do przygotowania moda. Poniższe polecenie działa bez otwierania gry i bez wczytywania archiwów.

```powershell
python -B app.py cli --projects-dir qa/ArdeaWalk -p BeliarWalkClassic dialogue-trace "V:\QA\Diego\dialogue-frames.tsv" --language Polish
```

Wynik obejmuje wpisy zmienione w zapisanym projekcie. `choices` łączy identyfikator opcji z właścicielem rozmowy. `lines` pokazuje osobno zarejestrowane kwestie, mówców i numery klatek. `matchesTranslation` wymaga dokładnej zgodności z niepustym tłumaczeniem. Bez `--language` Studio korzysta z języka projektu. Brak wpisu oznacza brak dopasowania w tym nagraniu. Wyświetlenie kwestii nie potwierdza późniejszego wykonania poleceń skryptu, np. zmiany rutyny NPC.

### Obserwacja trasy NPC w Adanosie 1.3.1

Opcjonalny rejestrator QA wymaga Adanos-Core 0.1.23 z odpowiadającym mu SDK i wersji gry `1e5bb572`. Używaj osobnej kopii testowej. Moduł zajmuje miejsce VobLocatora. Nie zastępuj wtyczki w używanej instalacji.

1. Zbuduj rejestrator w PowerShell poleceniem `& .\qa\AdanosNpcTrace\build.ps1`. Potrzebny jest Visual Studio C++ x64. Jeśli SDK znajduje się poza `..\Adanos-Core\sdk`, podaj jego katalog przez `-Sdk`. Skrypt wykonuje test na sztucznych pozycjach. Nie instaluje plików.
2. W przygotowanej kopii QA z działającym Core i wolnym miejscem na wtyczkę umieść `qa\AdanosNpcTrace\build\VobLocator.dll` w folderze `AdanosPlugins`. W osobnym PowerShell ustaw `$env:BELIAR_NPC_TRACE = 'V:\RisenDev\BeliarQA\przejscie-01.tsv'` i z tego okna uruchom kopię QA. Użyj pełnej ścieżki do nowego pliku w istniejącym folderze. Istniejący plik pozostanie bez zmian.
3. Włącz odczyt NPC w ustawieniach Locatora. Klawisz Y przełącza jego aktywność. Rejestrator używa tego miejsca do pomiaru, nie rysuje ikon. Trzymaj tę samą żywą postać w zasięgu kamery podczas przejścia w obie strony. Nie wczytuj innego zapisu w trakcie. Po próbie zamknij grę. Domyślnie rejestrator pobiera dostępne pozycje stóp najwyżej 10 razy na sekundę przez maksymalnie 10 minut. ID obowiązuje w danej sesji i nie jest GUID postaci.
4. W Studio otwórz projekt z połączeniami XNAV na źródłach sprzed wdrożenia. W **Narzędzia → Zapisy gry → Ślad NPC z rejestratora QA** wybierz TSV i numer trasy z `routeChecks`, licząc od 1. Opcjonalnie wpisz ID postaci oraz X Y Z i promień przeszkody w cm. Kliknij **Sprawdź ślad**. Przyciski z czasem pokazują próbki na mapie.

### Jak sprawdzić, czy NPC skorzystał z nowego przejścia

1. W podglądzie eksportu XNAV rozwiń **Symulacja w pełnej sieci po eksporcie**. W sekcji **Kontrola przed zmianą** Studio próbuje przejść po starej sieci z przeszkodami kołowymi. Na tej trasie sprawdza po kolei nowe ścieżki i strefy pośrednie. Próbki dzieli najwyżej 10 cm. Kontrola pomija trasy ponad 1 km i niedopasowane lub zablokowane końce. Wynik 3/3 oznacza, że stara trasa już przechodzi przez te trzy punkty. Wybierz inny odcinek lub sprawdź w CP identyfikatory nawigacji. W CLI dane znajdują się w `routeChecks[].sourceControl`.

   W sekcji **Lokalna siatka Recast** porównaj marsz tam i z powrotem bez wymuszania przystanków. Studio numeruje pominięte punkty od strony startu. Jeśli przejście po prostej jest możliwe, NPC może wybrać skrót. Wynik 3/3 mówi, że wyliczona trasa przecina wszystkie punkty w kolejności. Potwierdzenie użycia XNAV w grze wymaga osobnej obserwacji. CLI zwraca wynik w `routeChecks[].recast`. Jeśli trasa obejmuje kilka siatek, sprawdź odcinki osobno.

2. Przykład w pobliżu Ardei przy promieniu NPC 35 cm i wysokości 180 cm. Dodaj kolejno połączenia A–B i B–C. Użyj współrzędnych XYZ w cm. W próbie na plikach XNAV droga skróciła się z 23,302 m do 10,438 m w obie strony. Adanos może wybrać inną trasę.

   | Punkt | X | Y | Z |
   |---|---:|---:|---:|
   | A | 83250 | 4080 | −5943 |
   | B | 82755 | 4188 | −5650 |
   | C | 82731 | 4099 | −5173 |

3. Nagraj ruch tego samego NPC z A do C i z powrotem przed wdrożeniem, a potem powtórz próbę z modem. Użyj osobnych nazw TSV. Domyślny minimalny odstęp między próbkami wynosi 100 ms. Krótkie przejście może wypaść między próbkami. Ustaw `$env:BELIAR_NPC_FAST='1'` w PowerShell przed uruchomieniem kopii QA, aby skrócić odstęp do minimum 20 ms w CP lub 65 ms w Adanosie. W Adanosie zostaw okno gry na pierwszym planie, włącz znaczniki NPC i zamknij mapę oraz panele nakładki. Rzeczywista częstotliwość zależy od liczby klatek i dostępności pozycji. Adanos może wcześniej osiągnąć limit ok. 32 MiB.
4. W **Ślad NPC z rejestratora QA** jako badane nagranie wybierz plik po zmianie. Rozwiń **Porównaj z nagraniem sprzed wdrożenia** i dodaj wcześniejszy TSV. Wybierz projekt na danych sprzed wdrożenia. Podaj numer trasy i dla nagrań z wieloma postaciami wskaż osobno ID w każdej sesji. Panel przyjmuje do 34 MiB na plik i 44 MiB łącznie. CLI przyjmuje dwa pliki po 34 MiB.
5. Kliknij **Sprawdź ślad**. Sekcja **Przed i po** podaje osobno dla obu kierunków liczbę pełnych przejść, trafień we wszystkie punkty, zgodnych identyfikatorów w CP oraz obejść, jeśli podano koło. A i B w raporcie oznaczają końce całej trasy, czyli w przykładzie A i C. Brak pełnego przejścia może wynikać z przerwy w rejestracji. Identyczne numery w Adanosie nie gwarantują tej samej postaci. Sprawdź również aktywne warstwy obu prób.

### Czy Adanos ma już inną drogę?

Przed nagrywaniem sprawdź numer **Trasa** w podglądzie eksportu XNAV. Przykładowo **Trasa #2 · Połączenia #3–4** oznacza, że w polu numeru trasy wpisujesz `2`. W **Narzędzia → Zapisy gry → Ślad NPC z rejestratora QA** kliknij **Sprawdź trasę w pamięci Adanosa**. Wystarczy projekt na danych sprzed wdrożenia i ostatni dziennik `viewer.log` z pasującą siatką NPC. W CLI możesz wskazać starszą sesję tej samej instalacji.

```powershell
python -B app.py cli --profile Test -p MojProjekt navigation cache --chain 2 --log viewer-4.log
```

- Studio sprawdza przejście tam i z powrotem. **3 / 3** oznacza, że trasa z pamięci przecina wszystkie punkty w kolejności. Jeśli pochodzi sprzed wdrożenia, wybierz inne miejsce próby. **0 / 3** oznacza, że nie dopasowano pierwszego wymaganego punktu. Trasa może przecinać kolejne.
- Otwórz **Planowana trasa XNAV na siatce Adanosa**. Studio sprawdza dodatkowo przebieg wybranych ścieżek z odstępem od obrysów przeszkód 0 i 35 cm w obu kierunkach. Jeśli zobaczysz współrzędne XYZ, sprawdź w tym miejscu krawędź siatki, piętro i obrys przeszkody. Jeśli tylko próba z większym odstępem zakończyła się powodzeniem, odsuń ścieżkę od obiektu i powtórz kontrolę. Sprawdź każdy wybrany odstęp osobno, bo po zmianie trasy przy przeszkodzie NPC może znów wyjść poza siatkę. W CLI wyniki są w `plannedSegments[]`. Przy `otherPath` XNAV wybrał inną trasę i Studio pomija tę próbę. Test nie modyfikuje połączeń ani siatki.
- Wiersz **Pominięte punkty od strony startu** (`missedCheckpoints`) podaje numery obszarów, przez które nie przeszła żadna próbka trasy. W każdym kierunku numeracja zaczyna się od 1. Przy wyniku **0 / 3** i liście `[1]` trasa omija pierwszy obszar, ale przecina drugi i trzeci.
- **Zapas strefy do krawędzi siatki z sesji** w `navigation cache --chain` (lista `landings`) porównuje nowe strefy XNAV z geometrią pamięci Adanosa. Numer A–B odpowiada połączeniu w raporcie eksportu. Jeśli zapas jest mniejszy niż w Recast, sprawdź wersję świata, położenie przeszkód i poziom terenu. Brak kafli oznacza brak pomiaru. Pełne pokrycie strefy nie gwarantuje, że NPC ją wybierze.
- W CLI `navigation cache --chain` oraz `npc-trace --chain` działają także po instalacji projektu przez Studio. Wskaż kopię z aktywnym wdrożeniem w `--game` i ten sam zapisany projekt w `-p`. Studio sprawdza warstwy, zgodność projektu i pliki źródłowe. Następnie odczytuje plan z manifestu i punkty kontrolne z zainstalowanej sieci. Dziennik może pochodzić ze starszej sesji tej kopii. Sprawdź `session.layers`, zanim przypiszesz wynik zmianom projektu.
- Komunikat o krótszej drodze pojawia się, gdy Detour pomija część przejścia, a różnica długości względem planowanej trasy XNAV z przeszkodami przekracza sumę przesunięć końców. To symulacja. Sprawdź nagranie NPC, zanim uznasz ścieżkę za zablokowaną.
- Przy przesunięciu końca o ponad 65 cm albo drodze dłuższej niż 1 km ocena punktów jest pomijana. Sprawdź, czy dziennik i projekt dotyczą tego samego poziomu terenu. Przy błędzie **Recast XYZ** w eksporcie sprawdź wskazany punkt A lub B w widoku 3D. Dodatnie ΔY oznacza, że siatka leży wyżej. Wybierz właściwe piętro i zaznacz punkt ponownie.

### Adanos 1.3.1 w trybie przechwytywania

W odizolowanej kopii QA można rejestrować ruch w okolicy Ardei również bez HUD. W PowerShell z narzędziami C++ x64 uruchom `& .\qa\AdanosNpcTrace\build.ps1 -Capture`. Potrzebne są źródła Adanos-Core 0.1.24 z SDK i `AddonHost.h`. W sprawdzonej konfiguracji obok testowego `adanos.exe` (1e5bb572) znajduje się pełna wersja ReShade 6.9.1 x64 i plik `qa\AdanosNpcTrace\build\BeliarNpcCapture.addon64` skopiowany z wyniku kompilacji. Użyj jednego rejestratora na sesję.

1. Dla każdej próby przygotuj osobny katalog. Wskaż pełną ścieżkę nowego pliku `npc.tsv` w `BELIAR_NPC_TRACE`. Opcjonalnie ustaw `$env:BELIAR_NPC_FAST='1'`, aby skrócić minimalny odstęp ze 100 do 20 ms.
2. Do parametrów próby w Adanosie dodaj `--capture --trace --output "V:\QA\po\Session"`, jeśli plik ma trafić do `V:\QA\po\npc.tsv`. Podkatalog `Session` utworzy silnik. Nie wczytuj innego zapisu w tej sesji. Rejestrator czeka na zmianę pozycji w okolicy Ardei (zasięg 110 m). Kolumna `ms` mierzy czas rejestratora od pierwszej próbki. Czas symulacji sprawdź w dzienniku silnika.
3. Przykład porównania dwóch sesji marszu na posterunek

   ```powershell
   python -B app.py cli npc-trace V:\QA\po\npc.tsv --before V:\QA\przed\npc.tsv --actor-name Diego --start 88540 5158 -10058 --end 87335 5062 -10186
   ```

Opcja `--actor-name` szuka identyfikatora osobno w każdym `sim-ticks.tsv`, obok nagrania lub w podkatalogu `Session`. Dziennik wymienia tylko wybrane postacie w poszczególnych krokach symulacji. Gdy imienia brakuje lub wynik jest niejednoznaczny, sprawdź identyfikatory przed użyciem `--actor` i `--before-actor`. Zachowaj oryginalne pary plików. Przy `--chain` pole `missedCheckpoints` pokazuje numery punktów bez próbki, licząc od początku danego przejścia. Brak próbki w krótkim przejściu może wynikać z odstępu między odczytami.

### Analiza nagrań z obu wersji w CLI

Przykłady dla pierwszej trasy projektu oraz dla grupy worków w Ardei. W drugim poleceniu zastąp 7 numerem obserwowanej postaci. W CP użyj 1.

```powershell
python -B app.py cli -p MojProjekt npc-trace przejscie-01.tsv --chain 1
python -B app.py cli -p MojProjekt npc-trace po.tsv --chain 1 --actor 7 --before przed.tsv --before-actor 9
python -B app.py cli npc-trace przejscie-01.tsv --actor 7 --start 90065 5159 -11797 --end 89645 5159 -11377 --obstacle 89855.33 5159.46 -11587.39 131
```

Wyniki `passes` obejmują odcinek od ostatniej próbki w pobliżu jednego końca do pierwszej przy drugim. Promień to 20% odległości, maksymalnie 70 cm. Brak klatki, odstęp ponad 350 ms, skok ponad metr lub tempo powyżej 10 m/s przerywa pomiar. Sprawdź, czy w obu kierunkach widzisz to samo ID. `nearest` może wskazywać różne osoby. `allCheckpoints` wymaga osobnych próbek w kolejnych pasach ścieżek i strefach pośrednich z tolerancją wysokości 65 cm. `obstacle.around` wymaga, aby prosta między końcami weszła w koło na ponad 1 cm, ślad zachował ponad 1 cm odstępu w XZ, a próbki leżały w granicach ±65 cm od podanego Y. Sprawdzana jest linia między pozycjami stóp, bez promienia postaci. Położenia nie potwierdzają załadowanej wersji moda ani przyczyny wyboru drogi przez AI.

**Tam i z powrotem bez przerwy** (`roundTrips`) łączy dwa kolejne przejścia tej samej postaci w jedną parę A → B → A lub B → A → B. Postój jest dozwolony, jeśli nagranie pozostaje ciągłe. Pole `breakReasons` rozróżnia brak klatki, przerwę czasową i skok pozycji. Dwa odczyty tej samej pozycji na granicy nie zaliczają dwóch kolejnych punktów. W parze `allCheckpoints` wymaga trafienia we wszystkie punkty w obu kierunkach. W CP sprawdź też `allCpReferences`, które wymaga zgodności pozycji i ID w obu przejściach.

### Próba marszu Diega w Ardei

W wymuszonej rozmowie po wyzwoleniu Ardei w Adanosie zaobserwowano start (88540, 5158, −10058) cm. Poniższy przykład używa punktu rutyny. Sprawdź początek własnego nagrania. Dla tej konkretnej próby `python -B test_compatibility.py --ardea classic --observed-crate V:\QA\przed\npc.tsv` sprawdza w pamięci, czy ślad kontrolny przecina zaplanowaną wysoką skrzynię. Opcja `--control-mesh` przyjmuje plik `navmesh-*.bin` z tej samej sesji. Aby utworzyć osobny projekt w `qa/ArdeaGuardCrate`, dodaj `--save-walk`.

W **Narzędzia → Zapisy gry → Ślad NPC z rejestratora QA** rozwiń **Własne punkty obserwacji A i B**. Użyj obu pól, gdy postać zaczyna i kończy marsz poza edytowanym odcinkiem. Wpisz współrzędne w cm w kolejności trasy. Puste pola przywracają końce z projektu. Zmiana dotyczy obu nagrań TSV. Kontrola ścieżek i stref nadal używa wybranej trasy XNAV.

1. Wskaż kopię testową bez aktywnego wdrożenia przez `GOTHIC3_DIR`. Polecenie `python -B test_compatibility.py --ardea classic --walk` sprawdza eksport w pamięci. Dla Adanosa zamień `classic` na `adanos`. Wariant `--save-walk` zamiast `--walk` tworzy też nowy projekt w `qa/ArdeaWalk`, odczytuje go i testuje. Odmawia nadpisania istniejącego projektu. Żadne z tych poleceń nie instaluje plików ani nie uruchamia gry.
2. Do późniejszej próby w silniku użyj odizolowanej kopii z osobnymi ustawieniami i zapisami. W CP ustaw nazwę obserwatora na `Diego` i `BELIAR_NPC_FAST=1`. Zarejestruj rozmowę i marsz po walce, kiedy Diego jest na swoim miejscu. Wariant QA dodaje kwestie **[QA] Idź na posterunek.** oraz **[QA] Wróć na swoje miejsce w Ardei.** Po pierwszym poleceniu zaczekaj, aż Diego dotrze do celu, i dopiero tam wydaj drugie. Widoczność kwestii i reakcję postaci trzeba potwierdzić w grze.
3. Przykład analizy z katalogu Studio po zapisaniu projektu i nagraniu TSV

   ```powershell
   python -B app.py cli --game "$env:GOTHIC3_DIR" --projects-dir qa/ArdeaWalk -p BeliarWalkClassic npc-trace diego.tsv --chain 1 --start 88306 5115 -11121 --end 87335 5062 -10186
   ```

   Dla Adanosa wybierz `BeliarWalkAdanos` i wskaż `--actor` z danej sesji. Na obu silnikach sprawdź przejścia A → B i B → A. W CP sprawdź też `allCpReferences`. Sama geometria jest niewystarczająca, ponieważ w tym miejscu istnieje też droga bez zmian XNAV.

#### Powrót tą samą drogą przy skrzyni

Zwykła komenda powrotu do rutyny `Start` prowadzi ponad 10 m od miejsca, w którym Diego stał po wymuszonej rozmowie. Wariant `--return-post` dodaje tam osobny punkt `Guard`. Wybierz **[QA] Idź na posterunek.**, poczekaj na dotarcie, a następnie użyj **[QA] Wróć na posterunek początkowy.** (`G3S_Diego_BeliarReturn`). Nagrywaj oba przejścia bez przerwy. W Studio wybierz trasę 1 oraz własne punkty A (88540, 5158, −10058) i B (87335, 5062, −10186) w cm.

Testy plików z katalogu Studio po wskazaniu instalacji przez `GOTHIC3_DIR`

```powershell
python -B test_compatibility.py --ardea classic --return-post
python -B test_compatibility.py --ardea classic --return-post --observed-crate V:\QA\przed\npc.tsv
python -B test_compatibility.py --ardea classic --timed-return --observed-crate V:\QA\przed\npc.tsv
```

Wariant ze skrzynią wymaga opisanego wyżej nagrania kontrolnego Adanosa i jego dziennika. Parametry `--control-mesh` i `--edited-mesh` pozwalają dodatkowo porównać obie zapisane siatki Adanosa w obu kierunkach. Podaj pełne ścieżki do dwóch różnych plików siatki NPC. Dodanie `--save-walk` tworzy w `qa/ArdeaReturn` odpowiednio `BeliarReturnClassic` lub `BeliarReturnCrateClassic`. Dla wariantu z modami użyj `--ardea adanos`. W raporcie nagrania sprawdź `roundTrips`, osobno A → B i B → A oraz odstęp od bryły. Sama symulacja nie potwierdza marszu.

Wariant `--timed-return` zapisuje z opcją `--save-walk` projekt `BeliarShiftClassic` lub `BeliarShiftCrateClassic`. Wybierz raz **[QA] Obejmij wartę do wieczora.** (`G3S_Diego_BeliarShift`) w ciągu dnia. Rutyna kieruje Diega do B na czas pracy, a do A na odpoczynek i sen. Nagrywaj do nocy bez wydawania rozkazu powrotu. Sprawdź, czy Diego dotarł do B przed zmianą pory i czy wrócił do A bez przerwy w śladzie.

#### Posterunki A i B przy drugim przejściu

Polecenie `python -B test_compatibility.py --ardea classic --posts` sprawdza kopie dwóch punktów, przypisania Diega, dialogi i symulacje. Dla modowanej kopii użyj `--ardea adanos`. Dodanie `--save-walk` tworzy osobny projekt w `qa/ArdeaPosts` i odmawia nadpisania istniejącego pliku. Sam test nie uruchamia gry.

W grze wyślij Diega do A, poczekaj na dotarcie, następnie wydaj polecenie B i ponownie A. Dla nagrania z rejestratora NPC użyj `python -B app.py cli --game "$env:GOTHIC3_DIR" --projects-dir qa/ArdeaPosts -p BeliarPostsClassic npc-trace diego.tsv --chain 2`. Dla Adanosa wybierz `BeliarPostsAdanos` i dodaj `--actor` z numerem postaci w nagraniu. Weryfikuj oba kierunki osobno. Samo pokazanie kwestii dialogowej nie potwierdza ruchu.

Do testu zmiany warty użyj `--posts --timed-return --save-walk`. Powstanie projekt `BeliarRoundsClassic` albo `BeliarRoundsAdanos`. Wybierz rano **[QA] Pilnuj A, wieczorem przejdź do B i nocą wróć do A.** i pozostaw Diega bez dodatkowych rozkazów. Nagrywaj do nocy. Dla tej próby w CLI użyj nazwy projektu z wariantu Rounds i `--chain 2`. Przy analizie nagrania Adanosa z plikiem `sim-ticks.tsv` możesz użyć `--actor-name Diego`. Jeżeli pierwszy odcinek nie ma próbki, kliknij próbki poza potwierdzoną kolejnością, aby odnaleźć dalsze odcinki na mapie.

Do sprawdzenia samej symulacji na zapisanej siatce NPC dodaj do testu plików `--control-mesh "ścieżka\navmesh-….bin"`. Raport oddziela dojście do A od przejść między posterunkami i podaje numery punktów bez próbek, licząc od początku każdego kierunku.

Aby przetestować przeszkodę na skrócie drugiej trasy, użyj `--posts --timed-return --observed-crate "ścieżka\npc.tsv"`. Wskaż pierwotne nagranie Rounds z pełnym przejściem Diega A → B → A i powiązanym dziennikiem `sim-ticks.tsv`. Test nakłada bryłę skrzyni na wcześniejsze pozycje i porównuje symulacje Recast oraz XNAV. Do oceny zachowania NPC po zmianie potrzebujesz nowego nagrania. Pomiń `--save-walk`, aby wykonać próbę w pamięci.

Gdy brakuje pierwszego przejścia, wybierz jedną postać i odczytaj **Pierwsze wejście w promień**. Jeśli pierwszym punktem było B, kliknij najbliższą wcześniejszą próbkę przy A. Porównaj odległość z promieniem i sprawdź czas zmiany rutyny. Ogólne minimum może pochodzić dopiero z powrotu do A.

W panelu nagrań zaznacz **Porównaj z trasą Detour z ostatniej sesji Adanosa**. Wybierz TSV z tej samej sesji co `viewer.log`. Dla każdego zakończonego przejścia raport pokazuje medianę i największą odległość poziomą stóp od symulowanej trasy w danym kierunku. Kliknij maksimum, aby znaleźć próbkę na mapie. Pomiar nie uwzględnia wysokości piętra. Dotyczy nagrania po zmianie, nawet gdy dodasz plik kontrolny.

W CLI dodaj do `npc-trace --chain 2` opcję `--detour`. Dla archiwalnej sesji dodaj także `--log "V:\QA\po\Session\viewer.log" --cache-dir "V:\QA\po\User\AppData\Local\Adanos\NavmeshCache"`. Jeśli do dziennika pasuje kilka siatek, symulacja jest dostępna tylko przy identycznej zawartości poza kluczem pliku. Lista `equivalentMeshes` pokazuje wszystkie pasujące pliki. To nie ustala, który z nich odczytała gra.

**Wpływ miejsca startu.** Dla każdego kierunku Studio ponawia symulację 20, 40 i 60 cm dalej w stronę celu, do 20% odległości w poziomie. W `passes[].detour.departures` porównaj medianę i maksimum odchylenia XZ dla tych samych próbek nagrania. Długość `lengthM` liczy się od przesuniętego startu. Pole `skipped` wskazuje zablokowane lub niesprawdzone dojście, zbyt duże przesunięcie na siatce albo brak trasy. Duża zmiana wyniku oznacza wrażliwość symulacji na miejsce startu. Ocena zaliczenia punktów pozostaje oparta na nagraniu.

**Skróty między wielokątami.** W raporcie Detour lub po dodaniu `--detour` do `npc-trace` sprawdź `passes[].detour.anyAngle`. Porównaj odchylenia XZ dla tych samych próbek i kliknij największe odchylenie, żeby zobaczyć miejsce na mapie. Przy zdefiniowanych punktach kontroli sprawdź także `projection.ordered` oraz `projection.missed`. Krótsza trasa może ominąć strefę. Studio porównuje trasy, gdy oba końce leżą do 65 cm od zadanych pozycji i różnią się między wariantami najwyżej o 1 cm. Przy `skipped=unverified` przebuduj narzędzie poleceniem `python -B build_navmesh.py`. To porównanie symulacji. Nie przesądza o wyborze trasy przez Adanosa ani nie zmienia wyniku nagrania.

**Ślad stóp na siatce Adanosa.** Rozwiń tę sekcję dla wybranego kierunku. Kliknij początek pierwszego odcinka z przerwą, aby sprawdzić na mapie piętro, przeszkodę i krawędź siatki. Upewnij się, że plik siatki i nagranie pochodzą z tej samej wersji świata. Studio sprawdza trójkąty pod stopami z tolerancją wysokości ±65 cm, również między próbkami. Wynik nie potwierdza połączeń między wielokątami ani przejścia przez wszystkie punkty XNAV.

W CLI odczytaj `passes[].detour.surface`. Pole `offSamples` liczy próbki poza powierzchnią, a `offSegments` odcinki z przerwą. `offXZCm` mierzy łączną długość przerw wzdłuż śladu. `maxSampleOffsetXZCm` podaje największą odległość próbki od siatki w poziomie, jeśli najbliższe punkty leżą na zgodnej wysokości. Przykładowo 11,65 cm marszu poza siatką przy odchyleniu 0,244 cm może wynikać z zaokrąglenia pozycji do pełnych centymetrów. Jeśli jedno z ośmiu przesunięć próbnych całego śladu o 0,49 cm na wybranych osiach usuwa przerwy, zobaczysz `roundingShiftXZCm`. Oryginalny ślad i ocena punktów pozostają bez zmian. Przy `skipped=outsideTiles` wybierz krótsze przejście.

**Odcinki drożne w obie strony.** Przy włączonym Detour rozwiń sekcję i kliknij numery klatek, aby wskazać na mapie początek pierwszego odcinka z danym problemem. Studio pomija powtórzenia pozycji. Dla każdej pozostałej pary próbek sprawdza, czy odcinek prosty dociera do wielokąta końcowego, a potem powtarza test wstecz. To symulacja na siatce. Powrót NPC wymaga osobnego nagranego przejścia.

W CLI odczytaj `passes[].detour.segments.counts` i pozycje w `first`. Przy `forwardOnly` lub `reverseOnly` porównaj wynik z `roundingTrial`, jeśli jest dostępny. Przy `otherPolygon` sprawdź piętro i granicę wielokąta, przy `blocked` krawędź przeszkody lub połączenie kafli. `missing` oznacza brak pobliskiego wielokąta. Przy `offset` dopasowanie przekracza 0,5 cm na osi X lub Z albo 65 cm w przestrzeni. Przy `skipped=unverified` wykonaj `python -B build_navmesh.py`. Test nie zmienia wyniku punktów XNAV.

**Odstęp 0 cm i pominięta strefa.** Linia na rzucie z góry może tylko dotykać granicy lub przebiegać na innym piętrze. W symulacji Recast i Detour Studio sprawdza punkty co najwyżej co 10 cm. Dla przecięć wnętrza strefy krótszych niż 10 cm raport podaje długość w `shortCrossings[].insideXZCm`. Sprawdź wysokość i spróbuj poprowadzić trasę głębiej przez strefę. Ostrzeżenie nie zmienia oceny przejścia.

W sekcji **Jak zmiana miejsca startu wpływa na trasę** porównaj pierwszy wariant z przesuniętymi. Pole `projection` w `passes[].detour` i w poszczególnych próbach `departures` pokazuje liczbę kolejnych punktów, numery punktów bez próbki i pomiary stref w XZ. `deepestSampleXZCm` jest odległością najgłębiej położonej próbki od granicy. Jeśli znika pierwszy punkt, a trasa przecina strefę w tym samym miejscu, sprawdź, czy przesunięty start nie wypada już za pierwszym punktem.

**Z dojściem od pierwotnego startu** (`projection.withApproach`) dolicza sprawdzony odcinek początkowy do oceny punktów. Jeżeli nadal brakuje próbki na ścieżce, odczytaj `pathGaps`. Dodatni odstęp oznacza, że linia symulacji mija obrys ścieżki. Przy zerowym odstępie sprawdź wysokość, styczność i długość przecięcia. Pomiar dotyczy symulacji. Ocena nagrania korzysta wyłącznie z zaobserwowanych pozycji.

W **Najbliższych nagranych pozycjach w XZ** kliknij przycisk z czasem, aby znaleźć na mapie pozycję NPC najbliższą pominiętej ścieżce lub strefie. CLI zwraca ją w `passes[].nearestMisses`. Porównaj odległość z nagrania (`distanceXZCm`) z odległością po połączeniu klatek odcinkami (`interpolatedXZCm`). Jeśli tylko druga wynosi zero, rozważ częstsze próbkowanie.

Porównaj też odległości od prostego odcinka A–B. Studio sprawdza osobno dla obu kierunków, czy odcinek między punktami dopasowanymi do siatki dochodzi do wielokąta celu. Jeżeli jest drożny, NPC może wybrać skrót poza planowaną ścieżką. Wynik ujemny dotyczy tylko odcinka, więc sprawdź też trasę dookoła przeszkody. Test nie uwzględnia ruchomych obiektów ani skryptów. Przy starszym `navmesh.exe` pole może się nie pojawić. Po aktualizacji źródeł wykonaj `python -B build_navmesh.py`.

#### Czy Diego omija skrzynię?

Użyj `python -B test_compatibility.py --ardea classic --shared-crate` lub `--ardea adanos --shared-crate` do porównania symulacji XNAV z przeszkodą i bez niej. W Ardei położenie (88195, 5125, −10930) cm przecina obie trasy kontrolne, XNAV i Detour. Jeśli masz plik siatki NPC z sesji Adanosa bez skrzyni, dodaj `--control-mesh "ścieżka\navmesh-….bin"`. Test sprawdzi, czy symulacja Detour przecina przyszły obrys w obu kierunkach. Nie uruchamia gry.

Opcja `--save-walk` zapisuje nowy projekt w `qa/ArdeaSharedCrate`. Wariant kontrolny bez skrzyni jest w `qa/ArdeaWalk`. Projekty mają takie same identyfikatory, więc testuj każdy oddzielnie. Starsze ustawienie `--crate` w `qa/ArdeaCrate` przydaje się do kontroli XNAV. Na sprawdzonych siatkach Adanosa trasa omija to miejsce już bez skrzyni.

Przed nagrywaniem wypełnij pola **Własne punkty obserwacji A i B** oraz **Przeszkoda** i wybierz **Sprawdź trasę w pamięci Adanosa**. Możesz również użyć CLI. Wybierz projekt użyty przy instalacji moda. Przykład dotyczy Adanosa uruchomionego na danych klasycznego G3.

```powershell
python -B app.py cli --game "$env:GOTHIC3_DIR" --projects-dir qa/ArdeaSharedCrate -p BeliarWalkClassic navigation cache --chain 1 --start 88306.328 5115.416 -11121.124 --end 87334.992 5062.179 -10186.147 --obstacle-id ec3bb45f-ed3e-45c1-8c31-f7ecc00ed14d
```

Wynik opisuje symulację Detour na siatce z dziennika. Dla własnych punktów nie porównuj długości całej rutyny z krótszym łącznikiem XNAV. Jeśli trasa przecina obrys, porównaj wysokość obiektu z limitem stopnia. W próbie na Adanosie 1.3.1 droga przecinała obrys skrzyni o wysokości 46,79 cm przy limicie 65 cm. Sprawdź również kolizję i ruch postaci w grze.

Po wybraniu ID obiektu z pojedynczą statyczną bryłą Box sprawdź **Wewnątrz bryły kolizji**. Wynik w cm oznacza łączną długość odcinków linii 3D wewnątrz obróconego prostopadłościanu. Koło XNAV może być szersze od bryły. Wartość 0 cm nie gwarantuje swobodnego przejścia całej postaci. Dla nierozpoznanej bryły pozostaje pomiar koła. W CLI odczytaj `obstacle.collisionBox.insideCm` i `heightCm` w danym kierunku lub przejściu.

**Odstęp w poziomie od bryły** (`clearanceXZCm`) mierzy najmniejszą odległość śladu stóp od rzutu bryły na ziemię. Wartość 0 cm obejmuje dotknięcie krawędzi i przejście ponad bryłą. W porównaniu nagrań `comparison.directions.AB.box.crossedThenClear` wymaga ponad 1 cm śladu wewnątrz bryły w każdym przejściu kontrolnym i ponad 1 cm poziomego odstępu w każdym przejściu po zmianie. Dla powrotu sprawdź `BA`. Koło XNAV ma własny wynik w `outline`.

Do kontroli wyższej przeszkody użyj `--tall-crate` zamiast `--shared-crate`. W tym samym miejscu powstaje kopia w skali 110% z bryłą kolizji o wysokości 79,32 cm. Opcja `--save-walk` zapisuje ten wariant w `qa/ArdeaTallCrate`. W przykładach zmień odpowiednio katalog projektu. Wynik z dziennika niskiej skrzyni służy wyłącznie do porównania ze starszą siatką.

Do porównania nagrań użyj projektu ze skrzynią. Studio sprawdzi oba ślady względem tego samego koła odczytanego z XNAV. Dla projektu z modowanej instalacji wybierz `BeliarWalkAdanos`. Dla nagrań z Adanosa dodaj `--actor` oraz `--before-actor` z numerami Diega z odpowiednich sesji.

```powershell
python -B app.py cli --game "$env:GOTHIC3_DIR" --projects-dir qa/ArdeaSharedCrate -p BeliarWalkClassic npc-trace diego.tsv --chain 1 --start 88306 5115 -11121 --end 87335 5062 -10186 --before bez-skrzyni.tsv --obstacle-id ec3bb45f-ed3e-45c1-8c31-f7ecc00ed14d
```

W panelu śladu NPC w polu **Przeszkoda** wybierz zmianę świata lub wklej UUID z raportu NegCircle albo 40 znaków ID z CP. W CLI użyj `--obstacle-id` z numerem łańcucha `--chain`. Przy dwóch kołach Studio sprawdza cały wypukły obrys, w tym obszar między kołami. Dotyczy to śladu NPC i porównania z siatką Adanosa. Dla pary pole `obstacle` w JSON zawiera dwie listy [X, Y, Z, promień] w cm. Y oznacza poziom obiektu w XNAV. Dla jednego koła wynik pozostaje pojedynczą listą. Opcja ręczna `--obstacle 88195.71 5125.02 -10929.97 69.68` sprawdza jedno koło, tutaj dla skrzyni z `--shared-crate`.

Ujemny odstęp w XZ oznacza wejście w obrys, dodatni oznacza przejście obok. Sprawdź też poziom przejścia i wynik dla bryły Box, jeśli jest dostępny. Obrys XNAV opisuje obszar nawigacji. Bryła opisuje fizyczną przeszkodę. W CP `targetChanges` liczy przejścia, w których ostatnia przeszkoda zmieniła się na wybrane ID. Kliknij **Wybrana przeszkoda**, aby zobaczyć pozycję NPC w chwili odczytu. ID obecne już przy wyjściu nie wystarcza do zaliczenia zmiany. Rejestrator Adanosa udostępnia tylko pozycje.

Sprawdź `comparison.directions.AB.outline` oraz `BA.outline`. Wynik ujemny oznacza wejście w obrys, dodatni podaje odstęp od krawędzi. `crossedThenClear` wymaga, by każde przejście kontrolne w danym kierunku wchodziło ponad 1 cm w obrys, a każde późniejsze omijało go o ponad 1 cm. Brak `outline` oznacza brak pełnego przejścia w jednym z nagrań lub brak porównywalnych próbek w pobliżu przeszkody na tej samej wysokości. Porównanie pokazuje zmianę toru ruchu. Przyczynę trzeba sprawdzić w grze.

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
- Wybierz paczki, użyj **Uzupełnij zależności**, sprawdź konflikty i wczytaj nowy projekt. Późniejsze warstwy zastępują wcześniejsze pliki o tej samej ścieżce. Alternatywny balans włącza warstwy CPT/Cxx i NOD/Nxx oraz eksport szablonów do Templates.n0x w paczce launchera. Domyślna wersja zapisuje Templates.m0x.
- Jeśli instrukcja PL lub EN wymienia wprost identyfikator niewybranej paczki w wierszu wymagań, Studio może wyświetlić nazwę jej folderu i źródło wskazówki. Sprawdź wersję i zawartość Data, zanim ją dodasz. Tylko zależności z manifestu są dodawane automatycznie. W CLI sprawdź `readmeHints` w wyniku `plan`.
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
