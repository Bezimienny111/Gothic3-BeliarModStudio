# Gothic3 Beliar Mod Studio — plan rozwoju przed publiczną betą

Stan na 29 grudnia 2026 r. Plan obejmuje klasyczny Gothic 3 oraz Adanosa.

## TODO — zgodność profili z Sefaris ModManager 1.1.2

- [ ] Dodać tryb odtwarzający instalację Sefarisa (repozytorium `sefaris-mds`, commit `9a3d757`). Zachować ręczną kolejność dla projektów edytorskich. W trybie launchera filtrować wynik Node `fs.readdirSync(Mods)` według ID bez rozróżniania wielkości liter. Oddzielić dobieranie zależności przy klikaniu od wczytania listy `modIds` z presetu. Zgłaszać braki i konflikty.
- [ ] Sprawdzić w `profiles.py` i `catalog.py` nakładanie całej serii MOD/Mxx przed NOD/Nxx. W każdej serii po modach uwzględnić archiwa presetu i jego bezpośredniego rodzica. Zachować nazwę bazowego presetu po modyfikacji wyboru. Nie rozpoznawać Hard i Light po samym zbiorze ID.
- [ ] Porównać cztery presety Union+ 1.7.2.1 w obu balansach z solucją. Sprawdzić Torona i Renwika w EasyGame, Yorika w UltimateModPack, FILLERX2145 w Zliden i 18 szablonów czarów Light. Odwrócenie `modIds` nie powinno zmieniać wyniku instalacji.

## Punkt wznowienia — 29 grudnia 2026 r.

**Zadanie ciągłe wstrzymane na prośbę użytkownika. Stan 4/7.** Otwarte są obserwacja ruchu NPC i omijania przeszkód w obu silnikach, próba moda w klasycznym G3 oraz przeliczanie zapisanych danych oświetlenia i cieni. Ograniczać uruchomienia gry, chronić projekty i instalacje użytkownika, bez paczki wydania.

**Zamknięcie dnia.** Na obu instalacjach przeszły testy regresji PL/EN i CLI oraz `test_native_navigation.py --rounds-endpoints`. Dla wyższej skrzyni w Rounds kontrola zahaczająca o narożnik na 0,73 cm otrzymuje teraz wynik `grazing` w obie strony. Trzy pary końców z wcześniejszych nagrań dały w obu kierunkach `cleared` z minimalnym odstępem Recast 39,79 cm i XNAV 60,44 cm. To symulacja. Nie uruchamiano gry. W Myrtanie 102 filtr materiałów statycznych zmniejszył błędy z 481 do 185 na obu bazach. Pędzel [−23650, 1765, −42210] o promieniu 350 cm i mocy 20 wskazał sześć zmienionych punktów na każdej kopii. Zapis XLMP pozostaje wyłączony.

**Ostatni wynik w grze.** W Adanosie 1.3.1 na drugiej trasie Diego wykonał A → B → A. W kierunku B przeszedł prawie po prostej, poza nowymi ścieżkami i strefą (0/3). W drodze do A dwukrotnie zaobserwowano wszystkie trzy punkty w prawidłowej kolejności. Pełny ślad jest w `V:\RisenDev\BeliarQA\Rounds\LongWatch`, wcześniejszy w `PostTrace`. Zachować zweryfikowane wdrożenia Walk, SharedCrate, GuardCrate, ShiftCrate i Rounds.

**Wynik testów na plikach.** Wariant Rounds z punktem pośrednim [82885, 4168, −5550] i poprawką wysokości na granicach wielokątów ma bez skrzyni 9,532 m w XNAV oraz 9,519 m w lokalnym Recast w obie strony. Test `python -B test_native_navigation.py --ridge --integration` przeszedł dla GOG i Adanosa. Duża skrzynia przy dodatkowych 35 cm kieruje XNAV na starą trasę. Mniejsza zachowuje plan, ale obejście wychodzi poza siatkę. Żadnego wariantu nie wdrożono. W tej serii nie uruchamiano gry.

**Najnowszy wynik w pamięci.** W Rounds wyższa skrzynia `g3_object_crate_04` przy [83130, 4091, −5786] wystaje 74,84–89,84 cm nad zbocze. Na GOG i Adanosie w obu kierunkach przeszło 81/81 par przesunięć obu posterunków dla ±15 i ±35 cm. Przy ±35 cm trasa kontrolna w skrajnym przypadku przecina bryłę tylko na 0,73 cm. Do oceny obejścia użyć rzeczywistych końców z nagrania. Dla tej skrzyni właściwy zakręt jest przy [82755, 4188, −5650]. Nie wdrożono zmiany.

**Podgląd XLMP.** Na obu instalacjach odczyt wejścia Opacity w materiałach modeli zmniejszył w 11 sektorach liczbę błędów RGB z 88 180 do 86 845. Przy ośmiu zmianach położenia wynik spadł z 20 046 do 19 939. Studio liczy też cienie wyposażenia na gruncie. W teście przesunięcia łóżka pod lampę wskazało ten sam wierzchołek i tę samą zmianę na obu kopiach. Wszystkie próby wykonano w pamięci. Zapis oświetlenia pozostaje wyłączony.

**Oświetlenie profilu.** Dodano kontrolę kierunków XLMP w GUI i przez `query lighting-profile`. Działa bez zmian projektu. Test całego terenu z filtrem materiałów wyposażenia zakończył się wynikiem 9258 błędów RGB dla GOG i 9382 dla kopii Adanosa. Lampy z zasięgiem 0 w RB nie przerywają już podglądu. Poniżej opisano pomiar dla pięciu konfiguracji na obu instalacjach.

**Cienie w Gothcie.** W podglądzie zmian Studio wykrywa różne modele w tej samej pozycji, gdy jedna warstwa jest aktywna, a druga ma nieznany stan. Raport PL/EN i `query lighting` podają obie warstwy, modele i przykład XYZ. W symulacji wyjaśniono w ten sposób trzy rozbieżności Myrtany 266. Nie zmieniano aktywacji warstw.

**Po wznowieniu.** Na koniec dnia zatrzymano na obu kopiach pełny pomiar `python -B test_lighting.py --static-materials` i ponowną próbę `python -B test_compatibility.py --ardea classic --posts --timed-return --observed-crate ../BeliarQA/Rounds/LongWatch/npc.tsv --high-crate` (dla Adanosa `--ardea adanos`). Powtórzyć te testy z odpowiednim GOTHIC3_DIR. Brakuje końcowych wyników dla nowego filtra na całym świecie. Porównanie wersji SECDAT i wyniki dla 101, 102, 266 są poniżej. Dla nawigacji pozostaje obserwacja w silniku rzeczywistego obejścia wyższej skrzyni i przejść w obu kierunkach. Próba w grze na klasycznym G3 wymaga odizolowania profilu zapisów.

**Wcześniejsza próba z punktem [82755, 4188, −5650].** Po zmianie generatora odczytano ponownie XNAV i warstwy świata w pamięci na danych GOG z `V:\TestyG\Gothic 3` i Adanosa z `V:\RisenDev\Gothic 3`. Wyniki dla drugiej trasy Rounds w obu kierunkach są zgodne na obu instalacjach. XNAV prowadzi przez wszystkie trzy punkty. Lokalny Recast nadal skraca trasę. Nie uruchamiano gry. Projekty i instalacje pozostawiono bez zmian. Kontrola wdrożeń Walk, SharedCrate, GuardCrate, ShiftCrate i Rounds zwróciła `verified=True` dla wszystkich pięciu.

| Wariant Rounds | Zapas przed uproszczeniem / po nim | XNAV | Lokalny Recast | Punkty pominięte przez Recast |
|---|---|---|---|---|
| Bez przeszkody | 10 / 21,10 cm | 10,462 m | 9,318 m | 1, 2 i 3 |
| Skrzynia | 10 / 13,31 cm | 10,570 m | 10,12 m | 2 |
| Lada w [83030, 4116, −5344] | 10 / 10 cm | 10,578 m | 9,723 m | 1 i 2 do B, 2 i 3 do A |

**Skąd zmiana krawędzi.** Surowy kontur przy strefie o promieniu 104 cm zostawiał tylko 2 cm również bez lad. Druga lada przesunęła połączenie regionów Recast o jedną komórkę (20 cm). Uproszczona krawędź zmieniła przebieg i zapas spadł z 13,34 do 2 cm. Pierwsza lada sama nie powodowała tego efektu. Wariant ze skrzynią miał pierwotnie 7 cm przed uproszczeniem. Studio sprawdza obie granice oraz zaokrąglenie przy odczycie XNAV. Nowa strefa ma w trzech próbach promień 96 cm, pierwsza strefa Rounds pozostała przy 195,55 cm. Wysokości surowych krawędzi są filtrowane w zakresie ±180 cm, więc sąsiednie piętra wymagają kontroli. Eksport może zmienić promień generowanej strefy przy niezmienionym projekcie.

**Strome wejście.** W próbie z ladą ostatni odcinek wewnątrz strefy miał około 33 cm. Po skróceniu go wzdłuż tej samej prostej i sprawdzeniu całej szerokości ścieżki odchylenie wejścia B po odczycie spadło z 7,02 do 4,90 cm. Limit 5 cm pozostał bez zmian. Lokalna trasa omija strefę o 77,33 cm. Dla skrzyni ścieżka XNAV ma 93,31 cm zapasu od bryły. Odtworzenie bez projektu QA wymaga `python -B build_navmesh.py` i `python -B test_native_navigation.py --contours` z ustawionym `GOTHIC3_DIR` i narzędziami g3dit. Test obejmuje kontury bez przeszkody i z ladą oraz eksport z ladą.

**Nagranie LongWatch.** W `npc-trace --chain 2 --detour --actor-name Diego` na archiwalnej siatce Adanosa mediana / maksimum odchylenia XZ od nagrania do B wyniosły 148,99 / 229,02 cm. Po przesunięciu startu o 20, 40 i 60 cm ku B każda symulacja dała 24,41 / 25,15 cm. Linia prosta nadal pasowała lepiej (5,55 / 7,29 cm). Do A wynik zmienił się z 22,40 / 52,42 do 22,93 / 55,42 cm przy 60 cm. Pozycja startu wpływa na prognozę. Nie ustalono, dlaczego silnik wybrał skrót. Ocena nagrania pozostała 0/3 do B i 3/3 do A. Nałożenie starego śladu na nową ladę pokazuje przecięcie bryły do B na długości 93,44 cm. Brakuje nagrania z tą przeszkodą.

**Krótkie przecięcia.** W GOG porównano 60 ustawień skrzyni w skali 1,52. Dla 18 zabrakło miejsca na strefę. Tylko pięć dało przecięcie wnętrza strefy w rzucie XZ w obu kierunkach. Najdłuższe miało 4,41 cm w [83005, 4152, −5640] bez obrotu. Dla tego ustawienia osobno sprawdzono eksport i ponowny odczyt na obu instalacjach. XNAV prowadzi przez planowane połączenia (10,733 m). Recast daje 10,458 m, odstęp 0 cm i brak próbki w strefie w obu kierunkach. Potwierdzono `shortCrossings[].insideXZCm = 4.41` również bez projektu QA. Studio ostrzega o przecięciach krótszych niż rozstaw próbek 10 cm i nie zmienia oceny przejścia. Test na prostokącie pokazuje zmianę wyniku po przesunięciu próbek o 4 cm.

**Dalsze próby Rounds.** Na danych GOG, przy niezmienionych A, B i środku strefy, zmniejszono skalę skrzyni z 1,52 do 1,20. Do siatki ze sceny kontrolnej wstawiano w pamięci model skrzyni z macierzą Studio, ustawiając początek 6 cm poniżej wysokości gruntu. Sprawdzono 54 pary po przeciwnych stronach strefy w osi Z, 48 ustawień z drugą skrzynią dalej od strefy lub bez niej oraz 72 warianty jednej obróconej skrzyni. Z 174 prób 71 odpadło przy wyznaczaniu strefy. Żadna z pozostałych 103 nie dała odcinka dłuższego niż 10 cm wewnątrz strefy w obu kierunkach. Wariant [82990, 4157, −5610] z drugą skrzynią w [83150, 4117, −5540] dał jedynie 4,15 cm w obie strony. To przesiewowa symulacja geometrii bez eksportu, weryfikacji kolizji w silniku ani uruchamiania gry.

**Symulacja na archiwalnej siatce Adanosa.** Sprawdzono rzeczywiste wywołanie `npc-trace --actor-name Diego --chain 2 --detour` dla LongWatch (7354 próbki, 70 cm, `navmesh-2c4ac04aac93aabefde8e496edcaa428.bin`). Raport pokazuje punkty od strony startu, przecięcie wnętrza strefy na rzucie XZ i największą odległość próbki wewnętrznej od brzegu. Rzut pomija wysokość. Ocena punktów sprawdza również wysokość i kolejność.

| Kierunek i przesunięcie | Punkty bez próbki | Długość wewnątrz strefy XZ | Najgłębsza próbka od brzegu XZ |
|---|---|---:|---:|
| A → B od początku | 1 | 178,36 cm | 55,23 cm |
| A → B od 20, 40 i 60 cm | 1, 2 i 3 | 0 cm, odstęp 124,77 cm | brak |
| B → A od początku | brak | 28,66 cm | 2,99 cm |
| B → A od 20 cm | brak | 26,11 cm | 2,90 cm |
| B → A od 40 i 60 cm | 1 | 26,11 cm | 2,90 cm |

Przesunięte warianty pomijają początek drogi. W drodze do A zanik pierwszego punktu przy 40 i 60 cm nie oznacza ominięcia strefy. Wynik samego nagrania pozostał 0/3 i 3/3. Nie obserwowano nowego przejścia w grze.

**Kontrola z dojściem.** W CLI i panelu Detour doliczenie sprawdzonego odcinka od początku do przesuniętego startu nie zmieniło wyniku żadnej z sześciu prób LongWatch. Studio mierzy teraz również odstęp od obrysu pominiętych ścieżek (`pathGaps`). Pomiar uwzględnia zmienny promień, płaskie końce odcinków i zakręty. W kierunku B pierwotna trasa mijała pierwszą ścieżkę o 2,87 cm. W kierunku A przy przesunięciu o 40 i 60 cm pełna droga mijała pierwszą ścieżkę odpowiednio o 2,03 i 7,78 cm. W tych dwóch przypadkach brak trafienia wynika z przebiegu symulowanej trasy, nawet po doliczeniu jej początku. Nie zmieniano promieni ani kryteriów oceny.

**Ślad stóp w LongWatch.** W drodze do B odczytano 163 próbki. Największa przerwa wyniosła 32 ms, a największy krok w XZ 8,60 cm. W `passes[].nearestMisses` najbliższe pozycje do kolejnych obrysów są oddalone o 27,85 cm (134898 ms), 148,95 cm (136777 ms) i 39,81 cm (137846 ms). Po połączeniu próbek odcinkami pozostaje 27,82 / 148,95 / 39,81 cm. Nie wystarczy zmienić tolerancji wysokości, aby ten ślad przeciął strefę. Na powrocie z 175 próbek 49, 19 i 26 spełniło kryteria położenia i wysokości dla kolejnych punktów. Próbki w strefie sięgały do 21,04 cm od krawędzi. Kliknięcie najbliższej próbki w Studio prowadzi do jej pozycji na mapie. Odcinki między klatkami są wyłącznie przybliżeniem.

**Powtarzalność powrotu.** W PostTrace odczytano 185 próbek B → A, w tym 53 / 22 / 24 w kolejnych punktach, z maksymalną głębokością wejścia w strefę 22,14 cm. Odległość Hausdorffa w XZ między łamanymi PostTrace i LongWatch wyniosła 2,24 cm przy podziale każdego odcinka na cztery części. Względem tej samej bazowej prognozy Detour B → A największe odchylenie w obu nagraniach wyniosło 52,42 cm w dokładnie tym samym XYZ [82778, 4170, −5560] przy 87324 i 167940 ms. To dwa zgodne powroty w Adanosie. Nadal brakuje obserwacji przejścia przez wszystkie punkty do B.

**Detour i zakręty.** Na powrocie Rounds pierwszy wyraźny zakręt bazowej prognozy wypada przy XZ [82858, −5659]. W LongWatch Diego zaczął skręcać wcześniej, w okolicy [82780, −5566]. W Studio i w `npc-trace --detour` dodano porównanie z `DT_FINDPATH_ANY_ANGLE`. Poniżej mediana i maksimum odległości próbek od trasy w poziomie, w cm. Obie symulacje używają tych samych końców i tych samych wcześniej nagranych próbek Adanosa.

| Nagranie i kierunek | Próbki | Detour | Detour ze skrótami |
|---|---:|---:|---:|
| Rounds A → B | 163 | 148,99 / 229,02 | 24,41 / 25,15 |
| Rounds B → A | 175 | 22,40 / 52,42 | 56,85 / 133,05 |
| ShiftCrate A → B | 408 | 15,54 / 62,28 | 3,44 / 16,17 |
| ShiftCrate B → A | 303 | 147,42 / 200,66 | 18,83 / 34,67 |
| GuardCrate A → B | 225 | 15,35 / 62,28 | 3,30 / 16,01 |
| Walk A → B | 262 | 49,27 / 58,61 | 12,79 / 25,38 |

W LongWatch (7354 próbki) wynik nagrania pozostaje 0/3 do B i 3/3 do A. W powrocie ze skrótami symulacja omija punkty 1 i 2, w tym strefę o 94,47 cm. Sam wybór krótszej trasy nie wyjaśnia obu kierunków. Brak dowodu, którego wariantu używa silnik. Nie uruchamiano ponownie gry.

**Prognoza po kolejnych 2 m.** Z pierwszej próbki po każdym pełnym metrze marszu w XZ wyznaczono pozycję po dalszych 200 cm. Porównano ją z odpowiednim punktem nagrania. Dla stałej trasy zaczynano od najbliższego punktu łamanej, przy ponownym obliczeniu od bieżącej pozycji Diego na siatce. Kontrola liniowa przedłuża kierunek ostatnich 50 cm bez sprawdzania przeszkód. Poniżej mediana / maksimum błędu prognozy w cm. Okna zachodzą na siebie. Ten pomiar ocenia pozycję po przebyciu stałego dystansu, więc różni się od odległości od całej łamanej w tabeli wyżej.

| Odcinek | Okna | Stała trasa | Wyznaczona ponownie | Ze skrótami, stała | Ze skrótami, ponownie | Liniowa |
|---|---:|---:|---:|---:|---:|---:|
| Rounds A → B | 5 | 206,39 / 253,32 | 11,02 / 19,23 | 24,34 / 24,64 | 11,02 / 19,23 | 0,96 / 1,43 |
| Rounds B → A LongWatch | 6 | 22,13 / 51,78 | 11,71 / 107,90 | 62,34 / 127,09 | 41,20 / 89,14 | 4,26 / 129,08 |
| Rounds B → A PostTrace | 6 | 22,53 / 50,93 | 11,90 / 107,27 | 62,32 / 125,84 | 37,24 / 88,50 | 4,57 / 127,90 |
| ShiftCrate A → B | 8 | 28,28 / 56,26 | 24,48 / 55,46 | 2,96 / 10,63 | 2,68 / 6,82 | 9,06 / 31,97 |
| ShiftCrate B → A | 8 | 180,80 / 200,65 | 7,26 / 123,42 | 15,02 / 33,67 | 7,26 / 93,47 | 10,31 / 29,10 |
| GuardCrate A → B | 8 | 28,83 / 55,74 | 25,32 / 56,03 | 2,42 / 10,62 | 2,32 / 6,93 | 8,80 / 31,12 |
| Walk A → B | 8 | 51,64 / 57,85 | 35,16 / 78,50 | 17,70 / 23,57 | 1,86 / 5,88 | 1,81 / 3,84 |

W Rounds B → A przy ponownym obliczeniu bez skrótów po 1, 2 i 3 m błędy wyniosły 107,90 / 63,70 / 3,15 cm w LongWatch oraz 107,27 / 64,07 / 3,67 cm w PostTrace. Tuż przed zakrętem prognoza jest dobra, wcześniej bywa gorsza od stałej trasy. Nie przełączać algorytmu automatycznie. Kontrola wdrożeń Walk, SharedCrate, GuardCrate, ShiftCrate i Rounds nadal zwraca `verified=True` i pustą listę błędów.

**Dostępność odcinka.** Na zapisanych siatkach co 25 cm marszu wybrano pierwszą próbkę po danym dystansie i sprawdzono odcinek w Detour do celu i do pierwszego zakrętu bazowej łamanej (uproszczenie 1 cm). Próba wymaga dojścia do wielokąta końcowego. Miejsce skrętu oszacowano z największej zmiany kierunku między sąsiednimi odcinkami po 50 cm w XZ. Dystans liczy się od pierwszej próbki przejścia.

- W obu powrotach Rounds największy skręt wypadł po 331 cm przy XZ [82780, −5566] (38,5° i 38,3°). Odcinki do celu oraz do zakrętu były dostępne już od początku i pozostały dostępne do końca pomiaru. Zmiana drożności nie wyjaśnia tego skrętu. Również w Rounds A → B i Walk A → B cel był dostępny przez cały pomiar.
- W ShiftCrate i GuardCrate A → B zakręt stał się dostępny przy 375 cm, cel przy 400 cm. Największy skręt wypadł odpowiednio po 392 i 390 cm. Przy tym kroku pomiarowym kolejność skrętu i otwarcia odcinka do celu jest niepewna.
- W ShiftCrate B → A największy skręt wypadł po 627 cm, odcinek do celu stał się dostępny przy 700 cm. Odcinek do zakrętu bazowej trasy utracił drożność przy 625 cm, od 725 cm jego ocena była niewiarygodna. Test dotyczy przejścia po siatce. Nie mierzy rutyn ani decyzji NPC.

**Ślad stóp na siatce.** Panel PL/EN i `npc-trace --detour` sprawdzają każde przejście na trójkątach z tej samej siatki Adanosa, z której korzysta Detour. Sprawdzane są też odcinki między kolejnymi próbkami. Algorytm wyznacza części odcinków mieszczące się nad trójkątami przy różnicy Y do 65 cm i łączy nakładające się przedziały. Pomija wyłączone wielokąty i połączenia specjalne. Zgodność powierzchni nie rozstrzyga o połączeniach między wielokątami ani o użyciu XNAV.

| Nagranie i badana siatka | Próbki poza / wszystkie | Odcinki z przerwą | Łączna długość poza siatką w XZ |
|---|---:|---:|---:|
| Walk na Walk, A → B | 0 / 262 | 0 | 0 cm |
| Walk na GuardCrate po dodaniu skrzyni, A → B | 64 / 262 | 65 | 228,99 cm |
| ShiftCrate na własnej siatce, A → B | 0 / 408 | 0 | 0 cm |
| ShiftCrate na własnej siatce, B → A | 4 / 303 | 7 | 11,65 cm |
| Rounds LongWatch na własnej siatce, A → B | 0 / 163 | 0 | 0 cm |
| Rounds LongWatch na własnej siatce, B → A | 0 / 175 | 0 | 0 cm |

W ShiftCrate obrys skrzyni z CStat nie przecina pobliskiej powierzchni siatki. Minimalny odstęp w XZ wynosi 27,72 cm. Linia stóp omija rzut bryły o 43,60 cm do B i 29,60 cm do A. Na powrocie pierwszy odcinek z przerwą zaczyna się przy [88093, 5146, −10018] w 23 025 ms. Cztery pozycje po dopasowaniu przez Detour wymagały przesunięcia XZ o 0,153 / 0,244 / 0,244 / 0,153 cm. Wyniki zgadzają się z odległością od trójkątów do 0,01 cm. Rejestrator `qa/AdanosNpcTrace/Plugin.cpp` stosuje `std::lround`. Stałe przesunięcie całego przejścia o +0,49 cm w Z usuwa wszystkie przerwy w symulacji. Różnica mieści się w dokładności zapisu. Brak dowodu na opuszczenie siatki w grze.

**Kontrola obu konfiguracji.** `test_compatibility.py --ardea classic` i `--ardea adanos` z `--timed-return --observed-crate` dla Walk oraz `--control-mesh` Walk, `--edited-mesh` GuardCrate i `--load-ab` przeszły. Nałożenie niezmienionego marszu Walk na siatkę ze skrzynią wykryło przerwę od 2929 ms. Żadne z ośmiu przesunięć próbnych jej nie usuwa. Ponowny odczyt paczek i symulacja zadania Hamlara w PL/EN potwierdziły zużycie jabłka i jednorazowe 100 PD. Na GOG zachowano 4591 dialogów AB, w tym 61 różnic. W obu testach wykorzystano te same nagrania i siatki Adanosa. Nie uruchamiano gry.

**Kontrola przejść między trójkątami.** Dodatkowy pomiar poza interfejsem. Pominięto pary o identycznym XYZ. Gdy oba końce leżały w tym samym pojedynczym trójkącie na zgodnej wysokości, cały odcinek mieścił się w nim. Dla pozostałych par użyto `findNearestPoly` i `raycast` z kontrolą wielokąta końcowego. W Rounds LongWatch wynik dodatni uzyskano dla 11/11 takich par do B i 16/16 do A, w PostTrace 14/14 do A. W Walk było to 18/18 do B, w GuardCrate 17/17 do B, w ShiftCrate 19/19 do B i 18/19 do A.

Wyjątkiem jest odcinek 23 025–23 045 ms w ShiftCrate (klatki 1066–1067). Detour znalazł drogę przez cztery wielokąty. Test odcinka prostego po dopasowaniu pozycji dał wynik ujemny w kierunku marszu i dodatni wstecz. Przy przesunięciu obu próbek o +0,25 cm w Z oba wyniki były dodatnie. Po przesunięciu całego przejścia o +0,49 cm w Z pozostało 241 odcinków w jednym trójkącie, 46 powtórzeń pozycji i 15/15 dodatnich prób przejścia. Nie ma podstaw do stwierdzenia blokady na podstawie pojedynczego ujemnego wyniku na krawędzi.

**Kontrola dokładności i zmian.** Sprawdzono wynik dla 3000 pozycji i 2880 par na 120 losowych układach trójkątów na dwóch wysokościach względem operacji geometrycznych GEOS. Para identycznych próbek poza powierzchnią liczy się jako przerwa, ale nie dodaje długości. Testy obejmują też zbocze, wyłączone wielokąty i lukę bez próbki w środku. Przeszły testy PL/EN, CLI, Recast, Detour, XNAV, nagrań, wdrożeń i zabezpieczeń paczek. Pięć istniejących wdrożeń QA nadal zwraca `verified=True` i pustą listę błędów.

**Zbiorcza kontrola odcinków Detour.** W panelu PL/EN i w `npc-trace --detour` pojawiło się `passes[].detour.segments`. Jedno wywołanie lokalnego `navmesh.exe` obsługuje wszystkie ukończone przejścia nagrania oraz ewentualne próby przesunięcia. Pary próbek z osobnych przejść pozostają rozdzielone. Test każdego odcinka sprawdza oba kierunki i wielokąt docelowy. Wymaga dopasowania w granicach 0,5 cm na X i Z oraz 65 cm w przestrzeni. Działa również po wczytaniu poprawnej siatki, na której nie udało się wyznaczyć całej trasy. Można wskazać na mapie pierwszą parę klatek z każdej grupy problemów. Starszy program wymaga przebudowy przez `python -B build_navmesh.py`.

| Zapisana sesja Adanosa | Kierunek | Drożne w obie strony / pary z ruchem | Powtórzone pozycje |
|---|---|---:|---:|
| Walk | A → B | 258 / 258 | 3 |
| GuardCrate | A → B | 223 / 223 | 1 |
| ShiftCrate | A → B | 310 / 310 | 97 |
| ShiftCrate | B → A | 254 / 256 | 46 |
| Rounds LongWatch | A → B | 151 / 151 | 11 |
| Rounds LongWatch | B → A | 165 / 165 | 9 |
| Rounds PostTrace | B → A | 163 / 163 | 21 |

Wynik to 1524 z 1526 odcinków z ruchem. W ShiftCrate przy powrocie klatki 1066–1067 przeszły test tylko wstecz. Sąsiednie 1067–1068 przeszły tylko w kierunku marszu. Obie rozbieżności dotyczą tej samej próbki [88101, 5146, −10019] przy 23 045 ms. Po próbnym przesunięciu o +0,49 cm na osi Z wynik wyniósł 256/256. Zachowano oryginalny pomiar i punktację XNAV. W Rounds do B wszystkie badane odcinki są drożne, choć nagranie nadal omija wszystkie trzy punkty.

**Kontrola błędów.** Syntetyczne kafle o stykających się krawędziach bez portalu dały ujemny wynik w obu kierunkach, po dodaniu portalu dodatni. Przy przejściu między piętrami oddalonymi o 3 m test kończy się na innym wielokącie. W próbach eksportu Ardei na GOG i Adanosie nałożono ślad Walk na siatkę GuardCrate. W obu próbach 194 z 258 odcinków z ruchem przeszły, a 64 odrzucono z powodu przesunięcia przy dopasowaniu. Nie jest to dowód na błąd w grze, nagranie i siatka celowo pochodzą z różnych wersji świata.

**Planowana trasa XNAV na siatce Adanosa.** Panel PL/EN i `navigation cache --chain` pokazują w `plannedSegments[]` symulację przejścia w obie strony dla odstępów od przeszkód 0 i 35 cm. Studio sprawdza identyfikatory wybranych ścieżek, powierzchnię i drożność kolejnych odcinków do 10 cm w obu kierunkach. Przy wyborze innego połączenia zgłasza `otherPath`. Wyniki dotyczą zachowanych danych sesji i nie zmieniają trasy NPC.

| Kopia QA i odstęp | Długość | Punkty XNAV | Odcinki drożne w obie strony | Długość poza siatką w XZ |
|---|---:|---:|---:|---:|
| Rounds, 0 i 35 cm | 10,438 m | 3/3 | 108/108 | 0 cm |
| ShiftCrate, 0 cm | 14,444 m | 3/3 | 145/148 | 14,02 cm |
| ShiftCrate, 35 cm | 15,350 m | 3/3 | 159/159 | 0 cm |

Wyniki w tabeli są takie same dla każdego kierunku marszu. W Rounds użyto wcześniejszej wersji z kopii QA. Nowszy eksport projektu ma długość 10,462 m. Prosty odcinek A–B ma 9,288 m i również przechodzi kontrolę Detour w obie strony. Symulacja nie wykazała lokalnej blokady zaplanowanej drogi. Krótsza trasa jest możliwa, ale przyczyna pominięcia 3 punktów na nagraniu A → B pozostaje nieznana.

**Odstęp przy skrzyni.** Dodatkowo sprawdzono 72 przejścia ShiftCrate w pamięci, co 1 cm od 0 do 35 cm w obie strony. Wszystkie obejmowały 3 punkty. Przy 0–5 cm długość poza siatką malała z 14,02 do 2,08 cm. Próby 6–22 cm przeszły, przy 23 i 24 cm trasa ponownie wychodziła poza siatkę na 3,73 i 9,32 cm. Przy 25 cm długość trasy wzrosła z 14,580 do 15,237 m. Wszystkie próby 25–35 cm przeszły. Z tego powodu Studio podaje wynik dla konkretnego odstępu i zaleca ponowną kontrolę po przesunięciu ścieżki.

**Klasyczny G3.** `test_npc_trace.py --integration` na plikach czystego GOG i Adanosa potwierdził zgodność symulowanych śladów z XNAV dla Montera_Slave_02 (14/14) i Tukasha (16/16). W tej serii nie uruchamiano gier. Oba katalogi gry i kopie QA współdzielą lokalizację zapisów CP. Przed uruchomieniem klasyka potrzebny jest odseparowany profil Windows.

**Rounds bliżej skrótu.** Zmiana punktu wspólnego połączeń 3 i 4 na [82885, 4168, −5550] w pamięci. Przy starym wyborze obszaru pierwsza część mieściła się jeszcze na poprzednim kaflu, a druga wymagała nowego. Przez to Studio pomijało kontrolę całej trasy. Teraz przed zbudowaniem Recast sprawdza, czy da się objąć cały łańcuch jednym kaflem z zapasem 10 m. Dla dłuższych tras nadal może być potrzebny podział.

Po zapisie do pamięci i ponownym odczycie XNAV na GOG i Adanosie stara trasa XNAV ma 23,302 m i przecina 0/3 nowych punktów. Eksport ma 9,443 m. Lokalny Recast bez przystanków ma 9,325 m i przecina 3/3 w obie strony. Wszystkie trzy historyczne przejścia Diega z LongWatch (A → B → A) i PostTrace (B → A) również przecinają 3/3 po nałożeniu nowych obrysów z tolerancją końców 70 cm. Przy odstępach 0 i 35 cm dla obu kierunków 96/96 odcinków przechodzi kontrolę na tej samej archiwalnej siatce Adanosa. To dopasowanie geometrii do nagrań sprzed zmiany. Nie potwierdza użycia nowych identyfikatorów ani zgodności siatki Adanosa z klasycznym silnikiem.

**Rozbieżność wysokości przed korektą.** Na obu instalacjach przy limicie 40 cm lokalny Recast wykrył trzy błędy. Podejście B było o 40,89 cm poniżej siatki, ścieżka o 43,20 cm, a przejście w strefie o 65,06 cm. To pierwsze przekroczenia na poszczególnych odcinkach. Studio raportuje je w `connections[].offMeshDetails` jako `height` z wysokością, różnicą i limitem. Brak powierzchni pod współrzędnymi XZ oznacza osobno jako `outsideXZ`. Podgląd i ostrzeżenia eksportu PL/EN opisują sposób naprawy. Wstępny test na GOG odrzucił też [82910, 4160, −5500] oraz [82940, 4160, −5560] z powodu różnic na 322,70 i 267,65 cm trasy względem siatki Adanosa. Przy [82990, 4150, −5670] zostało 40 cm z wymaganych 90 cm promienia.

**Wysokość na granicy wielokątów.** Detour interpolował Y między końcami uproszczonej krawędzi. W punkcie XZ [83005,84 / −5680,11] wskazał 4105,93 cm, choć szczegółowa powierzchnia przejścia była na wysokości 4170,46 cm. Lokalny `navmesh.exe` sprawdza wysokość na wielokątach po obu stronach przejścia. Jeśli zaokrąglenie XZ wykluczy punkt z obu, dopuszcza odczyt z krawędzi wchodzącego wielokąta do 0,05 cm na oś. Zachowuje XZ i końce trasy. Nie szuka wysokości na innych piętrach ani nie koryguje przebiegów z pamięci podręcznej Adanosa.

Wariant zmieniający wszystkie wysokości pośrednie odpadł, bo w próbie z ladą przesunął wejście B o 32,32 cm od granicy strefy przy limicie 5 cm. Korekta działa po przekroczeniu wartości wspinania pomniejszonej o jedną pionową komórkę Recast (zwykle 40 − 5 = 35 cm). Zapas uwzględnia przesunięcie pionowe wierzchołków szczegółowej siatki względem wielokątów Detour. Na sztucznym grzbiecie o wysokości 2 m z drugim piętrem 3,5 m wyżej sprawdzono 19 tras w obu kierunkach. Wszystkie 308 punktów pozostało na dolnym poziomie, z maksymalną różnicą 38,82 cm względem trójkątów Recast. Test dotyczy punktów trasy. Odcinki między nimi nadal wymagają osobnej kontroli.

**Weryfikacja końcowa Rounds.** Po `python -B build_navmesh.py` przeszły `python -B test_navmesh.py` oraz na GOG i Adanosie `python -B test_native_navigation.py --ridge --contours` i `python -B test_native_navigation.py --integration`. W obu katalogach odczytano 9,532 m XNAV, 9,519 m Recast w obie strony i puste `offMeshCm` dla obu połączeń badanego wariantu. Po korekcie nadal 3/3 punkty pasują do każdego z trzech historycznych przejść. Na archiwalnej siatce Adanosa 97/97 odcinków przechodzi w obu kierunkach przy 0 i 35 cm. Zapas nowej strefy wynosi 26,61 cm. Kontrole wcześniejszych przypadków zachowały odchylenie 4,90 cm przy ladzie oraz ostrzeżenie `outsideXZ` przy sztucznym pniu 50 cm w [87937,0 / 5144,6 / −10108,0]. Po ponownym eksporcie starszego projektu możliwa jest zmiana wysokości pośrednich punktów lub obszaru Recast. Zweryfikować podgląd przed wdrożeniem.

**Skrzynia na skrócie.** Wariant Rounds z punktem pośrednim [82885, 4168, −5550]. W pamięci umieszczono kopię `g3_object_crate_01` w [83125, 4080, −5800], skala 1,1, obrót 0°. Nałożenie bryły na archiwalne pozycje Diega dało przecięcie na 41,06 cm w drodze do B oraz na 109,06 i 108,86 cm w powrotach. Pomiar dotyczy linii śladu i bryły skrzyni. Różnice wysokości na zboczu przekraczają próg 65 cm dla całego przejścia, więc samo porównanie dysków nie potwierdza obejścia przez NPC.

| Symulacja w obie strony | Bez skrzyni | Ze skrzynią | Odstęp od bryły w XZ | Odstęp od NegCircle |
|---|---:|---:|---:|---:|
| Lokalny Recast | 9,519 m | 10,491 m | 48,84 cm | 2,84 cm |
| XNAV z NegCircle | 9,532 m | 10,448 m | 48,70 cm | 3,28 cm |
| XNAV z NegCircle i odstępem 35 cm | 9,532 m | 23,302 m | 105,05 cm | 69,97 cm |

Wyniki zgodne na plikach GOG i Adanosa. Recast odrzucił skrót po prostej i przeszedł przez 3/3 punkty. Po uwzględnieniu dodatkowych 35 cm XNAV wybrał starą ścieżkę w obu kierunkach. Koło z pliku ma promień 117,92 cm i wychodzi poza bryłę skrzyni. Powiększenie o promień NPC jest próbą ostrożnościową. Na tej podstawie nie można twierdzić, że silnik dodaje taki sam zapas.

**Zmiany w Studio.** Podgląd i raport eksportu porównują `routeChecks[].withCircles` z `withClearance` dla promienia NPC z projektu. Flaga `lostPlan` wskazuje utratę wcześniej drożnej planowanej trasy osobno dla obu kierunków. Gdy przejście nadal prowadzi planowanymi ścieżkami, `surface` sprawdza odcinki wraz z obejściem co najwyżej co 5 cm. Przy kilku kaflach lub przekroczeniu 1 km albo 10 000 punktów raport wyjaśnia pominięcie kontroli. Test nie zmienia kół ani zapisanych tras. Przy przecięciu wejścia ze strefą zakazaną Studio podaje numer i stronę połączenia, XYZ obu końców, ID strefy i identyfikatory blokad zawierających punkt.

**Kontrole ujemne.** W obu katalogach skrzynia [83125, 4070, −5800] w skali 0,85 doprowadziła do wejścia A [83120, 4077, −5913] w blokadzie `C77D47A30B428F589172B1B67692221B00000000`. W [83150, 4070, −5820] przy skali 1,1 XNAV już bez dodatkowego zapasu korzystał z wcześniejszej drogi 23,302 m, więc `lostPlan` pozostało fałszywe. W GOG próbne zwiększenie obrysu dla samego Recast do 118 cm wokół [83126, 4080, −5800] przywracało plan przy 35 cm, ale dojście A wychodziło poza siatkę. Zwykła maska o tym promieniu wywołała odchylenie wejścia 28,63 cm przy limicie 5 cm. Nie wprowadzono automatycznej zmiany obrysu.

**Mniejsza skrzynia w symulacji.** W dodatkowej próbie na obu instalacjach ustawiono tę samą kopię w [83160, 4070, −5850], skala 0,65, obrót 90°. Po nałożeniu jej bryły na trzy wcześniejsze ślady Diego w środku wypadało odpowiednio 35,67, 77,30 i 77,08 cm śladu. To porównanie geometryczne. W trakcie nagrywania tych śladów skrzyni tam nie było.

XNAV zachował obie nowe ścieżki w obu kierunkach. Długość zmieniła się z 10,300 do 10,302 m po dodaniu 35 cm. Odległość od koła wyniosła 35,91 cm, od obrysu skrzyni 58,95 cm. Recast zablokował skrót po prostej i przeszedł przez 3/3 punkty na trasie 10,447 m z odstępem 61,96 cm od skrzyni. Mimo `lostPlan=false` kontrola `withClearance` wykazała dwa problemy na obu zestawach danych.

| Kierunek | Pierwszy punkt z problemem w cm | Wynik kontroli powierzchni |
|---|---|---|
| A → B | [83155,1 / 4070,1 / −5956,7] | `outsideXZ` · punkt leży poza obrysem siatki |
| B → A | [82872,7 / 4137,2 / −5500,7] | `height` · trasa leży 40,59 cm poniżej powierzchni przy limicie 40 cm |

### Start NPC a wejście na ścieżkę

W 40 kombinacjach na danych GOG sprawdzono 10 punktów startowych i 4 zakręty. Sześć kombinacji zachowało plan z odstępem i przeszło kontrolę powierzchni obu połączeń w obu kierunkach. Do testu `python -B test_native_navigation.py --ridge` wybrano wejście [83170, 4080, −5978], zakręt [82815, 4170, −5570], B [82731, 4099, −5173] i mniejszą skrzynię z poprzedniej próby. Punkt rutyny A pozostał w [83250, 4080, −5943].

| Początek w symulacji | XNAV z odstępem 35 cm | Lokalny Recast | Punkty po kolei na Recast | Największy zmierzony odstęp XZ |
|---|---|---|---|---|
| Wejście na ścieżkę | 9,656 m | 9,573 m | 3/3 | 56,59 cm |
| A z rutyny Diego | 10,429 m | 9,600 m | 0/3 | 204,34 cm |

Wyniki są zgodne w obu kierunkach na danych GOG i Adanosa. Dla A z rutyny XNAV przecina 3/3 punkty. Próbka [82974,1 / 4142,1 / −5779,9] leży najdalej od linii Recast w rzucie z góry. Najbliższy punkt Recast ma XZ [83130,5 / −5648,5]. Recast omija obie ścieżki, ale przecina wnętrze środkowej strefy na długości 9,84 cm. Wynik 0/3 w kolejności nie oznacza braku wszystkich przecięć.

Prosta A–B przecina 50,91 cm bryły skrzyni. Kontrola bez skrzyni wykazała, że Recast już wcześniej nie szedł po prostej. Odległość od obrysu wynosiła 15,11 cm przed dodaniem skrzyni i 22,67 cm po jej dodaniu. XNAV z odstępem zachował 56,29 cm. Dla Recast jest to mniej niż promień 35 cm. Żadna z tych wartości nie potwierdza kolizji ani decyzji NPC w grze.

**Dokładność kontroli.** Na trójkątach Recast zapisanych jako float32 obliczanie macierzy odwrotnej w tej samej precyzji zgłaszało 6 przerw o łącznej długości zaokrąglonej do 0,00 cm. Test dwóch przyległych trójkątów odtworzył błąd. Po przejściu na float64 przy obliczaniu przecięć obie trasy mają 0 przerw na 11 odcinkach i 0 z 12 punktów poza powierzchnią przy limicie 40 cm. Rzeczywista luka 10 cm między trójkątami nadal jest wykrywana.

**Studio i CLI.** Raport PL/EN i `recast.forward.observation` oraz `recast.reverse.observation` podają największą zmierzoną odległość poziomą od próbek XNAV z promieniem NPC do linii Recast. Odstęp próbek wynosi maksymalnie 10 cm. Pomijane są obszary końcowe używane w analizie nagrań. Pole pojawia się po przejściu kontroli powierzchni i porównaniu tras. `navigation preview --chain N --start X Y Z --end X Y Z` przeprowadza dodatkową próbę dla pozycji NPC w `routeChecks[N-1].custom` bez zmiany punktów projektu. W zweryfikowanym wdrożeniu Studio czyta aktywne warstwy i pomija kontrolę sprzed edycji.

**Próba CLI na zapisanych projektach.** Dla `qa/ArdeaPosts/BeliarRoundsClassic.json` i `BeliarRoundsAdanos.json` wykonano `navigation preview --chain 2 --start 83170 4080 -5978 --end 82731 4099 -5173`. To pierwotne projekty bez nowej skrzyni. W podglądzie obu źródeł A → B lokalny Recast miał 9,398 m i 1/3 punktów w kolejności, a największy zmierzony odstęp od XNAV wynosił 167,65 cm. Oddzielny odczyt wcześniejszego wdrożenia `BeliarQA/Rounds/Gothic 3` dał 9,398 m, 1/3 i 163,82 cm. Wynik pochodzi z aktywnych warstw. Pliki projektów porównano bajt po bajcie przed próbą i po niej. Nie wykryto zmian.

### Wpływ pojedynczej przeszkody

**Nowa kontrola CLI.** Do `navigation preview --chain N --start X Y Z --end X Y Z` można dodać `--obstacle-id UUID` lub identyfikator CP. Studio przelicza ten sam obszar z wybraną instancją i po pominięciu tylko jej w pamięci. Ustawienia terenu, maski i pozostałe modele są wspólne. Kontrola uwzględnia odcinki między próbkami na obu powierzchniach. `custom.obstacleTrial.recastBoxResult` ocenia w każdym kierunku przecięcie kontrolne z bryłą 3D i zapas w XZ po dodaniu modelu. Jest to test Recast. Dla XNAV z promieniem NPC sprawdzić osobno `obstacleTrial.xnav`, `withClearance` i identyfikatory ścieżek. Brak pojedynczej bryły, niedostępna trasa lub wyjście poza powierzchnię nie dają wyniku `cleared`.

**Rounds.** Wstępny przegląd 384 kombinacji na GOG dał 28 ustawień z przecięciem wcześniejszej trasy Recast i trzech historycznych przejść Diego na długości co najmniej 5 cm oraz z zapasem przy A. Po zmianie zakrętu każdą próbę kontrolną trzeba liczyć od nowa, bo zmienia się środek kafla. Test `python -B test_native_navigation.py --crate-control` odbudowuje XNAV i warstwy w pamięci oraz niezależnie porównuje długość przejścia z geometrią przed utworzeniem kopii.

Wybrane ustawienie zachowuje A [83250, 4080, −5943], wejście [83170, 4080, −5978], zakręt [82755, 4188, −5650] i B [82731, 4099, −5173]. Kopia skrzyni `fee934f0-ae48-48f0-ac50-6922c72db4f3` ma pozycję [83170, 4069, −5825], skalę 0,85 i obrót 0°. Nałożenie tej bryły na ślady LongWatch i PostTrace daje odpowiednio 85,59, 52,60 i 52,52 cm wewnątrz. Skrzyni w tym miejscu nie było podczas nagrywania.

| Pomiar dla obu kierunków na obu instalacjach | Długość | Wewnątrz bryły | Odstęp poziomy od bryły |
|---|---|---|---|
| Recast bez skrzyni | 9,500 m | 88,18 cm | 0 cm |
| Recast ze skrzynią | 10,283 m | 0 cm | 63,36 cm |
| XNAV z promieniem 35 cm | 10,881 m | 0 cm | 74,02 cm |

W obu kierunkach skrót po prostej był dostępny wyłącznie w próbie bez skrzyni. Wszystkie trzy trasy przeszły ciągłą kontrolę powierzchni. Brakujących modeli było 0. XNAV zachował 3/3 punkty. Po dodaniu skrzyni Recast ominął środkową strefę i ścieżkę przy B. W kolejności od A zaliczył 1/3, a od B 0/3. Największy zmierzony odstęp XZ wyniósł 144,19 cm, próbka XNAV [82750, 4169, −5560], najbliższy punkt Recast [82881 / −5499,8].

**Wrażliwość na start.** Dla każdej wartości d = 5, 15, 35 cm sprawdzono 9 kombinacji −d, 0, +d na osiach X i Z pozycji A, z niezmienionym B. Na każdej instalacji w każdym kierunku odpowiednio 9/9, 8/9 i 6/9 spełniło łącznie wymagania przecięcia kontrolnego, odstępu od bryły, powierzchni trzech tras, zgodności końców, zachowania planu XNAV i rozróżnienia przebiegów. Niepowodzenia dla ΔXZ [−15, +15], [−35, 0], [−35, +35] i [0, +35] dotyczą kontroli planu z końcami. W [−35, +35] nie przeszła też ciągła kontrola Recast po edycji. Nie zmieniano tolerancji.

**Kontrola starszego wdrożenia.** W zweryfikowanym GuardCrate uruchomiono `navigation preview --chain 1 --start 88540 5158 -10058 --end 87335 5062 -10186 --obstacle-id ec3bb45f-ed3e-45c1-8c31-f7ecc00ed14d` z projektem `qa/ArdeaGuardCrate/BeliarWalkClassic.json`. Lokalna trasa bez przeszkody przecinała bryłę na długości 54,84 cm. Ze skrzynią odstępy Recast wyniosły 151,39 i 41,60 cm, XNAV 72,23 cm w obu kierunkach. Kontrole powierzchni przeszły. Są to obliczenia edytora dla wcześniejszego wdrożenia, oddzielne od historycznego nagrania i siatki Adanosa. Projekt po próbie był identyczny bajt po bajcie.

**Dodatkowe ustawienia.** W GOG wariant [83154, 4075, −5790] przy skali 0,8 i obrocie 0° zwrócił `belowRadius` w obu kierunkach z odstępem Recast 33,31 cm przy promieniu 35 cm. Wariant [83142, 4079, −5805] w skali 0,75 przy obrocie 90° na obu instalacjach zachował plan z końcami we wszystkich przesunięciach. Pełne wyniki to 9/9, 7/9 i 6/9 na kierunek. Przy 15 cm dwa przejścia XNAV wychodziły poza powierzchnię, przy 35 cm trzy, w tym w jednym przypadku nie było już przecięcia kontrolnego. Dla dokładnego A wcześniejsza trasa przecinała bryłę na długości 85,36 cm i po zmianie miała 66,99 cm odstępu. Zachować pierwszy wariant [83170, 4069, −5825] w teście regresji.

### Rounds — ustawienie skrzyni na zboczu

Zachowano punkty warty A [83250, 4080, −5943] i B [82731, 4099, −5173]. Początek pierwszego połączenia jest w [83170, 4080, −5978], załamanie w [82755, 4188, −5650]. Kopia skrzyni `fee934f0-ae48-48f0-ac50-6922c72db4f3` ma pozycję [83110, 4093, −5785], skalę 0,8, yaw 0°, pitch −9,7° i roll −18,5°. Wariant poziomy przy Y = 4085 dawał na narożnikach od −38,92 do +8,96 cm. Po dopasowaniu wszystkie dziewięć próbek dolnej ściany jest od 0,30 do 9,24 cm pod gruntem. W CLI `navigation preview --chain … --obstacle-id …` zwraca je jako `custom.obstacleTrial.terrainSamples`. Kontrola dotyczy terenu i jednej bryły pudełkowej. Nie ocenia podparcia przez inne modele.

| Początek i koniec próby | Zaliczenia na kierunek | Najkrótsze przecięcie kontrolne | Najmniejszy odstęp Recast | Najmniejszy odstęp XNAV |
|---|---:|---:|---:|---:|
| A ±5 cm w X i Z, stałe B | 9/9 | 73,42 cm | 50,78 cm | 67,62 cm |
| A ±15 cm w X i Z, stałe B | 9/9 | 48,74 cm | 43,81 cm | 67,62 cm |
| A ±35 cm w X i Z, stałe B | 9/9 | 0,83 cm | 42,33 cm | 67,62 cm |
| Pary z LongWatch i PostTrace, sprawdzone w obie strony | 3/3 | 72,24 cm | 50,49 cm | 67,62 cm |

Wyniki identyczne na obu instalacjach. Dla każdej osi sprawdzono przesunięcie ujemne, zero i dodatnie. Wymagano m.in. pokrycia trzech tras przez siatkę, przejścia XNAV przez trzy punkty bez przesunięcia końców, odróżnialnej trasy Recast oraz odstępu 35 cm po edycji. Oryginalne ślady z nagrań przecinają hipotetyczną bryłę na długości 62,08, 52,25 i 52,08 cm. Test `python -B test_native_navigation.py --crate-control` zachowuje wcześniejszy przypadek graniczny, sprawdza nową podstawę i obie strony trzech par w XNAV. Pełny pomiar przesunięć wykonano osobno w pamięci. Przecięcie 0,83 cm jest zbyt małe do wiarygodnej oceny przy zaokrągleniu nagrania do centymetrów.

**Wysokość nad gruntem.** Przy każdym punkcie podstawy raport zawiera też `topXYZ` oraz `topDeltaYcm` dla górnej ściany. Na zboczu rozpiętość bryły w osi Y wynosi 91,49 cm, ale dziewięć próbek jej górnej powierzchni ma od 44,81 do 54,44 cm nad terenem. Część silników może pozwalać na wejście na taki obiekt. Sam wymiar obwiedni nie wystarcza do wybrania przeszkody testowej.

**Zmiana wysokości stopnia.** Na obu instalacjach sprawdzono w pamięci przejście A–B i B–A w lokalnym Recast przy promieniu 35 cm i nachyleniu 45°. Każdy wariant bez skrzyni pozwalał przejść po prostej. Wszystkie poniższe wyniki dotyczą obliczeń Studio. Własny generator Studio oznacza trójkąty obiektów jako niedostępne. Nie wiadomo, czy Adanos tak samo potraktuje tę skrzynię.

| Wysokość NPC / stopień | Długość bez skrzyni | Ze skrzynią A–B / B–A | Odstęp A–B / B–A | Poza siatką A–B / B–A |
|---|---:|---:|---:|---:|
| 180 / 40 cm | 9,500 m | 10,298 / 10,298 m | 50,78 / 50,78 cm | 0 / 0 cm |
| 190 / 40 cm | 9,500 m | 10,298 / 10,298 m | 50,78 / 50,78 cm | 0 / 0 cm |
| 190 / 55 cm | 9,493 m | 10,380 / 9,591 m | 65,51 / 40,66 cm | 0 / 106,48 cm |
| 190 / 65 cm | 9,536 m | 10,228 / 10,228 m | 54,11 / 54,11 cm | 0 / 0 cm |

**Powrót przy 55 cm.** Wszystkie 11 zakwestionowanych próbek na 100 leży w rzucie trójkątów. Odcinek interpolowany między punktami Detour przecina zbocze. Maksymalna różnica wynosi −60,009 cm przy XYZ [83056,690 / 4106,332 / −5533,263], wysokość siatki 4166,341 cm. Łącznie 12 odcinków z przerwą. Raport `surface.heightMismatch` podaje liczbę próbek i największą różnicę względem najbliższego piętra. Dostępny w CLI i panelu śladu oraz planowanej trasy na siatce Adanosa w PL/EN. Nie zmieniano kryteriów zaliczenia.

**Pełny eksport do pamięci.** Dla każdej instalacji wykonano `python -B test_compatibility.py --ardea classic --posts --timed-return --observed-crate ../BeliarQA/Rounds/LongWatch/npc.tsv --slope-crate` z odpowiednim `GOTHIC3_DIR` i zamianą `classic` na `adanos` w drugiej próbie. Oba testy przeszły. Po załadowaniu warstw z pamięci porównano bryłę, NegCircle, oba punkty warty, rutynę, cztery ścieżki, dwie strefy i edycję 104 wierzchołków terenu. Dla marginesów 0 i 35 cm droga do A ma 98,774 m, a A–B i B–A po 10,825 m z odstępem 67,62 cm. Symulacja Hamlara w PL/EN wymaga jabłka i przyznaje 100 PD tylko raz. W klasyku dodatkowo potwierdzono zachowanie 4591 dialogów AB, w tym 61 różnic. Oryginalny projekt oraz rozmiary i czasy modyfikacji plików Data pozostały zgodne. Nie zapisano projektu próbnego, nie instalowano warstw i nie uruchamiano gry.

### Wyższa skrzynia na zboczu w Rounds

**Jednoczesna zmiana obu końców.** Sprawdzono lokalny układ dwóch połączeń z początkiem [83170, 4080, −5978] i zakrętem [82755, 4188, −5650]. W każdej próbie do X i Z obu posterunków niezależnie dodawano −d, 0 lub +d. Na każdej kopii dla każdej wielkości przesunięcia przeszło 81/81 par w każdym kierunku. Sprawdzono, czy trasa bez przeszkody przecinałaby jej bryłę, czy po zmianie jest 35 cm odstępu, podparcie obu tras Recast i XNAV oraz trzy punkty przejścia XNAV. Nie mierzono zachowania NPC w silniku.

| Przesunięcie | Najkrótsze przecięcie kontrolne | Najmniejszy odstęp Recast | Najmniejszy odstęp XNAV |
|---|---:|---:|---:|
| ±15 cm | 72,67 cm | 39,46 cm | 68,60 cm |
| ±35 cm | 0,73 cm | 37,90 cm | 68,60 cm |

Przy przesunięciu obu posterunków o [+35, +35] w XZ kontrolna trasa ledwie zahacza o narożnik. Sam brak kolizji z takim początkiem i końcem jest słabym dowodem obejścia. Dla kolejnego nagrania porównać z trasą kontrolną od tych samych rzeczywistych pozycji. Test `python -B test_native_navigation.py --rounds-endpoints` odtwarza trzy pary skrajne w obie strony i przeszedł dla GOG oraz kopii Adanosa. Osobny eksperyment GOG z zakrętem [82885, 4168, −5550] z wariantu bez skrzyni oraz przesuniętym początkiem dał 0/81 poprawnych tras XNAV dla każdej wielkości przesunięcia 5, 15 i 35 cm w obu kierunkach. Nie łączyć wyników tych dwóch układów.

Pierwsze ustawienie `g3_object_crate_04` przy [83124, 4092, −5780] odpada. Przy jednej z trzech par pozycji z nagrań kontrola podparcia XNAV zawiodła w obu kierunkach. Drugie ustawienie przy [83130, 4091, −5786], skala 0,9, yaw 60°, pitch −6,3°, roll −19,3°, ma podstawę zagłębioną o 0,64–5,09 cm. Wszystkie dziewięć próbek górnej ściany jest ponad stopniem 65 cm. CLI w `custom.obstacleTrial.stepClearance` porównuje je ze stopniem wybranego profilu. Brak pomiaru gruntu liczy osobno.

Na każdej instalacji zbadano obie strony i trzy wielkości przesunięcia A w osiach X i Z. Wymagano m.in. pokrycia siatką, przecięcia bryły przez trasę kontrolną, minimum 35 cm odstępu po zmianie, kompletu trzech punktów XNAV i odróżnialnej trasy Recast. Wyniki minimalne w cm dla każdego kierunku są identyczne.

| Początek i koniec | Zaliczone na kierunek | Przecięcie kontrolne Recast | Odstęp Recast | Odstęp XNAV |
|---|---:|---:|---:|---:|
| A ±5 cm, B | 9/9 | 90,73 | 40,62 | 68,60 |
| A ±15 cm, B | 9/9 | 81,51 | 40,62 | 68,60 |
| A ±35 cm, B | 9/9 | 26,51 | 40,62 | 68,60 |
| Pary z LongWatch i PostTrace | 3/3 | 91,08 | 39,79 | 60,44 |

Same historyczne ślady przecinają hipotetyczną bryłę na długości 23,87, 24,98 i 25,00 cm. Dodatkowa symulacja Studio dla NPC 190 cm ze stopniem 65 cm na A–B i B–A dała 9,536 m bez skrzyni, 9,958 m ze skrzynią, 46,52 cm odstępu i 0 odcinków poza siatką. Recast Studio traktuje obiekty jako niedostępne. Te pomiary nie rozstrzygają, jak zachowa się Diego w silniku.

**Dojście do pierwszego posterunku.** W nagraniu LongWatch pierwsze wejście w promień 70 cm od A nastąpiło po 102,841 s. Odstęp poziomy wcześniejszego śladu do hipotetycznej skrzyni wynosi minimum 161,65 cm. W PostTrace Diego dotarł najpierw do B po 80,964 s, z odstępem 361,25 cm. W tym drugim nagraniu dopiero powrót B → A przeciąłby skrzynię. Oba nagrania pochodzą z wcześniejszej wersji bez tej przeszkody.

**Eksport i ponowny odczyt w pamięci.** W katalogu G3Studio użyto `python -B test_compatibility.py --ardea classic --posts --timed-return --observed-crate ../BeliarQA/Rounds/LongWatch/npc.tsv --high-crate` przy `GOTHIC3_DIR=V:\TestyG\Gothic 3`. Dla `V:\RisenDev\Gothic 3` użyto `--ardea adanos`. W obu testach przy marginesach 0 i 35 cm dojście XNAV do A miało 98,700 m, zaś przejścia A → B i B → A po 10,751 m z odstępem 68,60 cm od bryły. Sprawdzono cztery ścieżki, dwie strefy, NegCircle, obróconą bryłę, rutynę, zmianę 104 wierzchołków i zadanie Hamlara w PL/EN z jednorazową nagrodą 100 PD. Na GOG zachowano 4591 dialogów AB, w tym 61 różnic.

Obie próby zakończyły się zgodnością projektu i wykazu plików Data. Wariant `--high-crate` wyklucza `--save-walk` i `--slope-crate`. Przeszły też `test_native_navigation.py --crate-control` na obu instalacjach, testy widoku PL/EN, CLI, nawigacji, śladów NPC, oświetlenia, wdrożeń i kontroli wydania. Weryfikacja Walk, SharedCrate, GuardCrate, ShiftCrate i Rounds zwróciła pięć razy `verified=True`. Bez uruchamiania gry, wdrożenia nowych warstw i paczki wydania.

### Dlaczego przesunięcie A zmienia wynik w Rounds

Test `python -B test_native_navigation.py --crate-control` przeszedł na GOG i Adanosie w obu kierunkach dla A i dla ΔXZ [−35, +35]. W raporcie planowanej trasy na siatce z sesji Adanosa Studio pokazuje również przyczynę przesunięcia końca, jeśli XNAV ją zwrócił. Przekazywanie przyczyny i jej prezentację w PL/EN sprawdzono na danych testowych.

Na danych obu instalacji zbadano wariant [83170, 4069, −5825] w skali 0,85. Współrzędne A to [83250, 4080, −5943]. Przy promieniu NPC 35 cm wszystkie cztery problematyczne pozycje A wchodzą w wielokąt opisany na powiększonym NegCircle skrzyni. Dla ΔXZ [−15, +15], [−35, 0], [−35, +35], [0, +35] przesunięcia XNAV do dostępnego obszaru wynoszą odpowiednio około 4,8, 1,7, 32,6 i 13,1 cm. Przy zerowym promieniu tylko [−35, +35] wymaga korekty. Punkt leży w NegZone i przesuwa się o 11,73 cm. Raport `blockedDetails` pokazuje obie przyczyny przy 35 cm, warstwę NavZone, pozycję przed korektą i po niej, osobno dla każdego kierunku.

**Krawędź Recast.** Dla [−35, +35] w obie strony 6 ze 103 próbek jest poza siatką na długości 57,07 cm. Największa odległość od krawędzi w XZ to 0,000192 cm. Najbliższy punkt na krawędzi zapisany jako float32 daje identyczne X i Z jak koniec trasy przy A. Po podstawieniu dokładnego punktu i ponownym sprawdzeniu całej trasy `surface.endpointRounding` pokazuje 0 przerw w obu kierunkach. Ścisły wynik `recastBoxResult` pozostaje `offMesh`. Ta próba dotyczy lokalnej symulacji Detour i nie koryguje XNAV, nagrań ani geometrii.

**Porównanie z wcześniejszymi nagraniami.** Trzy próbki przy przekroczeniu granicy 70 cm od A w LongWatch i PostTrace to [83221, 4071, −5888], [83201, 4073, −5899] i [83199, 4074, −5898]. Ich pozycje wypadają 10,6–12,9 cm wewnątrz hipotetycznego NegCircle już przy zerowym promieniu agenta. Z promieniem 35 cm XNAV przesuwa je o około 45,9, 47,6 i 49,0 cm. To próbki z przejść Diego sprzed dodania tej skrzyni. Nie wyznaczają jego dokładnych miejsc postoju i nie potwierdzają reakcji na przeszkodę w grze.

### Materiały w prognozie cieni obiektów

W odczytanych tabelach właściwości XSHMAT nie znaleziono jawnej flagi dwustronności. Studio uwzględnia teraz `BlendMode` w prognozie oświetlenia obiektów przed i po edycji. Powierzchnie `AlphaBlend` (2) i `Brighten` (7) przepuszczają światło. Pozostałe materiały, w tym `Masked`, oraz nierozpoznane grupy zachowują przesłanianie. Filtr działa na częściach modelu i zachowuje numery trójkątów potrzebne do odczytu UV. W podglądzie PL/EN i CLI lista `blockTrial.shadowMaterials` opisuje obszar obliczeń. Nie jest listą trafień pojedynczego promienia. Bez zmian w prognozie gruntu, zapisanych XLMP, projektach i instalacjach.

**Odczyt materiałów.** `python -B test_lighting_masks.py --g3dit` potwierdził 1149 trybów w GOG i 1298 w Adanosie oraz 97 i 104 maski. g3dit nie obsługuje klasy w `g3_lightstreaks_01.xshmat`. Studio odrzuciło 16 materiałów Adanosa z niespójną długością. W obu instalacjach brakuje tekstury pióra. W badanych modelach rzucających cień zidentyfikowano dziesięć materiałów z trybami 2 i 7. Brak danych potwierdzających działanie trybu 8, więc zachowano dotychczasowe przesłanianie.

**Porównanie pełnych bloków.** W pięciu standardowych sektorach `python -B test_lighting.py --blocks --opaque` nie zmienił wyniku. Dlatego `--blocks --opaque-targets` porównuje także sektory ze światłami blisko korzeni, pajęczyn i kryształów. Obejmuje również modele występujące jeden raz. Dla każdej instalacji sprawdzono 60 położeń, 12 427 bloków i 270 911 pikseli w 11 sektorach. Cztery ostatnie sektory wydzielono do kontroli po pierwszych siedmiu. Instalacje zawierają wspólne zasoby, więc zgodność obu wyników nie podwaja liczby niezależnych próbek.

| Porównanie z plikami XLMP na każdej instalacji | Bez filtra | Z filtrem |
|---|---:|---:|
| Błędy RGB powyżej 1 na kanał | 107 068 | 94 134 |
| Błędy RGB w czterech dodatkowych sektorach | 21 094 | 17 069 |
| Niezgodna alfa | 28 619 | 24 319 |
| Brakujące bloki | 498 | 313 |
| Nadmiarowe bloki | 75 | 78 |

Zmiana poprawiła 13 246 pikseli RGB i pogorszyła 312. Test wywołania Studio z parametrem `fullTiles` przeszedł na obu instalacjach dla magazynu w Ardei i fragmentu lochu `87f15868-403b-4d43-b818-ed04547365e1`. Przy przesunięciu lochu o 50 cm w osi X raport rozpoznał `g3_nature_decal_spiderweb_01_a.xshmat` jako AlphaBlend i wykazał zmianę 188 z 198 bloków. To prognoza w pamięci. Nie sprawdzono obrazu w grze. Nadal obowiązuje blokada eksportu prognozy XLMP.

**Kolory wierzchołków.** W tych samych sektorach sprawdzono 303 948 wierzchołków bez przypisanej tekstury XLMP na 261 obiektach każdej instalacji. Przy stałej pierwszej regule mieszania kolorów błędy powyżej 1 na kanał spadły z 76 517 do 35 158. Poprawiono 41 707 próbek, pogorszono 348. Z samego sektora `x75000y0z-5000` pochodzi 28 527 poprawionych próbek. Wyniku nie można przenosić na całą mapę. Test odtwarza `python -B test_lighting.py --blocks --opaque-vertices`.

**Oświetlenie i cienie.** `python -B test_lighting.py --blocks --faces` porównał standardowe odrzucanie jednej strony trójkątów przeszkód z uwzględnianiem obu stron. Teren w obu próbach był dwustronny. Zachowano te same promienie, interpolację i zapas głębokości 25 cm. Na każdej instalacji sprawdzono 280 par położeń i 24 866 bloków XLMP z pięciu sektorów. Symulacja w pamięci, bez zapisu do gry.

| Miara | Obecny wariant | Obie strony przeszkód |
|---|---:|---:|
| Błędne piksele RGB GOG, tolerancja 1 | 128 067 | 129 933 |
| Błędne piksele RGB Adanos, tolerancja 1 | 128 091 | 129 957 |
| Niezgodna alfa na każdej instalacji | 56 200 | 60 301 |
| Brakujące bloki na każdej instalacji | 506 | 528 |
| Nadmiarowe bloki na każdej instalacji | 282 | 282 |

Na każdej instalacji poprawiło się 61 pikseli RGB, pogorszyło 1927. Wśród bezpośrednio próbkowanych miejsc z zapisaną alfą różną od zera i jednym źródłem rzucającym cień wynik pogorszył się w każdym paśmie kąta do normalnej. Przy 60–90° przybyły 242 błędy na 68 437 próbek, przy 30–60° 293 na 70 442, przy 0–30° 32 na 28 564. Zachować bieżące odrzucanie ścian.

**Które materiały zmieniają cień.** Próba `python -B test_lighting.py --blocks --opaque-targets` z opcją `--opaque-mode 2`, `--opaque-mode 7` lub bez tej opcji. Na każdej instalacji otrzymano te same wyniki dla 60 obiektów w 11 sektorach, 12 427 bloków i 270 911 porównanych pikseli. Błąd RGB oznacza różnicę powyżej 1 na dowolnym kanale.

| Materiały przepuszczające światło w symulacji | Błędy RGB | Błędy alfa | Brakuje bloków | Nadmiar |
|---|---:|---:|---:|---:|
| Żadne z tych dwóch | 107 068 | 28 619 | 498 | 75 |
| AlphaBlend (2) | 94 146 | 24 319 | 313 | 78 |
| Brighten (7) | 107 059 | 28 619 | 498 | 75 |
| Oba tryby | 94 134 | 24 319 | 313 | 78 |

Trzy dodatkowe bloki pojawiają się przy AlphaBlend. Przywracano zasłanianie przez pojedynczy materiał, pozostawiając resztę sceny bez zmian. W każdym przypadku maksimum pochodzi z bezpośredniej próbki powierzchni. Wynik dotyczy symulacji XLMP w pamięci, bez zapisu do gry.

| Model, grupa / blok | Szczyt RGB przed → po | Materiał przywracający poprzedni szczyt |
|---|---:|---|
| Myrtana Dungeon V02 S01 03, 3 / 94 | 0 → 11 | `g3_nature_decal_spiderweb_01_a.xshmat` lub `g3_nature_decal_spiderweb_02_a.xshmat` |
| Myrtana Dungeon SP01 S07 01, 4 / 25 | 5 → 11 | `g3_nature_tree_root_01_e.xshmat` |
| Nordmar Dungeon SP12 S02 01, 0 / 13 | 0 → 12 | `g3_nature_decal_spiderweb_01_a.xshmat` |

**Próg jasności.** Na tej samej próbie GOG i Adanosa przy włączonym filtrze obu materiałów sprawdzono wyższe progi przez ponowne zbudowanie bloków. Wyniki zgadzają się z szybką oceną maksimum RGB w raporcie obiektu (`blockTrial.higherThresholds`). Każdy próg porównano z 11/255.

| Próg | Usunięte nadmiarowe | Utracone obecne w pliku | Nadal brakuje | Nadal nadmiarowe |
|---|---:|---:|---:|---:|
| 11/255 | 0 | 0 | 313 | 78 |
| 12/255 | 13 | 53 | 366 | 65 |
| 13/255 | 22 | 134 | 447 | 56 |

Pozostawić 11/255. Podniesienie progu do 13 usuwa wszystkie trzy opisane nadmiarowe bloki, ale łączna liczba rozbieżności rośnie z 391 do 503. Zgodność obecności bloku nie gwarantuje zgodności koloru.

**Częściowa przepuszczalność AlphaBlend.** `python -B test_lighting.py --blocks --blend-alpha` mierzy wpływ alfy z bezpośrednio podłączonej tekstury diffuse bez osobnego wejścia krycia. Dla każdej z czterech próbek cienia uwzględnia kolejne przecięcia między lampą a odbiornikiem, filtrację dwuliniową na poziomie 0 i iloczyn przepuszczalności. Na obu instalacjach uzyskano identyczne wyniki dla 60 obiektów w 11 sektorach, 12 427 bloków i 271 100 pikseli bazowej symulacji. W tej próbie bazą jest bieżący filtr obu trybów.

| Pomiar | Obecny filtr | Z alfą diffuse |
|---|---:|---:|
| Błędy RGB przy tolerancji 1 | 94 134 | 101 322 |
| Różnice maski alfa | 24 319 | 25 098 |
| Brakujące bloki | 313 | 330 |
| Nadmiarowe bloki | 78 | 76 |

Poprawiło się 470 pikseli RGB, pogorszyło 7658. Zniknęły dwa nadmiarowe bloki w Myrtanie (pajęczyny i korzeń), pozostał blok w Nordmarze. Nie włączać tej metody w edytorze. Wynik dotyczy jednej metody próbkowania alfy. Próba nie zapisuje XLMP.

**Liczba lamp i sumowanie RGB.** W `blockTrial.bySource` i w widoku PL/EN porównujemy sposób sumowania kolorów przy stałych promieniach i blokach przed edycją. Źródła liczymy po uwzględnieniu kąta i zasięgu, przed sprawdzeniem przeszkód. Poniżej porównanie 10 → 8 bitów dla obecnego filtra materiałów w 11 sektorach. Ujęto tylko bezpośrednio próbkowane miejsca we wspólnych blokach ze zgodną maską i widocznym kolorem w pliku lub symulacji. Wyniki na GOG i Adanosie były identyczne.

| Grupa | Próbki | Błędy przy 10 bitach | Usunięte | Nowe | Błędy przy 8 bitach |
|---|---:|---:|---:|---:|---:|
| Brak wkładu lamp | 96 | 82 | 0 | 0 | 82 |
| Jedna bez cienia | 1283 | 212 | 8 | 11 | 215 |
| Jedna z cieniem | 28 449 | 4985 | 72 | 95 | 5008 |
| Kilka, co najmniej jedna z cieniem | 88 383 | 26 002 | 707 | 5984 | 31 279 |
| Łącznie | 118 211 | 31 281 | 787 | 6090 | 36 584 |

Nie było próbek oświetlanych wyłącznie przez kilka lamp bez cieni. W odrębnej próbie raportu magazynu Ardei na obu instalacjach wariant 8-bitowy usunął 16 błędów i wprowadził 163. Nie zmieniano reguły wyboru wariantu dla modelu ani zapisanych danych oświetlenia.

**Kolejność lamp.** `python -B test_lighting.py --blocks --lamp-order` dał identyczne wyniki na plikach GOG i Adanosa w 11 sektorach, dla 60 rozmieszczeń i 12 427 bloków. W porównaniu całych bloków (271 100 pikseli, tolerancja RGB 1) odwrócenie kolejności lamp w wariancie 10-bitowym usunęło 292 rozbieżności i dodało 451. Łącznie liczba błędów wzrosła z 94 134 do 94 293. Bez zmian pozostały błędy alfa (24 319), brakujące bloki (313) i nadmiarowe bloki (78). Wynik 8-bitowy był identyczny w obu kolejnościach. Pozostawiono dotychczasową kolejność w edytorze. Następnie sprawdzić, czy przy kilku lampach rzucających cień różnice RGB da się wyjaśnić widocznością poszczególnych źródeł. Nadal brak potwierdzonego przeliczenia XLMP.

**Widoczność kilku lamp.** `python -B test_lighting.py --blocks --visibility` na GOG i Adanosie dał te same wyniki w 11 sektorach. Dla 26 002 błędów RGB próbek powierzchni z wieloma źródłami, w tym przynajmniej jednym rzucającym cień, sprawdzono 0–4 widoczne promienie każdej lampy rzucającej cień. Pozostałe źródła, kolejność i wariant 10-bitowy pozostały stałe. Przy tolerancji 1 na kanał było 6781 jednoznacznych dopasowań liczby promieni, 16 771 wieloznacznych i 2450 bez dopasowania. Pierwsza próba pomijała 3837 przypadków z ponad czterema lampami rzucającymi cień. Odrzucenie kombinacji, które nawet przy skrajnej widoczności kolejnych źródeł nie osiągną celu, pozwoliło sprawdzić wszystkie. Przy ponad 4096 pozostałych stanach po zgrupowaniu kolorów raport może oznaczyć próbkę jako pominiętą. Test na sztucznych danych porównuje wynik z pełnym wyliczeniem dla obu wariantów zaokrąglania.

Panel PL/EN i CLI pokazują `blockTrial.multiVisibility`. W osobnej próbie raportu magazynu Ardei na obu instalacjach otrzymano 204 dopasowania jednoznaczne, 253 wieloznaczne i 30 bez dopasowania, zero pominiętych. Liczba pasujących promieni nie określa, które promienie zostały przesłonięte ani przez jaki obiekt. Wynik nie służy do zapisu XLMP.

**Granice RGB.** W 11 sektorach na obu instalacjach z 2450 niedopasowanych próbek 889 przekroczyło maksimum przynajmniej jednego kanału w pełnym świetle, 120 spadło poniżej minimum przy zasłonięciu wszystkich źródeł rzucających cień, a 1441 mieściło się w granicach, bez wspólnego dopasowania trzech kanałów. Żadna próbka nie przekroczyła obu granic jednocześnie w różnych kanałach. W magazynie Ardei było odpowiednio 20, 0, 10 i 0. W CLI to `multiVisibility.residuals` z polami `above`, `below`, `within` i `mixed`.

**Dokładniejsza skala widoczności.** Test `python -B test_lighting.py --blocks --visibility` tworzy pary dla 1441 próbek, w których cztery promienie nie wystarczają do dopasowania RGB mimo zgodnych granic. W kontroli zmienia jeden kanał o 4 w górę lub w dół, rotując kolejność kanałów. Kontrola musi również mieścić się w granicach i nie pasować przy czterech promieniach. Tolerancja pozostaje równa 1 na kanał. W `--shadow-grid` powtórzono tę próbę i dodatkowo policzono promienie z geometrii. Wyniki na 11 sektorach obu instalacji są takie same.

| Krok widoczności każdej lampy | Pasuje tylko plik | Pasuje tylko kontrola | Pasują oba | Nie pasuje żaden |
|---|---:|---:|---:|---:|
| 1/8 | 867 | 24 | 38 | 512 |
| 1/16 | 1100 | 18 | 127 | 196 |

Przy kroku 1/16 da się dobrać widoczność dla 1227 kolorów z pliku i 145 zmienionych kolorów kontrolnych. To test osiągalności. Nie identyfikuje modelu oświetlenia silnika ani rzeczywistych przeszkód.

**Próba z geometrii.** `python -B test_lighting.py --blocks --shadow-grid` zastępuje siatkę 2 × 2 siatką 4 × 4 przy tym samym średnim kwadratowym kącie obrotu na każdej osi. Na 118 211 bezpośrednich próbkach usunęła 2510 błędów i wprowadziła 23 950, co zwiększyło liczbę błędów z 31 281 do 52 721. W całych blokach liczba rozbieżności RGB wzrosła z 94 134 do 135 681, alfa z 24 319 do 25 336. Brakujących bloków było 335 zamiast 313, nadmiarowych 72 zamiast 78.

**Próba sąsiednich kierunków.** `python -B test_lighting.py --blocks --shadow-neighbors` uśrednia widoczność dla czterech niewielkich obrotów wokół każdego z pierwotnych kierunków (±π/128 na każdej osi, 16 promieni łącznie). Na 11 sektorach GOG i Adanosa wyniki były identyczne. Na 118 211 bezpośrednich próbkach poprawiono 624 kolory, pogorszono 4543. Liczba błędów wzrosła z 31 281 do 35 200. W pełnych blokach rozbieżności RGB wzrosły z 94 134 do 101 011, dla alfy spadły z 24 319 do 24 080. Brakujących bloków było 317 zamiast 313, nadmiarowych 69 zamiast 78. Po wyłączeniu obu sektorów x75000 pozostałe 9 sektorów także dało gorszy wynik RGB (71 517 → 75 681) i lepszy dla alfy (19 089 → 18 817). Zachowano cztery promienie w edytorze i dotychczasowe zasady zapisu XLMP.

**Pochodzenie błędów maski alfa.** Podział w `blockTrial.baseline` i panelu PL/EN „Skąd różnice maski alfa?” liczy piksele, a nie bloki. Ponowiony `python -B test_lighting.py --blocks --shadow-neighbors` dał zgodne wyniki na 11 sektorach każdej instalacji.

| Piksele o innej alfie niż w XLMP | 4 promienie | 16 promieni wokół 4 kierunków |
|---|---:|---:|
| Brakujący blok · `missingAlpha` | 18 052 | 18 253 |
| Nadmiarowy blok · `extraAlpha` | 4 085 | 3 645 |
| Blok obecny w pliku i próbie · `sharedAlpha` | 2 182 | 2 182 |
| Razem | 24 319 | 24 080 |

W obecnej symulacji 22 137 z 24 319 różnic (91,0%) przypada na niezgodną obecność całych bloków. Sprawdzono także zgodność kanału alfa piksel po pikselu pomiędzy obiema próbami we wszystkich blokach wygenerowanych w obu wariantach. Ubytek 239 różnic wynika z tego, które bloki przekroczyły próg jasności. Nie wykazano poprawy odtwarzania obrysu UV. Nie zmieniano zapisanych XLMP.

### Symulacja sąsiedztwa bloków XLMP

W 12 427 nagłówkach dwóch pól po indeksie nie dało się użyć do odczytu położenia. Każda para miała wartość (−1, −1). Z 65 braków z jasnością tylko na brzegu i zerowym wkładem lamp 31 miało jasny lewy brzeg, 30 górny, 4 tylko narożnik. Dla 31 lewych i 19 górnych dało się dopasować kolory innego fragmentu z przesunięciem, czasem na kilka sposobów. Dopasowanie kolorów służyło wyłącznie badaniu.

W podglądzie Studio szacuje układ z kolejności i wymiarów bloków. W każdej grupie wybiera pierwszy pasujący prostokąt, oddziela poziomy pas i w pierwszej kolejności wykorzystuje miejsce po prawej. Z szerokości 128, 256, 512, 1024, 2048 i 4096 najlepszy łączny wynik RGB na 11 sektorach dało 1024. Górna i lewa krawędź oraz narożnik uwzględniają bezpośrednie próbki sąsiadów. Wypełnienie nie rozchodzi się dalej. Luka w indeksach, zmiana grupy i wyczerpanie miejsca rozpoczynają nową stronę. To oszacowanie, bez potwierdzenia oryginalnego algorytmu gry.

`python -B test_lighting.py --blocks --thresholds` na GOG i Adanosie zwrócił te same sumy. W każdym przypadku 60 ustawień modeli, 12 427 bloków, 6721 z zapisanymi pikselami. Próg pozostał na 11/255.

| Miara na instalację | Poprzednio | Po zmianie |
|---|---:|---:|
| Trafienia / brakujące / nadmiarowe | 6408 / 313 / 78 | 6544 / 177 / 98 |
| Brakujące z jasnością tylko na brzegu | 187 | 56 |
| Brakujące bez dodatniego wkładu lamp | 66 | 9 |
| Różnice maski alfa | 24 319 | 15 596 |
| Błędy RGB powyżej 1 na kanał | 94 134 | 92 210 |
| Błędy RGB próbek bezpośrednich we wspólnej masce | 31 281 | 31 374 |
| Błędy RGB obrzeża we wspólnej masce | 56 470 | 56 377 |

W x75000y0z-5000 przybyło 13 błędów RGB, w pozostałych dziesięciu sektorach ubyło. W x-5000y0z65000 zostało 36 nadmiarowych bloków. Dalsze obniżenie progu odzyskałoby 17 kosztem 64 nowych nadmiarowych. Pominięcie zasłaniania lamp odzyskałoby 154 kosztem 1768. Dla par położeń i pojedynczych ustawień łącznie pozostawienie starych pikseli daje 75 990 błędów RGB. Obecna symulacja nie uzasadnia automatycznego zastępowania XLMP.

Dodatkowo na pięciu oddzielnych sektorach GOG porównano w pamięci pełne ułożenie 1024 z poprzednią metodą. Ubyło 3467 błędów RGB i 16 799 różnic alfa, liczba trafień wzrosła o 269, a nadmiarowych bloków o 102. W samej usłudze Studio dla magazynu Ardei na obu kopiach uzyskano 308/318 trafień, 7 nadmiarowych, 1007 różnic maski i 3001 błędów RGB na 15 157 badanych pozycji. Ponowny odczyt próbnych bloków i odtworzenie pierwotnych bajtów przeszły w pamięci.

### Wersje SECDAT, materiały modeli statycznych i porównanie komórek — 29 grudnia 2026 r.

**Co mierzy Studio.** W **Narzędzia → Oświetlenie → Sprawdź zgodność lamp z XLMP** działa historia odniesień do warstw. Dla każdej nazwy bez odczytanego przypisania Studio sprawdza poprzednie wersje SECDAT z aktywnego stosu archiwów. Pokazuje ostatni plik zawierający odniesienie i plik, który obecnie dostarcza dany sektor. Uwzględnia rozdział NODE i LRENTDAT oraz nazwy bazowe CStat. Przy błędnym lub niepełnym bieżącym indeksie nie wnioskuje o utracie odniesienia z tego sektora. Flaga w raporcie pochodzi z bieżącego WRLDATASC. Historia nie przywraca poprzednich flag, nie obejmuje usuniętych plików i nie dowodzi, jakie warstwy silnik załadował.

| Profil Studio | GOG bez przypisania / ze śladem wcześniejszego | Adanos bez przypisania / ze śladem wcześniejszego |
|---|---:|---:|
| Bez dodatkowych paczek | 33 / 0 | 36 / 1 |
| N_Main | 40 / 0 | 84 / 43 |
| N_Main z O_LivelyTownsMod | 37 / 0 | 89 / 51 |

**Próba.** `query lighting-profile` bez argumentów nadal sprawdza kierunki dla całego profilu. Przekazanie obiektu JSON z listą `cells` i opcjonalną nazwą `layer` uruchamia porównanie kolorów i kierunków w pamięci. Przykład PowerShell jest w README w sekcji „Jak ustalić, która warstwa zmienia cienie”. Próbę można też uruchomić przyciskiem **Porównaj z XLMP**. Studio pokazuje poprawione punkty i nowe błędy na mapie. Tolerancja RGB wynosi 1 na kanał. Dopasowanie sposobu zaokrąglania i obrotu promieni z próby kontrolnej jest zamrożone. Wszystkie warianty porównuje się osobno z tą samą kontrolą.

**Brakujące odniesienia.** W N_Main na obu kopiach pominięcie `g3_myrtana_01_gotha_objects_02.node` obniżyło liczbę błędów w Myrtanie 266 z 73 do 71. Identyczny wynik dało pominięcie samych jej przeszkód. Pominięcie tylko lamp tej warstwy pozostawiło 73 błędy. W próbie z LTM na Adanosie pominięcie warstw z utraconymi powiązaniami do wyłączonych sektorów dało 61 → 59 w komórce 266. Pominięcie wszystkich warstw bez przypisania nie poprawiło wyniku bardziej. W GOG z LTM wynik pozostał 58. Porównanie całej sceny z aktywnym XLMP ma inną kontrolę i inny filtr odniesienia niż wcześniejsza symulacja lokalnej edycji trzech próbek N_Main.

**Wpływ Lively Towns.** W komórkach 101 i 102 pomijanie warstw bez przypisań nie usunęło żadnej rozbieżności kierunku. W profilu z LTM na obu bazach pominięcie lamp `ltm_objects.node` przywróciło zgodność wszystkich 1425 i 691 kierunków, ale w komórce 266 stracono 16 wcześniej zgodnych kierunków. Wyniki CLI Adanosa z aktywnym filtrem materiałów podano w liczbach błędów RGB.

| Myrtana | Kontrola | Bez lamp LTM | Bez przeszkód LTM | Bez obu z tej warstwy |
|---|---:|---:|---:|---:|
| 101 | 1019 | 209 | 1040 | 61 |
| 102 | 355 | 185 | 379 | 185 |
| 266 | 61 | 73 | 67 | 73 |

Warianty mają różny wpływ zależnie od komórki. Nie wyłączać całej warstwy na podstawie pojedynczego wyniku. Na obu instalacjach sprawdzono również komórki 131, 132, 155, 179 i 190 w teście rozdzielającym źródła i geometrię przed filtrem materiałów statycznych. W 179 pominięcie lamp wprowadziło 20 błędów RGB i 31 rozbieżności kierunków przy zerze obu w kontroli.

**Pajęczyny.** W oryginalnym terenie Myrtany 102 na obu kopiach do wszystkich 481 błędnych próbek dociera światło z lampy [−22562,21, 2125,75, −42597,42]. W 480 punktach podgląd był zbyt ciemny. Przy odtwarzaniu przecięć w próbce 4906 cztery promienie trafiły w `g3_object_caves_spiderwebs_01.xcmsh` po około 29–31 cm. Wyłączenie wyposażenia nic nie poprawiło. Wyłączenie wszystkich przeszkód modelowych pozostawiło 121 błędów i wprowadziło 15 nowych wśród tej liczby. Filtr materiałów modeli statycznych poprawił 297 próbek i pogorszył jedną (481 → 185). Studio przepuszcza światło przez AlphaBlend, Brighten i rozpoznane wejście Opacity. Nieznane materiały i maski pozostają nieprzezroczyste. Grunt nadal blokuje światło z obu stron.

### Kontrola profilu i pełny pomiar cieni gruntu — 29 grudnia 2026 r.

**Pełny pomiar.** `python -B test_lighting.py --fixture-materials all` z `GOTHIC3_DIR` kolejno dla `V:\TestyG\Gothic 3` i `V:\RisenDev\Gothic 3`. Porównano wyposażenie nieprzezroczyste z filtrem jego materiałów. Każda próba objęła 782 komórki i 1 931 561 wierzchołków. Błąd oznacza odchylenie większe niż 1 w dowolnym kanale RGB po dopasowaniu do źródła. Nie zmienił się wariant sumowania RGB. To wynik rekonstrukcji oryginału, nie potwierdzenie poprawności zapisu po edycji.

| Instalacja | Błędy przed → po | Poprawione punkty | Nowe błędy | Komórki z poprawą / pogorszeniem |
|---|---:|---:|---:|---:|
| GOG | 9357 → 9258 | 100 | 1 | 18 / 0 |
| Adanos | 9480 → 9382 | 99 | 1 | 17 / 0 |

W obu próbach pogorszył się wierzchołek 3728 Myrtany 190, XYZ [−72197,71, 4090,34, 11903,91]. Zapisane RGB [86, 138, 125] wzrosło w prognozie do [96, 155, 140]. Pierwsza lampa zachowuje cztery widoczne promienie. Dla drugiej przy [−72054,40, 4187,86, 12798,94] wcześniejszy obrócony filtr dawał dwa widoczne promienie. Po przepuszczeniu światła przez materiał wszystkie trzy badane układy dają trzy widoczne promienie. W tej komórce poprawiło się również dziesięć innych punktów. Nie dodano wyjątku zależnego od współrzędnych.

**Nowa kontrola.** Wybierz **Narzędzia → Oświetlenie → Sprawdź zgodność lamp z XLMP** lub użyj `python app.py cli --game "V:\TestyG\Gothic 3" query lighting-profile`. W obliczeniach kierunku uwzględniono zasięg i normalną powierzchni. Punkty bez lampy i z domyślną osią są pomijane. Każda rozbieżność trafia do jednej kategorii. Raport zawiera źródło pliku, warstwy lamp, przykładowe pozycje na mapie i wyniki prób bez lamp jednej warstwy. Kontrola nie modyfikuje aktywnych sektorów, instalacji, zapisów ani projektu.

| Konfiguracja | GOG, różnice / sprawdzone | Adanos, różnice / sprawdzone | Nadpisane XLMP, wcześniejsza → aktywna zgodność w zmienionych punktach |
|---|---:|---:|---:|
| Instalacja bez dobierania paczek | 202 / 132 036 | 757 / 132 426 | brak zmian kierunków |
| N_Main | 467 / 132 148 | 980 / 132 538 | 78 → 0 z 78 |
| N_Main i O_LivelyTownsMod | 2797 / 133 238 | 2926 / 133 395 | 0 → 78 z 78 |
| R_RB_Mod_Without_LTM | 1433 / 134 136 | 1988 / 134 526 | 0 → 2831 z 2831 |
| ZZ_Alternative World | 2352 / 134 305 | 2859 / 134 695 | 80 → 1568 z 1654 |

W dziesięciu próbach odczytano po 782 komórki. Pakiety z `V:\RisenDev\Gothic 3\Mods` i zależności nałożono w pamięci, również na czystą bazę GOG. Zgodność porównuje kierunki przy odpowiadających sobie indeksach. Zgodne liczby wierzchołków nie wykluczają zmiany ich kolejności. Ścieżka CLI przeszła też dla klasyka z alternatywnym balansem (202 / 132 036), dla kopii Adanosa z Main i LTM po sortowaniu zależności oraz z RB. Dodatkowe symulacje pominięcia warstwy sprawdzono przez tę samą funkcję zapytania Studio.

**Wpływ warstwy.** W każdej próbie pominięto wyłącznie lampy wskazanej warstwy, zachowując lampy występujące także w innych warstwach. `cells[].lampLayers` dotyczy jednej komórki. `layerTrials` obejmuje również inne, wcześniej zgodne komórki. W Main z LTM pominięcie lamp `ltm_objects.node` przywraca 2553 kierunki na GOG i 2169 na Adanosie, ale traci 78 na obu. Na obu kopiach w Myrtanie 101 i 102 ta warstwa sięga wszystkich 1425 i 691 rozbieżnych punktów. W Alternative World pominięcie lamp `alternativ_world.node` usuwa 690 różnic i wprowadza 1568 nowych. Licząc wyłącznie komórki z lokalnym problemem tej warstwy, wykrywało się tylko 106 nowych różnic. Wynik nie uzasadnia automatycznego wyłączania żadnej warstwy.

**Oddzielenie wpływu lamp i geometrii.** W pięciu komórkach N_Main (27 812 punktów) sprawdzono lampy i przeszkody w czterech kombinacjach. Przewidywane próbki policzono przed odczytem docelowego XLMP. Dopasowanie kierunków jest takie samo na obu kopiach. Tabela podaje pozostałe błędy RGB pełnego i lokalnego przeliczenia.

| Lampy | Geometria | Trafione zmienione kierunki | GOG pełne / lokalne | Adanos pełne / lokalne |
|---|---|---:|---:|---:|
| Main | Main | 0 / 78 | 125 / 75 | 192 / 75 |
| Main z LTM | Main | 78 / 78 | 89 / 40 | 158 / 42 |
| Main | Main z LTM | 0 / 78 | 122 / 72 | 192 / 75 |
| Main z LTM | Main z LTM | 78 / 78 | 68 / 19 | 140 / 24 |

**RB.** Zasięg równy zero mają trzy lampy w `mod_myrtana_09.node`, `mod_varant_02.node` i `mod_varant_14.node`. Wcześniej przerywały cały podgląd komunikatem `Invalid point light data`. Teraz Studio pokazuje te lampy i ich XYZ w `zeroRange`. Pozostałe źródła pozostają w obliczeniach. Nadal odrzucany jest ujemny zasięg. Powtórzono w pamięci próbę podniesienia gruntu w Ardei o mocy 70 i promieniu 1400 cm. Na obu kopiach obliczenia doszły do końca i pokazały 15 zmienionych punktów Myrtany 155.

**Gotha, Myrtana 266.** Lampa przy [30175,82, 8766,94, 55551,16] oświetla wierzchołki 219, 608 i 8740. W bazie przy dwóch pozycjach beczek model `g3_object_barrel_04.xcmsh` zostawia odpowiednio 1, 1 i 4 widoczne promienie z czterech. Po dodaniu N_Main w tych samych miejscach dochodzi `g3_object_barrel_01.xcmsh`. Zostaje 0, 0 i 2. Warstwa `g3_myrtana_01_gotha_objects_01.node` jest aktywna. Dla `g3_myrtana_01_gotha_objects_02.node` brakuje przypisania w bieżącym SECDAT. Dopiero O_LivelyTownsMod dostarcza `g3_myrtana_01_gotha_npc_02.secdat` z przypisaniem do wyłączonego sektora. W kopii Adanosa wtedy traci powiązanie inna warstwa z tym samym modelem, `g3_world_01_x35000y0z55000_cstat_gotha_reb.node` z `Data/Projects_compiled.m03`.

**Próba kontrolna w pamięci.** Pominięcie tylko wskazanej warstwy o nieznanym stanie przywróciło zgodność trzech próbek z tolerancją 1 na kanał. W pięciu komórkach N_Main lokalnie pozostały 72 błędy zamiast 75 na obu kopiach. Dla N_Main z LTM na GOG pozostało 19, na Adanosie liczba spadła z 24 do 21. Kierunki nie uległy zmianie. Próba dotyczy profili Studio, nie odtwarza całej instalacji presetu Sefarisa. Nie potwierdzono aktywacji tych warstw w silniku.

**Diagnostyka.** W podglądzie `query lighting` pole `shadowOverlaps` grupuje miejsca według par warstw i różnych modeli. Uwzględnia dokładnie równe XYZ przed edycją, pomija początek świata, pary o tym samym modelu i warstwy wyłączone. Wymaga jednego stanu `active` i jednego `unknown`. Liczba miejsc dotyczy każdej pary z osobna. W GUI rozwiń **Modele w tym samym miejscu przed edycją**, wybierz warstwę i **Pokaż przykład na mapie**. To kontrola całego profilu. Modele mogą celowo mieć wspólny punkt początkowy. Studio zachowuje oba w obliczeniach.

**Test podglądu.** Pędzel podnoszenia w [30594, 8635, 55389], promień 1400 cm, moc 70. Dla bazy z A_2_BaseMod nie wykryto takich par na żadnej kopii. N_Main dał 8 par na GOG i 168 na Adanosie. W obu przypadkach para beczek 01 i 04 w warstwach `gotha_objects` powtarza się w ośmiu miejscach. Z LTM raport pokazał 0 par na GOG i 260 na Adanosie. Liczby opisują kandydatów do kontroli, nie potwierdzone błędy. Wszystkie sześć odpowiedzi przeszło zapis do JSON w pamięci, bez wartości nieskończonych i NaN.

**Regresja.** Na obu instalacjach przeszły `node test_viewport.js` i testy Pythona `test_lighting`, `test_navmesh`, `test_native_navigation`, `test_npc_trace`, `test_adanos_nav`, `test_cli`, `test_deployment` oraz `test_release`. Ponownie sprawdzono grupowanie wyników i wskazanie miejsca na mapie po polsku i angielsku. Walk, SharedCrate, GuardCrate, ShiftCrate i Rounds zachowały `verified=True` bez błędów. Bez uruchamiania gry, wdrożeń do instalacji użytkownika i paczki wydania. Zapis przeliczonego XLMP pozostaje wyłączony.

### Cienie wyposażenia na gruncie i wejście Opacity w modelach — 29 grudnia 2026 r.

**Zakres.** W podglądzie lamp zintegrowano przeszkody SHyb oraz meble LRENTDAT z aktywnym cieniem statycznym. Działa też samo przesunięcie obsługiwanego mebla bez pędzla i edycji CStat. Przy wyznaczaniu zasięgu liczy się obrys sprzed zmiany oraz po niej. Niezmienione warstwy wyposażenia są odczytywane jeden raz. Kontrola widoczności nieba pozostaje niezależna. CLI `query lighting` i interfejs PL/EN raportują `fixtureLayers`, `neighborsChecked` i `skippedFixtures`.

**Próba łóżka.** `python -B test_lighting.py --preview furniture` na GOG i kopii Adanosa. W pamięci przesunięto `1b91e4ed-25ed-49d9-9388-dcf0b5fb30ef` z SysDyn na [53084, 3037, −31475]. Sprawdzono cztery komórki Myrtany (106, 107, 129 i 130). W komórce 130 przy [53094, 3031, −31438] kolor w XLMP i prognoza przed zmianą wynosiły RGB [166, 129, 88]. Po zasłonięciu lampy prognoza wynosi [63, 49, 33]. Jedna próbka kwalifikowała się do próbnej aktualizacji. Oryginał warstwy pozostał zgodny bajt po bajcie. W osobnej kontroli z przesunięciem o [520, −420, −350] nie zmienił się żaden kolor powyżej tolerancji. Obie próby dotyczą symulacji.

**Cały teren przed filtrem materiałów.** `python -B test_lighting.py --terrain-fixtures` porównuje pierwotne przeszkody CStat z dodaniem nieprzezroczystego wyposażenia. Każda kopia obejmowała 782 komórki i 1 931 561 wierzchołków. To dopasowanie do źródłowych XLMP. Tolerancja wynosi 1 na kanał RGB.

| Instalacja | Błędy bez wyposażenia | Z wyposażeniem | Poprawione | Nowe błędy | Komórki z poprawą / pogorszeniem |
|---|---:|---:|---:|---:|---:|
| GOG | 11 529 | 9357 | 2335 | 163 | 107 / 9 |
| Adanos | 11 568 | 9480 | 2249 | 161 | 107 / 9 |

**Prognoza wobec danych modów.** `--mod-lightmaps` z katalogiem moda i opcjonalnie `--with-mod O_LivelyTownsMod`. Kontrolę uruchamia `--no-fixtures`. Sceny bazowe i zmienione współdzielono w pamięci między próbami, bez zmiany obliczeń. Źródłowy XLMP służy do wyboru filtra. Docelowy odczytano dopiero po wyliczeniu prognozy. Tabela podaje liczbę wierzchołków z różnicą ponad 1 w dowolnym kanale RGB przed dodaniem wyposażenia i po nim, w pierwszej próbie bez filtrowania materiałów wyposażenia.

| Profil | Komórki / wierzchołki | Stare kolory | Pełna próba GOG | Pełna próba Adanos | Lokalna GOG | Lokalna Adanos |
|---|---:|---:|---:|---:|---:|---:|
| R_RB_Mod_Without_LTM | 43 / 192 474 | 2061 | 1449 → 1225 | 1449 → 1225 | 514 → 515 | 514 → 515 |
| ZZ_Alternative World | 16 / 110 529 | 386 | 529 → 472 | 529 → 472 | 216 → 216 | 216 → 216 |
| N_Main i O_LivelyTownsMod | 5 / 27 812 | 72 | 91 → 68 | 163 → 140 | 19 → 19 | 24 → 24 |
| N_Main | 5 / 27 812 | 72 | 148 → 125 | 215 → 192 | 75 → 75 | 75 → 75 |

W RB lokalnie poprawiono 1549 zamiast 1550 punktów, w obu wariantach wprowadzając trzy błędy. W samym N_Main lokalnie poprawiono zero i zmieniono trzy wcześniej poprawne kolory. To powód do utrzymania blokady zapisu. Trzeci filtr w N_Main z LTM na Adanosie nadal wprowadza pięć błędów. W profilu z modami brakuje czasem siatki `g3_object_interact_bed_02.xcmsh`. W źródłach gry brakuje `g3_object_interact_pick_ore_01.xcmsh`. Na kopii Adanosa występują też niespójna hierarchia warstwy Montery oraz nierozwiązane odwołanie `silden_citizen.secdat`.

**Materiały modeli.** Próba z wyłączaniem pojedynczych materiałów na oprawach lamp wskazała m.in. zielony kryształ i szkło okienne. W obu materiałach zapisano tryb 0. Studio sprawdza połączenie wejścia Opacity przez identyfikator węzła w `eCShaderDefault` w wersji 2. Zachowuje przeszkody z nieznanym lub niejednoznacznym połączeniem oraz materiały maskowane. Na każdej kopii znaleziono sześć materiałów trybu 0 z rozpoznanym wejściem. Dla modeli CStat próbnie przepuszczane jest całe światło przez te części siatki. To przybliżenie, również dla stałej alfa 0,7 w krysztale.

**Druga próba terenu z filtrem materiałów wyposażenia.** Do każdego z 45 wcześniej zgodnych punktów, które pogorszyły się w komórkach Myrtany 154, 190, 153 i 176, docierał promień przecięty przez `g3_object_crystal_01.xcmsh` lub `g3_object_crystal_02.xcmsh`. Na obu instalacjach było to odpowiednio 18, 10, 9 i 8 punktów. W podglądzie gruntu zastosowano filtr materiałów wyłącznie do wyposażenia SHyb i LRENTDAT. Budynki CStat zachowują pełną geometrię. Interfejs i CLI pokazują `fixtureMaterials`. Obecność na liście oznacza materiał z badanego obszaru, przecięcie konkretnego promienia wymaga osobnego sprawdzenia.

Porównanie z nieprzezroczystym wyposażeniem obejmowało dziewięć komórek, które w pierwszej próbie wypadły gorzej, i dziewięć innych komórek. Powtórzenie tej próby umożliwia `python -B test_lighting.py --fixture-materials`. Na GOG błędy spadły z 1756 do 1698 (59 poprawionych i jeden nowy), na kopii Adanosa z 1761 do 1704 (58 poprawionych i jeden nowy). W obu nowy błąd wystąpił w komórce 190. W żadnej z 18 komórek nie zmienił się wariant sumowania RGB. Po filtrowaniu wyposażenia w RB lokalnie poprawiono ponownie 1550 punktów, końcowy wynik to 514 błędów na obu kopiach. Wynik pełnego przeliczenia pozostał na poziomie 1225. Wyniki dla pozostałych 764 komórek uwzględnia pełny pomiar powyżej.

W `--blocks --thresholds` na każdej instalacji w 11 sektorach błędy RGB spadły z 88 180 do 86 845, różnice alfa z 14 700 do 14 691, brakujące bloki ze 179 do 178. Nadal jest 77 dodatkowych bloków. Dziesięć sektorów poprawiło wynik, jeden pozostał bez zmian. Przy ośmiu przestawieniach modeli stare kolory dawały 75 990 błędów. Nowy podgląd poprawia 56 952, wprowadza 901 i pozostawia łącznie 19 939 błędów. W niezależnych pięciu sektorach `--blocks --paired` wynik bez zmian po dodaniu Opacity. GOG 102 605 błędów RGB, Adanos 102 629. W obu 36 198 różnic alfa i 247 brakujących oraz 323 nadmiarowe bloki. W magazynie w Ardei ponownie sprawdzono 1513 bloków i 61 723 próbki na instalację.

**Inne kontrole.** W `--preview terrain` w Myrtanie 155, 243 i 244 zmieniło się odpowiednio 15, 344 i 178 punktów. Próbna lokalna aktualizacja objęła 14, 322 i 173. W `--preview building` zmieniło się 14 punktów terenu, z czego 12 spełniło kryteria lokalnej aktualizacji. Zgodne na obu kopiach. Przeszły też `--preview nordmar`, widok PL/EN, składnia JS, podstawowe testy oświetlenia, Recast, XNAV, śladów NPC, danych Adanosa, CLI, wdrażania i kontroli wydania. Nie uruchamiano gry ani nie tworzono paczki.

Po zastosowaniu filtra wyniki pełnego i lokalnego przeliczenia w pozostałych trzech profilach modów pozostały takie jak w tabeli. Powtórzone testy podglądu terenu i łóżka po integracji dały identyczne liczby zmienionych próbek na obu instalacjach. Kontrola wdrożeń Walk, SharedCrate, GuardCrate, ShiftCrate i Rounds zwróciła za każdym razem `verified=True` i pustą listę błędów.

### XLMP modeli po uwzględnieniu wyposażenia

**Co zasłaniało lampy.** W Okarze ławka `g3_object_interact_bench_01.xcmsh` z SHyb przecinała 1152 z 1184 promieni od lampy [−1909,71, 3274,69, 67155,56] do 296 zbyt jasnych punktów palety `c1530d46`. Po zmianie powyżej tolerancji pozostały 23 z 296. W Reddock dla lampy [71378,63, 286,40, −11936,79] sprawdzono 453 zbyt jasne punkty chaty `f06b80fd` z prawie czarnym kolorem w pliku. Z wyposażeniem pozostało 286. Po przesunięciu łóżka `g3_object_interact_bed_01.xcmsh` o 300 cm w dół w kopii warstwy w pamięci wynik wrócił do 453. Paleta nadal miała 23. Badano wkład jednej lampy, bez obramowania i progu całego bloku. GOG i Adanos dały identyczne wyniki. Oryginał SysDyn pozostał zgodny bajt po bajcie.

**Zmiana w Studio.** Dla odbiorników CStat dodano statyczne modele SHyb i siatki dynamiczne LRENTDAT z `gCNavOffset_PS`. Wymagane są obie flagi `CastShadows` i `CastStaticShadows`. Odrzucane są postacie, przedmioty do podniesienia i wyłączone warstwy. Prognoza po edycji uwzględnia zmienione LRENTDAT. Obliczenia terenu i widoczności nieba pozostają osobne. Kliknięcie pełnego podglądu sprawdza te same przeszkody co próba powierzchni. Raport PL/EN i CLI rozdziela `skippedFixtures` od problemów z odczytem lamp.

**Wyniki 11 sektorów.** `python -B test_lighting.py --blocks --thresholds` na GOG i kopii Adanosa, 60 ustawień, 12 427 bloków na instalację. Tolerancja 1 na kanał. Próba kontrolna bez wyposażenia jest dostępna z dodatkowym `--no-fixtures`.

| Miara | Przed zmianą | Z wyposażeniem |
|---|---:|---:|
| Błędne piksele RGB | 92 210 | 88 180 |
| Różnice maski alfa | 15 596 | 14 700 |
| Trafienia / brakujące / dodatkowe bloki | 6544 / 177 / 98 | 6542 / 179 / 77 |
| Błędy RGB przy innym ustawieniu modelu | 21 731 | 20 046 |
| Nowe błędy względem starych pikseli przy innym ustawieniu | 1788 | 901 |
| Błędy RGB dla palety / chaty w próbie GOG | 959 / 10 872 | 204 / 10 188 |

W czterech sektorach ubyło błędów RGB, w jednym wynik bez zmian, w sześciu przybyło od 13 do 33. Największy spadek w x85000y0z115000 o 2592. W osobnym pomiarze GOG bez siatek zawierających światło punktowe wynik wynosił 89 832. Pominięcie własnej oprawy tylko dla promieni jej lampy dało 89 492. Po dodaniu także drobnych przedmiotów uzyskano 88 284. W tej ostatniej próbie odrzucono 11 strzał z nieprawidłowym obrysem. Do podglądu wybrano wyposażenie wraz z oprawami, bez przedmiotów do podniesienia.

**Ograniczenia.** Na obu instalacjach brakuje dokładnego modelu `g3_object_interact_pick_ore_01.xcmsh`. Dostępne odmiany złota, żelaza, magicznej rudy i siarki nie wskazują, którą siatkę wybrać. Na kopii Adanosa pominięto też `g3_myrtana_01_montera_npc_01.lrentdat`. Wśród 422 rekordów brakuje połączenia dla indeksu 400, na początku oczekiwanej tablicy jest niespójna para. Warstwa zawiera m.in. tron orków. Nie zmieniano hierarchii ani zasad eksportu. Ostrzeżenia dotyczą całej instalacji.

**Próba na pięciu innych sektorach.** Do odtworzenia służy `python -B test_lighting.py --blocks --paired`. Dla kontroli dodać `--no-fixtures`. Zestaw to 280 par ustawień i 24 866 bloków. Użyto tych samych filtrów materiałów i tolerancji co w próbie 11 sektorów. Sektory x-95000y0z-145000, x25000y0z165000, x85000y0z35000, x95000y0z-15000, x-35000y0z75000. Obie instalacje współdzielą oryginalne zasoby.

| Obliczenie | Błędy RGB | Nowe błędy względem starych pikseli | Różnice alfa | Brakujące / dodatkowe bloki |
|---|---:|---:|---:|---:|
| GOG bez dodatkowych przeszkód | 124 600 | 22 712 | 39 401 | 237 / 384 |
| GOG z wyposażeniem | 102 605 | 15 482 | 36 198 | 247 / 323 |
| Adanos z wyposażeniem | 102 629 | 15 485 | 36 198 | 247 / 323 |

Na GOG w każdym z pięciu sektorów spadła liczba błędów RGB. Wczesny wariant ograniczający dodatkowe dynamiczne siatki do SysDyn dał w sumie 102 518 błędów RGB. Uwzględnienie także pozostałych LRENTDAT zwiększyło liczbę błędów o 87 w x-95000y0z-145000. W Studio reguła nadal zależy od typu i flag obiektu, żeby obejmowała także warstwy modów.

**Kontrola usługi Studio.** Dla magazynu Ardei na każdej kopii pozostało 308/318 trafień. Ubyły dwa dodatkowe bloki (7 → 5), różnice alfa spadły z 1007 do 880, a błędy RGB z 3001 do 2375. Kontrola maski `python -B test_lighting_masks.py x-5000y0z65000` objęła 4371 próbek na instalację. Dla każdej badanej maski porównano wybraną próbkę z osobnym obliczeniem przecięć promieni. Wynik zależy od materiału. Dla liści `g3_nature_plant_leaf_07_a.xshmat` pełna nieprzezroczystość dała 86 błędów na 109 próbek, pełna przepuszczalność 55. Dla tkaniny `g3_architecture_drapery_01_a.xshmat` było odpowiednio 12 i 22 na 36. Nie wyłączono wszystkich masek.

**Mody z własnymi XLMP.** Ponowiono `python -B test_lighting.py --objects --mod-lightmaps` dla katalogów `R_Immersive World` i `R_(ARP)_Knight Chronicle` w `V:\RisenDev\Gothic 3\Mods`. Użyto źródeł GOG i kopii Adanosa, z zależnościami wczytanymi w pamięci. Wyniki dotyczą odtwarzania RGB na wierzchołkach poza mapami tekstur. Liczba ocenianych punktów zależy od tego, które próbki pozostają czarne jednocześnie w pliku i obu prognozach. Poprzednie liczebności są w sekcji „Dodatkowe pomiary na modach”.

| Profil | Wystąpienia modeli | Ocenione punkty | Zgodny kierunek | RGB zgodne 10 bit | RGB zgodne 8 bit |
|---|---:|---:|---:|---:|---:|
| Knight Chronicle, każda instalacja | 31 | 8264 | 7258 | 6269 | 6284 |
| Immersive World, GOG | 252 | 147 176 | 122 821 | 112 474 | 115 081 |
| Immersive World, kopia Adanosa | 253 | 147 107 | 122 762 | 111 692 | 114 343 |

W Knight Chronicle na 34 dopasowania GUID odpadły trzy przypadki. Jeden wskazywał inny model, jeden miał nierozpoznane UV, a `arp_mesh_hidden_dungeon.xcmsh` miał niezgodną liczbę wierzchołków. W Immersive World trzy dopasowania na każdej kopii wskazywały inny model. Na kopii Adanosa nadal pozostaje niepełne powiązanie `silden_citizen.secdat`. To pomiary wybranych zasobów, bez oceny całej rozgrywki.

**Kontrole po zmianie.** Na obu instalacjach przeszedł `test_world.py` z ponownym odczytem NPC, obiektów CStat, roślinności i punktów warty. Przeszły też testy flag cieni, przesuwania przeszkody w pamięci, panelu PL/EN, CLI, Recast, śladów NPC, wdrożeń i kontroli wydania. Walk, SharedCrate, GuardCrate, ShiftCrate i Rounds zachowały `verified=True`. W tej serii nie uruchamiano gry, nie instalowano warstw i nie utworzono paczki wydania.

### XLMP po zmianie położenia i przy odtwarzaniu oryginału przed dodaniem wyposażenia

Łączna liczba 75 990 błędów przy pozostawieniu oryginalnych pikseli wymaga rozdzielenia prób. W 52 przypadkach model porównywano z nim samym w tym samym ustawieniu. Kopia oryginału wtedy zawsze pasuje. Test `python -B test_lighting.py --blocks --thresholds` wypisuje teraz `placement scores` i sprawdza sumy obu grup. Na GOG i Adanosie wyniki są identyczne.

| Porównanie | Próby | Bloki | Błędne piksele RGB przy zachowaniu oryginału | Po przeliczeniu | Naprawione | Nowe błędy |
|---|---:|---:|---:|---:|---:|---:|
| To samo ustawienie | 52 | 10 537 | 0 | 70 479 | 0 | 70 479 |
| Inne ustawienie tego samego modelu | 8 | 1890 | 75 990 | 21 731 | 56 047 | 1788 |

W ośmiu próbach z trzech sektorów (x85000y0z115000, x75000y0z-15000, x-5000y0z65000) trafiono 1251 z 1272 zapisanych bloków przy 32 nadmiarowych. W dodatkowej próbie na GOG zachowanie starych bloków, gdy obie symulacje dawały identyczny wynik, podniosło liczbę błędów do 21 813. Zachowanie poszczególnych pikseli dało 21 961, przy tolerancji 1 na kanał 22 034. Żadnej z tych reguł nie zastosowano w edytorze.

W całej próbie 57 z 98 dodatkowych bloków osiąga próg 11/255 dzięki własnym próbkom. Pozostałe 41 potrzebuje koloru sąsiada. Od sąsiadów zależy też 355 trafień. W x-5000y0z65000 odpowiednio 21, 15 i 113. Z 31 079 błędnych próbek bezpośrednich w zasięgu lamp rzucających cień 13 970 jest jaśniejszych niż w pliku, 17 056 ciemniejszych, 53 mają jednocześnie dodatnie i ujemne odchylenia powyżej tolerancji. Obecność lampy nie przesądza o przyczynie różnicy.

**Gdzie przybyło błędów po zmianie położenia.** W osobnej analizie w pamięci na obu instalacjach porównano wyłącznie piksele, w których oryginał mieścił się w tolerancji, a prognoza ją przekroczyła. Z 1788 nowych błędów 1055 przypada na `g3_myrtana_house_hut_01` w x75000y0z-15000, w tym 792 w ustawieniu `f06b80fd`. Pozostałe 733 przypadają na `g3_object_wood_palette_02` w x-5000y0z65000, w tym 697 w ustawieniu `c1530d46`. W 1722 przypadkach symulacja jest jaśniejsza od celu, w 64 ciemniejsza, w 2 kierunki zmian kanałów są różne. W 1627 miejscach pierwotny kolor był czarny, z uwzględnieniem pustych bloków.

Podział 1788 pikseli według miejsca daje 516 w nadmiarowych blokach, 3 w brakujących, 31 przy różnej masce, 562 próbki bezpośrednie i 676 pikseli wypełnienia. Wąska próba dwóch modeli nie wystarcza do ustalenia ogólnej korekty jasności. Dla magazynu Ardei kontrola przez usługę Studio dała na obu kopiach 5 nadmiarowych bloków z własnych próbek, 2 dzięki sąsiadom i 21 trafień zależnych od sąsiadów.

### Brakujące bloki XLMP według materiału i liczby lamp przed zmianą układu

`python -B test_lighting.py --blocks --thresholds` dał identyczne sumy dla 11 sektorów GOG i Adanosa. Każdy blok przypisano do największej liczby lamp z dodatnim wkładem w jednej próbce przed cieniowaniem. Przy uwzględnianiu sąsiada z lewej badane są także jego próbki. Kolumna „tylko brzeg” obejmuje braki, dla których zapisany obraz osiąga 11/255 wyłącznie w pierwszym wierszu lub pierwszej kolumnie. Dwa ostatnie warianty badano niezależnie. Pary liczb podają odzyskane bloki i nowe nadmiarowe bloki względem próby wyjściowej.

| Lampy | Brakuje | Tylko brzeg | Próg 10/255 | Bez zasłaniania |
|---|---:|---:|---:|---:|
| 0 | 66 | 65 | 0 / 0 | 0 / 0 |
| 1 | 87 | 51 | 4 / 26 | 59 / 526 |
| 2 | 68 | 32 | 7 / 11 | 62 / 586 |
| 3 | 58 | 22 | 2 / 16 | 58 / 449 |
| 4 i więcej | 34 | 17 | 2 / 9 | 34 / 166 |
| Razem | 313 | 187 | 15 / 62 | 213 / 1727 |

Wśród 66 braków bez dodatniego wkładu 6 wypada całkowicie poza zasięgiem lamp, a w 60 co najmniej jedna próbka mieści się w zasięgu. Trzeba jeszcze ustalić wpływ normalnych, tłumienia i wypełnienia brzegu. Najwięcej braków dotyczy `g3_architecture_wood_09_a.xshmat` (97, próg 10 odzyskuje 1 i dodaje 14), `g3_architecture_wood_04_a.xshmat` (76, 5 / 17) i `g3_myrtana_dungeon_wall_01_a.xshmat` (50, 2 / 0). Nie zmieniano progu ani plików XLMP.

W obu instalacjach sprawdzono też raport `blockTrial.thresholdGroups` dla magazynu w Ardei. Przetworzono 1513 bloków i 61 723 próbki na instalację. Symulacja odtworzyła obecność 296 z 318 zapisanych bloków i dodała 5 nadmiarowych. Sumy grup odpowiadają niezależnym licznikom próby. To porównanie danych w pamięci, bez uruchamiania gry.

**Kontrola zmian.** Przeszły testy widoku PL/EN, Recast i Detour, XNAV, nagrań NPC, pamięci podręcznej Adanosa, CLI, wdrażania oraz zabezpieczeń paczek. Próby Ardei na plikach GOG i Adanosa obejmowały również zadanie Hamlara w PL/EN. Zachowano 4591 dialogów AB, w tym 61 różnic. Nie tworzono paczki wydania.

## Stan nawigacji NPC

Studio zapisuje nowe strefy i połączenia w plikach `.node` oraz `NavigationMap.xnav`. W teście na danych Ardei po ponownym odczycie paczki sprawdzono dwie nowe strefy i cztery ścieżki. Adanos 1.3.1 odbudował siatkę po zmianie gruntu przy zachowaniu poprzedniej siatki na dysku. Dotychczas zarejestrowano dwa marsze do B i jeden powrót do A z ominięciem bryły skrzyni. Nadal brakuje potwierdzenia wykorzystania całego nowego połączenia w obu kierunkach oraz próby w klasycznym G3.

## Priorytety krytyczne

- [ ] Sprawdzić w grze, czy NPC korzystają z nowych stref i przechodzą ścieżkami w obu kierunkach. Zweryfikować automatyczne omijanie przeszkód.
- [x] Potwierdzić, że Adanos po zmianie świata odbudowuje NavMesh dla edytowanego obszaru. Potwierdzono w Ardei w Adanosie 1.3.1.
- [ ] Przetestować edytor i wyeksportowane mody na czystej instalacji klasycznego Gothic 3 bez modpacka.
- [x] Sprawdzić różne konfiguracje modpacka i kolejności ładowania modów w Studio.
- [x] Skontrolować szczeliny na granicach sektorów, kolizje i powierzchnie wielopoziomowe w wyeksportowanych plikach terenu.
- [ ] Ustalić, czy można przeliczać zapisane dane oświetlenia i cieni.
- [x] Rozszerzyć wykrywanie konfliktów eksportu przy jednoczesnej edycji tych samych warstw świata.

### Długie przeszkody, obrys strefy i dokładność UV — 29 grudnia 2026 r.

**Zapas strefy po odczycie XNAV.** Raport eksportu mierzy cały wielokąt nowej strefy względem lokalnego Recast w `navigation.connections[].landing`. Sprawdza też otwory wewnątrz obrysu. Przy zapasie poniżej 10 cm wyświetla ostrzeżenie i współrzędne XZ. `navigation cache --chain` dodatkowo liczy `landings` na trójkątach z sesji Adanosa, z sąsiednimi kaflami. Granica wycinka o promieniu 420 cm daje jedynie dolne oszacowanie zapasu. Poziom wybierany jest jak przy generowaniu strefy, z tolerancją pionową 180 cm. Blisko ułożone piętra mogą się nakładać w rzucie XZ.

**Dwie różne geometrie.** W próbie z wcześniejszą skrzynią `--posts --timed-return --observed-crate` po odczycie XNAV z plików GOG i Adanosa zapasy wyniosły 52,60 oraz 10,32 cm. Symulacja na drugiej trasie w obu kierunkach ominęła punkt 2. Kontrola XNAV po wczytaniu zachowała 93,31 cm odstępu od fizycznej bryły skrzyni. Sprawdzono warstwy, 104 zmienione wierzchołki i zadanie Hamlara w PL i EN. W GOG zachowano 4591 dialogów AB, w tym 61 różnic. Wcześniejszy zapis siatki Adanosa Rounds **bez skrzyni** `navmesh-2c4ac04aac93aabefde8e496edcaa428.bin` dał z CLI dla łańcuchów 1 i 2 odpowiednio 62,39 oraz 25,18 cm. Pokrycie strefy nie potwierdza użycia jej przez AI.

**Kontrola granicy drugiej strefy w GOG.** Użyto środka kafla (83002, −5796) cm, promienia 60 m i oryginalnego wielokąta Rounds. Pierwszą ladę ustawiono w (83144, 4117, −5564), drugą w (83030, 4116, −5344) cm, obie ze skalą 0,9 i obrotem o −10°. Zapas bez zmian i z pierwszą ladą wynosił 13,34 cm. Z drugą i z obiema wyniósł 2 cm przy XZ (82755, −5756) cm. Odległości w poziomie od tego punktu do brył wyniosły 248,59 i 311,10 cm. Bezpośrednie zajęcie tego miejsca przez ladę odpada. Przyczyna zmiany konturu wymaga dalszego sprawdzenia.

**Zakres kontroli.** Testy JavaScript PL/EN oraz Python dla śladów NPC, eksportu nawigacji, Recast, pamięci Adanosa, CLI, wdrożeń i zabezpieczeń wydania przeszły. Wszystkie pomiary w tej serii pochodzą z plików, wcześniejszych nagrań lub symulacji. Bez uruchamiania gry, zapisu do projektów i instalacji ani paczki wydania.

**Ślad NPC i siatka Adanosa.** W panelu i CLI można podać ID przeszkody z dwoma kołami NegCircle. Studio mierzy minimalny odstęp w XZ na każdym odcinku śladu względem całego wypukłego obrysu, także przy różnych promieniach. Poziom pary pochodzi z wysokości obiektu w XNAV. Bryła Box nadal ma osobny wynik. W panelu dodano przyczyny braku potwierdzenia obejścia i podpowiedzi PL/EN.

**Kontrola obrysu.** Próba numeryczna 5000 odcinków i par kół, w tym zerowej długości i współśrodkowych, dała maksymalną różnicę poniżej 0,000001 cm względem niezależnej minimalizacji. W `test_npc_trace.py --integration` na GOG i Adanosie użyto lady z Ardei `2da5ab13-c6eb-423d-a5fb-a6e59f2b47cf`. Odcinek kontrolny biegnie ponad 80 cm od każdego z kół osobno. Dla całego obrysu ma odstęp −84 cm i przecina 102 cm bryły Box. Testy rutyn Montera_Slave_02 i Tukasha wykorzystują syntetyczne ślady na odczytanym XNAV.

**Odczyt wcześniejszego nagrania.** W CLI `npc-trace` z `--actor-name Diego --chain 2 --detour --obstacle-id 80df7930-e163-4b3a-9e17-ab04d0ac88d4` kamień z dwoma kołami jest oddalony od przejść LongWatch o 828,37 i 829,20 cm. Żadnego przejścia nie uznano za obejście tej przeszkody. Zachowano wynik 0/3 do B i 3/3 do A przy 7354 próbkach.

**Próby przeszkód na danych GOG.** Zbadano lokalny Recast z kopiami `g3_object_counter_01.xcmsh` w pamięci. Z 360 pojedynczych ustawień 235 nie spełniało wymogu 10 cm zapasu od krawędzi dla pierwotnej strefy. W pozostałych 125 linia A → B omijała tę strefę. Wszystkie 51 układów dwóch lad nie spełniło kryterium zapasu. W badanych przykładach granica przy XZ (82755, −5756) cm leżała tylko 2 cm od strefy. Żaden wariant nie przeszedł do testu w grze.

**Pełne mapy światła.** `python -B test_lighting.py --blocks --raster` porównuje dotychczasowe wnętrza trójkątów z regułą górnej i lewej krawędzi po zaokrągleniu UV do 1/256 piksela. Interpolacja odbywa się w oryginalnych UV. Pomiar obejmuje także utracone próbki oraz bloki występujące tylko w jednej wersji. Na każdej instalacji przebadano 280 par położeń i 24 866 bloków w pięciu sektorach. Brak utraty i przyrostu próbek po uwzględnieniu krawędzi. W obu przypadkach 4 piksele RGB poprawione i 5 pogorszonych, liczba błędów w GOG wzrosła z 128 067 do 128 068, w Adanosie ze 128 091 do 128 092. Te same 4 poprawy i 5 pogorszeń wystąpiły na 276 parach po wyłączeniu trzech modeli pilotażowych. Maska alfa bez zmian, po 56 200 rozbieżności względem oryginału. Wariant pozostaje wyłącznie w teście.

### Cienie na modelach i przejście przez strefę Rounds — 29 grudnia 2026 r.

**Trójkąty przy granicy UV.** Raport w Studio (PL/EN) i CLI podaje indeksy wierzchołków w całym XCMSH, odległość od najbliższej krawędzi w pikselach mapy światła i ostrzeżenie do 1/64 piksela. To połowa kroku siatki używanej do szacowania pokrycia krawędzi w Studio. Nie ustalono dokładności użytej do stworzenia oryginalnego XLMP.

| Obiekt i początek GUID | Grupa / blok / piksel | Odległość w px | RGB przy pełnym świetle | RGB w XLMP |
| --- | --- | ---: | --- | --- |
| Namiot 3b75186d | 1 / 54 / (20, 4) | 0,00866 | 23, 18, 12 | 20, 15, 10 |
| Dom rybacki 441dbfc2 | 3 / 77 / (3, 13) | 0,00081 | 60, 46, 32 | 8, 6, 4 |
| Dom rybacki 441dbfc2 | 3 / 237 / (2, 3) | 0,00105 | 53, 41, 28 | 61, 47, 32 |
| Dom rybacki 441dbfc2 | 3 / 279 / (2, 9) | 0,00188 | 25, 20, 14 | 10, 8, 5 |
| Dom piętrowy a52b4dd4 | 0 / 31 / (13, 2) | 0,01219 | 2, 1, 1 | 13, 11, 8 |

Wyniki są identyczne dla GOG i Adanosa. W blokach 237 i 31 plik jest jaśniejszy od symulacji bez przeszkód. Zmiana samej widoczności lampy nie wyjaśni tych dwóch wyników.

**Próba doboru trójkąta na GOG.** W dziewięciu sektorach porównano trzy powyższe modele przy zaokrągleniu UV w teście pokrycia z regułą górnej i lewej krawędzi. Interpolacja nadal korzystała z oryginalnych UV. Po wyłączeniu trzech instancji z tabeli, na punktach wspólnych o zmienionej normalnej, wariant 1/16 piksela poprawił 10 i pogorszył 34 wyniki na 410. Wariant 1/32 poprawił 11 i pogorszył 8 na 195. Wariant 1/256 poprawił 6 na 10 bez pogorszeń. To zbyt mało próbek do zmiany algorytmu. Próba pomija punkty, które utraciły pokrycie, i nie mierzy skutków dla całych bloków.

**Ponowny pomiar pełnych bloków w pamięci.** `python -B test_lighting.py --blocks` objął po 280 par położeń modeli w pięciu sektorach GOG i Adanosa. W każdym wariancie sprawdzono 24 866 bloków, bez pominięć. Symulacja wykryła 7810 z 8316 obecnych bloków i dodała 282 nadmiarowe. Kryterium koloru to najwyżej 1 różnicy w każdym kanale RGB.

| Dane | Błędy po pozostawieniu starego XLMP | Naprawione | Nowe błędy | Pozostałe błędy | Zgodne piksele spośród porównanych po symulacji |
| --- | ---: | ---: | ---: | ---: | ---: |
| GOG | 590 361 | 484 365 | 22 071 | 128 067 | 304 746 / 432 813 |
| Adanos | 590 361 | 484 344 | 22 074 | 128 091 | 304 726 / 432 817 |

Pierwsze cztery kolumny liczbowe obejmują też piksele z bloków obecnych wyłącznie w starym położeniu. Ostatnia porównuje wynik symulacji z położeniem docelowym. W obu instalacjach maski różnią się w 56 200 z 766 687 miejsc. Wynik nie wystarcza do zapisywania prognozy w modzie.

**Regresja.** Przeszły testy `test_viewport.js` (PL i EN), `test_navmesh.py`, `test_native_navigation.py`, `test_npc_trace.py`, `test_adanos_nav.py`, `test_cli.py`, `test_deployment.py` i `test_release.py`. Próba `test_lighting_masks.py --cube x95000y0z-15000` przeszła na obu zestawach danych. Ponowna kontrola plików Walk, SharedCrate, GuardCrate, ShiftCrate i Rounds zwróciła `verified=True` i puste listy błędów. Bez uruchamiania gry, zapisu do projektów i instalacji ani tworzenia wydania.

**Zmiany w Studio.** Podgląd pełnych bloków światła CStat i CLI rozróżniają dwa błędy dla próbek z jedną lampą rzucającą cień. W `blockTrial.shadowProbe` pełne światło odtwarza zapisany kolor. W `blockTrial.shadowResidual` różnica utrzymuje się także bez cienia. Każda grupa wskazuje swoją największą rozbieżność. Studio wylicza liczby widocznych promieni zgodne z zapisem do 1 na kanał RGB i sprawdza, czy da się je osiągnąć przez samą zmianę przepuszczalności rozpoznanych masek. Wskazuje zgodne poziomy MIP, przeszkodę za maską i pierwsze przecięcie w ostatnich 25 cm promienia. Raport pokazuje długość interpolowanej normalnej modelu. Ostrzeżenie poniżej 0,5 jest wskazówką do kontroli wierzchołków.

**Magazyn w Ardei.** Na obu instalacjach przebudowa w pamięci obejmuje 1513 bloków i 61 723 próbki. W 10 274 bezpośrednich próbkach z zapisaną alfą i jedną lampą rzucającą cień znaleziono 58 różnic odtwarzanych przez pełne światło i 685 pozostałych. W grupie 0, blok 10, piksel (19, 7) potrzeba 4 widocznych promieni. Sieć przepuszcza 3 na MIP 0 i 2 na MIP 1–4, więc żaden z poziomów nie odtwarza RGB (48, 38, 25).

**Największa pozostała różnica.** Grupa 2, blok 365, piksel (14, 2), XYZ (90456,86 / 4840,68 / −13222,81) cm. XLMP zawiera czerń, symulacja daje RGB (110, 85, 59). Własny model magazynu przecina cztery promienie 8,84, 9,03, 1,88 i 1,74 cm przed końcem. Te przecięcia mieszczą się w zapasie na samocieniowanie. Dwa wektory normalne trójkąta są niemal przeciwne, długość po interpolacji wynosi 0,4444. Nie rozstrzygnięto przyczyny. W obu instalacjach przy zapasie 25 cm były 743 rozbieżności w modelu 10-bitowym. Zmiana na 1 cm zmniejsza błąd w tym punkcie, lecz daje 4279 rozbieżności w całej próbie magazynu. Przy 24 cm było ich 842, przy 26 cm 811.

**Kontrola niezależna od dopasowania filtrów.** `python -B test_lighting_masks.py --transfer` na dziewięciu sektorach obu instalacji. W próbie z wyłączeniem badanego odbiorcy i jego lamp było 1406 punktów w GOG i 1405 w Adanosie. W obu wariantach z 38 punktów poza zakresem masek 24 wymagają mniej widocznych promieni, 9 więcej, a 5 nie pasuje do żadnej liczby od 0 do 4. Te ostatnie obejmują trzy próbki domu rybackiego, jedną domu piętrowego i jedną namiotu w Varancie. Badanie punkt po punkcie potwierdziło granice z obliczeń grupowych. Zapas 24 cm przywrócił pięć zgodnych zakresów, ale wykluczył pięć innych. Przy 26 cm odzyskano sześć i utracono czternaście. Zgodność zakresu jeszcze nie oznacza poprawnego koloru.

**Nawigacja bez gry.** Na geometrii GOG sprawdzono 170 ustawień modelu `g3_object_crate_03.xcmsh` z obiektu `806931ce-c1f9-4984-8b4d-7a3ca54257ac` oraz 447 prób z dwiema skrzyniami tego typu. W 59 próbach pojedynczych i 412 podwójnych pierwotna strefa nie mieściła się na powierzchni Recast z zapasem 10 cm. W pozostałych 111 i 35 próbach linia A → B omijała strefę. Najmniejszy zmierzony odstęp w tych dwóch seriach z parami to 5,93 cm. Nie wprowadzano tych wariantów do projektów i nie przenoszono wyniku na silnik Adanosa.

### Przeszkoda na skrócie i porównanie tras przed wdrożeniem — 29 grudnia 2026 r.

**Zmiany w Studio.** Wynik trasy na siatce zawiera test odcinka prostego. Podgląd XNAV i CLI pokazują w `routeChecks[].recast` swobodną trasę w obu kierunkach, bez wymuszania przystanków. Ocena pomija trasy przez kilka lokalnych siatek, zbieżne końce, przesunięcia końców ponad 65 cm i odległości ponad 1 km. Dla pominiętych stref raport mierzy odstęp w XZ od całej łamanej. Odstęp zerowy wymaga jeszcze kontroli piętra, styczności i próbek. Brak wyniku testu odcinka w starszym mostku pozostaje niewiadomą.

**Eksport.** Poprzedni kandydat XYZ [82991, 4161, −5537] przy obrocie 20° i skali 1,32 pozostawił 83,41 cm dostępnego promienia przy wymaganych 90 cm. Studio pokazuje obie wartości. Przy drugim ustawieniu g3dit wyznaczył wejście B na zboczu 6,79 cm od granicy. Studio skraca wewnętrzny fragment nowej ścieżki wzdłuż tego samego odcinka, gdy nachylenie grozi przekroczeniem tolerancji i pozostaje miejsce na szerokość ścieżki. Posterunki i limit odchylenia 5 cm po odczycie pozostały bez zmian.

**Test na plikach.** Polecenie `python -B test_compatibility.py --ardea classic --load-ab --posts --timed-return --observed-crate ..\BeliarQA\Rounds\LongWatch\npc.tsv` oraz odpowiednik `--ardea adanos` bez `--load-ab`. W obu testach dodano `--control-mesh` z plikiem Rounds `navmesh-2c4ac04aac93aabefde8e496edcaa428.bin`. Źródło skrzyni `23b7dd63-6802-4773-84e7-82f41bbb2cbd`, kopia `fee934f0-ae48-48f0-ac50-6922c72db4f3`, XYZ [83010, 4161, −5560] cm, skala 1,52 bez dodatkowego obrotu. Koło NegCircle jest poza strefami i ścieżkami. Ponownie odczytano skrzynię, jej bryłę, koło, strefy i ścieżki. Zachowano wszystkie 4591 dialogów AB, w tym 61 różnic. Symulacja zadania Hamlara przeszła w PL i EN.

| Pomiar dla obu instalacji | A → B | B → A |
|---|---:|---:|
| XNAV bez drugiego połączenia, margines 35 cm | 23,302 m | 23,302 m |
| XNAV po odczycie, margines 0 i 35 cm | 10,559 m | 10,559 m |
| Odstęp trasy XNAV od bryły w XZ | 93,31 cm | 93,31 cm |
| Swobodna trasa Recast, odcinek prosty zablokowany | 10,12 m | 10,12 m |
| Odstęp Recast od bryły w XZ | 63,56 cm | 63,56 cm |
| Punkty w kolejności na pierwotnych granicach Rounds | 3/3 | 3/3 |
| Punkty w kolejności po ponownym odczycie XNAV na trasie Recast | 1/3 | 1/3 |

**Rozbieżność.** Recast przecina oba korytarze. Brakuje punktu 2. Po zastąpieniu wyłącznie wielokąta pośredniego wynik także spada do 1/3. Maksymalna zmiana położenia jego wierzchołka w XZ wynosi 5,66 cm. Linia przechodzi 1,19 cm od nowej granicy. Nałożenie skrzyni na wcześniejsze nagranie LongWatch daje 154,06 cm marszu do B wewnątrz bryły i 30,74 cm odstępu podczas powrotu. To odstęp linii stóp, poniżej promienia 35 cm. Nie ma nagrania z tą skrzynią.

**Kontrola granic.** W obu instalacjach pierwotny wielokąt po zmianie mieści się na siatce, ale od krawędzi dzieli go tylko 5,34 cm przy zapasie 10 cm w generatorze. Różnica wysokości wierzchołków względem siatki sięga 16,3 cm. Po przeliczeniu i zaokrągleniu współrzędnych odstęp wynosi 10,32 cm, a różnica wysokości najwyżej 0,4 cm. Pozostawiono nową strefę i wynik 1/3 w Recast.

**Oświetlenie.** `test_lighting_masks.py --g3dit` potwierdził 97 masek na GOG i 104 na Adanosie. Nadal brakuje jednej tekstury pióra, a 16 materiałów modów ma niespójne długości. W `--transfer` sprawdzono dziewięć sektorów, wyłączając z doboru parametrów badany obiekt i jego lampy. W próbie pozostało 1406 punktów GOG i 1405 Adanosa. Na obu wynik wyniósł 629 rozbieżności bez dodatkowych filtrów, 627 po uwzględnieniu rzutu tekstury, 631 po rozszerzeniu o progi alfa i 640 w niezależnej próbie z przesunięciem UV ±0,5 teksela w obu osiach. Zmiany dotyczą tylko diagnostyki.

**Regresja.** Przeszły `test_navmesh.py`, `test_native_navigation.py`, `test_npc_trace.py`, `test_adanos_nav.py`, `test_cli.py`, `test_deployment.py`, `test_release.py` i `node test_viewport.js`. Bez nowej instalacji, zapisu projektu ani paczki wydania.

### Pełna zmiana warty na drugiej trasie — 29 grudnia 2026 r.

**Przed powtórzeniem próby.** Odczytano wszystkie 351 422 pozycje z nagrań Walk, GuardCrate, ShiftCrate i Rounds/PostTrace. Żadna postać nie przeszła od A do B na trasie 2. Wcześniejsza próba zapewniała 90 s symulacji na objęcie pierwszej warty. Powtórzono sesję na tym samym wdrożeniu i istniejącej siatce NPC. Zachowano punkty A (83250, 4080, −5943) i B (82731, 4099, −5173) cm, tolerancję 70 cm i ten sam dialog. Zmieniono tempo zegara i długość nagrania na `--time-of-day 8 --day-minutes 5 --clock-frame-seconds 0.0166666667 --frames 12600`, co dało 150 s do wieczora i 210 s łącznie.

**Wynik w silniku.** W 79,8167 s symulacji Diego zabił dzika, w 109,567 s objął wartę. Zarejestrowano 7354 próbki Diega (ID 1361 potwierdzone w dzienniku sesji). Pierwszy osiągnięty punkt to A. Pełna runda A → B → A bez przerw, bez kolejnej rozmowy. Najbliższe pozycje były 12 cm od A i 4 cm od B. Sesja doszła do limitu 12 600 klatek. W obu próbach wymuszono wyzwolenie Ardei i dialog. Nie sprawdzano naturalnego przebiegu wyzwolenia.

| Kierunek | Przedział rejestratora w ms | Próbki | Punkty XNAV w kolejności | Odległość w XZ od Detour, mediana / maks. | Odległość w XZ od odcinka A–B, mediana / maks. |
|---|---:|---:|---:|---:|---:|
| A → B | 134665–138095 | 163 | 0/3 | 148,99 / 229,02 cm | 5,55 / 7,29 cm |
| B → A | 166636–170355 | 175 | 3/3 | 22,40 / 52,42 cm | 100,82 / 179,02 cm |

**Interpretacja.** W kierunku B próbki nie przecinają żadnego z nowych obszarów. Dodatkowe sprawdzenie odcinków między próbkami co najwyżej co 10 cm też dało 0/3. Wszystkie 338 pozycji na obu przejściach mają pod sobą trójkąt bieżącej siatki NPC. Maksymalna różnica wysokości to 20,69 cm w kierunku B i 20,31 cm w kierunku A. Starsze siatki `83efcef6…` i `a34aa0f0…` dały w obu kierunkach 9,441 m po linii prostej w XZ. Podobieństwo samej geometrii do starszych tras nie dowodzi użycia starszej siatki. Dziennik wskazuje 464 807 wielokątów z pamięci podręcznej. Nie ma podstaw do zaliczenia użycia całego nowego połączenia w obu kierunkach.

**Kontrola bez ponownego startu.** Dla projektu `BeliarRoundsClassic` w `qa/ArdeaPosts` użyć `npc-trace` z TSV z LongWatch, `--actor-name Diego --chain 2 --detour`, ścieżką `--log` do `LongWatch\Session\viewer.log` oraz `--cache-dir` do `Rounds\User\AppData\Local\Adanos\NavmeshCache`. CLI i panel mierzą odległość od łamanej Detour i od prostego odcinka, oddzielnie dla obu kierunków. Współrzędna Y jest pomijana w tych dwóch miarach. Zgodność z wysokością powierzchni sprawdzono w osobnym teście plików.

**Drożność odcinka na siatce.** Mostek `navmesh.exe` po wyznaczeniu trasy testuje dodatkowo prosty odcinek przez `dtNavMeshQuery::raycast`. Wymaga dotarcia do właściwego wielokąta celu, co ogranicza fałszywe wyniki przy nakładających się piętrach. Odległość od prostej w XZ liczona jest względem zadanych punktów A i B, natomiast zapytanie o drożność korzysta z punktów dopasowanych do siatki. W CLI pola `forwardSegment` i `reverseSegment` są w wyniku `navigation cache`, a `passes[].detour.segment` w raporcie `npc-trace --detour`. Starszy mostek nie zwraca oceny odcinka.

| Siatka i trasa | A → B | B → A |
|---|---|---|
| Rounds i Walk, przejście 2 | drożny, 8 wielokątów | drożny, 8 wielokątów |
| Walk, posterunek 1 bez skrzyni | drożny, 11 wielokątów | drożny, 11 wielokątów |
| ShiftCrate, posterunek 1 ze skrzynią | niedrożny po 2 wielokątach | niedrożny po 7 wielokątach |

Wyniki CLI na LongWatch i ShiftCrate zgadzają się z odczytem bezpośrednim. Na drugiej trasie istnieje skrót, choć obie łamane wyznaczone przez `findPath` i `findStraightPath` biegną dookoła. Sama dostępność skrótu nie wyjaśnia, dlaczego silnik wybrał go tylko w jedną stronę.

**Regresja.** Na obu instalacjach ponownie przeszły eksport, odczyt i test dojścia do A z marginesami 0 i 35 cm. Zbudowano lokalnie mostek x64 z istniejących źródeł. Przeszły testy rejestratora, `test_navmesh.py`, `test_native_navigation.py`, `test_npc_trace.py`, `test_adanos_nav.py`, `test_cli.py`, `node test_viewport.js` i syntetyczne `test_deployment.py`. Bez ingerencji w instalacje i projekty użytkownika, bez paczki wydania.

### Drugi posterunek w Ardei i pomiar odległości od trasy — 29 grudnia 2026 r.

**Pliki.** Wariant `test_compatibility.py --ardea classic --posts --timed-return --save-walk --load-ab` oraz odpowiednik `--ardea adanos` z danymi z modami utworzyły `qa/ArdeaPosts/BeliarRoundsClassic.json` i `BeliarRoundsAdanos.json`. Oba zachowują komendy ręczne i aktywny `Start`. Nowy dialog `G3S_Diego_BeliarRounds` ustawia pracę w A, odpoczynek w B i sen w A. Po eksporcie sprawdzono ponowny odczyt punktów i rutyn, dialogi PL/EN, zadanie Hamlara i geometrię. Dla GOG zachowano 4591 dialogów AB, w tym 61 różnic.

**Symulacja.** Dla obu instalacji dojście od zaobserwowanego startu Diega do A ma w XNAV 98,395 m bez przerw i zablokowanych końców, przy marginesach 0 i 35 cm. Przejście A ↔ B skróciło się z 23,302 do 10,438 m w obie strony. Syntetyczny ślad trafił we wszystkie punkty. Opcja `--control-mesh` z siatką NPC z sesji Walk dała w Detour 80,268 m dojścia, 10,730 m A → B (brak próbki na pierwszej ścieżce) i 10,055 m B → A (3/3). Te same wyniki drugiego przejścia uzyskano na siatce z sesji Rounds. To dwie symulacje na siatkach Adanosa z danych GOG.

**Rejestrator.** Posterunek B leży 104,8 m od początku układu Adanosa. Rejestrator samodzielny odrzucał pozycje poza promieniem 100 m. Zwiększono go do 110 m. Przeszedł test kompilacji x64, współrzędnych, zasięgu, odstępów próbek oraz odmowy nadpisania pliku. Zaktualizowano wyłącznie dodatek w `BeliarQA\TraceEngine`.

**Jedna sesja Adanosa 1.3.1.** Wszystkie wcześniejsze kopie QA miały własne aktywne wdrożenia. Sprawdzono zgodność 66 plików nowej kopii z GOG i wdrożenie `20261229-111033-fd33ab39fd55` w `V:\RisenDev\BeliarQA\Rounds\Gothic 3`. Wymuszono wyzwolenie Ardei i jedną rozmowę z Diegiem. Użyto `--frames 7800 --time-of-day 8 --day-minutes 3 --clock-frame-seconds 0.0166666667`. W klatce 30 padła kwestia „[QA] Pilnuj A, wieczorem przejdź do B i nocą wróć do A.” W 79,8167 s Diego zabił dzika. W 114,383 s gra odnotowała objęcie warty. Sesja zakończyła się prawidłowo po 130 s symulacji. Walka i czas dojścia mogły opóźnić dotarcie do A. Sam dziennik nie rozstrzyga przyczyny. Nie uruchamiano klasycznego G3 ani gry na danych z modpackiem.

**Nagranie.** `sim-ticks.tsv` potwierdza Diega pod numerem 1361. Zarejestrowano 4050 próbek, maksymalny promień 104,83 m. Poniższe wartości w ms mierzy rejestrator, niezależnie od czasu symulacji.

| Obserwacja | Wynik |
|---|---|
| Pierwszy punkt w promieniu 70 cm | B w 80 964 ms |
| Najbliższa wcześniejsza pozycja względem A | 520,55 cm w 77 696 ms. Żadna próbka dojścia nie leżała na trzech bramkach |
| B → A | 85 925–89 693 ms, 185 próbek, 8,939 m między granicami pomiaru |
| Kolejne trafienia B → A | ścieżka 86 190 ms, strefa 87 303 ms, ścieżka 88 979 ms |
| Najmniejsze odległości w całym nagraniu | 4 cm od B i 12 cm od A |
| Odległość od łamanej Detour dla B → A w XZ | mediana 22,49 cm, maks. 52,42 cm w 87 324 ms |

Brak pełnego cyklu A → B → A. Pokrycie geometrii przez ślad stóp nie potwierdza wykorzystania konkretnych identyfikatorów XNAV przez silnik. Na trasie 1 w odrębnej próbie ShiftCrate nadal potwierdzono ominięcie skrzyni w obie strony.

**Studio i CLI.** Dla pojedynczego NPC `firstArrival` pokazuje pierwszy osiągnięty koniec i najbliższą wcześniejszą próbkę przy drugim końcu. `npc-trace --chain 2 --detour` porównuje zakończone przejścia z łamaną Detour w danym kierunku. W panelu można wybrać na mapie pozycję największej rozbieżności. Przy kilku siatkach pasujących do dziennika symulacja jest dopuszczona wyłącznie po sprawdzeniu identyczności całych danych poza zweryfikowanym 64-znakowym kluczem v5. Weryfikacja wdrożenia nadal wymaga jednoznacznego pliku. Dla Rounds i Walk zgodne są dane siatek `2c4ac04a…` i `541ef750…`. W powtórnym odczycie ShiftCrate i GuardCrate zgodne są `3eb51822…` i `b9c9ebe1…`. Dla ShiftCrate mediana A → B liczona ze średniej dwóch środkowych wartości wynosi 15,54 cm, maksimum 62,28 cm. Dla B → A uzyskano 147,42 i 200,66 cm.

### Dobór MIP na podstawie rzutu tekstury — 29 grudnia 2026 r.

W `test_lighting_masks.py --transfer` obliczono pochodne UV w osiach dominującej ściany mapy sześciennej przed zawinięciem tekstury. Dla poziomów 0–4 porównano najbliższy teksel, filtr dwuliniowy i trójliniowy. Ostatni interpoluje alfę przed porównaniem z progiem. Kontrole syntetyczne obejmują szew tekstury, zmianę rozmiaru ściany, granice MIP i wykluczenie badanej próbki z doboru filtra.

| Dane | Liczba próbek | Najbliższy teksel | Dwuliniowy | Trójliniowy | Dobór na niezależnych obiektach |
|---|---:|---|---|---|---:|
| GOG | 1406 | 1041 / 984 / 909 / 817 | 1039 / 979 / 907 / 814 | 1038 / 966 / 904 / 821 | 627 |
| Adanos z modami | 1405 | 1041 / 983 / 908 / 817 | 1039 / 978 / 906 / 814 | 1038 / 965 / 903 / 821 | 627 |

Kolejność rozmiarów to 128, 256, 512 i 1024 piksele na bok. Wyniki to liczby błędów RGB względem XLMP. Sam dobór MIP według rzutu dał co najmniej 814 błędów przy 753 dla najbliższego teksela MIP 0. Po dołączeniu nowych wariantów do wcześniejszego doboru na innych obiektach wynik poprawił się z 629 do 627 tylko dzięki pięciu próbkom `drapery_01` na `house_hut_02`. Dla sieci na domu rybaka pozostały 194 błędy. Test dotyczy plików bez zapisu XLMP.

**Test progów i wielu przecięć maski.** Na tych samych próbkach rozszerzono wybór o ścisłe porównanie alfy z progiem materiału, stałe progi 64, 128, 192 oraz wariant uwzględniający tylko najbliższą trafioną powierzchnię maski. Oceniono MIP 0–4 z najbliższym tekselem i filtrem dwuliniowym. Test syntetyczny sprawdza próg równy alfie, kilka trafień na tym samym promieniu oraz wpływ bliższej powierzchni. Nowe reguły wybrano dla 560 próbek GOG i 559 z modami. W obu instalacjach wynik pogorszył się z 627 do 631 błędów. Na domu rybaka dla `wallhang_01` liczba błędów wzrosła z 194 do 196, a dla `wallhang_03` spadła z 48 do 46. Zachowano dotychczasowe ustawienia edytora.

### Wieczorna zmiana warty w Ardei — 29 grudnia 2026 r.

**Poprawka XNAV.** Dodanie samego punktu rutyny rozszerzało obszar ponownego wyznaczania blokad. `FreePoint` ma zasięg interakcji i nie ma fizycznej bryły. Po odrzuceniu tego zasięgu przez `meshes.describe` kod `native_navigation.tiles` stosował dla niego zastępcze wymiary przeszkody. Teraz pomija obiekty typu `point` przy wyborze obszaru Recast. Test w `test_native_navigation.py` odróżnia kopię punktu od zwykłego obiektu bez wymiarów.

**Porównanie z GuardCrate.** Nazwa projektu wpływa na GUID nowych ścieżek i stref, więc do porównania użyto w pamięci identyfikatora projektu kontrolnego. Przed poprawką różniło się 97 bajtów w `NavigationMap.xnav`. Zmieniły się wielokąty blokad, przy zgodnych portalach i 74 146 rekordach przeszkód kołowych. Po poprawce cała mapa XNAV i oba pliki stref są identyczne bajt po bajcie z GuardCrate. Projekt testowy zachował własne identyfikatory. Zweryfikowano 66 plików bazowych GOG i wdrożenie `20261229-105002-b6fad437dd13` tylko w `V:\RisenDev\BeliarQA\ShiftCrate\Gothic 3`.

**Test plików.** `test_compatibility.py --ardea classic --timed-return --observed-crate … --save-walk --load-ab` utworzył osobny projekt `qa/ArdeaReturn/BeliarShiftCrateClassic.json`. Dla `--ardea adanos` sprawdzono wariant z modami w pamięci. Po ponownym odczycie rutyna `BeliarShift` ma punkty pracy B, odpoczynku A i snu A. Początkowa rutyna nadal nazywa się `Start`. Zachowano oba ręczne rozkazy powrotu, do A i do oryginalnego `Start`. Sprawdzono skrzynię, obrys przeszkody, obie nowe strefy, cztery połączenia, zmianę 104 wierzchołków oraz kompilację dialogów. W GOG z balansem alternatywnym zachowano 4591 pierwotnych dialogów, w tym 61 różnic.

**Symulacja.** Na obu zestawach danych zadanie Hamlara w PL i EN wymaga jabłka i daje 100 PD tylko raz. Po odczycie paczek XNAV trasa A → B i B → A ma po 14,445 m przy zerowym marginesie oraz 15,351 m przy 35 cm. Syntetyczny ślad obejmuje po trzy punkty kontrolne w obu kierunkach. Na zapisanej wcześniej siatce NPC Adanosa z GuardCrate odległości Detour wynoszą 12,446 m i 12,597 m, a odstęp od rzutu bryły skrzyni odpowiednio 27,99 i 44,07 cm. To prognoza dla istniejącej siatki.

**Pomiar w silniku.** Jedna sesja Adanosa 1.3.1 na izolowanej kopii GOG z modem QA, bez wczytywania i zapisywania gry. Uruchomiono przechwytywanie na 3300 klatek (55 s symulacji) z `--time-of-day 18 --day-minutes 3 --clock-frame-seconds 0.0166666667`. Wymuszono wyzwolenie Ardei i rozmowę. W klatce 30 padła kwestia „[QA] Obejmij wartę do wieczora.”, w 9,25 s silnik odnotował objęcie warty. Powrót nastąpił bez drugiej rozmowy. Nie mierzono dokładnej godziny przełączenia rutyny. Silnik załadował sześć warstw i zakończył sesję po osiągnięciu limitu klatek. Powstał `navmesh-3eb5182268b8fee1f0ed7b63e2829333.bin` (464 812 wielokątów, 37 635 kafli). Od siatki GuardCrate różni go wyłącznie 64-znakowe pole nagłówka na pozycji 12.

`sim-ticks.tsv` potwierdza Diega pod numerem 1361. CLI odczytało 2342 próbki bez przerw, dokładne pozycje A i B i jeden pełny powrót. Czas rejestratora podano w ms, niezależnie od zegara symulacji.

| Kierunek | Czas między granicami 70 cm | Punkty w kolejności | Pozostałe trafienia | Bez próbki | Odstęp od bryły w XZ |
|---|---:|---:|---|---|---:|
| A → B | 2666–11416 | 2/3 | brak | 3 | 43,60 cm |
| B → A | 18914–25404 | 0/3 | strefa nr 2 w 19 704 ms | 1 i 3 | 29,60 cm |

Przy powrocie próbka (87527, 5088, −10120) leży w nowej strefie, mimo braku próbki na pierwszej ścieżce. W raporcie PL/EN można ją teraz pokazać na mapie. CLI zwraca takie pozycje w `unsequencedCheckpoints`. W obu kierunkach długość śladu wewnątrz bryły wyniosła 0 cm, choć stopy weszły w szerszy obrys kołowy o 15,97 i 28,54 cm. Pomiar dotyczy położeń stóp. Nie potwierdza odstępu całego ciała, decyzji AI ani przejścia po wszystkich nowych ścieżkach. Brak próby kontrolnej B → A bez skrzyni. Klasycznego G3 nie uruchamiano.

**Zgodność przebiegu z Detour.** W siatce ShiftCrate dla A i B zaokrąglonych do centymetrów Detour wyznaczył 12,445 m i 12,597 m. Dla każdej próbki z przedziałów podanych w tabeli zmierzono najmniejszą odległość w XZ do łamanej Detour. Dla 408 próbek A → B mediana wyniosła 15,54 cm, maksimum 62,28 cm. Dla 303 próbek B → A mediana wyniosła 147,42 cm, maksimum 200,66 cm. W drodze powrotnej Diego obszedł skrzynię po tej samej stronie co w drodze na wartę, a Detour wyznaczył powrót po przeciwnej stronie. Odległość próbek powrotu od łamanej A → B ma medianę 5,95 cm i maksimum 40,98 cm. Sam odstęp od bryły nie określa strony obejścia.

**Wrażliwość symulacji na położenie A.** Na przekroju X = 88200 cm zmierzono przesunięcie Z względem środka skrzyni. Nagranie dało +102 i +90 cm, Detour z dokładnym B dał +89,33 i −101,57 cm. Dla każdej wartości d = 5, 15, 35 cm sprawdzono dziewięć kombinacji przesunięć X i Z punktu A o −d, 0 lub +d. Kierunek A → B pozostał po stronie dodatniej w każdym przypadku. Powrót był po stronie dodatniej dla 0/9, 1/9 i 3/9 ustawień. Wystarczyło np. przesunięcie A o (−15, +15) cm. To test czułości, bez zmieniania projektu i bez dowodu, że silnik przesunął cel.

**Regresja.** Po poprawce powtórzono test plików i symulacji obu instalacji, w tym AB dla GOG. Przeszły `test_native_navigation.py`, `test_npc_trace.py`, `test_adanos_nav.py`, `test_cli.py` i `node test_viewport.js`. Powtórny odczyt tego samego nagrania przez CLI potwierdził dodatkową próbkę przy niezmienionym wyniku kolejności.

### Cienie na innych obiektach i przy innych lampach — 29 grudnia 2026 r.

`python -B test_lighting_masks.py --transfer` porównuje istniejące XLMP z obliczeniami dla dziewięciu sektorów. Dla każdego materiału i pary siatek (przeszkoda, odbiornik) wyłącza z doboru filtra badany GUID odbiornika oraz wszystkie użyte przy nim pozycje lamp. Wybiera najmniej błędów spośród pełnej nieprzezroczystości i dwóch filtrów maski dla poziomów MIP 0–4. Błąd oznacza odchylenie o więcej niż 1 w dowolnym kanale RGB. Test syntetyczny sprawdza wykluczenia. Wyniki dotyczą plików, bez renderowania w grze.

| Dane | Próbki w 22 grupach | Pominięte bez niezależnego porównania | Błędy przy pełnej nieprzezroczystości | Najbliższy teksel MIP 0 | Dobór na innych obiektach | Minimum przy znajomości wyniku |
|---|---:|---:|---:|---:|---:|---:|
| Czysty GOG | 1406 | 3033 | 866 | 753 | 629 | 593 |
| Adanos z modami | 1405 | 2740 | 865 | 753 | 629 | 593 |

Wiersz `Matched samples` porównuje reguły na tych samych próbkach, z wykluczeniem wszystkich pozycji lamp zaobserwowanych przy danym odbiorniku również w innych grupach. W obu instalacjach sam materiał dał 691 błędów. Dodanie modelu przeszkody obniżyło tę liczbę do 639, a uwzględnienie także modelu odbiornika do 629. Test obejmuje również przypadek lampy współdzielonej pomiędzy grupami.

Na domu rybaka dla siatki sieci `wallhang_01` liczba błędów spadła z 254 do 194 na 294 próbki, dla trzciny z 115 do 35 na GOG i ze 114 do 35 z modami. Dla deski `fishing_plank_01` wzrosła z 9 do 19 na 25. Nawet przy znajomości wyniku dla każdego odbiornika zestaw badanych filtrów pozostawia 593 błędy. Nie włączono zapisu zmienionych XLMP.

`Residual errors` pokazuje granice dopasowania ze znajomością docelowego koloru. Na obu instalacjach wybór osobnego filtra dla każdej próbki pozostawia 274 błędy. Dowolny udział światła w krokach ¼ pomiędzy pełną nieprzezroczystością i pełnym przepuszczaniem maski daje 38 błędów. Po pominięciu nawet tych granic pozostaje 5 błędów. Dla `wallhang_01` na domu rybaka wartości wynoszą 71, 5 i 3. Są to dolne granice błędu, a nie wyniki prognozy.

### Powrót na stały posterunek, zapisy CP i pomiar cieni — 29 grudnia 2026 r.

**Stan 4/7.** W tym etapie nie uruchamiano gry ani nie zmieniano wdrożeń. Użyto poprzednich nagrań, odczytu plików, symulacji i testów z zastąpionym uruchamianiem procesu. Bez zmian instalacji, zapisów i projektów użytkownika, bez paczki wydania.

#### Dwie wersje pomiaru A → B → A

Zwykły powrót do `Start` kończy się w (88306, 5115, −11121) cm. Detour wyznaczył do tego celu 14,089 m z odstępem 432,68 cm od skrzyni. Dlatego `--return-post` dodaje osobną kopię punktu Guard w A (88540, 5158, −10058) cm z GUID `8d56b750-bae7-4e16-9f48-52ca7c86540e`. Zachowano oryginalne `Start`, `Braga` i punkt B (87334,992 / 5062,179 / −10186,147) cm. Kwestie PL i EN wywołują osobno `BeliarGuard`, `BeliarReturn` oraz `Start`. Pierwszy test ujawnił precyzję poniżej 1 cm w punkcie B. Zaokrąglenie dotyczy sprawdzenia zgodności ze śladem rejestratora. Obliczenia używają oryginalnej pozycji.

**Pliki.** Dla obu wariantów przeszły eksport w pamięci i ponowne wczytanie na czystym GOG i danych z modami. Dla GOG zapisano i ponownie otwarto dwa osobne projekty w `qa/ArdeaReturn`, a w teście `--load-ab` wczytano również warstwy balansu alternatywnego. Zachowano 4591 wcześniejszych dialogów AB, w tym 61 różnic. Symulacja zadania Hamlara w obu językach wymaga jabłka i przyznaje 100 PD tylko raz. Porównanie JSON potwierdza zgodność źródeł bazowych, instancji, dialogów, rzeźby terenu i planu nawigacji. Różnią się identyfikator i tytuł, wpis skrzyni oraz wykaz jej źródeł.

| Symulacja obu kierunków | Kontrola | Skrzynia |
|---|---:|---:|
| XNAV po wczytaniu warstw, zapas 0 cm | 14,244 m | 14,445 m |
| XNAV po wczytaniu warstw, zapas 35 cm | 14,244 m | 15,351 m |
| Detour na zapisanych siatkach A → B | 12,246 m | 12,446 m |
| Detour na zapisanych siatkach B → A | 12,246 m | 12,597 m |

W XNAV trasy wybrały obie właściwe ścieżki w kolejności bez luk i blokad końców. Syntetyczny ślad A → B → A zaliczył wszystkie punkty. Na siatce kontrolnej Detour oba kierunki przecinają 139,31 cm przyszłej bryły. Po zmianie minimalne odstępy w poziomie wynoszą 27,99 i 44,07 cm. Wykorzystano siatki Walk i GuardCrate sprzed dodania stanowiska. Różnice względem wcześniejszej symulacji wynikają z użycia dokładnego punktu B. Nie ma jeszcze nagrania faktycznego powrotu.

**Powtórzenie bez zapisywania projektów.** Uruchomić z katalogu Studio. Dla wariantu z modami zmienić `GOTHIC3_DIR` na `V:\RisenDev\Gothic 3` i `classic` na `adanos`.

```powershell
$env:GOTHIC3_DIR = 'V:\TestyG\Gothic 3'
$qa = 'V:\RisenDev\BeliarQA'
python -B test_compatibility.py --ardea classic --return-post
python -B test_compatibility.py --ardea classic --return-post --observed-crate "$qa\Walk\GuardTrace\npc.tsv" --control-mesh "$qa\Walk\User\AppData\Local\Adanos\NavmeshCache\navmesh-541ef7506e42b8ffce069b9a8fda8ac4.bin" --edited-mesh "$qa\GuardCrate\User\AppData\Local\Adanos\NavmeshCache\navmesh-b9c9ebe193260294c07edbdb91ad4264.bin"
```

#### Lokalizacja zapisów CP 1.75.20108.14

**Analiza statyczna.** W czystym GOG, instalacji z modami, Walk i GuardCrate sprawdzono identyczny `Game.dll`, SHA-256 `4491a10cdd5908a6f6d9111e0bd5406add7a79901eeeb8d80f769858147a6ca4`. Importy i eksporty PE odczytane przez REA, wywołania sprawdzone w lokalnym kodzie x86 przez Capstone. Eksport 4341 `gCWorld::GetSaveGameFolder` pod 0x101992C0 wywołuje `SHGetFolderPathA` z argumentem 5 (CSIDL_PERSONAL z ShlObj_core.h) i dodaje `\gothic3\`. Funkcję wywołują m.in. lista zapisów, odczyt i zapis konfiguracji oraz zapis świata. `UserOptions.ini` trafia do `ReadConfigFile` pod 0x1000CAE3. W tym fragmencie nie ma odczytu `Workspace.SaveGames`. Wniosek dotyczy sprawdzonej wersji i nie wyklucza zmian wprowadzanych przez dodatkowe wtyczki.

**Studio.** Panel wdrożenia klasyka, `doctor` i `deploy status` pokazują przewidywany katalog `classicFolder`. Studio porównuje wariant ANSI i Unicode ścieżki Dokumentów. Dla wszystkich czterech kopii uzyskano tę samą ścieżkę, również po ustawieniu zmiennych środowiska na katalogi QA. Opcjonalne `deploy launch --engine classic --expect-classic-folder <pełna ścieżka>` sprawdza wersję EXE, zawartość Game.dll i aktualną ścieżkę przed startem. Nie tworzy odrębnego profilu. W teście ze zmockowanym startem procesu próba użycia folderu GuardCrate została odrzucona. `test_deployment.py` sprawdził zgodną, nieznaną, względną i błędną ścieżkę, niezgodną wersję, inną DLL i wybór Adanosa. `node test_viewport.js` sprawdził oba języki i zmianę widoku po wyborze silnika. Przeszedł też `test_cli.py`.

#### Środki tekseli sześciennej mapy cienia

**Test plików.** `python -B test_lighting_masks.py --cube` porównuje na tych samych punktach cztery dokładne promienie i ich odpowiedniki skierowane do środków tekseli dominującej ściany mapy sześciennej. Dla każdej rozdzielczości od nowa wyznacza przecięcia, głębokości i UV. Obraz diffuse pozostaje na MIP 0. Zliczono punkty z błędem większym niż 1 na dowolnym kanale RGB względem XLMP. W dziewięciu komórkach wybrano do 20 000 punktów na komórkę z jedną lampą. Podział na grupy obejmuje wszystkie warianty promieni. Pominięto punkty z kilkoma różnymi rozpoznanymi maskami. Grupa kontrolna obejmuje promienie bez trafienia w rozpoznaną maskę przed pełną przeszkodą.

| Dane i grupa | Punkty | Promień dokładny | 128 | 256 | 512 | 1024 |
|---|---:|---:|---:|---:|---:|---:|
| GOG, jedna maska | 4875 | 1903 | 2073 | 1953 | 1917 | 1920 |
| GOG, kontrola | 115 550 | 7362 | 10 133 | 7943 | 7489 | 7393 |
| Adanos, jedna maska | 4553 | 1807 | 1959 | 1851 | 1831 | 1829 |
| Adanos, kontrola | 115 880 | 7632 | 10 396 | 8212 | 7757 | 7662 |

Na obu instalacjach dla 1159 punktów przy sieci rybackiej MIP 0 z dokładnym promieniem daje 690 błędów, a wariant 1024 daje 682. Poniżej 250 cm od lampy liczba błędów zmienia się z 40 na 41, między 250 a 500 cm z 332 na 343, od 500 cm z 318 na 298. Dla 953 punktów przy Varant Sheet 01 B liczba błędów rośnie ze 170 do 175, podczas gdy pełna powierzchnia dla dokładnych promieni daje 52. Nie ma podstaw do zmiany głównego filtra. Sprawdzono też wcześniejszy tryb pięciu poziomów alfy na komórce Ardei na obu instalacjach. Testy nie zapisują XLMP.

### Diego w Ardei przed dodaniem skrzyni i po zmianie — 29 grudnia 2026 r.

**Silnik Adanos 1.3.1 (1e5bb572), jedna ukończona sesja kontrolna.** W odizolowanym `BeliarQA\TraceEngine` użyto ReShade 6.9.1 i rejestratora `BeliarNpcCapture.addon64`. Źródłem danych była kopia czystego G3 z sześcioma warstwami projektu `BeliarWalkClassic`, wdrożenie Walk `20261228-141829-ebbbeab20f6e`. Pierwsza próba skończyła się na kontroli istniejącego katalogu wyjściowego. Właściwa sesja zapisała 1800 klatek do nowego katalogu. Zakończenie potwierdza `Walk\GuardTrace\Session\viewer.log`. Wymuszono wyzwolenie Ardei i rozmowę przez opcje testowe. Naturalna dostępność dialogu pozostaje do sprawdzenia.

- W klatce 30 zarejestrowano „[QA] Idź na posterunek.”. W czasie symulacji 9,21667 s dziennik podaje objęcie posterunku z halabardą. W `sim-ticks.tsv` Diego miał numer 1361, najpierw stan `ZS_Guard walk`, później `stand_guard`.
- `Walk\GuardTrace\npc.tsv` zawiera 40 993 pozycje 53 postaci, w tym 937 Diega. Startował w (88540, 5158, −10058) cm. Do zakładanej pozycji rutyny (88306, 5115, −11121) zbliżył się najwyżej na 10,33 m. Dokładny cel (87335, 5062, −10186) osiągnął po 8407 ms zegara rejestratora. Oba zegary mają różne początki i tempo.
- Między obszarami końcowymi o promieniu 70 cm zarejestrowano jedno przejście A → B bez przerw, 262 próbki i długość 10,964 m. Dla trasy 1 wynik w kolejności to 0/3. Niezależna kontrola wykazała próbki w strefie 2 oraz brak próbek na ścieżkach 1 i 3. Nie potwierdzono użycia nowych połączeń XNAV, powrotu ani omijania przeszkody.

**Pliki i symulacja.** Stary obrys skrzyni mijał się ze śladem o 761,72 cm. Nowa skrzynia ma środek ustawienia (88200, 5148, −10117) cm, skalę 110% i wysokość bryły 79,32 cm. Nałożenie tej bryły na nagranie bez skrzyni daje 138,93 cm śladu wewnątrz. Detour na siatce kontrolnej daje 12,246 m drogi w obu kierunkach, z tego 139,31 cm wewnątrz przyszłej przeszkody. Na zboczu `nearLevel` jest prawdziwe przy skrzyni, a `sameLevel` dla całej trasy jest fałszywe. Ocenić też `collisionBox.insideCm` i odstęp XZ.

**Stan kopii QA.** Sprawdzono 66 plików podstawy GuardCrate względem czystego GOG. W porównaniu z Walk plan dodaje CStat, zmienia węzeł stref Ardei SHyb i NavigationMap.xnav. Cztery identyfikatory połączeń zostały zachowane. Po usunięciu zmiany skrzyni wyłącznie w pamięci uzyskano identyczne bajty obu SHyb i XNAV jak w Walk. Pierwszą instalację zatrzymała blokada działającej gry Steam. Po zakończeniu tego procesu Studio ponownie sprawdziło plan i zainstalowało sześć warstw w GuardCrate. Nie uruchamiano klasycznego silnika w tej próbie. Instalacje i projekty użytkownika pozostały bez zmian. Bez paczki wydania.

**Testy Studio.** Dla czystego GOG i danych z modami przeszły `test_cli.py`, `test_npc_trace.py`, `test_adanos_nav.py`, `test_game_saves.py` oraz `test_compatibility.py --ardea classic|adanos --observed-crate … --control-mesh …`. Ponownie odczytano wyeksportowane warstwy w pamięci, sprawdzono 104 podniesione wierzchołki, trasy w obu kierunkach, PL/EN i zadanie z jabłkiem. Próba ścieżek CP opiera się na syntetycznych pozycjach i ID. Test `node test_viewport.js` sprawdził komunikaty PL/EN. CLI odrzuca ten sam dziennik dla dwóch nagrań porównywanych przez `--actor-name`.

**Silnik Adanos 1.3.1 ze skrzynią.** W drugiej sesji użyto tego samego TraceEngine i osobnego profilu GuardCrate. Po długim przygotowaniu materiałów silnik ukończył 1800 klatek. W logu wystąpiło ostrzeżenie o przestoju pętli na 39,8 s, potem potwierdzenie odzyskania odpowiedzi i `Finished successfully`. Wczytano sześć warstw. W `loaded-objects.tsv` jest `G3_Object_Crate_01.xcmsh` z CStat we właściwym miejscu. W klatce 30 padła ta sama kwestia. W 9,25 s symulacji Diego objął posterunek z halabardą. W tej sesji trzy wpisy `stand_guard` potwierdzają numer 1361. Zarejestrowano 828 pozycji Diega. Start i dokładny cel zgadzają się z kontrolą.

| Pomiar śladu stóp A → B | Kontrola Walk | GuardCrate |
|---|---:|---:|
| Próbki między obszarami końcowymi / przerwy | 262 / 0 | 225 / 0 |
| Długość między obszarami końcowymi | 10,964 m | 11,059 m |
| Długość wewnątrz bryły nałożonej na oba ślady | 138,93 cm | 0 cm |
| Najmniejszy poziomy odstęp od bryły | 0 cm | 43,32 cm |
| Odstęp od koła XNAV (minus oznacza wejście) | −94,59 cm | −15,97 cm |
| Punkty XNAV w kolejności / punkty bez próbek | 0 z 3 / 1 i 3 | 2 z 3 / 3 |

**Wniosek.** W tym przejściu po zmianie Diego ominął skrzynię. Pomiar obejmuje linię stóp, pomija szerokość postaci i nie ustala mechanizmu wyboru trasy. W obu sesjach ślad przecina większe koło XNAV. Nie potwierdzono pełnej trasy XNAV, powrotu ani zachowania w klasycznym G3. Studio pokazuje osobno `box.crossedThenClear` oraz `outline.crossedThenClear`. Przy sprawdzaniu bryły mierzy odległość od rzutu ośmiu narożników na płaszczyznę XZ. Przejście ponad bryłą nie zalicza obejścia bokiem.

**Dane wygenerowane przez silnik i symulacja Detour.** Adanos zbudował siatkę NPC z 464 812 wielokątami. Porównanie 11 261 zapisanych kafli wskazało zmianę powierzchni w `151,101,0` i inne zmiany w trzech sąsiednich kaflach. Na `navmesh-b9c9ebe193260294c07edbdb91ad4264.bin` symulowana droga do celu ma 12,445 m i odstęp od bryły 28,01 cm. Droga powrotna ma 12,597 m i odstęp 43,64 cm. Te wartości dotyczą pełnej trasy na siatce. W obu kierunkach symulacja przecina koło XNAV. W 125 067 blokach zasięgu światła dziennego zmienił się tylko blok (−4, −1, 1). Porównano `reach-c799d2b0203daab45e4c0ec9a08ede91.bin` i `reach-107b42cc599134f6e171e380e19bd705.bin`. Wynik dotyczy pamięci podręcznej Adanosa. Przeliczenie zapisanych cieni XLMP pozostaje otwarte.

**Powtórzenie analizy bez gry.** Obie sesje miały `BELIAR_NPC_FAST=1` i ustawienia `--capture --width 640 --height 360 --trace --frames 1800 --no-music --no-ambience --marvin --free-enclave Ardea --talk Diego --choose-topic G3S_Diego_BeliarGuard --skip-lines`. Każda ma własne `GuardTrace\npc.tsv` i `GuardTrace\Session`. Z katalogu Studio użyć poleceń

```powershell
$qa = 'V:\RisenDev\BeliarQA'
$env:BELIAR_ADANOS_DIR = "$qa\Adanos"
python -B app.py cli --game "$qa\GuardCrate\Gothic 3" --projects-dir qa/ArdeaGuardCrate -p BeliarWalkClassic npc-trace "$qa\GuardCrate\GuardTrace\npc.tsv" --before "$qa\Walk\GuardTrace\npc.tsv" --actor-name Diego --chain 1 --start 88540 5158 -10058 --end 87335 5062 -10186 --obstacle-id ec3bb45f-ed3e-45c1-8c31-f7ecc00ed14d
python -B app.py cli --game "$qa\GuardCrate\Gothic 3" --projects-dir qa/ArdeaGuardCrate -p BeliarWalkClassic navigation compare --before-game "$qa\Walk\Gothic 3" --before "$qa\Walk\GuardTrace\Session\viewer.log" --before-cache "$qa\Walk\User\AppData\Local\Adanos\NavmeshCache" --after "$qa\GuardCrate\GuardTrace\Session\viewer.log" --after-cache "$qa\GuardCrate\User\AppData\Local\Adanos\NavmeshCache" --daylight --after-reach reach-107b42cc599134f6e171e380e19bd705.bin --all-tiles
```

### Połączenia XSHMAT i próba filtrowania maski — 29 grudnia 2026 r.

**Stan 4/7.** Testy archiwów, porównanie z czytnikiem g3dit i symulacja na danych obu instalacji. Bez uruchamiania gry, zapisu XLMP, zmian w projektach i instalacjach oraz paczki wydania.

**Zmiana w Studio.** Czytnik materiału łączy wejście Diffuse z właściwym węzłem obrazu według GUID. Obsługuje tabelę nazw Genome i starsze pliki z nazwami przy polach. Odrzuca niejednoznaczne źródła, osobne wejście Opacity, transformację UV na badanym obrazie i nieobsługiwane formaty. Dla starszych materiałów bez parametrów animacji i powtarzania próba zakłada nieruchomy, powtarzany obraz. Poprzedni dobór po nazwie pomijał m.in. `G3_Misc_Fullalpha_01.tga` używaną przez granicę świata. Próg 0 w tym przypadku nie odblokowuje promieni.

**Odczyt grafu.** W `G3_Objects_Net_01_A`, `G3_Object_Varant_Sheet_01_B` i `G3_Objects_Curtains_Myrtana_01_A` wejście Opacity jest nieaktywne. W dwóch ostatnich materiałach węzeł mieszający kolory obsługuje wejście Specular. W zasłonach skala UV (3, 1) dotyczy mapy normalnych. We wszystkich trzech próbach Diffuse używa pierwszego zestawu UV bez dodatkowej skali.

| Instalacja | XSHMAT z tabelą / starsze | Odczytane maski z tabelą / starsze | Obraz i próg zgodne z g3dit | Udało się odczytać alfę |
|---|---:|---:|---:|---:|
| Czysty GOG | 651 / 499 | 71 / 26 | 97 z 97 | 96 |
| Adanos z modami | 724 / 591 | 74 / 30 | 104 ze 104 | 103 |

**Zakres kontroli.** `python -B test_lighting_masks.py --g3dit` sprawdza każdą rozpoznaną bezpośrednią maskę z niezależnym czytnikiem Java. W obu instalacjach brakuje `g3_weapons_ranged_ammo_feather_01.ximg`. Materiały `diegohair` i `g3_special_demoborder_01_a` nie mają bezpośredniego obrazu na wejściu Diffuse. Dla dziesięciu rozpoznanych materiałów w każdej instalacji odczytano trzy poziomy obrazu. Pozostałe dostępne obrazy dały pięć poziomów.

**Rozbieżności długości.** W czystym GOG nie znaleziono błędów odczytu. W Adanosie 16 starszych XSHMAT ma inne rozmiary niż zadeklarowane. Siedem plików jest krótszych o 2–14 bajtów (`bdt_h`, `bdt_m`, `crawler`, `paladinhelm`, `paladinruestung_neu`, `ritter`, `sld_h`). Dziewięć jest dłuższych o 4–11 bajtów, w tym maskowany `g3_human_milten_hair_gd`. Test wypisuje nazwy i obie długości. Sprawdzić źródłową warstwę moda i porównać materiał z wersją przed edycją. Samodzielna korekta długości całego pliku może pozostawić błędne długości wewnętrznych węzłów. Studio zachowuje zasłonięty promień. Nie sprawdzono, jak silnik reaguje na te zasoby.

**Filtrowanie.** `python -B test_lighting_masks.py` powtarza próbę dziewięciu komórek. Test porównuje najbliższy piksel oraz interpolację czterech sąsiednich pikseli z zawijaniem UV przed porównaniem z progiem. W tabeli podano liczbę błędów powyżej 1 na kanał RGB dla kolejnych poziomów 0–4. Wyniki tych grup były jednakowe na obu instalacjach.

| Materiał i zakres | Punkty | Pełna powierzchnia | Jeden piksel | Interpolacja |
|---|---:|---:|---|---|
| Sieć rybacka ze wszystkich komórek | 1077 | 863 | 683, 675, 695, 773, 861 | 677, 677, 692, 770, 860 |
| Varant Sheet 01 B | 923 | 45 | 163, 83, 97, 734, 911 | 160, 83, 97, 731, 911 |
| Zasłony w Ardei | 100 | 12 | 19, 28, 54, 47, 36 | 19, 28, 54, 47, 36 |
| Starszy Netting 01 A w Varancie | 204 | 70 | 70, 75, 96, 70, 70 | 69, 76, 94, 70, 70 |
| Starszy Varant Sheet 01 C | 53 | 6 | 10, 8, 6, 37, 50 | 11, 8, 6, 37, 50 |

**Wniosek.** Interpolacja poprawiła wynik Netting 01 A na czterech obiektach i pogorszyła na trzech przy MIP 0. Została w teście porównawczym. Liczby dla zasłon ograniczono do Ardei, gdyż poza nią na czystym GOG znaleziono dodatkowe 127 punktów bez odpowiedników w próbie Adanosa. Dla trawy `G3_Nature_Plant_Grass_05_A` w komórce `x-25000y0z65000` MIP 0 zmniejszył liczbę błędów ze 108 do 36 lub 35 z interpolacją na 114 punktów. Z tej obserwacji nie wynika uniwersalny sposób przeliczania zapisanych cieni.

**Regresja.** Na obu instalacjach przeszły `python -B test_landscape.py`, `python -B test_lighting.py --preview building` i porównanie masek. Sprawdzono też `node test_viewport.js` w PL/EN oraz przypadki syntetyczne z błędną długością, powtórzonym GUID, mylącą nazwą obrazu, transformacją UV, osobnym Opacity i starszym formatem z dodatkową końcówką. Odczyt magazynu Ardei po zmianie wyboru obrazu zachował RGB (36, 29, 19) dla MIP 0 oraz (24, 19, 13) dla MIP 1–4.

### Porównanie pamięci światła dziennego z dwóch kopii QA — 29 grudnia 2026 r.

**Odczyt wcześniejszych sesji, bez nowego uruchomienia gry.** Opcja `--before-game` pozwala porównać kopie o różnych ścieżkach. Każdy katalog gry nadal musi zgadzać się z własnym dziennikiem. Opcje `--before-reach` i `--after-reach` ograniczają wybór do nazwy z listy plików danej pamięci pasujących do liczby bloków. Studio sprawdza też nagłówek i parametry siatki. Wskazanie nazwy przez użytkownika jest widoczne w `daylight.selectedByName`. Dziennik sam nie rozstrzyga, który z dwóch pasujących plików powstał w danej sesji.

**Powtórzenie z katalogu G3Studio w PowerShell.** W SharedCrate wybrano jedyny nowy plik po wcześniejszym sprawdzeniu zgodności starszego pliku z Walk. Pominięcie `--after-reach` prawidłowo zgłasza dwóch kandydatów.

```powershell
& {
    $qa = 'V:\RisenDev\BeliarQA'
    $previous = $env:BELIAR_ADANOS_DIR
    try {
        $env:BELIAR_ADANOS_DIR = "$qa\Adanos"
        python -B app.py cli --game "$qa\SharedCrate\Gothic 3" --projects-dir qa\ArdeaSharedCrate -p BeliarWalkClassic navigation compare `
            --before-game "$qa\Walk\Gothic 3" --before "$qa\Walk\Diego\viewer.log" --before-cache "$qa\Walk\User\AppData\Local\Adanos\NavmeshCache" `
            --after "$qa\SharedCrate\Diego\viewer.log" --after-cache "$qa\SharedCrate\User\AppData\Local\Adanos\NavmeshCache" `
            --daylight --after-reach reach-8b860888cd4833e8b029c31f70cc0426.bin --all-tiles
    } finally {
        $env:BELIAR_ADANOS_DIR = $previous
    }
}
```

**Wynik.** Jeden zmieniony blok światła dziennego (−4, −1, 0) na 125 067, zero dodanych i usuniętych. Spośród 11 261 kafli nawigacji geometria zmieniła się w (151, 101, 0). W trzech innych zmieniły się dane przy tej samej powierzchni. Sam zakres zmian gruntu w projekcie nie wykazał tej różnicy, dlatego potrzebne jest `--all-tiles`. To pomiar pamięci Adanosa. Ruch NPC i przeliczanie XLMP pozostają otwarte. Dla obu ustawień `GOTHIC3_DIR` przeszły `test_cli.py`, `test_adanos_nav.py` i `test_deployment.py`, w tym odrzucanie niezgodnego katalogu gry, ścieżki zamiast nazwy, złej liczby bloków oraz niejednoznacznego wyboru.

### Poziomy maski i cienie zapisane w XLMP — 29 grudnia 2026 r.

**Stan 4/7. Test plików i symulacja promieni.** Na czystym GOG i na plikach Adanosa uzyskano poniższe wyniki dla tych samych trzech materiałów. Każdy wiersz podaje liczby dla jednej instalacji. Błąd oznacza punkt, w którym co najmniej jeden kanał RGB różni się od zapisu XLMP o więcej niż 1. Ostatnia kolumna pokazuje próbę całkowitego pominięcia powierzchni z rozpoznaną maską. Pozostałe przeszkody nadal zasłaniają światło.

| Materiał | Obiekty odbierające cień | Punkty | Pełna powierzchnia | MIP 0 | MIP 1 | MIP 2 | MIP 3 | MIP 4 | Bez maskowanych powierzchni |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Sieć `G3_Objects_Net_01_A` | 13 | 1077 | 863 | 683 | 675 | 695 | 773 | 861 | 626 |
| Płótno `G3_Object_Varant_Sheet_01_B` | 12 | 923 | 45 | 163 | 83 | 97 | 734 | 911 | 911 |
| Zasłony `G3_Objects_Curtains_Myrtana_01_A` w Ardei | 2 | 100 | 12 | 19 | 28 | 54 | 47 | 36 | 93 |

**Powtórzenie.** Uruchomić `python -B -u test_lighting_masks.py` z `GOTHIC3_DIR` kolejno dla `V:\TestyG\Gothic 3` i `V:\RisenDev\Gothic 3`. Z dziewięciu komórek pobrano do 20 000 punktów na komórkę z jedną lampą rzucającą cień (ziarno 42). Do porównania wchodzą tylko próbki, dla których maska może zmienić widoczność i da się ocenić ten sam materiał na wszystkich pięciu poziomach. Wykluczono też przypadek trzciny z drugą maską o trzech poziomach. Skontrolowano zgodność z podstawową prognozą oraz pierwszą próbkę każdego materiału w komórce z wynikiem edytora.

**Kontrola poza pierwszymi pięcioma komórkami.** W trzech z czterech dodatkowych komórek znaleziono 568 punktów na sześciu obiektach za siecią. Liczba błędów spadła z 437 do 353 dla MIP 1. Pominięcie sieci daje najlepszy wynik łączny, ale pogarsza wynik dwóch z 13 obiektów. Na płótnie MIP 1 pogarsza wynik siedmiu obiektów i nie poprawia żadnego. Pozostawiono główną prognozę z pełną powierzchnią oraz blokadę eksportu.

**Przykład w panelu i CLI.** W magazynie Ardei `ae97046c-ea43-47aa-8be8-761caf45fabf` w obu grach odtworzono 61 723 próbki układu XLMP i zgodność do 1 dla 12 097 z 15 146 ocenianych punktów. Grupa 0, kafel 10, piksel (19, 7) ma zapis RGB (48, 38, 25). Dla sieci o progu 176 promień 2 ma alfę 255 na każdym poziomie, a promień 4 kolejno 0, 238, 255, 255, 255. MIP 0 daje RGB (36, 29, 19) i błąd 12. MIP 1–4 dają (24, 19, 13) i błąd 24. Ten piksel nadal wymaga wyjaśnienia.

**Ograniczenia.** Próba odczytuje pojedynczy piksel alfy diffuse z UV strumienia 12. W obu instalacjach plik `Materials.pak/ge_default.fx` jest identyczny. W wariancie maskowanym przebiegu Z może używać osobnego wejścia opacity lub alfy diffuse. Tabele nazw płótna i zasłon zawierają też `eCColorSrcCombiner`, a zasłon dodatkowo `eCTexCoordSrcScale`. Nazwy nie dowodzą aktywnego połączenia ani sposobu obliczania XLMP. Nie uruchamiano gry, nie zmieniano instalacji ani projektów, nie tworzono paczki wydania.

**Kontrole.** Sprawdzono rozmiary danych bazowego poziomu 1897 obsługiwanych XIMG w GOG i 2275 w Adanosie. Dodano testy przesunięć bloków DXT3 w prostokątnej teksturze aż do 1 × 1, mipów DXT1, uciętych danych, kilku przeszkód na jednym promieniu i raportu PL/EN. Polecenia to `python -B test_landscape.py`, `python -B test_lighting.py --preview terrain` i `node test_viewport.js`.

### Kolizja skrzyni w 3D i wybór wyższej przeszkody — 29 grudnia 2026 r.

**Stan 4/7.** W panelu PL/EN i CLI dla `navigation cache --chain` oraz `npc-trace --chain` z `--obstacle-id` dodano odczyt pojedynczej aktywnej statycznej bryły Box z CStat. Studio sprawdza klasę, typ 3, statyczne grupy, flagi kolizji i odpowiedzi, wersje 63 i 74, osie i zgodność z lokalną obwiednią. Uwzględnia macierz obiektu, w tym obrót i skalę kopii. W warstwie Ardei odczytano takie bryły dla 29 obiektów z 12 modelami. Przy nierozpoznanym formacie, kilku bryłach lub ręcznym podaniu koła dostępny pozostaje pomiar XNAV. Wysokość wizualnej obwiedni i bryły kolizji może być różna.

**Co oznaczają wyniki.** `obstacle.collisionBox.insideCm` sumuje odcinki linii 3D wewnątrz bryły. Pomiar uwzględnia przecięcia pomiędzy próbkami i pomija styczność. `boxCrossings` liczy przejścia z takim przecięciem w porównaniu dwóch nagrań. Wynik nie uwzględnia promienia ciała ani odpowiedzi silnika. Przy kole NegCircle poprawiono przypadek, w którym ślad styczny dawał po zaokrągleniu 0,00 cm i jednocześnie zaliczone obejście. `around` wymaga teraz wejścia prostej w koło na ponad 1 cm oraz ponad 1 cm odstępu śladu od obrysu, przy zachowaniu warunku wysokości.

**Niska skrzynia.** Na zachowanych plikach SharedCrate potwierdzono wysokość bryły kolizji 46,87 cm przy wysokości obwiedni wizualnej 46,79 cm. CLI po wczytaniu zweryfikowanego wdrożenia i jego dziennika zwróciło 65,62 cm trasy wewnątrz bryły w stronę Guard i 52,08 cm w stronę Stand. Na starszej siatce Walk kontrolna trasa przechodziła przez przyszłą bryłę na długości 52,24 cm w obie strony. Są to obliczenia Detour na siatkach z poprzednich sesji.

**Wyższa skrzynia.** Przeszły testy `python -B test_compatibility.py --ardea classic --tall-crate` oraz `--ardea adanos --tall-crate`, oba z `--control-mesh` wskazującym `Walk/User/AppData/Local/Adanos/NavmeshCache/navmesh-541ef7506e42b8ffce069b9a8fda8ac4.bin`. W tym samym położeniu (88195, 5125, −10930) cm skala 110% daje wysokość bryły 79,32 cm. Na obu instalacjach sprawdzono zgodność środka i osi po odczycie eksportu do 0,01 cm. Kontrolna trasa Detour z próbkami zaokrąglonymi do cm przecina przyszłą bryłę na długości 113,69 cm w obie strony. Syntetyczne ślady XNAV bez dodatkowego marginesu przed zmianą wchodzą w przyszłe koło na 94,49 cm. Po zmianie mijają je o 5,88 cm w obu kierunkach i mają po 0 cm wewnątrz bryły.

**Ograniczenia.** W osobnej symulacji na klasyku z zapasem 35 cm punkt Stand wymaga przesunięcia o 10,1 cm. Przy skalach 120% i 130% bez zapasu trasa była styczna do koła. Nie tworzono siatki silnika z wyższą skrzynią. Do zachowania tego wariantu służy opcjonalne `--save-walk` w `qa/ArdeaTallCrate`. W tym etapie pracowano w pamięci, bez uruchamiania gry, zmian w projektach i instalacjach użytkownika oraz bez paczki wydania. Przeszły testy CLI, odczytu zapisów, danych Adanosa, wdrożeń i śladów NPC na obu konfiguracjach oraz `node test_viewport.js` w PL/EN. Zaktualizowano oba README.

### Adanos 1.3.1 i niska skrzynia w Ardei — 29 grudnia 2026 r.

**Pliki obu gier.** Przeszły `python -B test_compatibility.py --ardea classic --shared-crate` oraz odpowiednik dla Adanosa z `--control-mesh` wskazującym siatkę NPC z Walk. Użyto czystego GOG z `V:\TestyG\Gothic 3` i modowanej instalacji z `V:\RisenDev\Gothic 3`. Sprawdzono ponowny odczyt sześciu warstw, zmianę 104 wierzchołków, zadanie Hamlara w PL/EN, przejścia XNAV oraz syntetyczne ślady. Wariant klasyczny zapisano przez `--save-walk` w `qa/ArdeaSharedCrate/BeliarWalkClassic.json`. Nie zmieniano projektów użytkownika. Położenie kopii `g3_object_crate_01` to (88195, 5125, −10930) cm, skala 0,65. Środek NegCircle wynosi (88195,71, 5125,02, −10929,97) cm, promień 69,68 cm.

**Potwierdzone w silniku Adanos.** Jedno uruchomienie 1.3.1 (1e5bb572) na kopii czystych danych CP w `V:\RisenDev\BeliarQA\SharedCrate\Gothic 3`. 66 plików bazowych zgodnych według SHA-256 z czystym GOG oraz kontrolą Walk. Wdrożenie Studio `20261229-083552-e98563cc4e5a` zweryfikowane i pozostawione w tej kopii. Po rozpakowaniu sześciu warstw względem Walk różnią się tylko `NavigationMap.xnav` i `G3_World_01_x85000y0z-15000_CStat.node`. W `SharedCrate/Diego/loaded-objects.tsv` widać model skrzyni w zadanym miejscu. Silnik zamontował wszystkie warstwy, odtworzył wymuszony dialog Diega w klatce 30 i zakończył 360 klatek z komunikatem `Finished successfully`. Zapis nie obejmuje śladu ruchu postaci. Klasycznego EXE nie uruchamiano.

**Siatki z silnika.** Przed startem do osobnego profilu QA skopiowano pamięć kontroli Walk. Zachowane pliki pozostały identyczne. Nowa siatka NPC `navmesh-1bc8903862ebac153420353968767835.bin` ma 464 815 wielokątów wobec 464 807 w `navmesh-541ef7506e42b8ffce069b9a8fda8ac4.bin`. Log wskazuje budowę, czas 88,6 s i pojemność 37 635 kafli. Porównano wszystkie 11 261 zajętych kafli. Powierzchnia zmieniła się tylko w `151,101,0` pod skrzynią, trzy sąsiednie kafle mają inne rekordy przy tej samej geometrii. Pod środkiem koła powierzchnia nawigacji zmieniła wysokość z 5134,79 na 5130,94 cm.

**Symulacje na odcinku Stand ↔ Guard.** Liczby w tabeli to najmniejszy odstęp w XZ od koła skrzyni w cm. Wartość ujemna oznacza wejście w koło. Dla kontroli użyto przyszłego obrysu.

| Metoda | Bez skrzyni A → B / B → A | Ze skrzynią A → B / B → A |
|---|---|---|
| XNAV na obu instalacjach, syntetyczny TSV co najwyżej co 8 cm, pozycje w całych cm | −45,78 / −45,78 | +32,61 / +32,61 |
| Detour na siatkach silnika, odcinki z dokładnością współrzędnych 0,01 cm | −43,22 / −43,22 | −49,41 / −43,22 |
| Lokalny Recast Studio na danych klasyka, parametry 190 / 35 / 65 cm | −44,47 / −44,47 | +24,51 / +25,46 |

Detour wyznaczył 14,091 m w obie strony przed zmianą, następnie 14,091 i 14,089 m. W obu kierunkach omija wszystkie trzy obszary pierwszego łańcucha XNAV. Wcześniejszy wynik −43,27 cm pochodzi z zaokrąglania próbek do całych cm. Obiekt ma 46,79 cm wysokości według obwiedni świata, a profil NPC dopuszcza stopień 65 cm. Może to wpływać na wynik. Lokalny `navmesh.cpp` oznacza trójkąty obiektów jako niedostępne. Nie ma potwierdzenia, że silnik stosuje tę samą zasadę. Koło XNAV nie określa dokładnego kształtu kolizji.

**Światło dzienne.** Log zgłosił ponowną rasteryzację. W dwóch plikach reach v3 o identycznym rozmiarze i układzie siatki porównano 125 067 bloków według współrzędnych. Stary plik `reach-c799d2b0203daab45e4c0ec9a08ede91.bin` potwierdzono skrótem z Walk. Jedyny nowy to `reach-8b860888cd4833e8b029c31f70cc0426.bin`. Bez dodanych i usuniętych bloków. W bloku (−4, −1, 0) dwa bajty zmieniły wartość z 2 na 4, jeden z 2 na 3. To osobne porównanie plików. Automatyczny wybór po rozmiarze w `--daylight` przy kilku pasujących plikach nadal odmawia zgadywania. Wynik nie potwierdza przeliczania XLMP.

**Studio.** Panel w PL/EN i CLI `navigation cache --chain` używają tych samych pól A, B i przeszkody co analiza TSV. Dla niestandardowych końców pomijają porównanie długości z innym odcinkiem XNAV. Raport `evidence=detourSimulation` podaje odstępy dla obu kierunków, wysokość znanego obiektu i limit stopnia. Potwierdzono odczyt nowej siatki w CLI z rzeczywistego dziennika i katalogu pamięci. Przeszły `node test_viewport.js` i testy Pythona `test_cli.py`, `test_game_saves.py`, `test_adanos_nav.py`, `test_deployment.py`, `test_npc_trace.py` z obiema ścieżkami gry. Instrukcje znajdują się w obu README.

**Kontrola po sesji.** Dla Walk i SharedCrate ponownie sprawdzono 66 plików bazowych na kopię względem czystej instalacji, sześć warstw w każdym wdrożeniu i skrót odpowiedniego projektu. Wszystkie zgodne. CLI na dzienniku kontrolnym Walk z ręcznie podanym przyszłym kołem potwierdził −43,22 cm w obie strony. Dodano test pomijania oceny, gdy oba końce trasy trafiają w jeden punkt siatki. Ostatnie testy panelu i obu konfiguracji przeszły. Bez paczki wydania.

### Identyfikacja przeszkody na trasie Diega — 28 grudnia 2026 r.

**Stan 4/7.** Panel śladu NPC i `npc-trace --chain 1 --obstacle-id ec3bb45f-ed3e-45c1-8c31-f7ecc00ed14d` pobierają środek i promień wybranego obiektu z tej samej sieci XNAV, z której pochodzą punkty kontrolne. Oba nagrania są mierzone względem tego samego obrysu. Dla par kół program prosi o ręczne sprawdzenie pojedynczego koła. W nagraniach CP można wskazać na mapie, gdzie ostatnia przeszkoda zmieniła się na wybrane ID. Licznik `targetChanges` uwzględnia przejścia z taką zmianą. Samo ID przy wyjściu, brak ID lub zmiana na inny obiekt nie są doliczane. Adanos udostępnia tylko pozycje.

**Pliki i symulacje.** Testy `test_compatibility.py --ardea classic --crate --save-walk` i odpowiednik dla Adanosa przeszły. Zapisano i otwarto projekty QA w `qa/ArdeaCrate`. Względem odpowiednich kontroli z `qa/ArdeaWalk` zmieniły się tytuł, kopia skrzyni i wpis źródłowej warstwy CStat. Za każdym razem sprawdzono ponowny odczyt sześciu warstw z pamięci, 104 zmienione wierzchołki i zadanie Hamlara w PL/EN. Na obu zestawach danych syntetyczny ślad XNAV w obu kierunkach dał −31,85 cm przed zmianą i +29,99 cm po zmianie. Przeszły też testy CLI, odczytu zapisów, danych Adanosa, wdrożeń i śladów NPC oraz panelu PL/EN w Node.

**Ograniczenie próby.** Dla dokładnych współrzędnych Stand i Guard obie archiwalne siatki Adanosa (bazowa i Walk/Diego) dają trasę Detour długości 14,091 m w obu kierunkach. Po próbkowaniu co najwyżej co 8 cm i zaokrągleniu do cm trasa już bez skrzyni mija jej przyszły obrys z `--crate` o 83,32 cm. To położenie nie pozwala ocenić zmiany toru na tej trasie Detour.

**Stan pomiaru w grze.** Wbudowany zapis `--trace` z wcześniejszej sesji Walk/Diego zawiera wybór dialogu i liczniki planowania. Brakuje kolejnych pozycji Diega. Rejestrator Adanos-Core wymaga aktywnej nakładki i gry na pierwszym planie. W tej próbie nie uruchamiano gry, nie modyfikowano instalacji ani projektów użytkownika. Do potwierdzenia pozostają oba kierunki ruchu oraz przyczyna ewentualnego obejścia w obu silnikach.

### Cień rzucany przez materiał z maską — 28 grudnia 2026 r.

**Stan 4/7.** W podglądzie pełnych bloków CStat dodano sekcję **Gdzie symulacja daje zbyt ciemny cień** i wynik CLI `blockTrial.shadowProbe`. Obejmuje bezpośrednie próbki na powierzchni z jedną lampą, dla których usunięcie zasłaniania daje kolor jaśniejszy od symulacji i zgodny z XLMP do 1 na kanał. Dla największej różnicy można wskazać na mapie powierzchnię, lampę i pierwsze przecięcie każdego zasłoniętego promienia. Wszystkie współrzędne odnoszą się do stanu sprzed edycji. Dla rozpoznanej maski materiału osobna próba sprawdza alfa względem progu i kolejne przeszkody na tej samej drodze. Główna prognoza zachowuje pełne powierzchnie. Eksport prognozy pozostaje wyłączony.

**Wynik na plikach obu instalacji.** W magazynie Ardei znaleziono 58 takich próbek. Największa różnica dotyczy grupy 0, bloku 10 i piksela (19, 7). Powierzchnia leży w (90381,20 / 5594,74 / −14587,74) cm, lampa w (90655,22 / 5691,09 / −14475,16) cm. Dwa z czterech promieni trafiają w `g3_object_net_wallhang_03.xcmsh`. Oddzielono metalowe mocowanie od materiału sieci `G3_Objects_Net_01_A.xshmat`. Tekstura `g3_objects_net_01_diffuse_01.ximg` ma 1024 × 1024 piksele DXT3. W próbie z progiem 176 promień 2 pozostaje zasłonięty (277,81 cm, piksel 700 / 340, alfa 255). Promień 4 przechodzi przez otwór (280,98 cm, piksel 364 / 364, alfa 0). RGB w pliku wynosi (48, 38, 25), symulacja zwraca (24, 19, 13), a próba z maską (36, 29, 19). Błąd pozostaje. Nie ustalono, jak oryginalny generator dobiera poziom szczegółowości, filtr i próg dla cienkich powierzchni.

**Porównanie wariantów poza edytorem, wyłącznie na danych klasyka.** Zbadano bezpośrednie próbki w zapisanych blokach, z lampą rzucającą cień i niezasłoniętym RGB powyżej 1 w przynajmniej jednym kanale. Użyto do 20 000 punktów na obszar, ziarno 42. Liczby oznaczają błędy powyżej 1 w dowolnym kanale. Warianty korzystają z tych samych punktów. Ostatni wariant używa strumienia UV 12, współrzędnych zawijanych, pojedynczego piksela obrazu diffuse i progu MaskReference dla materiału Masked. Uwzględnia wszystkie trafienia do głębokości odbiorcy pomniejszonej o 25 cm. To badanie próbki, bez generowania pełnych XLMP.

| Obszar | Punkty | Pełne powierzchnie | Pominięcie materiałów Masked | Próba alfa |
|---|---:|---:|---:|---:|
| Magazyn Ardei | 12 991 | 1230 | 1181 | 1179 |
| Varant | 20 000 | 3805 | 4775 | 3945 |
| Nordmar | 20 000 | 2618 | 2816 | 2730 |
| Ruiny Myrtany | 20 000 | 2018 | 2018 | 2019 |
| Ardea, pozostałe pary | 20 000 | 2850 | 2702 | 2720 |
| Silden | 20 000 | 2302 | 2447 | 2339 |

**Decyzja.** W samym magazynie próba alfa poprawiła 82 punkty i pogorszyła 31, w Varancie poprawiła 5 i pogorszyła 145. Brak podstaw do zastosowania jej globalnie. Na oddzielnych próbach po 7000 punktów z jedną lampą porównano 15 kątów od 17° do 27° oraz odjęcie 24, 25, 26, 28 i 30 cm od głębokości. Dla magazynu, Varantu i Silden dotychczasowe 22,5° i 25 cm dały najmniej błędów, odpowiednio 585, 1080 i 687. W ruinach 26 cm dało 627 zamiast 642. Zachowano wspólne parametry. Następna kontrola powinna rozdzielić wyniki według materiału i skali próbkowania tekstury, z niezależnym porównaniem na innych położeniach modeli.

**Weryfikacja.** Sprawdzono syntetyczne przecięcia, orientację ścian, dwustronny grunt, przezroczysty przód i pełną ścianę za nim, wartość równą progowi, brak jednoznacznego obrazu oraz trzy przyciski mapy w PL/EN w `node test_viewport.js`. Na obu kopiach porównano kolejność trójkątów i strumienie materiałów sieci oraz trzech modeli podziemi Varantu. Kontrola magazynu odczytała także PNG i przywróciła bajty XLMP w pamięci. Na obu instalacjach przeszły `python -B test_landscape.py` i `python -B test_lighting.py --preview terrain`. Nie uruchomiono silników ani nie zmieniono instalacji i projektów użytkownika. Nie tworzono paczki wydania.

### Rutyna i cel Diega w nagraniu CP — 28 grudnia 2026 r.

**Stan 4/7.** Rozbudowano rejestrator Win32, analizę CLI oraz widok PL/EN. Na tym etapie nie uruchamiano gry, nie instalowano biblioteki ani nie zmieniano profili, wdrożeń i projektów użytkownika. Nie przygotowano wydania.

**Co zmierzysz w jednej sesji.** Rejestrator CP 1.75.20108.14 zapisuje teraz w TSV v2 także nazwę rutyny, ID punktu pracy, ID bieżącego celu i flagę dotarcia z komponentu nawigacji. W panelu **Rutyny i cele NPC w CP** sprawdź czas zmiany po rozmowie, również gdy NPC pozostał na miejscu. W trybie trasy porównujemy obserwacje ze zmienionymi rutynami postaci w projekcie. Porównanie wymaga zgodnego ID aktora i jednej pasującej nazwy rutyny. Cel może być punktem pracy, odpoczynku, snu albo celem pośrednim. Brak ID pozostawia porównanie nierozstrzygnięte. Sam odczyt flagi dotarcia nie potwierdza przejścia ani przyczyny zmiany rutyny. W CLI służą do tego `cpRoutines` i `comparison.beforeCpRoutines`. Opis w README PL/EN.

**Testy kompilacji i plików.** CMake Win32 Release oraz CTest w `qa/ClassicNpcTrace/build` przeszły. Na czystym GOG, kopii QA Walk i kopii z modami sprawdzono obecność 180 nazw importowanych przez rejestrator z bibliotek CP (Script 8, Engine 38, Game 15, SharedBase 119). We wszystkich trzech katalogach Gothic3.exe ma wersję 1.75.20108.14. Kontrola nazw nie potwierdza działania modułu w silniku. CLI odczytało TSV z testu C++, w tym brak klatki po odrzuceniu zmienionego ID postaci. Odczyt starszych TSV CP v1 i Adanosa pozostaje dostępny. Przeszły testy CLI, API śladu NPC, zapisów, siatki Adanosa i wdrożeń oraz `node test_viewport.js` w PL/EN.

**Symulacja.** Dla aktywnego `BeliarWalkClassic` w `BeliarQA/Walk/Gothic 3` ponownie sprawdzono warstwy i zgodność rutyn Diega z projektem. Na wczytanej sieci XNAV wygenerowano 472 próbki położenia z testowymi wpisami Start → BeliarGuard → Start. Dla `BeliarPostsClassic` i `BeliarPostsAdanos` wygenerowano po 270 próbek na drugim łańcuchu, używając nagłówków obu rejestratorów. Geometria w każdej próbie dała A → B → A przez wszystkie punkty. Podstawione stany BeliarA → BeliarB → BeliarA pasowały do obu stanowisk w projekcie CP. Celowo nie podano identyfikatorów aktywnej strefy i ścieżki, więc w CP wynik `allCpReferences` pozostał fałszywy. Dla Adanosa raport nie przypisał rutyn ani identyfikatorów CP. Żaden wynik nie potwierdza rzeczywistego marszu.

**Izolacja klasycznego G3.** W osobnym 32-bitowym procesie PowerShell uruchomionym z `USERPROFILE`, `APPDATA` i `LOCALAPPDATA` wskazującymi katalogi QA, `GetFolderPath(MyDocuments)` nadal wskazywało zwykły folder Dokumenty użytkownika. Wpisy `Workspace.SaveGames=Save`, `IgnoreUserOptions` i `SaveGame=SaveGame` nie potwierdzają przeniesienia ustawień i zapisów CP. Przed próbą użyć odseparowanego profilu Windows lub sprawdzić inną metodę izolacji. Nadal trzeba zaobserwować w silniku zmianę rutyny, faktyczny ruch, powrót, obejście przeszkody oraz przebieg zadania Hamlara. Można włączyć pomiar Hamlara i obserwację Diega w tej samej sesji.

### Brakujące bloki oświetlenia na obiektach CStat — 28 grudnia 2026 r.

**Stan 4/7.** W panelu Oświetlenie po przeliczeniu pełnych bloków rozwiń **Dlaczego brakuje bloków**. Sekcja pojawia się, gdy symulacja pominęła blok zapisany w oryginalnym XLMP. Pierwsza próba zmienia próg jasności z 11 do 10 na 255. Druga zachowuje próg 11 i pomija zasłanianie lamp. Obie dotyczą położenia sprzed edycji. Interfejs PL/EN i CLI pokazują, ile brakujących bloków pojawia się w każdej próbie i ile dodatkowych powstaje w miejscach pustych w pliku. Odzyskanie bloku nie dowodzi zgodności jego koloru. Symulacja pozostaje w pamięci, eksport prognozy jest wyłączony.

**Odczyt wyników.** W `blockTrial.sensitivity` pola `thresholdOnly`, `shadowsOnly`, `both` i `neither` dzielą brakujące bloki na cztery rozłączne grupy. Do wyniku każdej próby dolicza się `both`. W tabeli „nadmiar” obejmuje wyłącznie nowe bloki, których nie było w pliku ani w prognozie wyjściowej. Próby nie zmieniają domyślnych ustawień.

| Obszar | Braki na początku | Próg 10, odzyskane / nadmiar | Bez przeszkód, odzyskane / nadmiar | Odzyskane w obu | Nadal brak w obu |
|---|---:|---:|---:|---:|---:|
| Varant | 74 | 5 / 27 | 26 / 433 | 4 | 47 |
| Nordmar | 23 | 1 / 5 | 7 / 214 | 1 | 16 |
| Myrtana, ruiny | 277 | 22 / 63 | 175 / 3328 | 21 | 101 |
| Ardea | 38 | 1 / 5 | 9 / 108 | 0 | 28 |
| Silden | 94 | 9 / 34 | 33 / 742 | 7 | 59 |
| Ardea, osobna próba magazynu | 22 | 2 / 8 | 3 / 177 | 2 | 19 |

**Zakres.** W obu konfiguracjach uzyskano identyczne liczby bloków. `python -B test_lighting.py --blocks` obejmował pięć sektorów po 24 866 bloków łącznie na instalację, 280 par położeń i osobno magazyn. Porównanie z plikiem docelowym odbywało się po wyznaczeniu kolorów. Po przeniesieniu diagnostyki z testu do Studio powtórzono na obu instalacjach `object_tests()` i `check_warehouse_blocks()` z `test_lighting.py`. Dla 61 723 próbek magazynu usługa zwróciła 296 z 318 zapisanych bloków przy 3049 błędach RGB na 15 146 pikseli. Odczyt PNG i odtworzenie bajtów XLMP w pamięci przeszły. Przeszedł też `node test_viewport.js` w PL/EN. Gry nie uruchamiano.

**Dwie odrzucone zmiany.** Kontrola górnego brzegu ze znanymi kolorami powierzchni i ostatnim wierszem poprzedniego bloku o tej samej szerokości zwiększyła w ruinach liczbę błędów ze 133 do 1774 na 2588 próbek. Pominięto lewy narożnik i próbki bez znanej wartości. Osobno sprawdzono w samodzielnej prognozie dopuszczenie lewego sąsiada oddalonego o cztery indeksy, gdy wymiary obu bloków są identyczne. W ruinach ubyły 92 błędy RGB, w Silden 30, ale w Varancie przybyło 46 i cztery dodatkowe bloki. Obie instalacje dały takie same różnice. Zachowano dotychczasowy limit trzech indeksów i próg 11. Następny krok to ustalenie sąsiedztwa na podstawie układu powierzchni oraz sprawdzenie, gdzie symulowana przeszkoda zasłania lampę mimo jasnego piksela w pliku.

### Ciągłość obserwacji NPC i ponowny test eksportu — 28 grudnia 2026 r.

**Stan 4/7.** W tym etapie oba silniki pozostały wyłączone. Testy dotyczyły archiwów, symulacji i rejestratora z podstawionymi pozycjami. Projekty użytkownika, wdrożenia i instalacje pozostawiono bez zmian. Bez paczki wydania.

**Jak ocenić powrót.** W panelach śladu i rutyny oraz w CLI pole `roundTrips` paruje kolejne przejścia A → B → A lub B → A → B jednego aktora. Postój przy celu jest dozwolony. Brak klatki z aktorem, odstęp ponad 350 ms, skok ponad metr lub tempo powyżej 10 m/s przerywa obserwację także podczas postoju. Przyczyny podaje `breakReasons`. Porównanie z wcześniejszym TSV zawiera też `beforeRoundTrips` i `beforeBreakReasons`. Dla pary sprawdź `allCheckpoints`, a w CP również `allCpReferences`. Dwa odczyty identycznych współrzędnych na granicy nie zaliczają dwóch kolejnych punktów. Pozycje same w sobie nie rozstrzygają o działaniu AI ani o wersji moda.

**Ograniczenia Adanosa.** Adanos-Core 0.1.23 w widoku świata odświeża `Reader.blockers` w odstępach co najmniej 65 ms. Przy częstszym zapisie chwilę po powtórzonej pozycji mógł pojawić się pozorny skok. Dla `BELIAR_NPC_FAST=1` rejestrator Adanosa ma teraz minimum 65 ms, CP nadal 20 ms, domyślnie oba mają 100 ms. Test kompilacji x64 i zapisu TSV pominął wywołania po 20 i 64 ms, zapisał przesunięcie 26 cm po 65 ms. Wtyczki nie instalowano. Core wstrzymuje rysowanie w tle. Dla tego rejestratora potrzebne są aktywne okno gry i znaczniki NPC, zamknięta mapa i zamknięte panele nakładki. Powtarzanie ukrytej sesji w tym celu byłoby niemiarodajne.

**Symulacja próbkowania.** Z `BeliarQA/Walk/Diego/game-frames.tsv` pobrano tylko czasy symulacji 360 klatek z 6 s. To nie jest zegar nakładki. Pozycje interpolowano przy 4 m/s na trasie tam i z powrotem, z 14 opóźnieniami rozpoczęcia od 100 do 165 ms co 5 ms, przy modelowym odświeżaniu pozycji co najmniej co 65 ms. Przy rejestracji co 65 ms w każdej próbie na trasie XNAV zaliczono po 3/3 w obie strony. Na starszej siatce Detour z `Walk/Diego` otrzymano 0/3 w kolejności do B i 3/3 z powrotem. Przy 100 ms powrót na tej siatce zależnie od opóźnienia dawał 0/3 lub 3/3. Siatka kontrolna z `base-after-raised` dała 0/3 w obu kierunkach. Wynik 0/3 oznacza brak pierwszego wymaganego trafienia. Wciąż brakuje pomiaru ruchu samego Diega.

**Pliki obu gier.** Przeszły `python -B test_compatibility.py --ardea classic --posts` na czystym GOG i odpowiednik `--ardea adanos --posts` na kopii z modami. Ponowny odczyt wyeksportowanych warstw w pamięci, zadanie Hamlara w PL/EN i symulacja 10,438 m w obie strony przy zapasie 0 i 35 cm przeszły. Na trasie drugiego łańcucha para A → B → A z syntetycznego TSV trafiła we wszystkie punkty. Kontrola bez tej pary ścieżek dała 23,302 m przy 35 cm. Przeszły także `test_cli.py`, `test_game_saves.py`, `test_adanos_nav.py`, `test_deployment.py`, `test_npc_trace.py` i `node test_viewport.js` w PL/EN. Do sprawdzenia w silnikach pozostają rzeczywista zmiana rutyny, przejście, powrót i kontrola ze skrzynią. Przed uruchomieniem klasycznego G3 nadal trzeba potwierdzić izolację profilu.

### Dwa stanowiska Diega przy drugim przejściu — 28 grudnia 2026 r.

**Stan 4/7.** W edytorze 3D można przesuwać, obracać wokół Y i kopiować samodzielne punkty `Stand` i `Guard`. Po zapisaniu projektu lista **Rutyny i patrole → Wybierz punkt** pokazuje zmiany na początku listy. Kopia otrzymuje własny GUID. Studio blokuje wycofanie kopii używanej przez zapisaną rutynę i kolizję GUID z istniejącym punktem. Fioletowy znacznik w edytorze nie jest przeszkodą. Instrukcje są w README PL i EN.

**Zakres plików.** W promieniu 40 m od każdego końca drugiego przejścia w dotychczasowym indeksie kopii QA był tylko jeden punkt `Flee`. Nowy odczyt obejmuje samodzielne rekordy `FreePoint` z komponentem interakcji w `_SHyb.node` bez właściciela, użytkownika, kotwicy i skryptów wejścia lub wyjścia. Nie przenosi punktów powiązanych z obiektami. W plikach czystej gry znaleziono 1170 edytowalnych stanowisk w 64 warstwach, w kopii z modami 1169 w 64 warstwach. W obu instalacjach 74 stanowiska pomijał ogólny odczyt macierzy. Przykładowy `Guard` w Ardei miał w ostatnim polu 0,999998927 zamiast dokładnego 1. Dla tej struktury po sprawdzeniu hierarchii i komponentów przyjęto tolerancję 0,00001. Zachowano wyłączone obrysy wizualne i dane interakcji.

**Gotowe projekty QA.** `qa/ArdeaPosts/BeliarPostsClassic.json` odpowiada czystemu `V:\TestyG\Gothic 3`, a `qa/ArdeaPosts/BeliarPostsAdanos.json` kopii `V:\RisenDev\Gothic 3`. Oba projekty zachowują aktywną rutynę `Start` i rutynę `Braga`. Dodają `BeliarA` i `BeliarB`, po jednej nowej kopii punktu `Guard` na każdym końcu oraz trzy opcje dialogowe PL/EN do przełączania A, B i powrotu do Start. Źródłowy punkt `49a1f63c-6d48-4d3e-a6bf-15c9bfeaea31` pozostał na miejscu.

| Stanowisko | XYZ w cm | GUID kopii |
|---|---|---|
| A | 83250 / 4080 / −5943 | `00d045a2-522c-4847-a44a-87b757057d8b` |
| B | 82731 / 4099 / −5173 | `bacd011c-40bd-46c8-a51d-0ab814ffd24d` |

**Testy plików.** `test_compatibility.py --ardea classic --posts --save-walk --g3dit` i odpowiednik `--ardea adanos` zapisały projekty QA, ponownie je otworzyły, przygotowały warstwy w pamięci i wczytały wynik. Sprawdzono nazwy rutyn, GUID, powiązania dialogów, polskie i angielskie teksty oraz symulację zadania Hamlara. W CP g3dit odczytał 4596 wpisów dialogowych w obu wariantach balansu. Zachowano 4591 wcześniejszych wpisów AB, w tym 61 różnic. W obu projektach g3dit niezależnie odczytał po 190 obiektów w warstwie stanowisk i potwierdził oba GUID, położenie oraz obecność rodzica. Do powtarzania testu pomiń `--save-walk`, aby nie zapisywać ponownie projektów.

**Symulacja XNAV.** Na obu zapisanych projektach porównano w pamięci wersję kontrolną z pozostawioną pierwszą parą połączeń oraz wersję z obiema parami. Teren, kopie stanowisk i rutyny były takie same. Z zapasem 35 cm uzyskano 23,302 m bez drugiego przejścia i 10,438 m po jego dodaniu, w obu kierunkach. Trasy nie miały wspólnych identyfikatorów ścieżek, blokad końców ani luk. W ponownie wczytanym eksporcie trasa A–B również miała 10,438 m przy zapasie 0 i 35 cm. Próbki położeń wygenerowano z obliczonej trasy.

**Rozbieżność z Detour.** Wcześniejsza siatka z `Walk/Diego`, sprzed dodania stanowisk, dała na tych współrzędnych 10,730 m z pominięciem pierwszej ścieżki w stronę B i 10,055 m przez wszystkie punkty w drodze powrotnej. W dodatkowym przeglądzie sąsiednich pozycji nie znaleziono pary, dla której obie symulowane trasy Detour zaliczyłyby wszystkie obszary. Zachowano końce drugiego łańcucha, żeby można było sprawdzić tę rozbieżność.

**Kontrola edytora.** W obu projektach odczytano obszar 3D wokół A, listę wzorców `Stand` i `Guard` oraz dane znacznika bez siatki modelu. Próba wycofania używanych kopii zwróciła nazwę `BeliarA` i pozostawiła plik projektu bez zmian. Testy obejmują odpowiedzi serwera i kod widoku w Node. Nie przeprowadzono interaktywnego testu w przeglądarce.

**Do sprawdzenia w silnikach.** Najpierw wysłać Diega do A i potwierdzić dojście. Dopiero potem mierzyć A → B i B → A dla tego samego aktora. Sprawdzić dostępność warstwy Ardei w tej odległości od miasta, wykonanie `SetRoutine` po `End` i zgodność śladu z obrysami. W CP sprawdzić także ID ścieżek i stref, w Adanosie porównać nagranie kontrolne. Polecenia CLI w obu README używają `--chain 2`. Próba ze skrzynią pozostaje osobnym wariantem pierwszego przejścia.

**Bez uruchamiania gry w tym etapie.** W obu konfiguracjach przeszły `test_world.py --g3dit`, `test_cli.py`, `test_game_saves.py`, `test_adanos_nav.py`, `test_deployment.py` i `test_npc_trace.py`. Przeszedł też `node test_viewport.js`. Nie instalowano projektów A/B, nie zmieniano projektów użytkownika, nie generowano paczki wydania. Wcześniejsze wdrożenie `BeliarWalkClassic` w `BeliarQA/Walk` nadal przechodzi weryfikację.

### Ardea — instalacja warstw CP i rozmowa w Adanosie, 28 grudnia 2026 r.

**Stan 4/7.** W jednej próbie Adanos wyświetlił opcje i zarejestrował polską kwestię z projektu. Klasyczny Gothic 3 przeszedł kontrolę plików i symulacji w Studio. Nadal trzeba potwierdzić ruch NPC, działanie moda w klasycznym silniku oraz możliwość przeliczenia zapisanych cieni.

**Kopia QA.** W `V:\RisenDev\BeliarQA\Walk\Gothic 3` przygotowano niezależną kopię plików potrzebnych do działania czystego GOG CP 1.75.20108.14 z `V:\TestyG\Gothic 3`. Istniejąca kopia QA ma aktywną inną zmianę terenu. Pozostawiono ją bez zmian. Studio zainstalowało wyłącznie w nowej kopii projekt `qa/ArdeaWalk/BeliarWalkClassic.json` bez skrzyni. Wdrożenie `20261228-141829-ebbbeab20f6e` pozostaje tam aktywne do dalszych pomiarów. Po próbie sprawdzono SHA-256 wszystkich 66 plików bazowych, projektu i sześciu warstw. Bez zmian instalacji użytkownika, zapisów gry i paczki wydania.

**Pliki klasyka.** Ponownie otwarto z dysku oba warianty balansu. Dialogi pochodzą z `Projects_compiled.mod` przy zwykłym balansie i z `Projects_compiled.nod` przy alternatywnym. Oba korzystają z tej samej tabeli tekstów z MOD. Cztery wpisy dialogowe, siedem tekstów PL i EN oraz rutyny Diega są zgodne z projektem. W XNAV odczytano 2420 stref i 4163 ścieżki. Przy zapasie 35 cm symulacja przeszła przez obie pary nowych ścieżek w obu kierunkach bez luk, odpowiednio 6,742 m i 10,438 m. W obu językach i balansach symulator blokował zakończenie zadania Hamlara bez jabłka. Z jabłkiem zużył jedną sztukę i przyznał jednorazowo 100 PD. Klasycznego EXE nie uruchomiono. Przed próbą trzeba potwierdzić izolację katalogu zapisów i ustawień CP.

**Silnik Adanos 1.3.1 (1e5bb572).** Jedno uruchomienie z nową pamięcią podręczną na powyższych danych CP. Wczytano `Strings.mod`, `Quests.mod`, `Infos.mod`, `Projects_compiled.mod`, `Projects_compiled.nod` i `_compiledMesh.mod`. Silnik podał 2407 stref, 4595 wpisów dialogowych, 571 zadań i 22 248 tekstów. Względem archiwalnej próby bazowej przybyły odpowiednio 2, 4, 1 i 7. Liczniki silnika i liczby rekordów w plikach XNAV mają różne zakresy.

**Co faktycznie zaobserwowano.** Użyto `--capture --trace --frames 360 --free-enclave Ardea --talk Diego --choose-topic G3S_Diego_BeliarGuard --skip-lines`. Wyzwolenie Ardei i wybór tematu wymuszono. W klatce 30 wśród opcji Diega wystąpiły `G3S_Diego_BeliarGuard` i `G3S_Diego_Start`. Zarejestrowana kwestia bohatera „[QA] Idź na posterunek.” odpowiada wpisowi PL. Silnik zakończył sesję po 6 sekundach symulacji z komunikatem `Finished successfully`. Podczas pierwszego ładowania przez ok. 474 s Windows okresowo sygnalizował brak odpowiedzi. Silnik zgłosił 0 z 540 etapów shaderów z pamięci. Próba nie obejmowała naturalnego rozpoczęcia rozmowy, zadania Hamlara ani drogi powrotnej.

**Granica dowodu.** Wpis `Say` poprzedza `End` i `SetRoutine`. Sam tekst nie rozstrzyga wykonania ostatniej komendy. W `game-frames.tsv` jest łącznie 23 planów tras bez identyfikatora postaci, a `player-frames.tsv` śledzi bohatera. Brak zapisu pozycji Diega. Następny pomiar powinien powiązać ruch jednego aktora z odcinkiem w obie strony i porównać przebieg bez przeszkody oraz z przeszkodą.

**Pliki wygenerowane przez Adanosa.** Każdy dziennik dopasowano do jego własnej instalacji i katalogu pamięci. Porównano siatki z `BeliarQA/base-after-raised` i `BeliarQA/Walk/Diego` z różnych kopii gry. W obu jest 11 261 zajętych kafli na 37 635 możliwych. Liczba wielokątów wzrosła z 464 794 do 464 807. Sześć kafli ma inną geometrię, dziewięć zmienione dane przy identycznych trójkątach podłoża. Zmieniło się 17 ze 125 067 bloków zasięgu światła dziennego. Test obejmuje jednocześnie teren i XNAV. Nie wyodrębnia wpływu pojedynczej zmiany ani nie potwierdza przeliczenia XLMP.

**Symulacja Detour na dwóch rzeczywistych siatkach.** Przy porównaniu sprawdzano próbki co najwyżej co 10 cm i zgodność wysokości do 65 cm. Wyniki dotyczą obrysów z projektu. Nie identyfikują użytej ścieżki w silniku.

| Odcinek | Archiwalna siatka bazowa | Siatka z próby Diego |
|---|---|---|
| Łańcuch 1 | 6,733 m w obu kierunkach, 3/3 | 6,751 m w obu kierunkach, 3/3 |
| Łańcuch 2 od A do B | 9,441 m, pominięte wszystkie obszary | 10,730 m, pominięta pierwsza ścieżka, przecięte strefa i druga ścieżka |
| Łańcuch 2 od B do A | 9,441 m, pominięte wszystkie obszary | 10,055 m, 3/3 |
| Diego od Start do BeliarGuard i z powrotem | 14,091 m, poza trzema obszarami łańcucha 1 | Identyczna trasa i długość w obu kierunkach |

Do sprawdzenia wpływu nowych przejść lepiej nadaje się łańcuch 2 między (83250, 4080, −5943) i (82731, 4099, −5173). Spacer Diega między obecnymi stanowiskami może sprawdzić zmianę rutyny, ale na tej siatce planowana droga omija pierwszy łańcuch. Przed kolejną próbą w silniku trzeba dobrać punkty rutyny do badanego przejścia.

**Poprawki Studio.** CLI przy aktywnym wdrożeniu próbowało ponownie dodać `G3S_HamlarApple` i zgłaszało zajętą nazwę. Teraz `navigation cache --chain` i `npc-trace --chain` odczytują plan ze zweryfikowanego wdrożenia i sieć z dysku bez ponawiania zmian. Sprawdzono rzeczywisty odczyt łańcucha 2. Panel i CLI wskazują też pominięte obszary od strony startu. Sam licznik 0/3 zatrzymuje się na pierwszym brakującym punkcie. Lista `missedCheckpoints` dla A → B zawiera wyłącznie `[1]`. Test interfejsu `node test_viewport.js` przeszedł dla PL i EN.

**Odtworzenie bez uruchamiania gry.** Z katalogu Studio można ponowić odczyt poleceniami poniżej. Opcja `--cache-dir` sprawdza zgodność katalogu z dziennikiem. Polecenie `dialogue-trace` dopasowuje menu i kwestie niezależnie. Wymuszenie `--language English` przy polskim nagraniu poprawnie zwróciło `matchesTranslation=false`.

```powershell
$qa = 'V:\RisenDev\BeliarQA\Walk'
$env:BELIAR_ADANOS_DIR = 'V:\RisenDev\BeliarQA\Adanos'
python -B app.py cli --game "$qa\Gothic 3" navigation cache --log "$qa\Diego\viewer.log" --cache-dir "$qa\User\AppData\Local\Adanos\NavmeshCache"
python -B app.py cli --game "$qa\Gothic 3" --projects-dir qa/ArdeaWalk -p BeliarWalkClassic navigation cache --chain 2 --log "$qa\Diego\viewer.log" --cache-dir "$qa\User\AppData\Local\Adanos\NavmeshCache"
python -B app.py cli --projects-dir qa/ArdeaWalk -p BeliarWalkClassic dialogue-trace "$qa\Diego\dialogue-frames.tsv" --language Polish
```

W obu ustawieniach `GOTHIC3_DIR` (czysta gra i kopia z modpackiem) przeszły testy `test_cli.py`, `test_game_saves.py`, `test_adanos_nav.py`, `test_deployment.py` i `test_npc_trace.py`. Testy syntetyczne obejmują także błędną kolejność klatek, brak ścieżki pamięci w dzienniku i pomylenie katalogów.

### Skalowanie modeli i światło na brzegach XLMP — 28 grudnia 2026 r.

**Stan 4/7.** Podgląd oświetlenia modeli CStat lepiej odtwarza dane na krawędziach tekstury i na nierównomiernie skalowanych obiektach. Sprawdzono pliki klasycznego G3 w `V:\TestyG\Gothic 3` i kopii Adanosa w `V:\RisenDev\Gothic 3`. Testy wykonano w pamięci, bez uruchamiania gry, instalowania modów, zapisywania projektów użytkownika i tworzenia wydania. Eksport symulowanych cieni pozostaje wyłączony.

**Dlaczego brakowało bloków.** W ruinach Myrtany na danych klasyka przy poprzednim algorytmie 355 z 505 pominiętych bloków miało w symulacji maksymalny kanał równy zero. Po pominięciu przeszkód 148 bloków nadal nie miało próbki zwróconej do lampy, a w 95 światło było zbyt słabe. W pozostałych 262 próg był osiągalny bez przeszkód. W 158 z nich obliczenie cienia dawało czerń, w 104 pozostawał kolor poniżej progu. To klasyfikacja symulacji. Osobna kontrola zapisanych obrazów wykazała, że w 414 z 505 pominiętych bloków wartość 11/255 osiągała wyłącznie pierwsza kolumna lub pierwszy wiersz. Obie klasyfikacje nakładają się. Obniżenie progu z 11 do 10 odzyskałoby 22 bloki i dodało 46 nieobecnych w pliku. Zachowano próg 11.

**Normalne.** Plik `Materials.pak/Effects/ImageProcessing/IP_CreateLightmaps.fx` ma w obu instalacjach 11 057 bajtów i identyczny SHA-256. Dla próbek tekstury Studio stosuje macierz modelu i normalizuje wynik, zgodnie z odczytanym shaderem. Dla odrębnych strumieni kolorów wierzchołków pozostawiono odwrotność transponowaną. W ruinach na klasyku sama zmiana normalnych zmniejszyła liczbę błędów RGB z 61 791 do 53 051, przy liczeniu bloków oddzielnie. Ten test dotyczy danych XLMP i nie ustala sposobu renderowania przez silnik Adanosa.

**Szwy.** W dwóch badanych plikach modelu wejścia do zamku pola po indeksie bloku miały wartość −1. Zaobserwowano zbieżność koloru prawej kolumny bloku 6 z lewą kolumną bloku 11 w grupie 0. Ułożenia bloków w pamięci gry nie potwierdzono. Dla wszystkich bloków ruin z danymi powtórzono wypełnianie lewej kolumny ze znanymi kolorami powierzchni. Przy oddzielnych blokach wystąpiło 9229 błędów RGB. Włączenie poprzedniego bloku tej samej wysokości w grupie dało 2993. To eksperyment diagnostyczny, z użyciem wzorca.

**Dobór ograniczenia.** W samodzielnej prognozie sąsiedztwo bez limitu indeksów pogorszyło wynik Varantu o 170 pikseli, w tym o 513 na samym `g3_object_wood_palette_03.xcmsh`. Porównano m.in. limity 1, 3, 5, 8 i 10. Wybrano 3 jako kompromis między poprawą koloru a liczbą nowych bloków. Studio szuka najbliższego wcześniejszego bloku o tej samej wysokości w tej samej grupie. Różnica indeksów może wynieść najwyżej 3. Uwzględnia wyłącznie bezpośrednie próbki na skraju prawej kolumny, bez dalszego przenoszenia wypełnionego obrzeża. Próg sprawdza również po uśrednieniu. To przybliżenie nie odtwarza całego układu tekstur. Położenie i kolor w miejscu docelowym obliczono przed porównaniem z jego XLMP.

**W Studio.** W panelu Oświetlenie przelicz pełne bloki i sprawdź „Próg jasności osiągnięty tylko na brzegu”. CLI pokazuje w `blockTrial.baseline` pola `edgeOnly`, `edgeMissed` i `brightnessThreshold`. Gdy sąsiedni blok lub jego próbka są nieobecne w pliku, wynik sprawdzenia zależnych od nich kolorów trafia do `paddingUnchecked`. Jeśli tylko obramowanie przekracza tolerancję zmiany, Studio ukrywa przycisk mapy i zwraca `peak.sample = null`. Instrukcje są w obu wersjach README.

**Wyniki porównania.** Przeszły `python -B test_lighting.py --blocks` i `python -B test_lighting.py --tiles` na obu instalacjach. Pierwszy test obejmuje teraz 280 par położeń i 24 866 bloków na instalację, osobno mierzy magazyn w Ardei. Pary mogą obejmować oba kierunki tego samego przeniesienia. Błąd RGB oznacza różnicę większą niż 1 w dowolnym kanale. Podczas testów poprawiono też sumowanie w raporcie zbiorczym, aby wyświetlał pojedynczy próg 11 dla całego obszaru. Algorytm zawsze sprawdzał próg osobno dla każdego bloku.

| Obszar | Pary | Błędy RGB przed → po | Pominięte bloki przed → po | Dodatkowe bloki przed → po |
|---|---:|---:|---:|---:|
| Varant, klasyczny G3 | 118 | 48 687 → 47 835 | 171 → 74 | 73 → 84 |
| Varant, Adanos | 118 | 48 711 → 47 859 | 171 → 74 | 73 → 84 |
| Nordmar, każda kopia | 31 | 7676 → 7608 | 27 → 23 | 8 → 8 |
| Myrtana, ruiny, każda kopia | 37 | 61 791 → 49 077 | 505 → 277 | 135 → 125 |
| Ardea, dodatkowy pomiar na każdej kopii | 20 | 8604 po zmianie | 38 po zmianie | 6 po zmianie |
| Silden, dodatkowy pomiar na każdej kopii | 74 | 14 943 po zmianie | 94 po zmianie | 59 po zmianie |

W trzech wcześniej porównywanych sektorach liczba błędów RGB spadła ze 118 154 do 104 520 na klasyku i ze 118 178 do 104 544 na kopii Adanosa. Na każdej kopii liczba pominiętych bloków spadła z 703 do 374, dodatkowych wzrosła z 216 do 217. Względem pozostawienia starej mapy nadal powstaje 17 568 nowych błędów na klasyku i 17 571 na Adanosie. W ruinach 214 z 277 brakujących bloków osiąga próg jedynie na górnym lub lewym brzegu. Warto dalej sprawdzić górną krawędź i faktyczne sąsiedztwo bloków. W magazynie Ardei liczba rozpoznanych bloków wzrosła z 287 do 296 na 318, a liczba błędów RGB spadła z 3184 do 3049. Kontrola odczytu PNG i odtworzenia pierwotnych bajtów XLMP przeszła.

**Warianty miast.** Pierwsza dodatkowa próba w Silden na kopii Adanosa nie znalazła par. Test czytał wyłącznie bazowy `x-35000y0z75000_CStat.node`. W `Projects_compiled.m03` ma on 430 bajtów i nie zawiera modeli. Test korzysta teraz z aktywnych warstw CStat w tej komórce i z macierzy zapisanej w warstwie każdego obiektu. W klasyku wczytał warstwę podstawową, na kopii Adanosa także aktywny `CStat_Silden_Orc.node`. Pominął wyłączony `CStat_Silden_Reb.node`. W obu testach wczytano po 950 obiektów. Oświetlenie w Studio pokazuje nazwę warstwy i jej stan według konfiguracji. W CLI są to `objects[].layer` oraz `objects[].sectorState`. Stan po wczytaniu konkretnego zapisu gry może być inny.

**Próba w Silden przez usługę Studio.** Dla palety `1bd154b4-dc68-4bd7-b6da-d143dd8ae874` sprawdzono przesunięcie o +150 cm w X i −120 cm w Z oraz obrót o 35°. W obu instalacjach `query lighting` z `fullTiles` wskazało właściwy plik aktywnej warstwy. W pamięci zmieniła się tylko właściwa warstwa. Przed zmianą rozpoznano 30 z 30 zapisanych bloków przy zgodnej masce 1440 pikseli, lecz tylko 670 z 860 porównanych kolorów mieściło się w tolerancji. Po zmianie 30 z 44 bloków zmieniło RGB, w tym 7 stało się pustych. Wynik pokazuje, że poprawna maska nie wystarcza do potwierdzenia koloru cienia. Przeszły też `test_cli.py` na obu konfiguracjach, `node test_viewport.js` w PL/EN oraz testy syntetyczne normalnych, krawędzi i braku sąsiada. Nadal potrzebne są pomiary błędów wewnątrz powierzchni oraz weryfikacja w silnikach.

### Krawędzie bloków XLMP i czas obliczania cieni — 28 grudnia 2026 r.

**Stan 4/7.** W podglądzie pełnych bloków CStat zmieniono próbkowanie krawędzi i dodano niezależny pomiar obrysu. Wspólny algorytm szukania najbliższej przeszkody dla modeli i terenu odrzuca teraz grupy trójkątów poza zakresem kierunków promieni. To nadal przeliczenie w pamięci. Eksport prognozy jest wyłączony. Nie uruchamiano gry, nie instalowano modów i nie zapisywano projektów użytkownika.

**Dobór metody.** Na magazynie w Ardei sprawdzono piksele obrzeża, podstawiając znane kolory powierzchni z oryginalnego XLMP. W tym pomiarze różnicę powyżej 1 na kanał RGB miało wcześniej 446 pikseli. Zawijanie obrazu dla wymiarów będących potęgą dwóch dało 487, dodatkowe próbkowanie zaokrąglonych wierzchołków 515. Najlepszy z badanych wariantów dał 352. Krawędź jest próbkowana wzdłuż osi o większej rozpiętości. Przy ustalaniu pokrycia współrzędne są zaokrąglane do 1/32 piksela, przy remisie wybierany jest niższy indeks. Położenie w świecie i normalna nadal pochodzą z oryginalnej krawędzi. To przybliżenie dobrane na Ardei. W niezależnej próbie rzutowanie prostopadłe na krawędź zwiększyło liczbę błędów próbek bezpośrednich z 558 do 673 i zostało odrzucone.

**Kontrola obrysu.** W sekcji Oświetlenie po przeliczeniu bloków sprawdź „Obrys powierzchni bez wpływu jasności”. CLI zwraca `blockTrial.baseline.chartPixels`, `chartMissing` i `chartExtra`. Uwzględniono wszystkie bloki z danymi w pliku, także te zbyt ciemne, by trafiły do wyniku. Mianownik to suma powierzchni obu obrysów bez podwójnego liczenia części wspólnej. Porównanie pomija puste bloki bez maski wzorcowej i jest niezależne od końcowej różnicy masek alfa. Wartości są identyczne dla obu instalacji.

| Obszar | Bloki z danymi | Różnice obrysu przed | Brakujące po | Nadmiarowe po | Różnice po / porównane piksele |
|---|---:|---:|---:|---:|---:|
| Ardea, magazyn | 318 | 174 | 120 | 26 | 146 / 35 761 |
| Varant | 2163 | 1427 | 1137 | 89 | 1226 / 223 110 |
| Nordmar | 343 | 599 | 552 | 33 | 585 / 65 369 |
| Myrtana, ruiny | 3674 | 2702 | 2210 | 166 | 2376 / 316 768 |

**Wydajność.** Rozszerzono `python -B test_lighting.py --blocks` o sektor `x85000y0z35000`. W klasycznym G3 największa próba w tym sektorze obejmowała 193 683 trójkąty i 293 500 promieni dla jednego światła. Zamiast zestawiać każdą partię trójkątów z każdą grupą kierunków, Studio dzieli promienie wzdłuż osi o największym rozrzucie i odrzuca nieosiągalne trójkąty przed dalszym podziałem. Dla tych samych 32 768 wylosowanych promieni (ziarno 42) uzyskano identyczne odległości, w tym 32 614 trafień. Jeden pomiar trwał 24,91 s wcześniej i 6,84 s po zmianie. Pomiar dotyczy samego przecięcia promieni w tej scenie. Test syntetyczny obejmuje też 4111 losowych kierunków, powtarzające się promienie oraz bliższą przeszkodę po granicy partii 65 536 trójkątów.

**Próba samodzielnej prognozy.** Dla 149 par położeń w Varancie i Nordmarze (6859 bloków) prognozę obliczono przed odczytem kolorów w miejscu docelowym. Po zmianie próbkowania w klasycznym G3 liczba błędów RGB spadła z 56 966 do 56 363, a na kopii Adanosa z 56 990 do 56 387. Wobec pozostawienia starej mapy nadal pojawia się 11 001 nowych błędów na klasyku i 11 004 na Adanosie. W Nordmarze pomimo poprawy łącznej liczby błędów obrysu nadmiarowych pikseli przybyło z 27 do 33. Wyniki na tym samym układzie krawędzi przed zmianą algorytmu przecinania promieni i po niej były zgodne.

**Magazyn i teren.** Magazyn w Ardei dał na obu kopiach 3184 błędy RGB na 15 146 porównanych pikseli, poprzednio 3264 na 15 158. Wykryto 287 z 318 zapisanych bloków. Zmieniły się 392 bloki, w tym 100 zyskało dane, a 220 je utraciło. Test sprawdził odczyt PNG i przywrócenie pierwotnych bajtów XLMP w pamięci. `python -B test_lighting.py --preview terrain` odtworzył wcześniejsze liczby błędów dla komórek 155, 243 i 244. Łącznie 1006 na klasyku i 964 na Adanosie. Po zmianie gruntu na obu kopiach zmieniło się odpowiednio 15, 351 i 178 kolorów. Przeszły też `test_cli.py`, `node test_viewport.js` oraz porównanie 2040 losowych promieni na scenach syntetycznych z maksymalnie 66 000 trójkątów.

**Ruiny i pozostałe ograniczenia.** Pełny test `--blocks` zakończył się powodzeniem w `V:\TestyG\Gothic 3` i `V:\RisenDev\Gothic 3`. W dodatkowym sektorze Myrtany sprawdzono 37 par położeń i 9963 bloki bez pominięć. Klasyczny G3 przed zmianą próbkowania dał 62 594 błędy RGB. Po zmianie na każdej kopii odnotowano 61 791 błędów na 177 916 porównanych pikseli. Względem zachowania poprzedniej mapy poprawiło się 197 231 pikseli i pogorszyło 7261. To oddzielne porównanie obejmuje również miejsca, które po przeniesieniu zgasły. Do dalszej kontroli pozostaje 505 niewykrytych bloków i 135 dodatkowych. Na 29 995 błędów obrzeża 22 590 znika po podstawieniu kolorów z pliku. W następnej próbie warto oddzielić problem progów jasności od zasłaniania światła wewnątrz ruin. Symulacja nie potwierdza wyglądu w żadnym silniku.

### Kontrolowany marsz Diega i wspólna próba z Hamlarem — 28 grudnia 2026 r.

**Stan 4/7.** Powstał scenariusz do pomiaru przejścia przez strefę i dwie nowe ścieżki w Ardei. Nie uruchamiano gry, nie instalowano bibliotek ani modów. Sprawdzono pliki źródłowe, próbny eksport oraz symulację ruchu. Widoczność kwestii, reakcja na polecenie i rzeczywiste użycie XNAV przez AI nadal wymagają obserwacji w obu silnikach.

**Powód zmiany.** W źródłowej rutynie `Start` Diego pracuje, odpoczywa i śpi w jednym punkcie `Stand`. Hamlar, Milten i Gorn też nie mają w startowej rutynie potrzebnego odcinka. Wybrano istniejący punkt Diega i istniejący `Guard`, bez przesuwania obiektów ani zmiany współdzielonych punktów. W klasyku w przejrzanych wierszach rutyn instancji nie znaleziono przypisania wybranego `Guard`. Trzeba jeszcze sprawdzić, czy podczas próby stanowisko jest wolne. Leży 3,6 cm od granicy strefy, więc jako koniec samego połączenia XNAV nie przechodzi kontroli szerokości. Pomiar marszu obejmuje dłuższy odcinek niż same nowe ścieżki.

**Wariant QA.** `python -B test_compatibility.py --ardea classic --walk` oraz odpowiednik `--ardea adanos --walk` tworzą w pamięci projekt z zadaniem Hamlara, dwiema trasami XNAV i zmianą wysokości gruntu. Do istniejącej instancji Diega dodano rutynę `BeliarGuard` bez zmiany aktywnego `Start` i bez modyfikacji rutyny `Braga`. Dwie nowe kwestie PL/EN z poleceniami `Say;End;SetRoutine` wskazują odpowiednio na posterunek oraz punkt początkowy. Kolejność `End;SetRoutine` występuje m.in. w oryginalnym dialogu Gorna `BPANKRATZ31447`. Plik wzorcowy `Projekty/Przyklad_Ardea.json` pozostał bez zmian.

**Wyniki.** Na danych GOG i kopii Adanosa marsz między punktami rutyn w symulacji XNAV z kołami przeszkód miał 19,3 m przed zmianą i 18,6 m po niej w obie strony. Dopiero po zmianie symulacja wybrała obie nowe ścieżki i zaliczyła wszystkie trzy punkty w kolejności. Sama długość nie wystarcza do rozpoznania przejścia. Po ponownym wczytaniu warstw z pamięci porównano rutyny, GUID, dialogi i teksty. W CP sprawdzono również zachowanie 4591 wcześniejszych dialogów balansu alternatywnego, w tym 61 różnic. Symulacja Hamlara nadal blokuje oddanie bez jabłka i przyznaje 100 PD tylko raz.

**Rejestrator.** Skrypt CP w `qa/ClassicNpcTrace` obsługuje maksymalnie cztery niezależne pary `BELIAR_NPC_NAME` / `BELIAR_NPC_TRACE` z opcjonalnymi sufiksami `_2`, `_3`, `_4`. Każdy zapis ma osobny TSV i ustalone ID, ale próbki tej samej klatki pochodzą ze wspólnego zegara. Można równocześnie zapisywać przebieg zadania przez `BELIAR_ARDEA_TRACE`. Win32 Release oraz CTest 1/1 przeszły. Czytnik Studio rozpoznał cztery sztuczne identyfikatory, przerwę po braku postaci oraz odrzucenie podmienionego ID. `test_npc_trace.py --integration` na obu katalogach potwierdził odczyt symulowanych przejść kontrolnych na oryginalnych trasach Montery i Tukasha. Przeszły też `test_game_saves.py`, `test_cli.py` i `node test_viewport.js`.

**Pomiar.** W panelu śladu NPC wybierz trasę 1 i „Własne punkty obserwacji A i B”. Odpowiednik CLI to `npc-trace diego.tsv --chain 1 --start 88306 5115 -11121 --end 87335 5062 -10186`. W CP zalecany jest tryb `BELIAR_NPC_FAST=1`, ponieważ portale są krótkie. Oprócz geometrii porównaj ID Diega i `allCpReferences` w obu kierunkach. W Adanosie wskaż ID sesyjne i porównaj również przejście kontrolne bez nowych połączeń. Instrukcje są w README PL i EN.

**Przed próbą w grze.** W kopii `BeliarQA\Gothic 3` nadal istnieje aktywne wdrożenie `BeliarArdeaGround`. Nie zastępowano go. W CP 1.75.20108.14 ustawienie `Workspace.SaveGames=Save` i wpis `SaveGame=SaveGame` w `mountlist.ini` nie potwierdzają odizolowania od ustawień i zapisów użytkownika. Samo skopiowanie gry nie wystarcza jako dowód rozdzielenia profili. Nie utworzono paczki wydania.

### Próba ze skrzynią na trasie Diega — 28 grudnia 2026 r.

**Projekty kontrolne.** Zapisano lokalnie i otwarto ponownie `qa/ArdeaWalk/BeliarWalkClassic.json` i `qa/ArdeaWalk/BeliarWalkAdanos.json`. Oba zawierają nowe połączenia, rutynę Diega, zadanie Hamlara i zmianę terenu. Wariant ze skrzynią sprawdzono w pamięci. Można go zapisać osobno przez `--crate --save-walk` w `qa/ArdeaCrate`. W obu wariantach identyfikatory projektu i ścieżek są wspólne, aby zmieniała się tylko przeszkoda. Do pomiaru użyj jednej wersji naraz.

**Eksport i odczyt.** Polecenia `python -B test_compatibility.py --ardea classic --crate` i `python -B test_compatibility.py --ardea adanos --crate` przeszły na danych z `V:\TestyG\Gothic 3` i `V:\RisenDev\Gothic 3`. Po ponownym wczytaniu warstw z pamięci potwierdzono pozycję kopii `g3_object_crate_01`, zgodność środka i promienia koła XNAV z eksportem do 0,01 cm, rutyny, połączenia i pliki nawigacji. W obu wariantach silnika zmiana terenu objęła 104 wierzchołki. Nie zmieniano instalacji ani projektów użytkownika.

**Porównanie.** Środek koła XNAV wynosi w przybliżeniu (88134,71, 5138,02, −10637,97) cm, promień 69,68 cm. W obu kierunkach na obu zestawach danych syntetyczne próbki TSV z pełnej symulacji XNAV dały −31,85 cm bez skrzyni i +29,99 cm ze skrzynią. Pierwsza wartość to głębokość wejścia w przyszły obrys, druga to najmniejszy odstęp od krawędzi. W próbie pomocniczej z jednym połączeniem dwuodcinkowym bez zmiany terenu, bez dodatkowego marginesu i przed próbkowaniem było to −31,70 i +29,63 cm. Przy marginesie 35 cm symulator odsunął punkt `Stand` o 10,1 cm w obu wariantach. To ograniczenie dotyczy punktu rutyny, nie samej skrzyni.

**Kryterium i ograniczenia.** Prosta między stanowiskami omija koło już przed zmianą. Dlatego `comparison.directions.AB.outline` i `BA.outline` porównują pełne tory ruchu osobno dla każdego kierunku. Wymagane są odcinki w odległości do 100 cm od obrysu, z oboma końcami maksymalnie 65 cm powyżej lub poniżej środka. Każde przejście kontrolne musi wejść w obrys na ponad 1 cm, a każde późniejsze zachować ponad 1 cm odstępu. To pomiar osi ruchu, bez gwarancji miejsca na całe ciało NPC. Użyto sztucznych próbek w formacie TSV Adanosa na obu zbiorach danych. Nadal brakuje nagrań z gry, potwierdzenia użycia nowych połączeń w CP oraz ustalenia, jaką trasę wybiera AI Adanosa na własnej siatce. Stan pozostaje 4/7.

### Cienie na modelach CStat i dodatkowa kontrola terenu — 28 grudnia 2026 r.

**Stan 4/7.** Zmieniono symulację w widoku Oświetlenie i w CLI. Sprawdzono pliki klasycznego G3 z `V:\TestyG\Gothic 3` i kopii Adanosa z `V:\RisenDev\Gothic 3`. Wyniki dotyczą tych zestawów plików. Nie uruchamiano gry, nie instalowano modów ani nie zmieniano projektów użytkownika. Nie tworzono wydania. Eksport symulowanego oświetlenia pozostaje wyłączony.

**Diagnostyka.** W próbie pełnych bloków rozwiń „Gdzie różni się kolor przed edycją”. Studio rozdziela próbki zależnie od tego, czy przed uwzględnieniem przeszkód co najmniej jedna lampa rzucająca cień mogła oświetlić powierzchnię. Następnie sprawdza samo uśrednianie na obrzeżach za pomocą kolorów sąsiednich próbek z pliku. Pomija w tej kontroli punkty bez kompletu danych. To oddzielny pomiar po zakończeniu prognozy. W CLI wyniki są w `blockTrial.baseline`, m.in. `shadowErrors`, `plainErrors`, `paddingRecovered`, `paddingRemaining` i `paddingUnchecked`.

**Wybór metody.** Na magazynie w Ardei przed poprawką podstawienie znanych kolorów usunęło 1772 z 2044 błędów obrzeża. Z 1578 błędów koloru powierzchni 1563 wystąpiły przy co najmniej jednej lampie rzucającej cień. Wśród 7619 porównywanych próbek aż 7603 miały taką lampę. Sama liczebność tej grupy nie wskazuje przyczyny. Dwie próby przesunięcia punktów poza krawędź trójkąta pogorszyły dopasowanie. Zachowano próbkowanie na krawędzi.

**Kalibracja filtrów.** W osobnym pomiarze punktów powierzchni w zapisanych blokach magazynu cztery promienie przesunięte liniowo dały 1601 błędów. Obrót kolejno wokół X i Y o ±22,5° przy odsunięciu głębokości o 25 cm dał 1271 błędów. Sprawdzono też inną kolejność osi, obrót wokół przekątnej i inne odległości. Wartości są oszacowaniem. Podgląd modeli CStat stosuje wybrany układ przed i po zmianie. Obszar wyszukiwania przeszkód uwzględnia maksymalne przesunięcie promienia wynikające z macierzy obrotu.

**Weryfikacja poza Ardeą.** `python -B test_lighting.py --blocks` przed i po zmianie, po 149 par położeń i 6859 bloków na instalację. Obliczono prognozę przed odczytem kolorów w docelowym położeniu. Poniżej liczba pikseli różniących się od wzorca o więcej niż 1 w dowolnym kanale RGB. Ostatnia kolumna liczy nowe błędy względem zachowania starego XLMP. Wyników instalacji nie należy sumować.

| Dane | Obszar | Stary XLMP | Poprzedni filtr | Po zmianie | Nowe błędy względem starego XLMP |
|---|---|---:|---:|---:|---:|
| Klasyczny G3 | Varant | 175 976 | 54 816 | 49 271 | 8339 |
| Adanos | Varant | 175 976 | 54 837 | 49 295 | 8342 |
| Obie kopie, każda osobno | Nordmar | 22 012 | 9228 | 7695 | 2727 |

Łącznie na klasycznym G3 liczba błędów spadła z 64 044 do 56 966, a na Adanosie z 64 065 do 56 990. Przy znanych kolorach sąsiadów na obu kopiach po zmianie znika 25 323 z 29 633 błędów obrzeża. Pozostało 4310 różnic, bez brakujących próbek. Trzeba jeszcze zweryfikować m.in. rozmieszczenie próbek na szwach, kierunki normalnych i cienie za cienkimi ścianami.

**Magazyn po zmianie filtra.** Obie kopie dały 11 894 zgodne piksele z 15 158 i 2269 różnic maski na 36 191 miejsc. Rozpoznano 287 z 318 zapisanych bloków. W symulacji przesunięcia zmieniły się 393 bloki, w tym 100 zyskało dane, a 222 stały się puste. Odczyt PNG potwierdził zmianę RGB (0, 0, 0) → (142, 114, 76) w punkcie (90 464,7 / 4844,4 / −13 999,1) cm. Znacznik i statystyki niżej dotyczą wcześniejszego filtra. Odtworzono pierwotne bajty XLMP w pamięci. Szybki podgląd `--preview building` wskazał 68 kandydatów wśród 1195 pustych bloków. Testy `test_cli.py` i `node test_viewport.js` przeszły.

**Teren, próba eksperymentalna.** Zbadano 99 140 wierzchołków w 14 komórkach na każdej kopii przy stałym wariancie 10-bitowym. W Nordmarze (92) sam obrót 22,5° dał 13 błędów wobec 4 dla filtra liniowego. Dodatkowo sprawdzono zastosowanie trzeciego filtra tylko tam, gdzie oba wcześniejsze zawiodły przy odtwarzaniu znanego XLMP. Tabela pokazuje dopasowanie do źródła przed edycją. **W edytorze teren zachowuje dwa filtry.** Trzeci wariant pozostał w `test_lighting.py --mod-lightmaps` jako osobne porównanie.

| Źródłowy teren | Klasyczny G3, błędy po 2 → po 3 filtrach | Adanos, błędy po 2 → po 3 filtrach |
|---|---:|---:|
| Myrtana (155, 243, 244) | 1006 → 790 | 964 → 745 |
| Nordmar (92) | 4 → 4 | 4 → 4 |
| Varant (105, 143, 18, 217, 259, 295, 331, 370, 212, 202) | 33 → 26 | 32 → 25 |

W eksperymencie po podniesieniu terenu w Ardei i wyrównaniu w okolicach Gothy sprawdzono odczyt próbnego XLMP i liczniki trzech komórek Myrtany. Zmiany RGB objęły odpowiednio 15, 351 i 178 wierzchołków na obu kopiach. Dodatkowe dopasowania sprzed edycji nie potwierdzają jakości nowego cienia po edycji.

**Kontrola na plikach modów.** Porównano częściową aktualizację po wczytaniu `N_Main` z `--with-mod O_LivelyTownsMod` (5 komórek, 27 812 wierzchołków) i `ZZ_Alternative World` (16 komórek, 110 529 wierzchołków). Cel porównania odczytano dopiero po obliczeniu prognozy. W Alternative World oba warianty dały 216 błędów wobec 386 przy pozostawieniu źródłowych kolorów. W Main z LTM źródłowe kolory dawały 72 błędy. Na klasyku oba warianty próbnej aktualizacji dały 19. Na kopii z Adanosem dodatkowy filtr pogorszył wynik z 24 do 29. Zmienił pięć wcześniej zgodnych kolorów, żadnego nie poprawił. Stąd decyzja o wycofaniu trzeciego filtra dla gruntu. Przy obu modach na kopii Adanosa nadal występuje nierozwiązane odwołanie `silden_citizen.secdat`. Porównanie dwóch filtrów z trzema korzysta z tych samych warstw w ramach danej instalacji.

**Weryfikacja końcowej wersji.** Po przywróceniu dwóch filtrów `python -B test_lighting.py --preview terrain` przeszedł na obu kopiach i potwierdził wyniki z kolumny „po 2” dla Myrtany. Ponowny test Main z LTM porównał obie metody w jednym przebiegu. Na każdej instalacji próbny trzeci filtr dopasował 19 dodatkowych próbek źródła. W klasyku nie zmienił żadnego koloru docelowego, na Adanosie wprowadził pięć błędów. W teście kontrolują to liczniki `thirdUpdates`, `thirdFixed`, `thirdRegressed` i `threeFilterErrors`. Próba częściowa w kodzie Studio ponownie daje 19 oraz 24 błędy.

**Ostrzeżenie o Silden.** Ponowny odczyt `Data\Projects_compiled.m03` na kopii z Adanosem wskazał `G3_World_01/Consequences/Silden_Citizen/Silden_Citizen.secdat` (53 bajty). Tabela zawiera jedną nazwę pod indeksem 0. Powiązanie z aktywnym `silden_citizen.lrentdat` jest prawidłowe. Indeks 1 dla warstwy `.node` nie ma nazwy. W klasycznym G3 nie znaleziono tego pliku ani nierozwiązanych powiązań. W panelach Oświetlenie i Sektory są teraz wspólne objaśnienia PL/EN z liczbą odczytanych powiązań, brakującym indeksem i zaleceniem sprawdzenia źródła oraz kolejności warstw. Raport odróżnia częściowy odczyt od odrzucenia sektora i błędu źródła światła. Test `node test_viewport.js` przeszedł. Nie zmieniano uszkodzonej tabeli. Brak dowodu, że to odwołanie jest przyczyną rozbieżności cieni.

### Przeliczanie pełnych bloków światła na modelach CStat — 28 grudnia 2026 r.

**Stan 4/7.** W Oświetleniu po porównaniu zmian rozwiń przeniesiony model i wybierz „Przelicz bloki XLMP w pamięci”. Studio pokazuje zapisany obraz oraz symulację przed zmianą i po niej dla bloku z największą zmianą RGB. Szachownica oznacza przezroczystość. CLI obsługuje `query lighting` z parametrem `fullTiles` zawierającym UID modelu. Opis i przykłady są w obu wersjach README.

**Metoda.** Z geometrii XCMSH oraz wymiarów i skali XLMP Studio wyznacza próbki wewnątrz trójkątów i na krawędziach. Odtwarza również dotychczas puste bloki. Kolor obrzeża pochodzi ze średniej bezpośrednich próbek w sąsiedztwie 3 × 3. Próg 11 dla najjaśniejszego kanału to założenie oparte na plikach. Algorytm nie kopiuje RGB ani maski z oryginalnego bloku. Zachowuje strumienie wierzchołków. Limit wynosi 262 144 piksele na blok i 2 mln na model. Bloki bez próbek pozostają bez zmian i są wykazywane jako pominięte.

**Test plików i symulacja w Ardei.** Na klasycznym G3 z `V:\TestyG\Gothic 3` i kopii z Adanosem z `V:\RisenDev\Gothic 3` magazyn po przesunięciu o +500 cm w X i −320 cm w Z dał te same wyniki. Przeliczono 1513 bloków i 61 773 próbki. W pozycji początkowej odtworzono 285 z 318 zapisanych bloków i przewidziano 8 dodatkowych. Na 15 185 pikseli z niezerowym RGB w co najmniej jednym obrazie 11 190 zgadzało się z dokładnością do 1 na kanał. Maski różniły się w 2694 z 36 468 miejsc. Między symulacjami zmieniło się 390 bloków, w tym 97 zyskało dane, a 221 stało się pustych. Sprawdzono odczyt trzech obrazów PNG oraz przebudowę XLMP w pamięci z 613 157 do 500 817 bajtów. Przywrócenie pierwotnych bloków odtworzyło plik bajt w bajt.

**Niezależna kontrola na innych modelach.** `python -B test_lighting.py --blocks` porównuje położenia tego samego modelu w obrębie sektora. Oblicza światło dla docelowej pozycji w oryginalnej scenie ze stałym trybem sumowania 0. Dopiero potem porównuje wynik z docelowym XLMP. W każdej instalacji sprawdzono 149 par i 6859 bloków bez pominięć. Błąd oznacza różnicę powyżej 1 w dowolnym kanale RGB względem pliku docelowego. Tabela obejmuje też piksele, które przestały świecić.

| Dane | Obszar | Pary | Błędy przy zachowaniu starej mapy | Błędy po przeliczeniu | Poprawione piksele | Nowe błędy |
|---|---|---:|---:|---:|---:|---:|
| Klasyczny G3 | Varant | 118 | 175 976 | 54 816 | 129 703 | 8543 |
| Adanos | Varant | 118 | 175 976 | 54 837 | 129 684 | 8545 |
| Obie instalacje, każda osobno | Nordmar | 31 | 22 012 | 9228 | 15 800 | 3016 |

**Ograniczenia.** W obu instalacjach maski różniły się w 28 298 z 293 615 miejsc. Mimo spadku łącznej liczby błędów ze 197 988 do 64 044 i 64 065 pojawiło się odpowiednio 11 559 i 11 561 nowych błędów. Przed rozważeniem eksportu trzeba oddzielić wpływ błędnego zasięgu maski od różnic w oświetleniu wnętrza powierzchni i sprawdzić zasłanianie światła. Testy `test_lighting.py --preview building`, `test_cli.py` i `node test_viewport.js` oraz próby syntetyczne krawędzi i błędnych danych przeszły. Nie uruchamiano gry, nie zapisywano XLMP do instalacji lub projektów i nie przygotowano wydania. Wygląd w silniku pozostaje niepotwierdzony.

**Rozkład błędów RGB po przeliczeniu.** Raport „Gdzie różni się kolor przed edycją” oraz CLI w `blockTrial.baseline` przypisują każdy błędny piksel do jednej grupy. Ponownie wykonano próbę w Varancie i Nordmarze. Zsumowane wyniki dla 149 par w każdej instalacji pokazują, że samo poprawienie obrysu nie rozwiąże większości problemów.

| Grupa | Klasyczny G3 | Adanos |
|---|---:|---:|
| Brakujący blok | 2345 | 2345 |
| Nadmiarowy blok | 1964 | 1964 |
| Inna maska w bloku obecnym po obu stronach | 613 | 613 |
| Próbka powierzchni przy zgodnej masce | 26 578 | 26 603 |
| Kolor obrzeża przy zgodnej masce | 32 544 | 32 540 |

W magazynie w Ardei rozkład wyniósł odpowiednio 200, 129, 44, 1578 i 2044. Błędy obrzeża mogą pochodzić z nieprawidłowego koloru sąsiednich próbek. Następny pomiar powinien oddzielić te przypadki od samej metody uśredniania. Warto też porównać bezpośrednie próbki przy lampach z cieniem i bez niego.

**Punkt kontroli w świecie.** „Pokaż punkt na mapie po edycji” wskazuje największą zmianę bezpośrednio na powierzchni wybranego bloku. W obu instalacjach dla magazynu otrzymano XYZ (90 972,0 / 4845,1 / −14 301,3) cm. Odczyt piksela (41, 31) z obrazów PNG potwierdził zmianę RGB (143, 114, 76) → (0, 0, 0) w symulacji. `node test_viewport.js` potwierdził przekazanie pozycji i kolorów do mapy w PL i EN na danych syntetycznych. Pomiar nie obejmował renderowania w grze.

### Kontrola zadania Hamlara w klasycznym G3 — 28 grudnia 2026 r.

**Stan 4/7.** Skrypt QA i Studio są przygotowane do zebrania przebiegu zadania `G3S_HamlarApple` w jednej sesji CP 1.75.20108.14. Przeprowadzono kompilację, sprawdzenie plików oraz symulacje. Nie uruchomiono silników ani nie instalowano biblioteki. Instalacje, projekty, ustawienia i zapisy użytkownika pozostały bez zmian. Nie utworzono paczki wydania.

**Warunki próby.** Istniejąca kopia `BeliarQA\Gothic 3` ma nadal aktywne wdrożenie `BeliarArdeaGround` z warstwą `_compiledMesh.mod`. Nie wycofano go ani nie nałożono drugiego wdrożenia. Wpisy `Workspace.SaveGames=Save` i `SaveGame=SaveGame` w konfiguracji CP nie potwierdzają odrębnego miejsca zapisu. Przed uruchomieniem potrzebna jest weryfikacja odizolowanego profilu ustawień i zapisów oraz czystej bazy w kopii QA.

**Nowa funkcja.** Skrypt `qa/ClassicNpcTrace` może rejestrować zadanie i pozycje NPC niezależnie do dwóch różnych plików. Tryb zadania włącza `BELIAR_ARDEA_TRACE` z pełną ścieżką do nowego TSV. Nie wymaga `BELIAR_NPC_NAME`. Przez maksymalnie 10 minut, w odstępach co najmniej 100 ms, odczytuje stan zadania, PD gracza, liczbę `It_Apple`, rozmówcę i wpisy `G3S_HamlarApple_Start` oraz `G3S_HamlarApple_Finish`. Flagi oznaczają obecność wpisu (1), obecność na liście (2), aktywną kwestię (4) oraz `InfoGiven` (8). Moduł nie wywołuje warunków dialogu ani nie przyznaje nagród. Nagranie zamyka się przy dezaktywacji świata po rozpoczęciu pomiaru.

**Odczyt.** Wybierz **Narzędzia → Zapisy gry → Próba zadania Hamlara w Ardei** albo `python -B app.py cli ardea-trace plik.tsv`. Raport oddziela listę menedżera dialogów od aktywnej kwestii. Pokazuje obserwacje bez jabłka oraz zmiany liczników między ostatnią ofertą oddania z jabłkiem a zakończeniem rozmowy po sukcesie. Kolejną rozmowę mierzy osobno od wyświetlenia menu z co najmniej jednym jabłkiem. Brak próbki lub przerwa ponad 350 ms w danym oknie uniemożliwia obliczenie różnicy. Raport nie potwierdza wersji wdrożenia. W Adanosie do obserwacji zadań pozostaje porównanie zapisów gry.

**Weryfikacja biblioteki.** MSVC 2022 Win32 Release oraz CTest 1/1. W pliku DLL skryptu potwierdzono eksport `_ScriptInit@0`. W tabelach eksportów bibliotek klasyka na GOG, BeliarQA i kopii RisenDev odnaleziono wszystkie 178 symboli wymaganych przez skrypt (118 SharedBase, 38 Engine, 14 Game, 8 Script). Nie sprawdzono działania tych funkcji w załadowanej grze.

**Dane syntetyczne.** CLI odczytało 10 próbek zapisanych w teście C++. Odtworzono stany 0 → 1 → 2. Między 400 a 700 ms liczba jabłek spadła z 1 do 0, a PD wzrosły z 500 do 600. W kolejnej rozmowie z jabłkiem między 800 a 900 ms oba liczniki pozostały bez zmian. Testy `test_game_saves.py`, `test_npc_trace.py`, `test_cli.py` i `node test_viewport.js` przeszły. Sprawdzono m.in. niepełny zapis, przerwy, zmianę rozmówcy, błędne flagi, ponowne pojawienie się opcji, zmiany liczników w drugiej rozmowie oraz odrzucanie nieaktualnych wyników w PL i EN.

**Test eksportu.** `python -B test_compatibility.py --ardea classic --world` na `V:\TestyG\Gothic 3` i wariant `--ardea adanos --world` na `V:\RisenDev\Gothic 3` przeszły w pamięci. Sprawdzono 104 podniesione wierzchołki i dwie drogi w obu kierunkach (6,742 m oraz 10,438 m przy odstępach 0 i 35 cm). W obu językach symulator zablokował oddanie bez jabłka, zużył jedną sztukę i przyznał 100 PD tylko raz.

**Dalsza weryfikacja w grze.** W jednym przebiegu sprawdzić widoczność i treść kwestii, przyjąć zadanie bez jabłka, zobaczyć menu bez możliwości oddania, zdobyć dwa jabłka, oddać jedno i ponownie porozmawiać z pozostałym. Porównać nagranie z tym, co widać na ekranie. Inne nagrody i zmiany ekwipunku w tym samym czasie mogą zmienić wynik. Brak próbki z krótką kwestią nie dowodzi, że gra jej nie wykonała.

### Kontrola rejestratora NPC na istniejących ścieżkach — 28 grudnia 2026 r.

**Stan 4/7.** Dodano próbę kontrolną przed wdrożeniem moda. Sprawdzono pliki, archiwalne zapisy CP i sztuczne przebiegi. W katalogach obu instalacji i BeliarQA nie znaleziono nagrań przejść z rejestratorów Studio. W tej serii nie uruchamiano gier, nie instalowano wtyczek, nie zmieniano zapisów, instalacji ani projektów użytkownika. Nie tworzono wydania.

**Nowa funkcja.** W **Narzędzia → Zapisy gry → Próba kontrolna na istniejącej ścieżce** oraz CLI `npc-control` można sprawdzić aktywną rutynę z plików źródłowych bez otwierania projektu XNAV. Studio rozwiązuje odwołania do punktów pracy, odpoczynku lub snu i symuluje obie drogi z przeszkodami kołowymi. Odrzuca niejednoznaczną nazwę NPC, brak punktu, zablokowane lub niedopasowane końce i powrót innymi ścieżkami. Próba wymaga przejścia przez co najmniej jedną ścieżkę między strefami i trafień we wszystkie punkty kontrolne w kolejności. Przyciski A i B wskazują obiekty na mapie.

**Wyniki na plikach.** Na czystym GOG i kopii Adanosa aktywna rutyna `Start` wskazała te same punkty, odległości i ID. Nazwy obiektów mogą być inne niż czynność przewidziana w danym polu rutyny. Vandorn i Flint mieli jednoznaczne dopasowanie tylko na GOG. Dla Hamlara w obu źródłach brakowało punktu snu w indeksie.

| Polecenie po `python -B app.py cli` | Obiekty A i B | Długość w każdą stronę | Oczekiwane ID ścieżki CP |
|---|---|---:|---|
| `npc-control Montera_Slave_02` | Sit_Ground → Clean_Floor | 10,7 m | `DBE616DA47404243A606CE2AE808562D00000000` |
| `npc-control Tukash --leg rest-sleep` | Practice_Sword → Sleep_Ground | 31,7 m | `B15C989C1DCC0C4D864C1A4F899A1CB800000000` |

**Nagranie TSV.** Opcja `--trace` uruchamia analizę pozycji. W CP wymagane jest ID wybranej postaci. Pole `observation.alignment` mierzy także niepełne przejścia, porównując próbki z ID oczekiwanej ścieżki z pasem XZ i wysokością osi. W Adanosie przy wielu postaciach bez `--actor` zwracana jest lista do ośmiu kandydatów według odległości od obu końców. Studio nie zalicza wtedy przejścia. Po wyborze ID pozostaje sprawdzić tożsamość w grze. Numer sesji nie jest trwałym identyfikatorem.

**Sztuczne przejścia.** `python -B test_npc_trace.py --integration` na obu instalacjach wykorzystał rzeczywiste punkty i XNAV, próbki co 50 ms z odstępem do 20 cm oraz oba formaty TSV. Dla każdej postaci odczytano A → B i B → A bez przerw. Sztuczne ID CP przypisano z geometrii trasy. Dla Montery wszystkie 14 pozycji z ID ścieżki, dla Tukasha wszystkie 16 mieściły się w pasie i granicach ±65 cm. To sprawdza czytnik i obliczenia. Nie dowodzi, że gra raportuje takie ID ani że NPC wykona tę rutynę. Przeszły też testy CLI, odczytu zapisów, API i interfejsu PL/EN z wyborem punktów na mapie i odrzucaniem nieaktualnych wyników.

**Kontrola wysokości na istniejących zapisach.** Te same 16 archiwalnych plików `Mods*/QuickSave.g3savcpxdat` porównano osobno z oboma indeksami świata, według GUID postaci i znanego ID ścieżki. Sumy SHA-256 przed odczytem i po nim były identyczne. To są zapisy CP o niepotwierdzonym zestawie modów. Kolumna Adanosa opisuje dopasowanie do jego katalogu danych. W żadnym z tych plików nie znaleziono pozycji z odwołaniem do ścieżki dla czterech wypróbowanych postaci.

| Wielkość | Indeks czystego GOG | Indeks kopii Adanosa |
|---|---:|---:|
| Odwołania do znanych ścieżek | 510 | 356 |
| Odwołania z osobną pozycją postaci | 497 | 343 |
| Pozycja postaci w pasie XZ | 442 | 304 |
| Pozycja także w granicach ±65 cm | 413 | 276 |
| Mediana wysokości postaci względem osi w pasie XZ | −0,1 cm | +0,45 cm |

W obu porównaniach zakres wyniósł od −105,7 do +92,9 cm. Nie wprowadzono stałej poprawki wysokości. Różnice mogą wynikać z piętra, nieaktualnego odwołania lub wersji świata. Przy pierwszej próbie w grze trzeba sprawdzić zgodność ID z pozycjami na znanej ścieżce. Następnie osobno porównać nagrania przed zmianą i po niej dla nowych połączeń oraz przy przeszkodzie. Sam przebieg w pasie XZ nie rozstrzyga o decyzji AI.

**Ponowny test eksportu Ardei po zmianie obsługi punktów kontrolnych.** Przeszły `python -B test_compatibility.py --ardea classic --world` na GOG oraz `python -B test_compatibility.py --ardea adanos --world` na kopii Adanosa. W pamięci przygotowano i odczytano archiwa obejmujące dwie nowe strefy, cztery połączenia i 104 podniesione wierzchołki. Symulacja po odczycie wykazała po 6,742 m i 10,438 m w obie strony przy odstępach 0 i 35 cm. Druga droga w źródłowym XNAV miała 23,302 m. Dla klasyka zachowano 4591 pierwotnych dialogów balansu alternatywnego, w tym 61 różnic. Symulacja PL i EN na obu profilach wymagała jabłka i przyznała 100 PD tylko raz. Nadal trzeba potwierdzić zachowanie tego eksportu po załadowaniu w czystej grze.

### Puste bloki i odtwarzanie map światła XLMP — 28 grudnia 2026 r.

**Stan 4/7.** Studio wykrywa powierzchnie, które po przesunięciu modelu mogą wymagać dodatkowego oświetlenia. Badanie objęło pliki i symulacje na klasycznym G3 oraz kopii z Adanosem. Nie uruchamiano gry, nie zmieniano instalacji ani projektów użytkownika. Eksport pozostaje bez zmian. Nie przygotowano wydania.

**W Studio.** Po przesunięciu modelu wybierz **Narzędzia → Oświetlenie → Porównaj przed i po → Światło na modelach CStat → Puste bloki mapy światła**. Przycisk **Pokaż nowe światło na mapie** wskazuje najsilniej oświetlony punkt spośród nowych wskazań. Jeśli oryginalna mapa światła pozostanie w grze, powierzchnia może być za ciemna. W CLI wynik jest w `query lighting` pod `objects[].emptyTiles`. W polu `peak` podano grupę, blok i indeks trójkąta w grupie, liczone od zera, oraz pozycję po przesunięciu w centymetrach.

**Metoda.** Najniższe maksimum RGB w bloku z danymi wynosiło 11 w GOG i w każdym z sześciu archiwów modów. To próg empiryczny. Studio bada do 4096 dodatkowych punktów na obiekt. Zaczyna od środka największego trójkąta UV w każdym pustym bloku, potem bada kolejne trójkąty oraz punkty między środkiem a narożnikami. Blok jest kandydatem, jeśli co najmniej jeden kanał osiąga próg po zmianie i żaden z badanych punktów nie osiągał go wcześniej. Licznik `baseline` pokazuje bloki wyłączone z powodu rozbieżności już przed edycją. Dane docelowego XLMP służą wyłącznie do sprawdzenia prognozy.

**Porównanie w trzech regionach.** Na obu instalacjach wyniki były takie same. Pierwsze dwa wiersze dotyczą Ardei. Sprawdzono pary istniejących ustawień tego samego modelu. Każdy wiersz ocenia wyłącznie bloki objęte jego próbą. Punktów na trójkątach nie utożsamiamy z pikselami XLMP.

| Metoda | Pary z próbkami | Zbadane puste bloki | Z danymi w pliku docelowym | Trafienia | Fałszywe alarmy | Pominięte |
|---|---:|---:|---:|---:|---:|---:|
| Środki pikseli we wnętrzach trójkątów | 17 | 245 | 78 | 47 | 1 | 31 |
| Punkty na powierzchni trójkątów, wersja w Studio | 18 | 783 | 286 | 228 | 4 | 58 |
| Varant, ten sam algorytm, sektor `x-95000y0z-145000` | 100 | 3701 | 830 | 656 | 43 | 174 |
| Nordmar, ten sam algorytm, sektor `x25000y0z165000` | 3 | 652 | 94 | 60 | 2 | 34 |

Wynik 228 z 232 wskazań w Ardei dotyczy obecności danych, nie potwierdza koloru ani kształtu cienia. Na tych samych parach dobierano miejsca próbkowania. Na dwóch dodatkowych sektorach, bez zmiany parametrów, potwierdzono 716 z 761 wskazań (94,1%). Wykryto 716 z 924 bloków z danymi (77,5%). Próba w Nordmarze obejmuje tylko trzy pary. Powtarzające się modele i pliki wspólne dla obu instalacji ograniczają możliwość uogólnienia tych wyników.

Na magazynie w Ardei po zmianie położenia sprawdzono 1195 z 1195 pustych bloków zamiast 199. Wskazano 66 kandydatów i wyłączono 2 bloki z rozbieżnością przed zmianą. Najjaśniejszy nowy punkt to grupa 2, blok 341, trójkąt 1558, pozycja (90433,3 / 4839,7 / −13954,7) cm. Symulowane RGB zmieniło się z (0, 0, 0) na (136, 108, 73). W tym położeniu nie ma pliku odniesienia.

**Testy.** `python -B test_lighting.py --tiles`, `python -B test_lighting.py --preview building` i `python -B test_cli.py` przeszły dla obu katalogów gry. `node test_viewport.js` sprawdził oba języki i otwieranie mapy.

**Kontrola eksportu i tras NPC po zmianie czytnika XLMP.** Na obu instalacjach `python -B test_native_navigation.py --integration` sprawdził w pamięci eksport z edycją terenu i bez niej. Po ponownym odczycie plików trasa przez dwie nowe ścieżki miała po 6,742 m w obie strony. Przy masce przeszkody droga wydłużyła się z 14,144 do 21,006 m. Wśród 414 badanych połączeń symulacja znalazła 29 obejść na każdej instalacji. Dla 98 połączeń na GOG i 99 na kopii Adanosa nie znalazła obejścia. Przy testowym pniu o średnicy 50 cm Studio prawidłowo ostrzegło o punkcie A poza siatką Recast. Testy `test_npc_trace.py` i `test_adanos_nav.py` przeszły na danych syntetycznych. Nadal potrzebne są zapisy ruchu rzeczywistego NPC w obu silnikach oraz próba moda w klasycznym G3.

**Format.** Po pikselach BGRA każdego zapisanego bloku występuje długość tabeli w bajtach oraz po dwa pola 16-bitowe na wiersz. Wyznaczają początek i koniec przedziału zajętych pikseli, z wyłączeniem prawego końca. Pusty wiersz ma parę (szerokość, 0). Wśród 1 951 012 wierszy w plikach GOG było 138 pustych i 91 809 z przerwami wewnątrz przedziału. Konieczne jest zachowanie maski alfa. W danych GOG i sześciu paczkach każda alfa wynosiła 0 albo 255, a przy zerowej alfie również RGB było zerowe.

**Próba zapisu w pamięci.** `lighting_tiles.repack` odtwarza dane bloków i przedziały wierszy oraz aktualizuje obie długości w nagłówku Genome. Ponowny zapis wszystkich bloków z oryginalnymi pikselami dał identyczne bajty w całych plikach. W GOG sprawdzono 2811 plików z blokami (517 012 bloków, 313 128 pustych). W sześciu archiwach modów sprawdzono 1119 takich plików (238 121 bloków, 125 063 puste). Dane obejmują N_Main, Knight Chronicle, Immersive World, oba warianty RB_Mod oraz Alternative World. Warianty liczono oddzielnie.

W 16 parach ustawień modeli w Ardei na każdej instalacji sprawdzono też zmianę długości pliku. Test przeniósł gotowe dane z drugiego ustawienia, dodając zawartość 270 bloków i usuwając zawartość 286. Po odczycie i odwróceniu tych zmian wszystkie pliki były identyczne z pierwotnymi. W 286 blokach z danymi po obu stronach maski alfa były zgodne. Ten test potwierdza sposób zapisu, ocena prognozy światła odbywa się osobno.

**Ograniczenia odbudowy.** W GOG maska była identyczna dla 84 871 powtórzeń tego samego modelu, grupy, indeksu bloku, wymiarów i odstępu próbek. Dla 166 781 z 313 128 pustych bloków istniał w tym archiwum odpowiednik z danymi. Przed wykorzystaniem takiej maski trzeba potwierdzić zgodność geometrii i układu UV między warstwami modów. Na magazynie w Ardei 76 z 318 bloków z danymi nie zawierało ani jednego środka piksela ściśle wewnątrz trójkąta. Samo rozszerzenie wnętrz o osiem sąsiednich pikseli dało 10 552 różnice względem maski. Pozostaje odtworzyć obramowania i kolory na krawędziach oraz sprawdzić wynik w obu silnikach.

### Przypisanie próbek XLMP do powierzchni modeli — 28 grudnia 2026 r.

**Stan 4/7.** Udało się powiązać bloki XLMP z trójkątami XCMSH oraz w pamięci zmienić, odczytać i przywrócić wybrane RGB. Nie ustalono jeszcze poprawnej odbudowy całej mapy po edycji. Prace objęły pliki i symulacje. Nie uruchamiano silników, nie zmieniano instalacji, zapisów ani projektów użytkownika. Nie włączono eksportu symulowanych cieni i nie utworzono paczki wydania.

**Co widać w Studio.** W **Narzędzia → Oświetlenie → Porównaj przed i po → Światło na modelach CStat** rozwiń model i **Próbki z mapy światła**. CLI zwraca `objects[].texels` w `query lighting`. Przycisk **Pokaż próbkę na mapie** wskazuje największą prognozowaną zmianę w badanej próbie na modelu po przesunięciu. Numeracja grup, bloków i pikseli zaczyna się od zera. Błąd dopasowania bloku pozostawia dostępne wyniki wierzchołków, jeśli ich strumienie są zgodne.

**Odczyt i zakres próby.** Za strumieniami grupy XCMSH znajdują się dwie listy indeksów oraz tabela obszarów mapy. Kolejne wpisy podają wierzchołki, trójkąty i 21 liczb zmiennoprzecinkowych, w tym wymiary. W XLMP wartość float pod offsetem 71 odpowiada odwrotności odstępu w układzie modelu. Wymiary po uwzględnieniu obramowania pasowały do 517 012 bloków w 2811 plikach GOG. Rozpoznano odstępy 15, 25, 30, 50 i 100 jednostek. Na magazynie sprawdzono kilka sposobów wyznaczenia środka piksela. Najlepszy z badanych wyników dało odjęcie 1 od X i Y piksela i pomnożenie przez odstęp. Położenie i normalna wynikają z interpolacji w trójkącie strumienia 73.

Na potrzeby podglądu Studio wybiera powtarzalną próbę do 4096 pikseli z bloków zawierających dane. Pomija zerową alfę i miejsca, których nie można jednoznacznie przypisać do wnętrza jednego trójkąta. **Próbny zapis w pamięci** zastępuje tylko trzy bajty koloru zakwalifikowanych próbek, odczytuje je ponownie, przywraca poprzednie RGB i porównuje cały bufor z oryginałem. Ta liczba obejmuje także różnice zaokrąglenia względem pliku. Licznik prognozowanych zmian porównuje symulację sprzed zmiany i po niej z tolerancją 1 na kanał.

**Magazyn w Ardei.** Na obu instalacjach podgląd rozpoznał 318 bloków z danymi wśród 1513. Z 72 978 pikseli sprawdził 4096, przypisał 793 do trójkątów i odtworzył 228 z 291 jasnych próbek z tolerancją 1 na kanał. Po przesunięciu magazynu prognoza zmieniła się w 330 z 793 punktów. Największa zmiana w próbie dotyczyła grupy 2, bloku 304 i piksela (41, 31). Współrzędne po przesunięciu wyniosły (90972,0 / 4845,1 / −14301,3) cm. Zapisane RGB (143, 114, 76) zgadzało się z symulacją sprzed przesunięcia. Prognoza po przesunięciu wyniosła (0, 0, 0).

**Porównanie z plikami przed zmianą.** Poniżej użyto stałego wariantu sumowania 10 bitów. Wspólny zbiór do oceny obejmuje punkty jasne w pliku lub przynajmniej jednej z dwóch symulacji. Różni się od zbioru w podglądzie, który nie uwzględnia dodatkowej symulacji bez przeszkód. Wiersz magazynu obejmuje pełne badanie wnętrz trójkątów obiektu, na którym dobierano położenie próbek. Pozostałe obiekty sprawdzono odrębnie.

| Źródło i liczba wystąpień z próbkami | Przypisane | Ocenione | Zgodne bez cienia | Zgodne z cieniem |
|---|---:|---:|---:|---:|
| Magazyn, każda instalacja | 13 902 | 9121 | 2721 | 8192 |
| Pozostałe 25 obiektów Ardei, każda instalacja | 9346 | 6779 | 2043 | 5761 |
| Knight Chronicle, jeden obiekt na każdej instalacji | 563 | 225 | 150 | 199 |
| Immersive World, 13 wystąpień na GOG | 8038 | 5890 | 1160 | 4338 |
| Immersive World, 14 wystąpień na kopii Adanosa | 8857 | 6372 | 1301 | 4357 |

Próby paczek wykonano dodatkowo na warstwach z zależnościami, w pamięci. W Knight Chronicle pominięto `g3_object_shelf_weapons_03.xcmsh` bez zgodnej grupy współrzędnych oraz `arp_mesh_hidden_dungeon.xcmsh` z inną liczbą wierzchołków. Dla Immersive World nadal obowiązuje uwaga o podwójnym GUID w Gocie poniżej. Nie sumować wyników obu instalacji.

**Próba zmiany położenia.** W tej samej scenie Ardei dobrano kolejne wystąpienia identycznej siatki z innymi transformacjami. Przeliczono te same punkty w obu położeniach przy zachowaniu istniejących przeszkód świata. Docelowe kolory nie uczestniczyły w obliczeniu. To sprawdzenie na istniejących obiektach, bez symulowania usunięcia pierwotnego egzemplarza. Spośród 16 par kierunkowych 13 miało wspólne próbki. W pamięci sprawdzono zapis 10 570 zmienionych kolorów z 15 388 próbek źródłowych. W obu plikach dostępnych było 10 438 próbek, z czego 8271 oceniono po pominięciu czarnych wyników.

| Sposób wyznaczenia RGB dla innego położenia | Rozbieżności powyżej 1 na kanał, każda instalacja |
|---|---:|
| Zachowanie starego koloru | 7834 |
| Zmiana tylko przy zgodnej prognozie źródłowej i zmianie powyżej 1 | 1950 |
| Przeliczenie wszystkich badanych kolorów | 1140 |

Pełne przeliczenie w badanym zbiorze poprawiło 6918 i pogorszyło 224 próbki. Wyniki są częściowo zależne, bo obejmują również odwrotne pary tych samych modeli. Następna kontrola powinna objąć puste bloki, krawędzie, alfę i dane wierszy oraz pomiar po zmianie geometrii. Obecne próby nie potwierdzają wyglądu całego modelu w grze.

**Powtórzenie.** Dla `GOTHIC3_DIR` ustawionego kolejno na `V:\TestyG\Gothic 3` i `V:\RisenDev\Gothic 3` przeszły `python -B test_lighting.py --tiles`, `python -B test_lighting.py --preview building`, `python -B test_landscape.py` i `python -B test_cli.py`. Test `--tiles` obejmuje magazyn, pozostałe obiekty Ardei i pary wystąpień. Przeszedł też `node test_viewport.js` z raportem i wskazywaniem próbki po polsku i angielsku.

### Oświetlenie przeniesionych obiektów CStat — 28 grudnia 2026 r.

**Stan 4/7.** Można odczytać dodatkowe bloki map światła budynków, przeliczyć kierunki i oszacować RGB wierzchołków po zmianie położenia. Pozostaje ustalić przypisanie trójkątów do bloków i sprawdzić wynik na ich próbkach oraz w obu silnikach. W tej serii testowano wyłącznie pliki i symulacje w pamięci. Nie uruchamiano gry, nie modyfikowano projektów ani instalacji. Eksport pozostał bez zmian i nie przygotowano wydania.

**Obsługa w Studio.** Po zapisaniu ruchu, obrotu, skali lub kopii modelu wybierz **Narzędzia → Oświetlenie → Porównaj przed i po → Światło na modelach CStat**. CLI zwraca `objects[]` w `query lighting`. Studio rozpoznaje model po pliku siatki i GUID wzorca. Dla XLMSH korzysta z pierwszej dostępnej siatki XCMSH. Sprawdza liczby pozycji, normalnych i próbek w kolejnych grupach. Przelicza punkty i normalne do współrzędnych świata, porównuje pierwotną symulację z zapisanym XLMP i pokazuje na mapie największą prognozowaną zmianę RGB wierzchołka. Dla kopii porównanie dotyczy wzorca. Nowy GUID nie otrzymuje pliku XLMP. Nie porównujemy automatycznie wszystkich budynków w sąsiedztwie ani roślinności SpeedTree.

**Odczyt.** Za każdą grupą kolorów i kierunków statycznego XLMP jest 16-bitowa liczba dodatkowych bloków. W badanych plikach każdy blok ma 30 bajtów nagłówka, znacznik `0x11223344`, wersję 1 i kolejny indeks od zera. Dane są puste lub mają 4 bajty na piksel i dodatkową tablicę po 4 bajty na wiersz. Odczyt sprawdza długości oraz zakończenie zasobu. Domyślny czytnik terenu nadal odrzuca grupy z tymi blokami. W każdej instalacji sprawdzono 10 451 XLMP obiektów z `Lightmaps.pak` (517 012 bloków, 18 757 778 próbek wierzchołków). Dodatkowo odczytano 2268 plików z sześciu paczek w `V:\RisenDev\Gothic 3\Mods`, w tym oba warianty RB, które częściowo powtarzają dane.

**Jak interpretować RGB.** W 2811 mapach z blokami podstawowego GOG 4 864 270 punktów miało nieujemne współrzędne w strumieniu 73 modelu i zawsze zerowe RGB wierzchołka. Przy wartościach (−1, −1) niezerowe RGB miało 2 837 690 z 6 529 189 punktów. W Main wystąpiło 63 926 niezerowych RGB także przy nieujemnych współrzędnych. Studio oddziela punkty z mapą od oceny RGB i podaje ich liczbę, liczbę zapisanych niezerowych kolorów oraz liczbę zmian w symulacji. Ten podział opiera się na obserwacji danych. Nie ustalono reguły łączenia kolorów i mapy w silniku.

**Magazyn w Ardei.** Na czystym GOG CP 1.75 i kopii z modami dla Adanosa wykonano `python -B test_lighting.py --preview building`. Magazyn przesunięto w pamięci o +500 cm w X i −320 cm w Z. Model ma 16 178 wierzchołków, 1513 bloków i 9778 punktów z mapą. Kierunek światła zgadzał się w 4890/4890 próbek. Pierwsze porównanie bez rozdzielenia sposobów zapisu dało 1156/2624 zgodnych RGB. Po wydzieleniu punktów z mapą wynik wyniósł 1085/1241. Zmienił się zbiór porównywanych punktów. W symulacji zmieniło się 1589 z 6400 pozostałych kolorów oraz 1765 punktów z mapą. Wśród 1192 porównywalnych punktów zmiany 1045 było zgodnych przed edycją. Osobna próba kopii obróconej o 45° ze skalą 0,85 wykazała 1356 i 1672 zmian. Test rozpoznał też inny model bez XLMP. Oryginalna warstwa CStat pozostała zgodna bajtowo z archiwum.

**Dodatkowe pomiary na modach.** `python -B test_lighting.py --objects --mod-lightmaps "V:\RisenDev\Gothic 3\Mods\R_Immersive World"` oraz analogicznie dla `R_(ARP)_Knight Chronicle`. Na każdej instalacji wczytano zależności w pamięci. Test porównuje dwa wcześniej opracowane modele bez dostrajania ich do tych paczek. Ocenia tylko próbki bez dodatkowej mapy, dla których zapis lub co najmniej jedna prognoza zawiera niezerowe RGB. Tolerancja to 1 na kanał. Kolumny z liczbą zgodnych RGB dotyczą odtworzenia istniejących danych, a nie trafności po przeniesieniu.

| Profil | Wystąpienia modeli | Ocenione punkty | Zgodny kierunek | RGB 10 bit | RGB 8 bit |
|---|---:|---:|---:|---:|---:|
| Knight Chronicle, każda instalacja | 31 | 8267 | 7262 | 6047 | 6061 |
| Immersive World, GOG | 252 | 147 409 | 123 081 | 107 405 | 109 874 |
| Immersive World, kopia Adanosa | 253 | 147 265 | 122 947 | 106 924 | 109 430 |

W Knight Chronicle pominięto m.in. niezgodną liczbę wierzchołków `arp_mesh_hidden_dungeon.xcmsh` i jeden model bez zgodnego strumienia 73. W obu profilach Immersive World rozpoznano 255 unikalnych GUID, trzy wskazywały inny model. Na kopii Adanosa GUID `30ea37bb-bd62-4be3-bebe-0c70fb65fb1a` występuje w dwóch warstwach Gothy, podstawowej i `_CStat_Gotha_Orc.node`. Drugiej warstwy nie udało się rozstrzygnąć na podstawie sektorów. Oba wystąpienia wchodzą do tabeli. Pozostaje też nierozwiązane odwołanie `silden_citizen.secdat`. Wyniki obu kopii nie są niezależnymi próbami.

**Kontrole regresji.** Testy panelu PL/EN z przypięciem punktu na mapie, CLI, błędnych rozmiarów bloków, obrotu i skali, `test_landscape.py` oraz kontroli terenu Main z LTM przeszły. Na pięciu komórkach Main z LTM pozostało 19 i 24 rozbieżności próby częściowej, tak jak wcześniej. Wyniki nie uzasadniają automatycznego nadpisywania oświetlenia.

### Kontrola trasy XNAV na zapisanej siatce Adanosa — 28 grudnia 2026 r.

**Stan 4/7.** W panelu **Narzędzia → Zapisy gry → Ślad NPC z rejestratora QA** przycisk **Sprawdź trasę w pamięci Adanosa** porównuje projekt z siatką rozpoznaną na podstawie ostatniego dziennika. Nagranie TSV nie jest potrzebne. CLI obsługuje również wcześniejsze sesje przez `-p PROJEKT navigation cache --chain 2 --log viewer-4.log`. Podgląd eksportu pokazuje osobno numer trasy i numery połączeń.

Studio sprawdza kolejność punktów w obie strony. Przy przesunięciu końca o ponad 65 cm lub długości powyżej 1 km pomija ocenę. Ostrzeżenie o krótszej drodze wymaga pominięcia co najmniej jednego punktu i różnicy większej niż suma przesunięć końców. Studio porównuje długości tylko wtedy, gdy symulacja XNAV z przeszkodami wybrała zaplanowane ścieżki bez przesuniętych i zablokowanych końców. Te warunki ograniczają ryzyko mylnej interpretacji. Nie rozstrzygają, którą drogę wybierze NPC.

**Próba na istniejącej kopii QA.** W `BeliarQA\Gothic 3` jest już wcześniejsza modyfikacja gruntu `BeliarArdeaGround` o mocy 90 cm wokół (87671, 5110, −10002). Dla starego punktu A pierwszej trasy Recast zwrócił poziom wyższy o 90,97 cm, dla B o 99,16 cm. Eksport słusznie odrzucił stare współrzędne. Studio sprawdza teraz limit 90 cm również przy powrocie. Błąd podaje kierunek, punkt, odległość, ΔY i XYZ na siatce. W próbie na podniesionym terenie użyto w pamięci wysokości 5235, 5209 i 5163 cm przy zachowaniu X i Z pierwszej trasy.

| Siatka z sesji Adanosa 1.3.1 | Pierwsza trasa po korekcie Y | Druga trasa |
|---|---|---|
| `base-after-raised/viewer.log` | 6,733 m. Porównanie pominięte, początek 92,10 cm niżej | 9,441 m. Krótsza droga, 0/3 w kolejności |
| `raised-same-cache/capture/viewer.log` | 6,752 m. Wszystkie 3/3 punkty już na zapisanej siatce | 9,441 m. Krótsza droga, 0/3 w kolejności |

Wyniki były takie same w obu kierunkach. Pierwsza próba ujawnia różnicę poziomów, druga wykrywa alternatywę wobec 10,438 m w XNAV. Żadna sama w sobie nie wystarcza do potwierdzenia użycia nowych ścieżek przez postać. Przed kolejnym uruchomieniem Adanosa wybrać przejście, dla którego zmiana geometrii faktycznie otwiera drogę na siatce, i porównać nagrania tej samej postaci. W CP sprawdzić także identyfikatory ścieżek i strefy.

**Dwa cele kontrolne dla Adanosa.** Porównanie trójkątów Detour w okolicy podniesionego terenu wskazało dwa miejsca, do których siatka bazowa nie dochodzi dokładnie. Dla każdej pary współrzędnych XYZ w cm można powtórzyć próbę przez `navigation cache --start X Y Z --end X Y Z --log ...` na obu dziennikach QA. Kierunki tam i z powrotem dały te same odległości.

| Początek | Cel | Siatka bazowa, odległość od celu | Po podniesieniu, odległość od celu |
|---|---|---:|---:|
| (87850, 5091, −11275) | (87654, 5194, −10393) | 83,83 cm | 0,05 cm |
| (88900, 5173, −10375) | (88128, 5220, −9899) | 99,14 cm | 0,22 cm |

Początki przesunęły się o mniej niż 1 cm. Na każdej trasie analizator śladu zaliczył 0/16 syntetycznych przejść na bazowej siatce i 16/16 na podniesionej przy tolerancji 70 cm, 4 m/s, 10 Hz i ośmiu przesunięciach początku próbkowania w obu kierunkach. Do próby dojścia po zmianie podłoża w pierwszej kolejności użyć drugiej pary, z większym odstępem od progu. Detour zwrócił drogę na obu siatkach. Zmieniło się miejsce zakończenia trasy. Próba dotyczy dojścia do celu i nie potwierdza użycia identyfikatorów XNAV ani decyzji NPC.

**Zakres.** Na plikach czystego GOG CP 1.75 i instalacji z modami dla Adanosa obie trasy XNAV po 6,742 m i 10,438 m przeszły kontrolę kierunków, końców oraz identyfikatorów planowanych ścieżek. W obu instalacjach przeszedł też `test_native_navigation.py --integration`. Testy panelu PL i EN, CLI, odpowiedzi API, obsługi brakującej trasy powrotnej, zmiany piętra oraz pominięcia zbyt długiej trasy przeszły. Sprawdzono zapisane pliki i symulacje. Nie uruchamiano gier, nie zmieniano instalacji ani projektów, nie tworzono paczki wydania.

### Porównanie trasy NPC przed zmianą i po niej — 28 grudnia 2026 r.

**Stan 4/7.** W tej serii sprawdzono pliki, zapisane wcześniej siatki i sztuczne przebiegi. Nie uruchamiano gier, nie instalowano rejestratorów, nie zmieniano projektów użytkownika ani instalacji. Nie przygotowano wydania.

**Wybór miejsca próby.** Podgląd eksportu i `routeChecks[].sourceControl` porównują trasę źródłową XNAV z nowymi ścieżkami i strefami w obu kierunkach. Studio uwzględnia kołowe przeszkody, pobiera próbki co najwyżej co 10 cm i sprawdza kolejność przejść. Przy zablokowanych lub przesuniętych końcach albo trasie ponad 1 km pomija ocenę. Jeśli stara droga przechodzi przez wszystkie punkty, sam ślad pozycji nie rozstrzyga, czy NPC użył nowych połączeń.

| Próba pod Ardeą | XNAV przed zmianą | XNAV po zmianie | Długości nowych ścieżek między wejściami |
|---|---:|---:|---:|
| Pierwsza, A = (87969, 5144, −10158) | 6,869 m | 6,742 m | po ok. 27 cm |
| Druga, A = (83250, 4080, −5943) | 23,302 m | 10,438 m | 366,3 i 254,7 cm |

Druga próba prowadzi przez B = (82755, 4188, −5650) do C = (82731, 4099, −5173). W obu kierunkach stara trasa dopasowała 0 z 3 punktów w wymaganej kolejności. Nowe połączenia mieszczą się na siatce Recast. Po ponownym odczycie działają w symulacji z odstępem 0 i 35 cm. Przy prędkości 4 m/s i zapisie co 100 ms wszystkie 32 sztuczne przejścia na każdą instalację zaliczyły trzy punkty w kolejności (8 przesunięć początku próbkowania × 2 kierunki × 2 odstępy).

**Ograniczenie w Adanosie.** W dwóch wcześniejszych siatkach Detour z Adanosa 1.3.1 (`base-after-raised` i `raised-same-cache`) druga trasa ma już 9,441 m w obu kierunkach. Końce po dopasowaniu przesunęły się o ok. 9 i 22 cm. Ta trasa nie zalicza nowych punktów w kolejności. NPC może wybrać krótszą drogę. Brak przejścia przez nową strefę w takiej próbie nie dowodzi blokady.

**Testy plików.** `test_compatibility.py --ardea classic --world` na czystym GOG CP 1.75.20108.14 oraz `--ardea adanos --world` na danych z modami przeszły z dwiema trasami, 104 podniesionymi wierzchołkami i bez brakujących modeli. Archiwa sprawdzono w pamięci. Dla klasyka powstały `Projects_compiled.mod` (40 127 874 B) i `Projects_compiled.nod` (4 434 409 B), dla Adanosa `Projects_compiled.m06` (18 193 909 B). Symulacja zadania Hamlara w PL i EN zużyła jabłko i przyznała 100 PD jednokrotnie. `test_native_navigation.py --integration` przeszedł na obu instalacjach, w tym obejście pnia, objazd maski i wykrycie punktu A poza Recast przy 50 cm.

**Rejestratory i porównanie.** Kompilacja i testy sztucznych próbek przeszły dla CP Win32 i SDK Adanos-Core x64. W krótkiej próbie 26 cm przy 4 m/s próbki co 100 ms ominęły przejście, a co 20 ms je zarejestrowały. Opcjonalne `$env:BELIAR_NPC_FAST='1'` zmniejsza minimalny odstęp ze 100 do 20 ms. Częstotliwość zależy też od liczby klatek i dostępności pozycji.

Panel **Narzędzia → Zapisy gry → Ślad NPC z rejestratora QA** i CLI `npc-trace po.tsv --before przed.tsv --chain 1` porównują dwa nagrania osobno dla obu kierunków. Numer trasy pochodzi z podglądu eksportu. Raport rozdziela pozycje, identyfikatory nawigacji CP i obejścia przeszkody. Odrzuca identyczne pliki, różne silniki oraz różne ID postaci w CP. W Adanosie numery `--before-actor` i `--actor` są ważne tylko w danej sesji. Trzeba niezależnie potwierdzić, że obserwowano tę samą postać. Instrukcje są w README PL i EN.

### Sumowanie światła i przyczyny rozbieżności RGB — 28 grudnia 2026 r.

**Stan 4/7.** Można odtworzyć światło bez cieni z dużą dokładnością na zbadanych oryginalnych próbkach. Po zmianie geometrii nadal brakuje wiarygodnej metody wyznaczenia widoczności lamp oraz niezależnego pomiaru w grze. Podgląd i próbny zapis pozostają w pamięci. Nie zmieniano eksportu, instalacji, zapisów ani projektów użytkownika. Nie uruchamiano silników i nie przygotowano wydania.

**Zmiana w Studio.** Sumowanie RGB po każdej lampie w kolejności odczytu daje inne wyniki niż jednorazowe zaokrąglenie na końcu. Wariant 10-bitowy rozwija poprzednią wartość kanału do 10 bitów, dodaje zaokrągloną jasność i wraca do 8 bitów. Wariant 8-bitowy dodaje zaokrągloną jasność bezpośrednio do bajtu. Dla wcześniejszego wkładu lampy E w skali 128 używa `floor(E × 255/256 + 0,46875)`. Są to modele empiryczne. Nie ustalono formatu bufora ani sprzętu używanego przez autorów. Wariant 8-bitowy dopasowano na danych modów wymienionych poniżej. Ich wyniki nie stanowią niezależnej walidacji parametrów.

**Wybór i diagnostyka.** Studio porównuje dokładne trafienia obu wariantów przed edycją, tylko tam, gdzie dają różne wyniki. Zachowuje jeden sposób sumowania dla całej komórki. Remis lub brak porównywalnego źródła oznacza wariant 10-bitowy. Następnie sprawdza drugi filtr cienia jak opisano niżej. W **Narzędzia → Oświetlenie** lub CLI `query lighting` sprawdź `cells[].shadowFilter`, `rgbErrors` i `blendDifference`. Raport PL/EN rozdziela rozbieżność kierunku, brak lamp rzucających cień, kolory osiągalne i nieosiągalne w modelu czterech promieni oraz punkty pominięte przy ponad pięciu lampach rzucających cień. Wskazuje na mapie największy błąd każdej grupy. Porównanie po edycji używa tych samych promieni dla obu wariantów. Zgodność nie potwierdza położenia cienia.

**Oryginalne pliki.** Przy `GOTHIC3_DIR` wskazującym kolejno `V:\TestyG\Gothic 3` i `V:\RisenDev\Gothic 3` wykonano `python -B test_lighting.py --blend`. Wybrano nieczarne próbki z aktywnym światłem i zgodnym kierunkiem. Dane obu kopii częściowo się pokrywają. Nie sumować wyników.

| Próbki bez cienia, na każdej kopii | Liczba | Dokładne RGB wcześniej | Dokładne RGB po zmianie | Zgodność ±1 po zmianie |
|---|---:|---:|---:|---:|
| Jedna lampa | 8361 | 5736 | 8346 | 8361 |
| Kilka lamp | 299 | 124 | 293 | 299 |

Przy lampach z cieniem test szukał **dowolnego** dopasowania wśród poziomów 0, ¼, ½, ¾ i 1 dla każdej lampy, ze wspólnym poziomem dla RGB. Dla jednej lampy z cieniem dokładnie osiągalne było 43 992 z 44 051 kolorów na GOG i 43 986 z 44 045 na kopii Adanosa. Przy wielu lampach z przynajmniej jedną rzucającą cień osiągalne było po 28 912 z 29 038. Wszystkie badane mieściły się w tolerancji ±1. W każdej kopii pominięto 3350 punktów z ponad pięcioma lampami rzucającymi cień. Ten test korzysta ze znanego wyniku i nie przewiduje kształtu cienia.

**Pliki autorów jako źródło.** W osobnej kontroli z wczytanym już XLMP moda `baseline_estimate` wybrało 8 bitów w 4 z 5 komórek Main z LTM, 13 z 16 Alternative World i 34 z 43 RB bez LTM na obu kopiach. W pozostałych był remis. Przyjęto konfiguracje jak dla `--mod-lightmaps`, lecz źródłem był komplet warstw z modem. W plikach Ardei i Gothy sprzed dodania tych modów w badanych komórkach wygrywał wariant 10-bitowy.

**Prognoza sprzed dodania moda.** Wykonano `--mod-lightmaps` dla folderów `N_Main`, `ZZ_Alternative World`, `R_RB_Mod_Without_LTM` w `V:\RisenDev\Gothic 3\Mods`, a dla Main również z `--with-mod O_LivelyTownsMod`. Test ponownie odczytuje częściowy XLMP z pamięci. Docelowe kolory odczytuje dopiero po obliczeniu prognoz. Tabela pokazuje liczbę rozbieżności powyżej 1 na dowolnym kanale. Mniej oznacza lepiej. Ostatnia kolumna to osobny eksperyment ze zmianą tylko końcowych obliczeń na 8 bitów. Obejmuje również różnice samego zaokrąglenia.

| Profil | Stary XLMP | Poprzednia próba częściowa | Nowa próba częściowa według źródła | Próba częściowa po zmianie na 8 bitów |
|---|---:|---:|---:|---:|
| Main, obie kopie | 72 | 75 | 75 | 70 |
| Main z LTM, GOG | 72 | 18 | 19 | 13 |
| Main z LTM, kopia Adanosa | 72 | 23 | 24 | 18 |
| Alternative World, obie kopie | 386 | 204 | 216 | 134 |
| RB bez LTM, obie kopie | 2061 | 447 | 514 | 319 |

W tej próbie wcześniejsze warstwy wskazywały 10 bitów. Wybór zgodny ze źródłem pogorszył prognozę przy zmianie sposobu zapisu przez autora moda. W Main bez LTM 59 z 75 rozbieżności obejmuje też niezgodny kierunek, 8 można wyjaśnić zmianą widoczności, 4 są nieosiągalne w wybranym modelu, a 4 pozostały przez zachowanie starszego koloru. Po dołączeniu LTM wszystkie 78 zmienionych kierunków jest zgodnych z docelowym XLMP. Pozostaje nierozwiązane odwołanie `silden_citizen.secdat` na kopii Adanosa. Przed ewentualnym eksportem trzeba sprawdzić osobno sceny, w których geometria uległa zmianie przy zachowaniu tego samego sposobu zapisu światła.

**Próby pędzla i magazynu.** W obu kopiach przeszły `python -B test_lighting.py --preview terrain`, `--preview building`, `--temple` oraz `python -B test_cli.py`. Po zmianie sumowania przed edycją w komórce 155 pozostało 157 błędów wobec wcześniejszych 155. W Gocie w komórkach 243 i 244 było odpowiednio 645 i 204 na GOG oraz 627 i 180 na kopii Adanosa. Każdy z tych błędów można wyjaśnić innym stopniem przesłonięcia lamp. Dla tej samej geometrii po edycji sposoby sumowania różniły się o więcej niż 1 w 4 z 15 zmienionych punktów Ardei oraz 3 z 351 i 5 ze 178 w Gocie. Po przesunięciu magazynu był to 1 z 15 punktów, w XYZ (90224,1 / 4826,3 / −13838,1) cm. RGB wyniosło (58, 46, 31) i (55, 45, 30). Kontrola świątyni dała 1817 trafień na 1824 i odtworzenie 782 plików XLMP bajt po bajcie w każdej kopii. Testy syntetyczne sprawdziły kolejność lamp, nasycenie, remis, wspólny poziom widoczności dla RGB oraz odrzucenie niezmienionych punktów przy wyborze największej różnicy. Przeszedł `node test_viewport.js` z raportem i wskazywaniem pozycji w PL/EN.

### Rejestrator klasycznego G3 i identyfikatory XNAV — 28 grudnia 2026 r.

**Stan 4/7.** Bez uruchamiania gry przygotowano opcjonalny skrypt QA w `qa/ClassicNpcTrace` dla CP 1.75.20108.14. Projekt CMake buduje bibliotekę Win32 w katalogu Studio. W tej serii nie zmieniano instalacji, zapisów ani projektów użytkownika. Nie tworzono paczki wydania. Nie potwierdzono jeszcze działania skryptu po załadowaniu przez grę.

**Pomiar.** Moduł wykorzystuje `eCEngineComponentBase::Process` z lokalnego gothic3sdk. Wymaga unikalnej nazwy NPC w `BELIAR_NPC_NAME` oraz nowego pliku TSV w `BELIAR_NPC_TRACE`. Śledzi jedną tożsamość obiektu, wyklucza gracza i odrzuca zmianę ID. Pobiera pozycję obiektu w świecie, `CurrentZoneEntityProxy`, właściciela `GetNavigationPath()` i `GetLastObstacleID()`. Wartości zapisuje w kolejności bajtów Core i Count. W CLI i panelu PL/EN `allCheckpoints` opisuje geometrię. Dodatkowe `allCpReferences` wymaga trafień w kolejności, gdzie położenie i ID zgadzają się w tej samej próbce. Przy zadanym kole `obstacle.initialId` przechowuje stan na początku przejścia, a `changes` podaje czas i miejsce późniejszych zmian. Poprzedni identyfikator może dotyczyć innej przeszkody. Raport nie przypisuje przyczyny ruchu AI.

**Testy plików.** MSVC 2022 Win32 i CTest 1/1. W końcowej bibliotece wyjście `_ScriptInit@0` jest zgodne z nazwą eksportu Script_Game. W trzech katalogach G3 (czysty GOG, BeliarQA i RisenDev) sprawdzono statycznie obecność 164 wymaganych symboli gry w bibliotekach SharedBase (118), Engine (37), Game (6) i Script (3). Nie obejmuje to uruchomienia ani potwierdzenia zachowania funkcji. CLI odczytało TSV z testu C++ i poprawnie wykryło przerwę między klatkami 1 i 3 bez zaliczenia przejścia. Przeszły `test_npc_trace.py` z API dla obu formatów i `node test_viewport.js` w PL/EN. Podstawienie obcego ID strefy w sztucznym nagraniu pozostawiło trafienia geometryczne, ale przerwało zgodność identyfikatorów w obu kierunkach.

**Ardea.** Powtórzono `test_compatibility.py --ardea classic --world` na `V:\TestyG\Gothic 3` i `--ardea adanos --world` na `V:\RisenDev\Gothic 3`. Oba testy eksportu i symulacji przeszły. Po odczycie XNAV trasa w obie strony mierzyła 6,742 m przy odstępach 0 i 35 cm. Dla klasyka do symulowanych próbek przypisano oczekiwane identyfikatory eksportu. Analizator odtworzył dwa przejścia po trzech punktach kontrolnych. Nie były to dane z uruchomionej gry.

**Pozostaje do potwierdzenia.** Pierwsza próba CP wymaga odizolowanych ustawień i zapisów. Kopia BeliarQA zawiera wcześniejszą warstwę terenu. Nie potwierdzono rozdzielenia profili przez samo skopiowanie gry. Porównać nagrania z kontrolą bez nowych połączeń, zweryfikować znaczenie ID na znanej ścieżce i ustalić pionowe przesunięcie pozycji obiektu względem stóp. W Adanosie obowiązuje osobny format pozycji. Do obu testów nadal potrzebna jest obserwacja rzeczywistego NPC. Nie rozstrzygnięto też przeliczenia cieni po zmianie geometrii.

### Pomiar przejść NPC i wybór miejsc kontrolnych — 28 grudnia 2026 r.

**Stan dowodów.** W zachowanych sesjach Adanosa `player-frames.tsv` opisuje gracza. `game-frames.tsv` podaje liczbę planowanych tras i przeszkód, a `sim-ticks.tsv` zawiera dane o czasie symulacji. Brakuje kolejnych pozycji stóp tego samego NPC. Nie potwierdzono przejścia ani automatycznego obejścia w grze. W tej serii nie uruchamiano silników, nie wdrażano plików do instalacji i nie zapisywano projektów użytkownika.

**Nowe narzędzia.** W `qa/AdanosNpcTrace` znajduje się opcjonalny rejestrator dla Adanosa 1.3.1 (1e5bb572) i SDK Adanos-Core 0.1.23. SHA-256 pliku adanos.exe w BeliarQA odpowiada profilowi SDK. Wtyczka wykorzystuje slot VobLocatora wyłącznie w osobnej kopii QA. Powstała w katalogu kompilacji Studio. Nie zainstalowano jej w grze. Rejestrator wymaga jawnego wskazania nowego TSV przez `BELIAR_NPC_TRACE`. Zapisuje dostępne pozycje żywych NPC z aktywną pozą w zasięgu odczytu Core. ID jest numerem w danej sesji. Należy nagrać jedną rozgrywkę bez przeładowywania świata. W klasycznym G3 nadal dostępne są obserwacje z zapisów CP.

Panel **Narzędzia → Zapisy gry → Ślad NPC z rejestratora QA** i CLI `npc-trace` analizują próbki w obu kierunkach. W trybie `--chain 1` Studio ponownie odczytuje geometrię eksportu XNAV i wymaga oddzielnych pozycji w kolejnych pasach ścieżek i strefach pośrednich. Tolerancja wysokości to 65 cm względem osi ścieżki lub średniej wysokości narożników strefy. Wynik `allCheckpoints` opisuje trafienia w kolejności. Nie dowodzi pozostania w granicach korytarza przez całą drogę. Obserwacja urywa się po utracie postaci, przerwie ponad 350 ms, skoku ponad metr lub ruchu szybszym niż 10 m/s. W panelu można wskazać punkty na mapie. Pole `obstacle.around` sprawdza obejście podanego koła przez łamaną łączącą pozycje stóp. Nie rozstrzyga przyczyny ruchu ani dostępności przejścia dla całej bryły NPC. Instrukcje PL i EN zawierają komendy i sposób interpretacji.

**Kontrola bez nowego XNAV.** Siatka ludzi z archiwalnej sesji `BeliarQA/base-after-raised/viewer.log` już przed wdrożeniem nowych połączeń pozwala wyznaczyć trasę przez obrysy obu planowanych ścieżek oraz nowej strefy w Ardei. Próba Detour z A (87969, 5144, −10158) do B (87375, 5093, −9844) dała 6,733 m w obu kierunkach. Do porównania z geometrią projektu użyto interpolowanych punktów w odstępach do 10 cm i sztucznych czasów. To oznacza, że nawet zgodność późniejszego nagrania z tymi trzema obrysami nie wystarczy do przypisania efektu nowemu XNAV.

**Przesunięcie do siatki.** W obu kierunkach na bazowej siatce A przesunięto o −1,10 cm w pionie, B o +6,52 cm. Na siatce z `raised-same-cache/capture/viewer.log` droga miała 6,752 m, ale przesunięcia wyniosły +101,83 i +86,20 cm. Przy starych współrzędnych próbki nie trafiły w obie kule kontrolne. W CLI `navigation cache` i `navigation compare` pola `forwardOffsetsCm` oraz `reverseOffsetsCm` podają osobno odległość i ΔY dla A i B. Podgląd w Studio zaleca ponowne sprawdzenie piętra powyżej 65 cm.

**Miejsce do próby obejścia.** W Ardei grupa worków `g3_object_sackgroup_03` ma GUID `d4ef9711-df1f-43d6-bd2c-accb6dadca49`. Na obu zestawach danych trasa XNAV z zapasem 35 cm między (90065, 5159, −11797) i (89645, 5159, −11377) miała 7,1 m w obu kierunkach bez korekty końców. Na dwóch archiwalnych siatkach QA Detour dał po 7,006 m i 23,31 cm odstępu od źródłowego koła. Prosta przecina koło. Korekty wysokości mają wartości bezwzględne 28,68 i 2,91 cm. Ten przypadek jest lepszy do próby niż osika `40264189-8b18-4c0b-a221-ad1eb72d5656`, przy której w czterech wypróbowanych ustawieniach wystąpiły duże korekty końców lub brak trasy.

**Weryfikacja.** Przeszła kompilacja x64 i test syntetyczny C++ rejestratora, w tym odmowa nadpisania pliku. CLI odczytał obie pozycje z testowego TSV. Przeszły `test_npc_trace.py`, `test_game_saves.py`, `test_adanos_nav.py`, `test_cli.py`, `test_deployment.py` i `node test_viewport.js`. Na GOG oraz danych kopii Adanosa testy `test_compatibility.py --ardea classic --world` i `--ardea adanos --world` odtworzyły syntetyczne przejście przez trzy punkty kontrolne w obu kierunkach. Ponownie odczytano teren, zadanie i dialogi. W grze pozostaje zweryfikować działanie rejestratora oraz porównać obserwacje tego samego NPC z aktywnym modem i bez niego. W CP należy odrębnie sprawdzić użycie nowych identyfikatorów i przebieg drogi.

### Cienie od lamp po edycji terenu — 28 grudnia 2026 r.

**Co zmieniono.** W podglądzie **Filtr cienia** i w CLI `query lighting` pole `cells[].shadowFilter` podaje liczbę pierwotnych rozbieżności RGB (`linearErrors`) oraz dopasowań odzyskanych drugim filtrem (`recovered`). Studio zaczyna od czterech promieni z przesunięciem liniowym. Tam, gdzie różnica względem źródłowego XLMP przekracza 1 na dowolnym kanale RGB, sprawdza jeszcze cztery promienie z uwzględnieniem obrotów. Stosuje drugi filtr po edycji wyłącznie w punktach, w których odtworzył kolor sprzed edycji. Nie przenosi tego wyboru po przebudowie siatki ani przy niezgodnych indeksach. Instrukcje PL i EN opisują odczyt wyniku.

**Podstawa pomiaru.** W `Materials.pak` plik `Effects/ImageProcessing/IP_CreateLightmaps.fx` opisuje interpolację kierunków, cztery próbki o równych wagach i przesunięcie głębokości o jeden teksel. Brakuje wartości macierzy. Przyjęto rozmiar 25 cm oraz obroty kolejno wokół X i Y o ±0,5/√2 radiana. Parametry oszacowano na 12 455 wierzchołkach z co piątej lampy w teście GOG. Symulacja mapy sześciennej przy rozdzielczościach 128, 256, 512 i 1024 nie poprawiła najlepszego wyniku. Na pozostałych 42 479 punktach sam filtr obrotowy przy dwustronnych przeszkodach dał 38 572 trafienia wobec 38 305 poprzednio. Poprawił 532 próbki i pogorszył 265.

**Odrzucone warianty.** Pomijanie tylnych ścian także na terenie utraciło cień po podniesieniu gruntu nad lampą w Gocie. W sąsiedniej komórce 244 zmiana RGB dotyczyła tylko 1 punktu zamiast 176. Dlatego tylko dla modeli statycznych Studio uwzględnia kolejność narożników trójkąta. Sam teren blokuje światło z obu stron. Dobór jednego filtra dla całej komórki pogorszył odtworzenie fragmentu przy świątyni w Varancie z 1816 do 1809 punktów na 1824. Wybrano dopasowanie osobne dla każdego wierzchołka. Poprawa w oryginalnym XLMP mierzy dopasowanie do znanych próbek. O jakości prognozy po edycji więcej mówi porównanie z plikami modów.

**Testy terenu.** Na obu instalacjach ustawiono `GOTHIC3_DIR` i wykonano `python -B test_lighting.py --preview terrain` oraz `--preview building`. W Ardei po dopasowaniu do oryginału liczba rozbieżności spadła ze 199 do 155. W Gocie w komórkach 243 i 244 było odpowiednio 791 → 655 i 260 → 214 na GOG oraz 777 → 637 i 243 → 190 na kopii Adanosa. W obu instalacjach pędzel zmienił prognozę RGB w 15, 348 i 176 punktach. Wśród nich zgodność przed edycją uzyskano w 13, 307 i 156 punktach. Przesunięcie magazynu zmieniło światło w 16 punktach, w 14 z nich odtworzono wcześniejszy kolor.

**Kontrola bez dopasowania drugiego filtra.** Test `--shadows` (z `--clean` na GOG) odtworzył filtrem liniowym 49 340 z 54 934 punktów na GOG i 48 176 z 53 729 na kopii Adanosa. Przed zmianą sposobu obsługi modeli było to 49 289 i 48 097. Kontrola obejmuje punkty w zasięgu pojedynczej lampy i wszystkie odczytane lampy świątyni.

**Próba świątyni.** Na obu instalacjach `--temple` odtworzył 1817 z 1824 kolorów w badanym fragmencie po wyborze filtra dla każdego wierzchołka. Filtr liniowy odtworzył 1816. Wynik dotyczy symulacji z pominięciem rozpoznanej warstwy świątyni. Ponowny zapis do pamięci i odczyt 782 oryginalnych XLMP objęły 1 931 561 wierzchołków na instalację.

**Prognoza wobec plików autorów modów.** Uruchomiono `python -B test_lighting.py --mod-lightmaps` ze ścieżkami do folderów `ZZ_Alternative World`, `R_RB_Mod_Without_LTM` i `N_Main` w `V:\RisenDev\Gothic 3\Mods`. Ostatnią próbę powtórzono z `--with-mod O_LivelyTownsMod`. Test dobierał filtr na źródłach sprzed zmiany i obliczał prognozę przed odczytem docelowych próbek. Liczymy wierzchołki z błędem powyżej 1 na dowolnym kanale RGB. Im mniej, tym lepiej. Strzałka porównuje poprzednią wersję Studia z obecną. Ostatnie dwie kolumny porównują obecną próbę częściową z pozostawieniem oryginalnego XLMP.

| Profil | Stary XLMP | Pełna próba | Częściowa próba | Poprawa | Pogorszenie |
|---|---:|---:|---:|---:|---:|
| Alternative World, obie kopie | 386 | 529 → 431 | 204 → 204 | 198 | 16 |
| RB bez LTM, obie kopie | 2061 | 1387 → 1237 | 460 → 447 | 1616 | 2 |
| Main, GOG | 72 | 152 → 142 | 74 → 75 | 0 | 3 |
| Main, kopia Adanosa | 72 | 221 → 209 | 74 → 75 | 0 | 3 |
| Main z LTM, GOG | 72 | 95 → 84 | 18 → 18 | 54 | 0 |
| Main z LTM, kopia Adanosa | 72 | 168 → 156 | 22 → 23 | 52 | 3 |

**Wniosek.** Pełne przeliczenie lepiej pasuje do tych plików niż poprzednia wersja algorytmu, ale w Alternative World i Main nadal przegrywa z pozostawieniem źródłowego XLMP. Próba częściowa w Main bez LTM i w Main z LTM na kopii Adanosa ma o jedną rozbieżność więcej względem poprzedniej wersji. W Main bez LTM wciąż brakuje zgodności we wszystkich 78 zmienionych kierunkach, z LTM zgadza się 78 z 78. W kopii Adanosa pozostaje niepełne odwołanie w `silden_citizen.secdat`. Kolejna próba powinna oddzielić zmiany cienia sprzeczne z plikiem autora od rozbieżności spowodowanych innym zestawem lamp. Nie znamy konfiguracji, w której autorzy przygotowali mapy.

**Zakres potwierdzenia.** Test syntetyczny sprawdził niezmienny wybór filtra po przeniesieniu przeszkody, brak XLMP i trzy różne wyniki dopasowania na tej samej geometrii. Przeszły też `python -B test_cli.py` i `node test_viewport.js` z raportem PL/EN. Nadal są to testy plików i symulacji. Podgląd nie zastępuje map światła w eksporcie. Ten etap nie zmienia obliczeń alfy, nie ustala rzeczywistych macierzy silnika i nie potwierdza wyglądu sceny po zmianie. Nie uruchamiano gry, nie instalowano modów ani nie zmieniano zapisanych projektów użytkownika.

### Klasyczny G3 i zachowanie obu balansów przy wdrożeniu — 28 grudnia 2026 r.

**Poprawka.** Według dodatku CP 1.75 dla modderów (§1.1.3–1.1.4) MOD ma pierwszeństwo przed CPT również przy alternatywnym balansie. Wcześniej dodanie jednej rozmowy do standardowego MOD mogło zastąpić całą tabelę dialogów z CPT. Na czystym GOG obie tabele mają 4591 tych samych identyfikatorów, ale różnią się 61 rekordami. Teraz przy bezpośrednim wdrożeniu standardowym Studio sprawdza oba zestawy źródeł i scala zmiany osobno dla odrębnych tabel BIN oraz plików .info i stringtable.ini. Do dodatkowej warstwy NOD/Nxx nie kopiuje świata. Plan w interfejsie PL/EN i CLI (`alternativeTables`) wymienia dodatkowe zasoby. Projekt przygotowany z alternatywnym balansem nadal trafia wyłącznie do NOD/Nxx. Zasady eksportu dla launchera i Adanosa pozostały bez zmian.

**Pliki czystego GOG.** W `V:\TestyG\Gothic 3` uruchomiono `python -B test_compatibility.py --clean --g3dit` z ustawionym `GOTHIC3_DIR`. Studio odtworzyło obie oryginalne tabele dialogów bajt po bajcie. Po dodaniu rozmowy g3dit odczytał po 4592 rekordy w standardowym MOD, towarzyszącym NOD i osobnej próbie tylko z balansem alternatywnym. Zachowano wszystkie wcześniejsze wpisy obu wariantów. Ponownie odczytano zadanie, przedmiot, NPC, tekst PL/EN i 22 241 wcześniejszych tłumaczeń. W dodatkowej próbie na projekcie `Przyklad_Ardea` zmieniono w pamięci SortID rozmowy FILLER433 z 3258 na 333. W plikach .info i BIN pozostał koszt 5000 w standardzie i 7500 przy alternatywnym balansie. Pozostałe właściwości oraz 4590 innych oryginalnych rekordów BIN nie zmieniły się. g3dit odczytał po 4593 dialogi wraz z dwiema rozmowami Hamlara.

**Ardea i modpack.** Próby `--ardea classic --world` na GOG, tego samego wdrożenia z `--load-ab` oraz `--ardea adanos --world` na danych `V:\RisenDev\Gothic 3` objęły 104 podniesione wierzchołki i trasę 6,742 m w obie strony przy odstępie 0 i 35 cm. Symulator PL/EN zablokował oddanie zadania bez jabłka, zużył jedną sztukę po dostarczeniu, przyznał 100 PD i zablokował powtórzenie. Klasyczny wariant na danych modpacka korzysta w obu trybach z Projects_compiled.m03. Zachowano 5678 rekordów i dodano dwa bez zbędnego Nxx. Nadal 1466 dialogów tekstowych nie ma odpowiedników w aktywnym BIN tego zestawu. Studio ostrzega o rozbieżności.

**Kontrola i ograniczenia.** W syntetycznej instalacji `test_deployment.py` sprawdził różne ceny i tłumaczenia po ponownym otwarciu, odrzucenie planu po zmianie źródła alternatywnego oraz przywrócenie pierwotnej zawartości Data. Przeszły też `test_cli.py`, `test_release.py` i `node test_viewport.js`. Sprawdzenie obu balansów dotyczy dialogów i tekstów. Nie gwarantuje zgodności szablonów, świata ani modyfikacji o innych ścieżkach źródłowych.

**Do sprawdzenia w grze.** Nie uruchamiano gry ani nie wdrażano plików do rzeczywistych instalacji. Gothic3.exe w GOG i kopii BeliarQA ma tę samą wersję 1.75.20108.14 i identyczny SHA-256. W Data kopii QA pozostaje dodatkowy `_compiledMesh.mod` z testu BeliarArdeaGround. Przed próbą w silniku trzeba uwzględnić to wdrożenie i sprawdzić odseparowanie ustawień użytkownika. Do potwierdzenia pozostają rozmowa i nagroda w klasycznym G3, ruch NPC z omijaniem przeszkód w obu silnikach oraz wygląd przeliczonego oświetlenia.

### Pozycja postaci i odwołania do nawigacji w zapisach — 28 grudnia 2026 r.

**Co można sprawdzić.** Panel **Narzędzia → Zapisy gry** i CLI `save-check --npc` porównują zapisaną pozycję z obrysami źródłowymi i z nowymi strefami oraz ścieżkami w otwartym projekcie. Przy włączonym XNAV i połączeniach A–B Studio ponownie odczytuje wygenerowane w pamięci .node oraz XNAV. Dla pasa ścieżki sprawdza położenie między wejściami i promień interpolowany na odcinku. Pokazuje numer połączenia, odległość od osi w poziomie i różnicę wysokości w cm. Pokrywające się piętra mogą pasować do tego samego obrysu XZ. Gdy przeliczenie się nie uda, widać ostrzeżenie i nadal dostępne są dane źródłowe. Instrukcje PL i EN zawierają opis pól `projectZonesXZ`, `projectPathsXZ` i `navigationError`.

**Eksperymentalny odczyt CP 1.75.20108.14.** W rekordach NPC wykryto współrzędne obok powtórzonego identyfikatora oraz flagi odpowiadającej strefie lub ścieżce. Czytnik wymaga zgodności obu ID, niezerowego GUID, obsługiwanego układu pól i pojedynczego dopasowania w rekordzie tej postaci. Pole `npc.navReference.match` podaje zgodność typu i ID ze źródłami (`source`), nowym połączeniem lub strefą (`project`) albo brak dopasowania (`unknown`). Czas i przyczyna aktualizacji tego wpisu przez grę są nieznane. Mapa wskazuje wyłącznie pozycję postaci. Brak pozycji nie powoduje zastąpienia jej punktem nawigacji.

**Próba na istniejących plikach.** Porównano 16 archiwalnych plików `QuickSave.g3savcpxdat` w podkatalogach Mods z indeksem czystego GOG. Liczymy rekordy, jedna postać może wystąpić w wielu plikach. Pochodzenie tych zapisów z czystej instalacji nie zostało potwierdzone.

| Obserwacja | Rekordy |
|---|---:|
| Postacie dopasowane po GUID | 101 067 |
| Odwołania do znanych stref / ścieżek | 94 318 / 510 |
| Flaga niezgodna z typem znanego ID | 0 |
| Punkt nawigacji w obrysie XZ wskazanej strefy | 94 286 z 94 318 |
| Rozpoznany układ z ID spoza indeksu | 577 |
| Znane ID bez osobnej pozycji postaci | 19 187 |
| Odległość punktu nawigacji od pozycji postaci poniżej 0,001 cm | 71 087 |
| Odległość od 0,001 cm do mniej niż 50 cm | 2 310 |
| Odległość co najmniej 50 cm | 2 244 |

**Test paczki.** Na czystym GOG i kopii Adanosa przeszły odpowiednio `python -B test_compatibility.py --ardea classic --world` i `python -B test_compatibility.py --ardea adanos --world`. Dla kontrolnych współrzędnych i syntetycznych odwołań dopasowano nową strefę i obie ścieżki. Na osi każdej ścieżki odległość i różnica wysokości wyniosły 0 cm. Po ponownym wczytaniu paczki w pamięci trasa w obie strony nadal miała 6,742 m przy odstępie 0 i 35 cm. Symulator rozmów PL/EN potwierdził blokadę bez jabłka, zużycie jednej sztuki, 100 PD i brak ponownej nagrody. Przeszły też `python -B test_game_saves.py`, `python -B test_cli.py` i `node test_viewport.js`.

**Kontrola na zapisach Hamlara.** Po dodaniu obu połączeń do projektu `Przyklad_Ardea` w pamięci porównano pozycje z `Mods9\QuickSave.g3savcpxdat` i `quicksave_2.json.previous`. Obie mieściły się w obrysie źródłowej strefy Ardei, poza nową strefą i pasami obu nowych ścieżek. W CP odwołanie wskazywało tę samą strefę, a odległość od pozycji NPC wyniosła 0 cm. Studio zgłosiło odmienny balans w zapisie Adanosa. Żaden z tych zapisów nie zawierał `G3S_HamlarApple`. Sumy SHA-256 obu zapisów i pliku projektu przed próbą i po niej były identyczne. Osobna próba CLI rozpoznała w CP odwołanie postaci ScorpionKing do ścieżki mimo dopasowania położenia do dwóch obrysów stref.

**Granice dowodu.** Pojedynczy GUID może potwierdzić obecność odwołania w zapisie CP. Samo odwołanie nie dowodzi przejścia ścieżką. Adanos w badanych zapisach wersji 3 udostępniał pozycję przez `feet` tylko dla części postaci. W obu przypadkach pozostaje obserwacja tego samego NPC podczas przejścia w obie strony i przy omijaniu przeszkody. Nie uruchamiano gry, nie instalowano paczek i nie zapisywano projektów.

### Cienie w osobnych warstwach modów — 28 grudnia 2026 r.

**Wynik po poprawce.** Przy obliczaniu cieni od lamp i przesłonięcia nieba Studio uwzględnia teraz także statyczne modele z osobnych warstw .node w wersji 83. Wcześniej z `alternativ_world.node` odczytywało lampy, lecz pomijało m.in. pomost i szopę w Trelis. Test plików Alternative World na obu kopiach dał po 204 rozbieżności RGB w próbie częściowej wobec 1083 przed poprawką i 386 przy pozostawieniu starego XLMP.

**Porównanie z plikami autorów.** Mniejsza liczba oznacza lepszą zgodność. Liczymy wierzchołki z różnicą powyżej 1 na dowolnym kanale RGB. Poprawa i pogorszenie dotyczą próby częściowej względem zachowania starego XLMP. Ostatnia kolumna dotyczy tylko kierunków zmienionych w pliku odniesienia.

| Profil | Stary XLMP | Pełna próba | Częściowa próba | Poprawa | Pogorszenie | Zgodne kierunki |
|---|---:|---:|---:|---:|---:|---:|
| Alternative World, obie kopie | 386 | 529 | 204 | 198 | 16 | 1568 / 1576 |
| RB bez LTM, obie kopie | 2061 | 1387 | 460 | 1603 | 2 | 2831 / 2831 |
| Main, GOG | 72 | 152 | 74 | 0 | 2 | 0 / 78 |
| Main, Adanos | 72 | 221 | 74 | 0 | 2 | 0 / 78 |
| Main i LivelyTownsMod, GOG | 72 | 95 | 18 | 54 | 0 | 78 / 78 |
| Main i LivelyTownsMod, Adanos | 72 | 168 | 22 | 52 | 2 | 78 / 78 |

**Jak powtórzyć.** Uruchomiono `python -B test_lighting.py --mod-lightmaps "V:\RisenDev\Gothic 3\Mods\N_Main"` osobno i z opcją `--with-mod O_LivelyTownsMod`, a także próby dla `ZZ_Alternative World` i `R_RB_Mod_Without_LTM`. Zmienna `GOTHIC3_DIR` wskazywała kolejno kopię Adanosa i czysty GOG. Test ładuje paczki w kolejności zależności. Porównuje stan przed badaną paczką ze stanem po wczytaniu całego wyboru. Bada wyłącznie XLMP, dla których badana paczka nadal dostarcza końcowy plik. LivelyTownsMod zależy od Main, dostarcza lampy w `ltm_objects.node` i pozostawia mapy światła z Main. Nie oznacza to, że Main wymaga LivelyTownsMod.

**Ostrzeżenie w Studio i CLI.** Przed edycją Studio wykrywa niedomyślne kierunki zapisane w XLMP bez odpowiadającego im kierunku w symulacji. W podglądzie **Światło bez rozpoznanego źródła** można pokazać pierwszy punkt na mapie. Pole `cells[].unexplainedLight` zwraca liczbę i XYZ w cm. W obu instalacjach Main bez LTM zgłosił w komórkach 131, 132, 179 i 266 odpowiednio 11, 20, 31 i 16 takich punktów. Po dołączeniu LTM wszystkie te ostrzeżenia zniknęły.

Potwierdzono też wynik dla komórki 179 przez `query lighting` z pędzlem w pamięci w punkcie (95763, 182, 40) cm. Pierwszy wykryty punkt ma współrzędne X = 95763 cm, Y = 182,1 cm i Z = 39,5 cm. Inne rozbieżności nadal występują. Przykładowo w komórce 132 Adanosa z LTM zgadza się 28 ze 126 wszystkich badanych kierunków.

**Granice próby.** Obiekty interaktywne nie zasłaniają lamp w tym modelu. Pierwsza próba ujawniła odwrócone granice ogniska w `armormod_dynamic_objects_01.node` na kopii Adanosa. Studio zachowuje jego widoczny model i wyklucza go z obliczeń przeszkód dla światła na podstawie `gCInteraction_PS`. Nadal sprawdza poprawność granic statycznej scenografii. Pomija jako przeszkody warstwy SHyb, SPG, LowPoly, SpeedTree i obiekty ruchome. W Alternative World spośród 1403 zmian samego kierunku 1345 odtworzyło zmianę autora, 52 pogorszyły wcześniejszą zgodność, a 6 pozostawiło rozbieżność. Przeliczenie pozostaje próbą w pamięci. Eksport nie zastępuje XLMP tym wynikiem.

**Regresja.** Na obu instalacjach przeszły `python -B test_world.py` oraz `python -B test_lighting.py` z opcjami `--preview terrain`, `--preview building` i `--sky`. Po zmianie terenu wykryto 15, 348 i 176 zmian RGB w komórkach 155, 243 i 244. Po przesunięciu magazynu odnotowano 16 zmian RGB i 17 zmian spośród 32 próbek przesłonięcia nieba w pobliżu budynku. Przeszedł też `node test_viewport.js` z obsługą wskazania punktu w PL i EN. Są to testy plików i symulacji. Nie uruchamiano gry, nie instalowano paczek i nie zapisywano projektów.

### Oświetlenie w paczkach modów przed dodaniem osobnych warstw statycznych — 28 grudnia 2026 r.

**Wniosek.** Na danych RB widać poprawę zgodności RGB, lecz dla Alternative World wynik jest gorszy od pozostawienia oryginału. Nie ma podstaw do automatycznego zastępowania XLMP po zmianie świata. Zapis próbny nadal powstaje wyłącznie w pamięci. Punktem odniesienia są pliki dostarczone przez autorów paczek. Nie wiadomo, jak je przygotowano i w jakiej konfiguracji powstały. Nie badano wyglądu sceny w silniku.

**Nowa kontrola.** Test `python -B test_lighting.py --mod-lightmaps "V:\RisenDev\Gothic 3\Mods\R_RB_Mod_Without_LTM"` uruchomiono również z folderami `N_Main` i `ZZ_Alternative World`. Zmienna `GOTHIC3_DIR` wskazywała kolejno GOG i kopię Adanosa. Test dodaje zależności z manifestów przed badaną paczką, uwzględnia jej ustawienia sektorów i porównuje komórki z takim samym plikiem siatki terenu. Wylicza barwy i kierunki ze źródeł i geometrii przed odczytem docelowych próbek XLMP. Źródła obu kopii częściowo się pokrywają.

W tabeli podano liczby wierzchołków, dla których różnica względem docelowego RGB przekracza 1 na co najmniej jednym kanale. Mniej rozbieżności oznacza lepsze dopasowanie. Kolumny poprawy i pogorszenia dotyczą próby częściowej względem zachowania starszego XLMP.

| Paczka i instalacja | Komórki | Wierzchołki | Stary XLMP | Pełne przeliczenie | Częściowe przeliczenie | Poprawa | Pogorszenie |
|---|---:|---:|---:|---:|---:|---:|---:|
| RB bez LTM, każda kopia | 43 | 192 474 | 2061 | 1387 | 460 | 1603 | 2 |
| Alternative World, każda kopia | 16 | 110 529 | 386 | 1409 | 1083 | 133 | 830 |
| Main, GOG | 5 | 27 812 | 72 | 236 | 154 | 0 | 82 |
| Main, kopia Adanosa | 5 | 27 812 | 72 | 244 | 72 | 0 | 0 |

**Kierunki lamp.** Cień może pozostawić ten sam kolor mimo zmiany wektora światła. Przy zgodnym kolorze i kierunku przed zmianą Studio uwzględnia w próbnej wersji częściowej również zmiany samego kierunku. W panelu PL/EN i CLI pole `cells[].trialXLMP.local.directionOnly` liczy je oddzielnie. Zachowywane są RGB i alfa takich wierzchołków. W RB wszystkie 997 dodatkowych korekt kierunku trafiło w tolerancję 0,001414 długości różnicy wektorów. W Alternative World spośród 555 korekt 516 odtworzyło zmieniony kierunek, 37 pogorszyło wcześniej zgodny, a 2 pozostawiły rozbieżność. W Main nie wykonano dodatkowych korekt. W kopii Adanosa pozostaje niepełne odwołanie w `silden_citizen.secdat`.

**Próba pędzla i magazynu.** Testy `python -B test_lighting.py --preview terrain` oraz `--preview building` przeszły na obu zestawach. W porównaniu z 27 grudnia liczba korekt koloru jest taka sama. Doszło 18 zmian samego kierunku w komórce 155 Ardei i 12 w komórce 243 w Gocie. W sąsiedniej 244 i przy przesunięciu magazynu takich zmian nie było. Próbny zapis i odczyt zachowują alfę oraz bajty pozostałych próbek.

**Kolejność modów.** Manifest `N_Main` wymienia `BaseMod`, a `Readme/readme_pl.md` także wskazuje `ContentModBase`. Wybór **Uzupełnij zależności** lub **Uporządkuj** oraz CLI `plan` pokazują takie wskazówki w `readmeHints` bez automatycznego zaznaczania paczki z instrukcji. Sprawdzane są jawne wiersze wymagań w pierwszych 8192 bajtach trzech plików Readme PL/EN. Rozpoznawane są jednoznaczne ID bez rozróżniania wielkości liter. Studio pomija niejednoznaczne nazwy, skróty i swobodny opis. Dla `N_Main` CLI pokazało folder `B_ContentModBase`, a po jego dodaniu wskazówka zniknęła. Czysty GOG zwrócił pustą listę.

Dodatkowo powtórzono próby Main i Alternative World z opcją `--with-mod B_ContentModBase` na obu instalacjach. Wszystkie cztery porównania zakończyły się z takim samym wynikiem jak w tabeli. Dołączenie tej paczki nie wyjaśniło rozbieżności oświetlenia w badanych komórkach.

### Nawigacja, przeszkody i zadanie Hamlara w jednej paczce — 28 grudnia 2026 r.

**Wynik.** Dokończono testy przerwane 27 grudnia. Na danych GOG z `V:\TestyG\Gothic 3` i kopii Adanosa z `V:\RisenDev\Gothic 3` przeszły trzy osobne uruchomienia `python -B test_native_navigation.py` z opcjami `--assignments`, `--integration` oraz `--circles`. Wszystkie wyniki z tej serii pochodzą z odczytu plików i symulacji. Nie uruchamiano gry, nie instalowano paczek i nie zmieniano zapisanych projektów.

**Odstęp w XNAV.** Na mapie 2D zaznacz **Omijaj przeszkody kołowe** i ustaw **Odstęp od przeszkód (cm)** w zakresie 0–120. Domyślne 0 zachowuje wcześniejszy obrys. W CLI dodaj `--circles --clearance 35` do `navigation preview --start … --end …` albo użyj `circles` i `clearanceCm` w `query route`. Zapas powiększa obrysy pojedynczych i połączonych kół w obu kierunkach trasy, także po ponownym odczycie eksportu. Dotyczy wyłącznie symulacji mapy i CLI. Nie zwęża korytarza ścieżki, nie rozszerza czerwonych blokad wielokątowych i nie zapisuje powiększonych promieni w XNAV. Raport paczki nadal liczy wariant bez zapasu.

| Próba | Czysty GOG | Kopia Adanosa |
|---|---:|---:|
| Ścieżki z promieniami / zbadane połączenia z przeszkodami | 4159 / 414 | 4159 / 414 |
| Obejścia w obrębie ścieżki / brak lokalnego obejścia | 29 / 98 | 29 / 99 |
| Ardea, trasa przy wiadrze, w obie strony | 3,938 m | 3,938 m |
| Strefa na wiadrze, powiązania wyłączone → włączone | 3,778 m → blokada | 3,778 m → blokada |
| Przesunięcie drzewa i skrzyni z kopią, odstęp 35 cm, przed → po | 14,872 → 14,982 m | 14,872 → 14,982 m |
| Recast CLI, obszar 120 m, wielokąty / trójkąty przeszkód | 1706 / 726 656 | 1609 / 730 440 |

Przy X = 88000, Y = 5123, Z = −11081 cm odległość od krawędzi oryginalnego koła wynosi 12,15 cm. Przy odstępie 15 cm symulacja przesuwa początek o 0,029 m i oznacza A, a przy powrocie B. Wcześniejsze zaokrąglenie do jednej cyfry pokazywało 0 m. Teraz pole `gaps` zachowuje trzy miejsca po przecinku w metrach. Przy X = 87950 cm i drugiej pozycji (89395, 5123, −11081) trasa z odstępem 35 cm nie wymaga korekty końców. Test sprawdza odległość linii od pnia i kopii skrzyni.

**Brakujące modele.** Recast zgłasza w `missingModels` brakujące modele wskazane do obliczeń przeszkód. W obu instalacjach brakuje zasobów `g3_armor_shield_tower_03.xcmsh` i `g3_armor_shield_tower_05.xcmsh`. Ekwipunek jest pomijany podczas budowy Recast, więc tarcze pozostały problemem wyświetlania. W teście `navmesh 88000 -11081 --size 120 --start 87969 5144 -10158 --end 87375 5093 -9844` obie kopie zwróciły pustą listę brakujących przeszkód oraz długość 674,98 cm. Test syntetyczny potwierdza jedno zgłoszenie powtarzającego się brakującego modelu skały i pustą listę przy wyłączonych obiektach.

**Wspólna próba eksportu.** Po ustawieniu `GOTHIC3_DIR` uruchomiono `python -B test_compatibility.py --ardea classic --world` na GOG i `python -B test_compatibility.py --ardea adanos --world` na kopii Adanosa. Do wczytanego projektu `Przyklad_Ardea` dodano w pamięci podniesienie gruntu i dwa połączenia przez nową strefę. W obu zestawach sprawdzono 104 podniesione wierzchołki komórki 155, zgodność wysokości z pędzlem, pozycje XZ, indeksy trójkątów, obecność XNVMSH i brak nowych otwartych krawędzi. Odczytane .node i XNAV odpowiadały wynikowi przeliczenia. W obu kierunkach przy odstępie 0 i 35 cm trasa przez dwie nowe ścieżki miała 6,742 m.

Na GOG pięć warstw MOD obejmowało Strings, Quests, Infos, Projects_compiled i _compiledMesh. W Projects_compiled potwierdzono też obecność obu skompilowanych rozmów i tekstów PL/EN. Na kopii Adanosa przygotowano odpowiednio M06, M02, M05, M06 i M04. Po ponownym odczycie obu zestawów symulator blokował oddanie bez jabłka, odejmował jedną sztukę przy oddaniu, przyznawał 100 PD i blokował powtórzenie. Porównano treść projektu oraz listę, rozmiary i czasy zapisu plików Data przed próbą i po niej.

**Otwarte.** Faktyczne przejście NPC i ominięcie przeszkody nadal wymagają obserwacji w obu silnikach. W klasycznym G3 trzeba też sprawdzić dostępność obu rozmów oraz stan zadania, PD i jabłka po oddaniu. W osobnej kopii QA pozostaje aktywny wcześniejszy test terenu. Nie zastępowano jego wdrożenia.

**Testy regresji.** Przeszły również `python -B test_release.py`, `python -B test_navmesh.py`, `python -B test_native_navigation.py`, `python -B test_cli.py` i `node test_viewport.js`.

**Odczyt wcześniejszych pomiarów silnika.** 28 grudnia sprawdzono dwa wcześniejsze zapisy Adanosa w `V:\RisenDev\BeliarQA` — `raised-same-cache\capture\game-frames.tsv` i `base-after-raised\game-frames.tsv`. Każdy obejmuje trzy klatki do 0,05 s symulacji. W obu licznik `route_plans` wynosi kolejno 0, 14 i 14, a `moving_obstacles` pozostaje równy 0. Liczby przeszkód wynoszą odpowiednio 42, 58, 44 oraz 43, 59, 45. Brakuje identyfikatora i pozycji NPC na trasie. Pliki `player-frames.tsv` śledzą bohatera, a odległość do wybranej postaci w `focus-frames.tsv` nie wystarcza do ustalenia jej drogi. Pomiary potwierdzają planowanie tras. Nie potwierdzają przejścia przez nową strefę ani ominięcia przeszkody.

### Stan przy wstrzymaniu prac — 27 grudnia 2026 r.

**Zmiana wysokości ścieżek.** Studio porównuje istniejące przypisania XNAV z wynikiem g3dit przed edycją i po niej. Przy włączonej opcji **Obiekty i pnie drzew** aktualizuje powiązania pobliskich nieruchomych przeszkód z edytowanymi ścieżkami. Zachowuje wcześniejsze rozbieżności, w tym brak przypisania. W CLI `navigation preview` pokazuje w `circles[]` pola `addedAreas`, `removedAreas` i `preservedAreas`. Ograniczenie opisane we wcześniejszej sekcji o nowych połączeniach dotyczy poprzedniej wersji.

Test `python -B test_native_navigation.py --heights` na czystym GOG i kopii Adanosa sprawdził oba kierunki w grafie po odczycie eksportu. Przy wysokości bazowej, +500 cm i −500 cm uzyskano odpowiednio 19, 3 i 15 przeszkód w Ardei oraz 1, 1, 0 i 1, 0, 0 dla dwóch ścieżek w Silden. Przy +500 cm w Ardei odłączono 18 kół i dodano 2. Wyłączenie opcji zachowało tabelę bez zmian. Po ponownym włączeniu i przesunięciu o dalszy 1 cm zachowano 21 wcześniejszych różnic. Szczegóły i identyfikatory zawiera [podsumowanie sesji](PODSUMOWANIE_SESJI_2026-12-27.md).

**Częściowy XLMP.** Wariant w pamięci zachowuje całą alfę oraz próbki poza zmianą RGB większą od 1 na kanale. Wymaga zachowanych indeksów, zgodności pierwotnego koloru do ±1 i zgodnego kierunku światła. Testy `python -B test_lighting.py --preview terrain` oraz `--preview building` w obu kopiach dały te same liczby. Wyników z dwóch kopii nie sumowano.

| Próba | Przeliczono | Pominięto z powodu RGB | Pominięto z powodu kierunku |
|---|---:|---:|---:|
| Ardea 155, grunt | 13 z 15 | 2 | 0 |
| Gotha 243, grunt | 301 z 348 | 47 | 0 |
| Gotha 244, cień na sąsiedniej komórce | 153 z 176 | 23 | 0 |
| Ardea 155, magazyn | 13 z 16 | 3 | 0 |

Sprawdzono odczyt strumieni po ponownym złożeniu, zachowanie alfy i niezmienionych próbek. Symulacja nie trafia do eksportu. Zgodność przed edycją nie potwierdza wyglądu nowego cienia.

**Przerwane próby.** Test `--assignments` ukończono na GOG. Na kopii Adanosa pozostała kontrola blokady przy włączonym przypisywaniu. Serię `--integration` zatrzymano na GOG przed przejściem do Adanosa. Po wznowieniu powtórzyć te próby i sprawdzić `--circles`. Wyniki dotyczą plików i symulacji. W tej serii nie uruchamiano silników i nie zmieniano instalacji ani projektów.

### Istniejące przeszkody przy tworzeniu nowych połączeń — 27 grudnia 2026 r.

**Zmiana.** Eksport sprawdza istniejące koła NegCircle również wtedy, gdy obiekt pozostaje na miejscu. Włącz **Zapisz nawigację G3 w paczce** oraz **Obiekty i pnie drzew**. Rozwiń **Przeszkody obiektów → Nowe przypisanie**. Wiersz wskazuje numer ścieżki lub nowej strefy przy B. W CLI polecenie `navigation preview` pokazuje stan opcji w `assignObstacles` i nowe identyfikatory w `circles[].addedAreas`. Wyłączenie obsługi obiektów pozostawia tabelę bez zmian i powoduje ostrzeżenie przy tworzeniu połączeń.

**Zasada zapisu.** Studio wyszukuje koła, których granice w XZ przecinają granice nowej strefy albo ścieżki z uwzględnieniem promienia. g3dit oblicza przypisania na podstawie geometrii po edycji. Dla nieruchomych przeszkód Studio dopuszcza wyłącznie dopisanie identyfikatorów nowych obszarów. Po odczycie sprawdza poprzednie przypisania i ich kolejność, geometrię kół, wysokości i flagi. Dodatkowo g3dit sprawdza powiązania w indeksie stref. Koła przenoszone i kopiowane są obsługiwane osobno. Przy nieznanej fladze lub niedodatnim promieniu Studio pomija automatyczne przypisanie. Przypisanie bez rozpoznanego obiektu w edytorze wymaga sprawdzenia warstw świata.

**Naprawa tworzenia strefy.** Na niektórych wysokościach przecięcie siatki Recast z otoczeniem celu daje pustą powierzchnię lub zbiór różnych figur. Wywołanie `walk.boundary.distance` mogło kończyć się błędem `NoneType`. Studio wybiera fragment powierzchni zawierający cel. Przy braku miejsca wskazuje konieczność przeniesienia B na otwarty grunt. Test obejmuje pusty poziom i dwa piętra.

**Sprawdzenie wcześniejszych tras.** W `python -B test_native_navigation.py --integration` na czystym GOG i kopii Adanosa odczytano promienie wszystkich 4159 ścieżek. W Ardei po ponownym odczycie paczki trasa przez dwie nowe ścieżki miała nadal 6,742 m w każdą stronę, bez przesunięcia końców. Trasa przy masce nadal wydłużała się z 14,144 do 21,006 m.

**Próba przypisania w Ardei.** Test `python -B test_native_navigation.py --assignments` obejmuje dwie różne sytuacje. W pierwszej Studio buduje połączenie przez Recast z (88080, 5132, −9850) do (87690, 5124, −9840) i odczytuje wygenerowaną paczkę z pamięci. W drugiej test przekazuje bezpośrednio do zapisu XNAV i .node celowo kolizyjną strefę o promieniu 54 cm z punktem B (87934, 5132, −9782) pośrodku przeszkody. Punkt A to (87969, 5144, −10158). Ten wariant omija etap dobierania miejsca na strefę przez Recast, aby sprawdzić sam mechanizm przypisania.

Wiadro z drewnem `g3_object_bucket_w_logs_01` ma wpis `45F20DDD8714BF4A88F8A5230E041D36` bez początkowych powiązań. W próbie kolizyjnej z aktywną obsługą obiektów test wymaga przypisania zarówno do nowej strefy, jak i ścieżki. Porównuje też pozycje, promienie, flagi, wysokości i wszystkie wcześniejsze przypisania w tabeli. Przy wyłączonej obsłudze wynik ma zachować tabelę bajt po bajcie.

**Wyniki symulacji w obu kierunkach.** Porównano standardowe źródła z `V:\TestyG\Gothic 3` i kopii Adanosa `V:\RisenDev\Gothic 3`.

| Próba | Czysty GOG | Kopia Adanosa |
|---|---|---|
| Recast obok wiadra, odczyt paczki | 3,938 m, bez zmian tabeli | 3,938 m, bez zmian tabeli |
| Strefa na wiadrze, przypisywanie wyłączone | 3,778 m, bez zmian tabeli | 3,778 m, bez zmian tabeli |
| Ta sama strefa, przypisywanie włączone | Pełna blokada, nowe powiązania ze strefą i ścieżką | Pełna blokada, nowe powiązania ze strefą i ścieżką |

W ostatnim wariancie komunikat zawiera XYZ oraz oznaczenie B w drodze do celu i A na powrocie. Przenieś punkt poza przeszkodę albo zmień położenie obiektu. W teście syntetycznym odrzucono podmianę starego przypisania, dopisanie obcego lub powtórzonego identyfikatora oraz zmianę geometrii nieruchomej przeszkody. Przeszły też testy CLI i raportu PL/EN.

**Ograniczenia.** Automatyczne dopisywanie dotyczy nowych stref i ścieżek. Przy samej zmianie wysokości istniejącej ścieżki Studio nie przebudowuje całej listy nieruchomych przeszkód. W Ardei nadal występują ostrzeżenia o dwóch brakujących modelach. To testy plików i symulacji. Nie uruchamiano gry, nie instalowano paczek i nie zapisywano projektów. Zachowanie NPC przy tych przejściach pozostaje otwarte dla obu silników.

### Przeszkody na ścieżkach między strefami — 27 grudnia 2026 r.

**Zmiana.** Włącz **Omijaj przeszkody kołowe** na mapie 2D. Studio uwzględnia teraz również NegCircle przypisane do ścieżek. Wypisuje XYZ przecięcia z osią i informuje o obejściu w granicach ścieżki albo wyborze innego przejścia. Przy braku trasy sprawdź pozycję w 3D, poziom podestu, promień ścieżki oraz wysokość NPC. W raporcie paczki porównaj **Tam** i **Powrót** z sekcją **Z przeszkodami kołowymi**. CLI udostępnia `routeChecks[].withCircles` dla tworzonych połączeń oraz `pathObstacles` w podglądzie A–B z `--circles`. Ten pomiar rozszerza wcześniejszą próbę ograniczoną do stref.

**Kontrola plików.** Uruchomiono `python -B test_native_navigation.py --integration` oraz `--circles` z `GOTHIC3_DIR` kolejno dla `V:\TestyG\Gothic 3` i `V:\RisenDev\Gothic 3`. Studio sprawdza promienie z właściwości Radius w .node po ponownym odczycie, w tym zachowanie promieni istniejących ścieżek. Dla przeniesionej osiki, skrzyni i przeskalowanej kopii skrzyni sprawdzono wysokości względem granic zapisanych w rozpakowanej warstwie CStat. Przeszły też testy świata, CLI, paneli PL/EN oraz próby syntetyczne obejścia na zboczu, zmiennej szerokości, przeszkody nad głową, rozłączonej sieci i alternatywnej drogi.

**Symulacja XNAV przy wzroście NPC 180 cm.** Zbadano każde połączenie dwóch różnych znanych stref z przypisanymi obsługiwanymi przeszkodami. Dla każdej wyznaczonej lokalnej drogi sprawdzono zgodność przebiegu tam i z powrotem. Przy braku obejścia w pasie ścieżki sprawdzono wykluczenie jej w obu kierunkach z próbnego grafu.

| Źródła | Odczyt promieni | Ścieżki sprawdzone | Oś bez przeszkody | Lokalne obejście | Bez lokalnego obejścia |
|---|---:|---:|---:|---:|---:|
| Czysty GOG | 4159 z 4159 | 414 | 287 | 29 | 98 |
| Kopia Adanosa | 4159 z 4159 | 414 | 286 | 29 | 99 |

W obu kopiach pominięto 24 878 z 74 145 wpisów NegCircle. W porównaniu z próbą ograniczoną do stref uwzględniono dodatkowo 283 wpisy. Liczba połączeń bez lokalnego obejścia nie przesądza, czy da się dotrzeć do celu inną drogą.

- **Cyprys.** Od (−6905, 2889, 50169) do (−6666, 2585, 49331) i w drugą stronę długość wzrosła z 9,229 do 9,370 m. Końce pozostały na miejscu. Linia ominęła wnętrze obrysu z tolerancją 0,01 cm. Wynik był identyczny w obu kopiach.
- **Ardea.** Po zbudowaniu paczki w pamięci, ponownym odczycie dwóch nowych ścieżek i jednej strefy symulator wybrał planowane połączenia w obu kierunkach, 6,742 m bez przesunięcia końców. W tej próbie na trasie nie napotkano kół. Po przesunięciu drzew i skrzyń w osobnej próbie nadal uzyskano 14,1 → 14,2 m. Próba maski w strefie dała 14,144 → 21,006 m.
- **Vengard.** Różnica jednego przejścia dotyczy `2A8079F71F64FE4CB132554AE8E035D5`. Geometria i trzy przypisania kół są zgodne. W GOG wiadro i grupa worków znajdują się poniżej odpowiednich fragmentów zbocza. W kopii Adanosa aktywny plik `G3_World_01_x95000y0z35000_CStat.node` pochodzi z `Projects_compiled.m03`. W jego bajtach nie ma identyfikatorów tych dwóch obiektów obecnych w PAK. W XNAV ich wpisy pozostały. Studio zachowuje obrysy przy nieznanej wysokości i ostrzega o niepewnym wyniku. Nie stwierdzono, czy obiekty występują w grze pod innymi identyfikatorami.

**Ograniczenia.** Symulacja zachowuje oryginalne załamania i interpoluje wysokość oraz promień pomiędzy nimi. Uwzględnia granice wysokości obiektu na ścieżce, gdy można powiązać je z wpisem XNAV. W strefach nadal obowiązują obrysy przypisane do stref. Próba nie dodaje odstępu na promień NPC, nie mierzy ruchu postaci, nie tworzy brakujących przypisań istniejących kół do nowych ścieżek i nie zapisuje obejścia do gry. Podczas tej serii nie uruchamiano gry ani nie zmieniano instalacji. W obu silnikach pozostaje sprawdzenie przejścia NPC tam i z powrotem oraz zachowania przy przeszkodzie.

### Zasłonięcie nieba przez budynki — 27 grudnia 2026 r.

**Wniosek.** W próbie pod magazynem w Ardei doliczenie pobliskich modeli pogorszyło zgodność z oryginalnym XLMP we wszystkich 32 punktach. W Gocie 19 wyników zbliżyło się do oryginału, lecz 12 oddaliło się na tyle, że średni błąd wzrósł. Zostawiamy osobną symulację na mapie. Nie ma podstaw do automatycznego dodawania tego efektu do alfy w eksporcie.

**Obsługa.** Na mapie 2D wskaż grunt i wybierz **Sprawdź światło otoczenia**. Po zapisaniu zmian modeli w projekcie powtórz próbę. **Pokaż największą zmianę** wskazuje największą bezwzględną różnicę wśród próbek. CLI przyjmuje `query sky -` z obiektem `{"xyz":[90581,4845,-14210]}` na wejściu. Bez projektu obie instalacje zwróciły 32 próbki, 0 zmian i brak znacznika. Testy `node test_viewport.js` i `python -B test_cli.py` obejmują panel PL/EN, skok na mapę, spóźnioną odpowiedź i zapytanie bez zapisu.

**Pliki i symulacja.** Test `python -B test_lighting.py --sky` wczytał źródła z `V:\TestyG\Gothic 3` (GOG) oraz `V:\RisenDev\Gothic 3` (kopia Adanosa). W pamięci przesunięto magazyn o (+500, 0, −320) cm. Każdy pomiar obejmuje 32 najbliższe różne pary położenia i normalnej w kuli o promieniu 10 m. Błąd oznacza średnią bezwzględną różnicę względem alfy XLMP przed przesunięciem. Kolumna zmian porównuje symulacje z modelami przed przesunięciem i po nim, oddzielnie w każdej kopii.

| Punkt XYZ w cm | Błąd samego terenu GOG / Adanos | Błąd z CStat GOG / Adanos | Zmienione próbki w każdej kopii |
|---|---:|---:|---:|
| Ardea, magazyn (90581, 4845, −14210) | 0,94 / 1,06 | 70,12 / 70,12 | 17 z 32 |
| Gotha (35057, 6670, 47766) | 10,25 / 10,25 | 11,56 / 11,56 | 0 z 32 |
| Nordmar (19137, 16313, 166182) | 39,28 / 39,28 | 39,28 / 39,28 | 0 z 32 |
| Varant (−100324, 2413, −170114) | 28,81 / 28,81 | 28,81 / 28,81 | 0 z 32 |

W obu kopiach największa przewidywana zmiana wystąpiła w komórce 155 przy X = 90714,6 cm, Y = 4832,3 cm i Z = −13550,1 cm. Symulacja z modelami dała 179 → 225 przy zapisanej wartości 253. Różnica 46 jest mniejsza od błędu początkowego 74 w tym punkcie. Panel sygnalizuje taki przypadek. W Nordmarze 32 z 32 próbek, a w Varancie 11 z 32 miało zapisaną alfę poniżej 178 w każdej kopii. W kopii Adanosa pozostaje jedno nierozwiązane odwołanie w `silden_citizen.secdat`. To ostrzeżenie dla całego świata.

**Kontrola wcześniejszych funkcji.** W obu kopiach przeszły próby `python -B test_lighting.py --preview building`, `--preview terrain` i `--preview nordmar`. Po przesunięciu magazynu w komórce 155 liczba wierzchołków oświetlonych lampami wzrosła z 1271 do 1279. Symulacja pędzla w Nordmarze zmieniła alfę 9 z 14 wierzchołków. To oddzielne obliczenia światła punktowego i terenu.

**Granice próby.** Studio porównuje oryginalny teren z tym samym terenem po uwzględnieniu modeli. Każdy z 256 kierunków może zostać zasłonięty tylko raz. Zasięg dla terenu to 200 m, dla modeli CStat rzucających cień 10 m. Studio pomija sektory wyłączone, SpeedTree, przezroczystości, obiekty ruchome i zmiany pędzla. Do pomiaru nie potrzeba lamp. Wartości poniżej 178 pozostają poza zakresem. Sprawdzamy zgodność grup i alfy XCMSH z XLMP. Przy niejednoznacznych próbkach pomiar jest przerywany. Bez uruchamiania gry i bez zapisu do instalacji. W obu silnikach pozostaje sprawdzenie wyglądu terenu pod budynkiem i po jego przesunięciu przy tej samej porze dnia.

### Światło otoczenia przy bliskich powierzchniach — 27 grudnia 2026 r.

**Wniosek.** W próbie na krawędziach oryginalnego terenu mieszanie dwóch prognoz zmniejszyło średni błąd bezwzględny z 4,449 do 4,332. Jednocześnie liczba wyników w tolerancji ±1 spadła z 579 do 570. W Myrtanie średni błąd wzrósł. Oba warianty pozostają w podglądzie. Nie ma podstaw do automatycznego zapisywania tak przeliczonej alfy w modzie.

**Jak sprawdzić.** Po edycji pędzlem otwórz **Narzędzia → Oświetlenie → Porównaj przed i po → Próbny XLMP w pamięci**. W sekcji **Drugi wariant · mieszany** kliknij **Pokaż różnicę na mapie**, jeśli prognozy się różnią. W CLI wyniki zawiera `query lighting` w `cells[].trialXLMP.ambient.blended`. Pole `peak` wskazuje miejsce największej różnicy pomiędzy wynikami po edycji. Pole `sensitive` podaje, w ilu punktach pominięcie bliskich trafień zmienia przewidywaną różnicę alfy o więcej niż 1 przed mieszaniem. Ostrzeżenie o dużym błędzie porównuje maksymalny błąd modelu przed edycją z maksymalną zmianą wariantu podstawowego. Te maksima mogą wystąpić w różnych miejscach.

**Obliczenie.** Dla tych samych 256 promieni i tej samej geometrii Studio oblicza wartość podstawową F oraz wartość D po pominięciu trafień do 50 cm od początku promienia. Przy dalszym trafieniu kierunek pozostaje zasłonięty. Waga D wynosi `w = clamp((alfa_XLMP − F + 4) / (D − F + 8), 0, 1)` na danych sprzed zmiany. Po edycji waga pozostaje stała. Do oryginalnej alfy dodajemy `0,75 × ((1 − w) × ΔF + w × ΔD)`, zaokrąglamy i ograniczamy do 0–255. To wariant empiryczny. Wynik podstawowy nadal dodaje pełną ΔF. Próbne XLMP są składane osobno w pamięci. Przy ponownym odczycie testowane są wszystkie alfy obu wersji.

**Dobór i kontrola.** Na GOG porównano warianty na 1157 parach wierzchołków w 26 komórkach. Zliczanie dodatkowych przecięć promienia z kolejnymi warstwami terenu poprawiało część bezwzględnych oszacowań w Nordmarze, lecz pogarszało prognozowanie różnic wzdłuż krawędzi we wszystkich trzech regionach. Wariant ten odrzucono. Oddzielny test `python -B test_lighting.py --edges` korzysta z listy 30 innych komórek, do 64 krawędzi na komórkę o długości ponad 10 i poniżej 500 cm, ziarno 815. Dla każdej pary Studio prognozuje alfę drugiego wierzchołka z pierwszej alfy i geometrii obu punktów. Dopiero potem porównuje wynik z drugą alfą z XLMP. To próba przestrzenna na istniejącym terenie. Nie mierzy reakcji silnika na zmianę gruntu.

| Region | Krawędzie | Bez korekty, średni błąd | Podstawowy | Mieszany | W tolerancji ±1 podstawowy → mieszany | Maks. błąd podstawowy → mieszany |
|---|---:|---:|---:|---:|---:|---:|
| Nordmar | 512 | 5,570 | 4,693 | 4,572 | 161 → 152 | 40 → 40 |
| Myrtana | 515 | 6,099 | 4,623 | 4,701 | 191 → 190 | 29 → 29 |
| Varant | 448 | 3,741 | 3,969 | 3,632 | 227 → 228 | 94 → 78 |
| Łącznie | 1475 | 5,199 | 4,449 | 4,332 | 579 → 570 | 94 → 78 |

Wyniki były identyczne przy `GOTHIC3_DIR` ustawionym na `V:\TestyG\Gothic 3` i `V:\RisenDev\Gothic 3`. W tabeli nie sumowano kopii tych samych danych.

**Próba pędzla.** Uruchomiono `python -B test_lighting.py --preview` oraz `python -B test_lighting.py --preview nordmar` w obu kopiach. W Nordmarze podniesiono teren o maksymalnie 60 cm w promieniu 400 cm od (19137, 16313, 166182). Próby Ardei i Goty wykorzystują wcześniejsze ustawienia.

| Komórka | Sprawdzone indeksy | Wrażliwe na bliskie trafienia | Różne wyniki po edycji | Maks. rozbieżność | Bajty drugiego XLMP |
|---|---:|---:|---:|---:|---:|
| Ardea 155, GOG | 104 | 0 | 2 | 1 | 219 656 |
| Ardea 155, kopia Adanosa | 104 | 0 | 1 | 1 | 219 656 |
| Gotha 243, obie kopie | 88 | 19 | 83 | 7 | 407 237 |
| Nordmar 92, obie kopie | 14 | 2 | 3 | 1 | 275 192 |

**Granice próby.** W Gocie w punkcie (35033, 6843,5, 47935) oryginalna alfa wynosi 205. Prognozy po edycji to 177 i 184. Obie surowe różnice wynoszą −28, więc rozbieżność wynika z zastosowania 75% zmiany. W Nordmarze wszystkie 14 oryginalnych wartości leżało poniżej 178. Tam średni błąd odtworzenia alfy przed edycją wynosi 41,71 i maksymalny 43 mimo niewielkich różnic między wariantami. Nie wyjaśniono w pełni ciemnych obszarów. Następna próba powinna oddzielić wpływ geometrii CStat od terenu w punktach o największym błędzie źródłowym. Testy syntetyczne sprawdziły bliską powierzchnię, dalszą przesłonę na tym samym promieniu, brak zmian i odczyt raportu z przejściem na mapę w PL i EN. Nie uruchamiano gry, nie instalowano próbnych danych i nie zmieniano zapisanych projektów.

### Eksport przeszkód przy przenoszeniu obiektów — 27 grudnia 2026 r.

**Zmiana w Studio.** W profilu NPC włącz **Obiekty i pnie drzew** i **Zapisz nawigację G3 w paczce**. Studio odczytuje z warstwy świata pierwotną macierz obiektu, dopasowuje NegCircle po GUID i stosuje tę samą zmianę położenia, obrotu i skali do środków kół. Przelicza też promienie i wysokość obiektu. Kopia dostaje osobny wpis. Biblioteka g3dit oblicza przypisania do obszarów z geometrii stref i ścieżek. W raporcie **Przeszkody obiektów** lub w polu `circles` polecenia `navigation preview` można sprawdzić wynik.

**Odczyt i eksport w pamięci.** W czystym GOG dopasowano do edytowalnych obiektów 69 290 spośród 74 145 wpisów NegCircle, w tym 29 094 drzewa i 19 145 skał. Dla każdej dopasowanej pary różnica między wysokością obiektu a polem `objectY` była mniejsza niż 0,5 cm. Samo dopasowanie identyfikatora nie dowodzi poprawności położenia poziomego w innej wersji świata.

Uruchomiono `python -B test_native_navigation.py --circles` z `GOTHIC3_DIR` kolejno dla `V:\TestyG\Gothic 3` i `V:\RisenDev\Gothic 3`. Test przenosi osikę z Ardei do (88775, 5123, −11081) i obraca ją o 90°. Przenosi skrzynię do (87375, 5093, −9844), a jej kopię ustawia w (88300, 5123, −11081) ze skalą 0,8 i obrotem o 55°. Po rozpakowaniu `Projects_compiled.m0x` test odczytuje macierze CStat i niezależnie porównuje pozycje kół z XNAV. Sprawdza też promienie, wysokości i identyfikatory. Skrzynia zmieniła strefę, a kopia trafiła do strefy źródłowej skrzyni. Sprawdzono indeksy wcześniejszych i nowych stref po ponownym odczycie mapy.

| Dane | Wpisy NegCircle przed → po | Odsunięcie startu od dawnego pnia przed → po | Trasa w obu kierunkach przed → po |
|---|---:|---:|---:|
| Czysty GOG | 74 145 → 74 146 | 0,6 → 0 m | 14,1 → 14,2 m |
| Kopia Adanosa | 74 145 → 74 146 | 0,6 → 0 m | 14,1 → 14,2 m |

**Symulacja.** Dla punktu (87769, 5046, −10711) zniknęła blokada startu. W drugiej próbie między (88000, 5123, −11081) a (89395, 5123, −11081) linia omijała koła drzewa i kopii skrzyni bez przesunięcia końców. Na wynik wpływają także blokady wielokątne wygenerowane z Recast. Odczyt i symulacja korzystały z XNAV w obu kopiach. Nie jest to pomiar ruchu NPC ani siatki Adanosa w silniku.

**Kontrola zmian.** Eksport sprawdza zgodność pozostałych rekordów z oryginałem. Osobna próba GOG z samą nową blokadą wielokątną zachowała 6 229 428 bajtów tabeli NegCircle. Testy syntetyczne odrzuciły niezaplanowaną zmianę innego rekordu i zły promień. Przeszły też `test_cli.py` i `test_viewport.js` z raportem po polsku i angielsku.

**Pozostałe ograniczenia.** W dodatkowej próbie na GOG osika po zwiększeniu skali do 1,5 w tym samym punkcie nie dostała przypisania od g3dit. Studio ostrzega o pustej liście obszarów. Sprawdź skalę, wysokość i położenie obiektu w stosunku do strefy. Przy niezgodnej wysokości źródła, niedodatnim promieniu lub nierozpoznanym typie przeszkody eksport jej zmiany jest zatrzymywany. Studio nie tworzy prototypów dla obiektów bez źródłowego NegCircle. Blokady wielokątne pozostają niezależne. Wyłączenie obsługi obiektów albo eksportu XNAV pozostawia istniejące koła bez zmian. W tej serii nie uruchamiano gry, nie instalowano paczek i nie zapisywano projektów.

### Przeszkody kołowe XNAV w Ardei — 27 grudnia 2026 r.

**Widok użytkownika.** Ustaw A i B na mapie i zaznacz **Omijaj przeszkody kołowe**. Pomarańczowe obrysy na mapie i w **Sieci AI** w 3D pokazują przeszkody uwzględnione podczas szukania trasy. Sprawdź przesunięcia końców. W starszej próbie z punktem A (88155, 5123, −11081) po uwzględnieniu NegCircle początek przesuwał się o 0,6 m. Do porównania wybrano nowy punkt na zachód od przeszkody.

**Test plików i symulacji.** Przy `GOTHIC3_DIR` ustawionym kolejno na `V:\TestyG\Gothic 3` i `V:\RisenDev\Gothic 3` uruchomiono `python -B test_native_navigation.py --integration`. Test zbudował archiwa w pamięci, odczytał wynik i sprawdził zachowanie całej tabeli NegCircle bajt po bajcie. W obu instalacjach odczytano po 74 145 wpisów. Do symulacji w strefach zakwalifikowano 48 984, pominięto 25 161. Studio pomija wpisy bez rozpoznanej strefy, z niedodatnim promieniem lub nieznaną flagą.

Na trasie A (88000, 5123, −11081) do B (89395, 5123, −11081) dołożono w projekcie maskę o promieniu 350 cm w (88775, 5123, −11081). Wynik dla każdego kierunku podano osobno dla obu kopii. Punkty A i B pozostały na miejscu. Trasy omijały wnętrza uwzględnionych obrysów z tolerancją 0,01 cm.

| Dane | Kierunek | Bez NegCircle i maski | Z NegCircle | Z NegCircle i maską po eksporcie |
|---|---|---:|---:|---:|
| GOG | A → B i B → A | 13,9 m | 14,144 m | 21,006 m |
| Kopia Adanosa | A → B i B → A | 13,9 m | 14,144 m | 21,006 m |

W CLI użyj `navigation preview --circles --start 88000 5123 -11081 --end 89395 5123 -11081` w projekcie z taką maską. W `comparison.before` i `comparison.after` sprawdź `circleExclusions`, `gaps` i `blockedEnds`. Przeszły również testy syntetyczne, CLI oraz renderowania w `test_viewport.js`. Próba terenu nadal zgłasza brak dwóch modeli tarcz w Ardei.

**Ograniczenia.** Opcja dotyczy podglądu A–B. Symulator dodaje napotkane obrysy i ponawia szukanie trasy do 16 razy. Pojedyncze koło przybliża opisanym na nim szesnastokątem, parę kół wspólną otoczką wypukłą. To może zamknąć wąskie przejście. Symulacja omija przeszkody w przypisanych strefach, zachowuje osie ścieżek między strefami i nie dodaje odstępu na szerokość NPC. Zapis zmian po przesunięciu obiektu opisano wyżej. Nie uruchamiano gry. Nadal trzeba zaobserwować przejście NPC i omijanie przeszkód w obu silnikach.

### Ekwipunek i doświadczenie w zapisach — 27 grudnia 2026 r.

W **Narzędzia → Zapisy gry** i `save-check` przy wyborze zadania widać PD bohatera, liczby przedmiotów z celów typu 0 i 11 oraz zmiany od poprzedniego zapisu. Brak danych przerywa porównanie. CP wymaga jednoznacznego `PC_Hero` z indeksu świata i dopasowuje identyfikatory szablonów przedmiotów. Liczba 0 w CP oznacza brak stosu o danym GUID. Inna instalacja może używać innego GUID. Adanos udostępnia nazwy przedmiotów i pole `dialogue.progress.experience`.

**Próba odczytu.** W 320 archiwalnych zapisach CP odczytano 162 990 stosów bohatera z powtórzeniami między plikami. Wartość 72 bajty przed pierwszym komponentem atrybutu mieściła się we wszystkich przypadkach w przedziale od 250 × poziom × (poziom + 1) do 250 × (poziom + 1) × (poziom + 2) bez górnej granicy. Pole jest nieopisane, dlatego to nadal szacowane PD. Studio sprawdza podpis i układ tablicy atrybutów.

**Test CLI z projektem Przyklad_Ardea.** Indeks GOG i cztery archiwalne zapisy Mods45 dały 8 jabłek w każdym pliku oraz szacowane 1670, 2000, 4410 i 4410 PD. W czterech zapisach Adanosa odczytano 0, 1, 1 i 1 jabłko oraz po 1500 PD. Sumy SHA-256 ośmiu plików pozostały zgodne. Brak rekordu zadania `G3S_HamlarApple` w tych próbach. Zmiana liczby przedmiotów ani PD nie dowodzi wykonania zadania. Nadal potrzebna jest obserwacja rozmów i oddania jabłka w czystej grze.

### Światło otoczenia po użyciu pędzla — 27 grudnia 2026 r.

**Wniosek.** Można policzyć przybliżoną zmianę alfy i odczytać ją po złożeniu XLMP w pamięci. Wyniki na oryginalnym terenie są zbyt nierówne, żeby włączyć taki zapis do eksportu. W tej serii sprawdzono pliki i symulację bez uruchamiania gry.

**Co pokazuje Studio.** Wybierz **Narzędzia → Oświetlenie → Porównaj przed i po → Próbny XLMP w pamięci**. W CLI użyj `query lighting` i odczytaj `cells[].trialXLMP.ambient`. Studio porównuje pierwotną alfę z niezależnym oszacowaniem, a potem dodaje do oryginału różnicę symulacji po i przed zmianą. Ogranicza wynik do 0–255 i ponownie odczytuje wszystkie wartości alfa z próbnego pliku. Zgodność z oryginałem opisuje stan **przed** zmianą. Wielkość korekty nie jest miarą jej dokładności.

**Metoda.** W czystym G3 wśród 1 931 561 wierzchołków znaleziono 21 138 pozycji o różnych wartościach alfy. Przy porównaniu pozycji i normalnej pozostały 24 niejednoznaczne grupy. Dla każdej unikatowej pary pozycji i normalnej objętej próbą Studio śledzi 256 kierunków na półkuli odsuniętej o 1 cm od powierzchni. Uwzględnia sąsiednie komórki terenu i wymienia zmienione trójkąty w pamięci. Na próbie GOG z 604 punktami dobrano zasięg 200 m, wagi proporcjonalne do cosinusa kąta z normalną podniesionego do potęgi 0,6 i skalę 77,4. Od 255 odejmowany jest ważony udział zasłoniętych kierunków pomnożony przez skalę. To model empiryczny. Nie ustalono algorytmu, którym twórcy gry przygotowali teren.

**Kontrola poza zbiorem użytym do doboru parametrów.** Uruchomiono `python -B test_lighting.py --ambient` z `GOTHIC3_DIR` ustawionym kolejno na czysty GOG i kopię dla Adanosa. Wybrano do 64 unikatowych par na komórkę z ustalonym ziarnem 42. Wyniki w obu kopiach były identyczne. W tabeli podano wyniki dla jednej kopii, bez podwajania próby ze wspólnych zasobów.

| Region | Komórki | Punkty | Błąd ≤ 1 | Błąd ≤ 8 | Średni błąd bezwzględny | Maksymalny błąd |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Myrtana | 7 | 369 | 120 | 272 | 7,30 | 47 |
| Nordmar | 3 | 148 | 7 | 104 | 8,21 | 40 |
| Varant | 10 | 432 | 184 | 378 | 3,82 | 28 |
| Łącznie | 20 | 949 | 311 | 754 | 5,86 | 47 |

**Próba pędzla.** `python -B test_lighting.py --preview` podnosi grunt w Ardei i wyrównuje teren w Gocie wyłącznie w pamięci. Poniższe liczby obejmują indeksy ze zmianą pozycji lub normalnej. Sąsiednia komórka 244 zachowała alfę z XCMSH.

| Instalacja i komórka | Zgodność przed edycją ±1 | Średni błąd | Maksymalny błąd | Zmienione wartości w próbie | Największa korekta |
| --- | ---: | ---: | ---: | ---: | ---: |
| GOG, Ardea 155 | 97/104 | 0,91 | 2 | 35 | 2 |
| Adanos, Ardea 155 | 96/104 | 0,95 | 2 | 34 | 2 |
| GOG, Gotha 243 | 0/88 | 10,53 | 13 | 86 | 29 |
| Adanos, Gotha 243 | 0/88 | 10,53 | 13 | 86 | 29 |

W Ardei obie kopie miały identyczny źródłowy XLMP i takie same pozycje oraz normalne 104 badanych wierzchołków. Spośród 16 sprawdzonych komórek geometria różniła się w 131, 154 i 155. Po podstawieniu w pamięci samej geometrii 155 z kopii Adanosa do danych GOG odtworzono wszystkie cztery różnice oszacowanej alfy. Jedna przekroczyła tolerancję ±1. Podstawianie osobno 131 i 154 pozostawiło wynik GOG bez zmian.

**Ciemne miejsca.** Model nie schodzi poniżej 178. W próbie kontrolnej 38 ciemniejszych punktów leżało w komórce 374 Myrtany, a 20 w komórce 33 Nordmaru. W obu instalacjach pełny odczyt strumienia 5 XCMSH wykazał 108 878 takich wierzchołków w 185 komórkach. W Myrtanie było ich 45 422, w Nordmarze 56 264 i w Varancie 7192. Panel ostrzega o takich punktach w obszarze próby. W CLI ich liczbę podaje `belowRange`.

**Ograniczenia i dalsza próba.** W dodatkowej próbie na GOG zmiana samej funkcji przeliczającej widoczność nie rozwiązała problemu. Na GOG w komórkach 92, 93, 33 i 77 Nordmaru sprawdzono po 96 pozycji z normalnymi. W komórce 92 dla 12 punktów wszystkie 256 promieni napotkało teren w zasięgu 200 m. Oryginalna alfa wynosiła od 111 do 208, podczas gdy model daje wtedy zawsze 178. W punktach o skrajnych wartościach alfy średnia odległość pierwszego trafienia wynosiła odpowiednio 6,9 m i 8,3 m. Dla całej dwunastki korelacja tej średniej z alfą wyniosła 0,35. Tak mała próba nie rozstrzyga, jak należy ważyć odległość. Warto sprawdzić, czy trafienia tuż przy powierzchni wynikają z odsunięcia początku promieni lub z przecinających się ścian. Obliczenia pomijają budynki i roślinność. Korekta nie obejmuje nieruszonych wierzchołków, przebudowanych siatek ani osobnych zmian CStat. Przy niezgodnej alfie XCMSH i XLMP Studio pomija próbę i wyświetla ostrzeżenie. Nadal nie potwierdzono poprawności oświetlenia po zmianie w żadnym silniku.

### Omijanie blokad XNAV w Ardei — 27 grudnia 2026 r.

**Test plików i symulacji.** W czystym G3 z GOG i w kopii Adanosa odczytano po 795 wpisów `NegZone`. Studio przypisało 784 wielokąty do 154 stref. Pominęło 11 wpisów bez przypisanej strefy, w tym 2 z mniej niż trzema punktami. Przy kontroli eksportu sprawdza także zachowanie pierwotnych identyfikatorów, przypisań i współrzędnych.

**Próba do powtórzenia.** Uruchom `python -B test_native_navigation.py --integration` po ustawieniu `GOTHIC3_DIR` na katalog wybranej gry. Test tworzy archiwum w pamięci. Maska wykluczająca w punkcie (88775, 5123, −11081) ma promień 350 cm. Punkty A (88155, 5123, −11081) i B (89395, 5123, −11081) leżą w tej samej strefie.

| Instalacja | Liczba blokad przed i po eksporcie | A → B i B → A przed zmianą | A → B i B → A po zmianie |
| --- | --- | --- | --- |
| Klasyczny Gothic 3 z GOG | 795 → 796 | 12,400 m | 15,048 m |
| Adanos | 795 → 796 | 12,400 m | 15,048 m |

Po ponownym odczycie XNAV linia trasy omijała wnętrze dodanej blokady w obu kierunkach. Test uwzględnia tolerancję 0,01 cm przy granicy. Oba końce pozostały na miejscu. W próbie syntetycznej blokada pod mostem pozostawiła przejście górą. Pełna przegroda wymusiła obejście przez sąsiednią strefę, a zablokowanie wejścia odcięło tę drogę.

**Jak sprawdzić wynik w Studio.** Na mapie 2D włącz „Strefy AI”. Czerwień oznacza blokady z wczytanego świata. Po zapisaniu maski z włączonym XNAV ustaw A i B i wybierz „Porównaj z projektem”. Fiolet oznacza nowe blokady z porównania. W edytorze 3D włącz „Sieć AI”, aby obejrzeć obrysy oraz trasę pierwotną (niebieska przerywana) i po eksporcie (złota). Jeśli A lub B leży w blokadzie, Studio wskaże literę punktu i odległość od granicy. W teście `test_map.py` dla obu instalacji cel w Ishtar wymagał przesunięcia o 34,8 m.

**Regresja.** `test_native_navigation.py` odrzuca też ucięty wpis, zduplikowany identyfikator blokady i niezgodną liczbę rekordów. Przeszły testy porównania tras w CLI i rysowania w 3D (`test_cli.py`, `test_viewport.js`) oraz testy odczytu zapisów i wdrażania na danych testowych (`test_game_saves.py`, `test_deployment.py`).

**Pozostaje próba w grze.** Symulacja obchodzi wielokąty w granicach przypisanej strefy. Wybiera kolejność wejść na podstawie odległości w linii prostej i zachowuje osie istniejących ścieżek. Dopuszcza ruch po krawędzi bez dodatkowego zapasu na szerokość NPC. Ta próba pomijała `NegCircle`, przeszkody ruchome i decyzje silnika. Osobną próbę z włączonym NegCircle opisano wyżej. W obu wersjach trzeba jeszcze zaobserwować obejście przeszkody oraz osobno przejście NPC przez nową strefę w obu kierunkach.

### Test zadania po eksporcie i dzienniki rozmów — 27 grudnia 2026 r.

**Próba na plikach.** Studio odczytało istniejący projekt `Przyklad_Ardea`, przygotowało warstwy bez instalacji i wczytało je do nowego indeksu gry przed plikami luźnymi. Test porównał wszystkie zmienione rekordy z projektem. Dla klasycznego G3 sprawdził również obie rozmowy w `compiledinfos_G3_World_01.bin` oraz tytuł i kwestie PL/EN w `stringtable.bin`.

| Źródło i polecenie przy ustawionym `GOTHIC3_DIR` | Warstwy odczytane w pamięci |
|---|---|
| Czysty GOG w `V:\TestyG\Gothic 3`, `python -B test_compatibility.py --ardea classic` | `Strings.mod`, `Quests.mod`, `Infos.mod`, `Projects_compiled.mod` |
| Kopia dla Adanosa w `V:\RisenDev\Gothic 3`, `python -B test_compatibility.py --ardea adanos` | `Strings.m06`, `Quests.m02`, `Infos.m05` |

**Symulacja po ponownym odczycie.** W obu kopiach i obu językach rozmowa `G3S_HamlarApple_Start` rozpoczęła zadanie bez naliczenia PD. Bez jabłka symulator blokował `G3S_HamlarApple_Finish`. W wariancie z jednym jabłkiem wyświetlił cztery kwestie z obu rozmów, odjął jedną sztukę, przyznał 100 PD i zablokował ponowne wykonanie. Zawartość pliku projektu oraz lista, rozmiary i czasy modyfikacji plików Data pozostały bez zmian.

**Dane z istniejących zapisów.** Panel **Narzędzia → Zapisy gry** i `save-check` pokazują dziennik zadania. CP przechowuje klucze rozmówcy i tekstu. Studio dopisuje bieżące tłumaczenie projektu. W zapisach CP 1.75.20108.14 sprawdzono 9063 rekordy zadań, 23 438 wpisów dziennika i 93 718 wierszy tabeli dialogów w dziewięciu plikach. Są to sumy z powtórzeniami między zapisami. Raport porównuje siedem pól definicji zadania z projektem i odróżnia surowe flagi 0 i 1 od nieobecności dialogu w tabeli.

W czterech zapisach CP zadania `Hamlar_gotoReddock` wszystkie sprawdzane pola były zgodne z indeksem GOG. Liczba wpisów dziennika wynosiła kolejno 0, 4, 4 i 4. Flaga `FILLER937` zmieniła się z 0 na 1 przy drugim zapisie, `FILLER938` przy trzecim. Wtedy również kod stanu zmienił się z 1 na 2. Flaga `FILLER936` pozostała zerowa mimo niezerowego stanu zadania. Na podstawie jednej flagi nie można potwierdzić całej rozmowy.

W dwóch zapisach Adanosa dla `Ardea_Revolution` odczytano po trzy polskie kwestie Hamlara i ID `FILLER65` na listach `given_infos` i `logged_infos`. Poprawiono odczyt UTF-8 przy jednoczesnym występowaniu jednobajtowych znaków w nazwie innego zadania. Sumy SHA-256 sześciu plików testowanych przez CLI pozostały zgodne po odczycie. `test_game_saves.py` i `test_viewport.js` sprawdzają też rozbieżności z projektem, uszkodzone rekordy i prezentację w obu językach.

**Pozostaje próba w grze.** Żaden z tych zapisów nie dokumentuje działania `G3S_HamlarApple`. Trzeba sprawdzić w klasycznym G3 faktyczną dostępność rozmów, zmianę stanu, oddanie jednej sztuki i nagrodę. Przy kolejnej próbie warto zebrać trzy zapisy z tej samej rozgrywki, przed przyjęciem, po przyjęciu i po oddaniu jabłka. W tej serii nie uruchamiano gry ani nie zmieniano aktywnego wdrożenia terenu w kopii QA.

### Kierunki światła i próbna przebudowa XLMP — 27 grudnia 2026 r.

**Stan przed próbą alfy.** Studio potrafi zbudować w pamięci strumienie kolorów i kierunków dla siatki po edycji oraz ponownie odczytać strukturę XLMP. Panel **Narzędzia → Oświetlenie** i CLI `query lighting` pokazują rozmiar, liczbę grup i liczbę wierzchołków w `trialXLMP`. Alfa pochodzi ze strumienia 5 siatki XCMSH. Późniejszy eksperyment dla pędzla opisuje sekcja „Światło otoczenia po użyciu pędzla”. Eksport pomija próbne XLMP. Przy zgodnej geometrii nadal można przenosić istniejące próbki po zmianie materiałów i UV.

**Format i kierunki.** W obu instalacjach ponowne złożenie oryginalnych RGB i kierunków z alfą z XCMSH odtworzyło bajt po bajcie 782 z 782 plików, łącznie 1 931 561 wierzchołków na instalację. Osobno sprawdzono zapis próbnych barw i wektorów po podziale trójkąta w Ardei, zmianie materiału i utworzeniu dodatkowej grupy w pamięci (`python -B test_landscape.py`). Weryfikacja formatu nie dowodzi poprawności wyliczonych cieni.

Przy obliczaniu kierunku od podstaw Studio sumuje kierunki źródeł padających na przednią stronę powierzchni z wagami zależnymi od zasięgu, przed nałożeniem cienia. Dla 20 931 oświetlonych punktów GOG z dwoma aktywnymi źródłami i co najmniej jednym źródłem z cieniem ten wariant odtworzył 20 655 kierunków. Ważenie widocznością dało 11 432 dopasowania nawet przy wyborze najkorzystniejszej pary poziomów zgodnej ze znanym RGB. W ocenie kierunków obowiązuje iloczyn skalarny powyżej 0,999999. Pominięto brak kierunku po stronie symulacji, jeśli oryginał zawierał w tym punkcie (0, 0, 0) lub (1, 0, 0).

| Indeks świata, balans standardowy | Odtworzone kierunki | Niezgodne |
|---|---:|---:|
| Czysty GOG | 131 833 / 132 036 | 203 |
| Kopia dla Adanosa na V | 131 668 / 132 426 | 758 |

**Świątynia Mora Sul.** Po sprawdzeniu wszystkich źródeł warstwy `g3_varant_01_morasul_temple_lights_01.lrentdat` w obu instalacjach znaleziono 1386 punktów, na które padałoby tylko światło z tej warstwy. Wszystkie miały czarne RGB i wektor (1, 0, 0). W kolejnych 438 punktach z innymi źródłami wszystkie zapisane kierunki odpowiadały sumie po pominięciu świątyni. Podgląd pomija 91 lamp tylko dla tej nazwy i sumy SHA-256 `2520cdf30ef95a17fead9a8df97d9d6ece8c5b1b9896691fe3c1a1bd49039319`. Zmodyfikowana warstwa pozostaje w obliczeniach. Raport wymienia pominiętą warstwę w `excludedFromBake`. To pomiar oświetlenia terenu w oryginalnych plikach. Nie ustalono aktywności lamp podczas rozgrywki.

**Filtr cieni.** Na GOG do wyboru układu promieni wzięto co piąte źródło z testu pojedynczej lampy z cieniem. W 12 455 punktach poprzedni filtr odtworzył 9937 próbek, a przybliżenie obrotów wokół dwóch stałych przekątnych XY dało 10 984 dopasowania. Studio stosuje rozstaw do 12 cm, odsunięcie głębokości 25 cm i wagę 1/4 dla każdej próbki. Starsze wyniki z rozstawem 7 cm poniżej opisują stan przed tą zmianą.

**Porównanie filtra z poprzednim wariantem.** Uruchomiono `python -B test_lighting.py --clean --shadows` dla GOG i `python -B test_lighting.py --shadows` dla kopii Adanosa. Dla porównywalności ten test liczy wszystkie odczytane lampy, w tym 91 ze świątyni. Obejmuje wierzchołki w zasięgu jednego źródła z cieniem, o przewidywanej wartości bez cienia powyżej 1,5 na najsilniejszym kanale. Tolerancja to 1 na każdym kanale RGB. Pełny zbiór GOG zawiera również punkty użyte do dopasowania filtra. Kopie współdzielą oryginalne zasoby.

| Źródło | Badane punkty | Poprzedni filtr | Nowy filtr | Poprawa liczby dopasowań |
|---|---:|---:|---:|---:|
| Czysty GOG | 54 934 | 44 924 (81,8%) | 49 289 (89,7%) | 4365 |
| Kopia dla Adanosa na V | 53 729 | 43 832 (81,6%) | 48 097 (89,5%) | 4265 |

W odrębnym teście `python -B test_lighting.py --temple` na siedmiu komórkach Varantu nowy filtr z uwzględnieniem lamp świątyni odtworzył 574 z 1824 kolorów. Po pominięciu rozpoznanej warstwy zgodność wzrosła do 1816 z 1824 w obu instalacjach. Żaden wcześniej zgodny kolor w tej próbie nie przekroczył tolerancji po zmianie. Test sprawdza też układ strumieni w 782 plikach i kierunki dla całego terenu.

**Próby pędzla i przesunięcia magazynu.** Dla poniższych prób `python -B test_lighting.py --preview` oraz `python -B test_lighting.py --preview building` wykorzystują takie same współrzędne jak we wcześniejszych pomiarach. Zgodność porównuje symulację stanu przed zmianą z oryginalnym XLMP. Pierwsza kolumna RGB pomija punkty czarne w obu wariantach. Druga obejmuje tylko wierzchołki ze zmianą symulowanego koloru większą niż 1 na dowolnym kanale.

| Próba | Zgodność RGB | Zgodność RGB w punktach zmiany | Zgodność kierunku | Próbny XLMP po edycji |
|---|---:|---:|---:|---:|
| Ardea 155, podniesienie gruntu | 1119/1318 | 13/15 | 3004/3004 | 6 grup, 219 656 B |
| Gotha 243, wyrównanie | 5901/6692 | 301/348 | 9903/9904 | 9 grup, 407 237 B |
| Gotha 244, cień na sąsiedniej komórce | 1534/1794 | 153/176 | 2277/2277 | 8 grup, 212 614 B |
| Ardea 155, przesunięcie magazynu | 1119/1318 | 13/16 | 3004/3004 | 6 grup, 219 656 B |

W obu kopiach próba zmiany nazwy lampy w warstwie świątyni w pamięci przywróciła do obliczeń wszystkie 91 źródeł. Test porównujący grupowanie promieni z osobnymi partiami po 128 kierunków dał zgodne odległości dla 4111 promieni i 270 trójkątów. Współrzędne i wyniki panelu sprawdzono w testach Node w obu językach.

**Ograniczenia.** Osiem pozostałych błędów w Varancie oraz tysiące niezgodnych kolorów w szerszej próbie wykluczają traktowanie tego filtra jako dokładnego odtworzenia oryginału. Nie znamy rzeczywistych macierzy próbkowania ani rozdzielczości map cieni użytych przy tworzeniu gry. Testy obejmują pliki i symulacje. Nie uruchamiano silników, nie instalowano próbnych danych i nie potwierdzono wyglądu scen po zmianach.

### Pozycje NPC i stany zadań w zapisach gry — 27 grudnia 2026 r.

**Zmiana w Studio.** Panel **Narzędzia → Zapisy gry** i polecenie `save-check` odczytują pozycję NPC według GUID, kod stanu zadania oraz liczniki. Mapa wskazuje współrzędne z zapisu. Strefy są dopasowane do obrysów XZ z aktualnego indeksu Studio, bez sprawdzania piętra ani przebiegu drogi. Pomiar między kolejnymi pozycjami przerywa się przy braku pozycji lub informacji o śmierci NPC. Adanos wymaga tej samej rozgrywki, zestawu warstw i balansu. Dla CP pochodzenie i kolejność zapisów trzeba sprawdzić samodzielnie.

**Odczyt istniejących plików bez uruchamiania gry.** Przeszukano 9 zapisów CP 1.75.20108.14 i 6 zapisów Adanosa w wersji formatu 3. Żaden nie zawierał rekordu `G3S_HamlarApple`. Osobno sprawdzono CLI dla Hamlara i zadania `Hamlar_gotoReddock`. Sumy SHA-256 ośmiu użytych w tej próbie plików pozostały bez zmian.

| Źródło indeksu świata | Zapisy | Kod stanu | Pozycje Hamlara |
|---|---|---|---|
| Czysty GOG, `V:\TestyG\Gothic 3` | 4 archiwalne CP z 29 sierpnia, ze 118 warstwami w indeksie zapisu | 1 → 1 → 2 → 2 | 4 pozycje, odległości 0,244 m, 1,568 m i 0 m |
| Kopia dla Adanosa, `V:\RisenDev\Gothic 3`, balans alternatywny | 4 z jednej rozgrywki z 27 grudnia | 0 we wszystkich | Pierwsza pozycja dostępna, trzy dalsze rekordy bez `feet` |

W obu próbach licznik wynosił 0. Dostępne pozycje leżały w obrysie tej samej strefy Ardei. Testy syntetyczne objęły też uszkodzone dane, niejednoznaczne nazwy, mieszanie rozgrywek, obsługę żądania w aplikacji oraz przekazanie pozycji z panelu do mapy w PL i EN.

**Pozostaje do potwierdzenia w grze.** Czysty GOG dostarczył indeks obiektów. Pochodzenie archiwalnych zapisów CP z tej instalacji pozostaje niepotwierdzone. Dla `Przyklad_Ardea` trzeba sprawdzić rozmowę przed przyjęciem zadania, po przyjęciu i po oddaniu jabłka oraz porównać dziennik z zapisami. Pojedyncze pozycje nie dowodzą, że NPC przeszedł nową ścieżką w obu kierunkach lub ominął przeszkodę. Potrzebna jest obserwacja ciągła w obu silnikach.

### Cienie poza edytowanym terenem — 27 grudnia 2026 r.

**Zmiana w Studio.** Podgląd w **Narzędzia → Oświetlenie** i `query lighting` uwzględnia komórki gruntu bez zmian geometrii. Studio sprawdza, które statyczne światła z włączonym cieniem sięgają do starego lub nowego obrysu przeszkody. Następnie dla komórek w zasięgu tych świateł porównuje oświetlenie przed edycją i po niej. W `neighborsChecked` wymienia wszystkie dodatkowo sprawdzone komórki. Wyniki z `neighbor=true` wskazują zmianę przekraczającą 1 na przynajmniej jednym kanale RGB. Przycisk **Pokaż na mapie** ustawia punkt największej różnicy. Podgląd działa również po zmianie samego modelu CStat.

**Wyniki symulacji na plikach.** Czysty GOG w `V:\TestyG\Gothic 3` i kopia dla Adanosa w `V:\RisenDev\Gothic 3` dały te same liczby. Ostatnia kolumna sprawdza, w ilu punktach z przewidywaną zmianą model odtwarza oryginalne XLMP przed edycją z tolerancją 1 na każdym kanale.

| Próba | Komórka | Oświetlone przed → po | Zmiana RGB | Zgodność przed edycją |
|---|---|---:|---:|---:|
| Gotha, podniesienie gruntu | 243, edytowana | 6567 → 6475 | 348 | 209/348 |
| Gotha, ten sam pędzel | 244, bez edycji | 1757 → 1726 | 175 | 89/175 |
| Ardea, przesunięcie magazynu | 155, bez edycji | 1272 → 1278 | 18 | 7/18 |

1. `python -B test_lighting.py --preview` łączy próbę Ardei opisaną poniżej z wyrównaniem terenu w Gothcie w (35057, 6670, 47766) cm do Y = 7000 cm, promień 263 cm, moc 100. Sam pędzel w Gothcie zmienił w pamięci wyłącznie XCMSH i XNVMSH komórki 243. W komórce 244 największą różnicę wykryto w (35287,7 / 6637,3 / 47627,0) cm. Początkowe RGB (89, 69, 48) zgadzało się z XLMP. Prognoza po edycji to (0, 0, 0).
2. `python -B test_lighting.py --preview building` przesuwa magazyn `g3_myrtana_ardea_house_storage_01.xlmsh` o +500 cm w X i −320 cm w Z. Nie używa pędzla. W punkcie (90510,3 / 4811,8 / −13200,1) cm przewiduje zmianę z RGB (27, 21, 14) na (106, 82, 57). Oryginał XLMP zawiera (0, 0, 0), więc w tym punkcie obliczenia są niepewne już przed edycją.

**Pozostaje do sprawdzenia.** Wyniki potwierdzają propagację w symulacji Studio. Odtworzenie filtra cieni i zapis zgodnych danych XLMP pozostają otwarte. Test interfejsu w Node sprawdził wybór punktu na mapie w obu wersjach językowych na danych testowych. Nie uruchamiano gry ani nie zmieniano projektów i instalacji.

### Podgląd światła po zmianie gruntu — 27 grudnia 2026 r.

**Funkcja w Studio.** Po zapisaniu edycji terenu wybierz **Narzędzia → Oświetlenie → Porównaj przed i po**. Odpowiednikiem w CLI jest `query lighting`. Studio porównuje modele terenu w pamięci, uwzględniając cienie od terenu i statycznych modeli CStat. Przy szacowaniu cienia używa czterech promieni na punkt i źródło. Identyczne źródła liczy raz. Podgląd i eksport sprawdzają te same zapisane sumy kontrolne plików terenu. Eksport nie zapisuje oszacowanych kolorów w XLMP.

**Ardea.** W `python -B test_lighting.py --preview` pędzel podnosi grunt wokół (90673, 5445, −14665) cm, z promieniem 14 m i mocą 70. Komórka 155 ma 13 709 wierzchołków. Zgodność porównuje symulację źródłową z XLMP przed edycją, z tolerancją 1 na kanał RGB. Pierwszy wskaźnik pomija punkty czarne w obu wariantach. Drugi obejmuje wszystkie punkty, dla których prognoza zmieniła się o więcej niż 1 na przynajmniej jednym kanale, w tym początkowo czarne.

| Instalacja | Oświetlone przed → po | Zgodność z XLMP | Punkty ze zmianą RGB | Zgodność w tych punktach przed edycją |
|---|---:|---:|---:|---:|
| Czysty GOG | 1272 → 1277 | 934/1334 | 17 | 9/17 |
| Kopia dla Adanosa na V | 1272 → 1277 | 934/1334 | 17 | 9/17 |

Największa przewidywana zmiana wystąpiła przy XYZ (90610,8 / 4865,4 / −14386,1) cm. Zapisany i przewidywany początkowy kolor wynosił RGB (0, 0, 0). Po podniesieniu terenu symulacja zwróciła (110, 88, 59). Brak pomiaru tego punktu w grze po zmianie.

**Zapisany projekt.** `python -B app.py cli --game "V:\TestyG\Gothic 3" -p Adanos_World_Test query lighting` uwzględniło dwie warstwy CStat i trzy komórki (131, 154 i 155). Przy zmianach zapisanych w tym projekcie nie stwierdzono zmiany RGB przekraczającej 1 w żadnej z nich. SHA-256 pliku projektu przed i po próbie był identyczny. Na kopii z już wdrożonym modem wcześniejsza kontrola odrzuciła powtórzony GUID. Nie wycofywano wdrożenia. Podgląd na danych tej kopii przetestowano osobno na pędzlu w pamięci.

**Powtarzające się źródła z cieniem.** W `test_lighting.py --shadows` warunkiem wyboru punktu było jedno odrębne źródło w zasięgu po zliczeniu powtórzeń raz oraz najsilniejszy kanał bez cienia powyżej 1,5. W obu instalacjach z modami pozostało 19 grup świateł i 1358 próbek. Test obu wariantów wykorzystywał te same promienie. Pełna suma dała 476/1358 zgodnych próbek, pojedyncze zliczanie 1119/1358. Wynik poprawił się dla 662 punktów i pogorszył dla 19. W czystej instalacji nie ma takich par. Niezależny test jednej lampy z cieniem na GOG po przeniesieniu wspólnego kodu do `lighting.py` nadal daje 44 924/54 934. Te miary mają różne zbiory odniesienia.

**Sektory.** `Silden_Citizen.secdat` w obu instalacjach z modami zawiera jedną nazwę i odwołania do indeksów 0 i 1. Po poprawce Studio odczytuje aktywne powiązanie `Silden_Citizen.lrentdat`, pomija nieistniejącą nazwę `.node` i zgłasza jej indeks w **Narzędzia → Sektory** oraz `sectors.unresolved`. Plik moda nadal zawiera błąd. Odczyt katalogów dał 2459 warstw na GOG i po 2550 na V i Steam, bez odrzuconych plików SECDAT. W każdej z dwóch instalacji z modami pozostało jedno niepełne powiązanie.

**Ograniczenia.** Podgląd pomija SpeedTree, przezroczystości, ruchome przeszkody i światło dzienne. Po przebudowie siatki pomija różnice RGB między indeksami. Nie wyznacza nowego kanału alfa ani kierunków do zapisu XLMP. Rzeczywisty wybór warstw po zmianie stanu Gothy pozostaje nieznany. Nie uruchamiano gry.

### Ardea — porównanie tras XNAV na plikach 27 grudnia 2026 r.

**Zakres testu.** `python -B test_native_navigation.py --integration` utworzył archiwa w pamięci, sprawdził zawartość `Projects_compiled.m0x` i ponownie odczytał zmienione warstwy `.node` oraz `NavigationMap.xnav` na tle pozostałych stref i ścieżek. Współrzędne w cm to A (87969, 5144, −10158), B (87671, 5110, −10002) i C (87375, 5093, −9844). Do sieci dodano strefę B oraz ścieżki A–B i B–C.

| Dane wejściowe | A → C przed zmianą | A → B → C po zmianie | C → B → A po zmianie | Odstęp końców od sieci |
|---|---:|---:|---:|---:|
| Czysty GOG w `V:\TestyG\Gothic 3` | 6,869 m | 6,742 m | 6,742 m | 0 / 0 m |
| Kopia z modami dla Adanosa w `V:\RisenDev\Gothic 3` | 6,869 m | 6,742 m | 6,742 m | 0 / 0 m |

W obu próbach symulacja wybrała identyfikatory nowych ścieżek w oczekiwanej kolejności w obu kierunkach. Kontrolne wyznaczenie trasy na pierwotnej sieci dało ten sam wynik co przed podglądem. Bez sztucznej przeszkody nie wykryto wyjścia poza Recast. Osobny test syntetyczny potwierdził rozpoznanie krótszej istniejącej drogi omijającej nową strefę.

**Przeszkody.** Studio próbkuje dojścia A i B, ścieżkę oraz przejście przez wspólną strefę co najwyżej co 5 cm. Przy sztucznym pniu szerokości 50 cm w obu kopiach wykryło wyjście poza Recast na dojściu A w pobliżu (87937,0 / 5144,6 / −10108,0) cm. To ostrzeżenie o możliwym skrócie przy przeszkodzie. Margines siatki może wykraczać poza obrys pnia. W teście zmiany gruntu i maski na obu kopiach zabrakło modeli tarcz `g3_armor_shield_tower_03.xcmsh` i `g3_armor_shield_tower_05.xcmsh`.

**Odtworzenie.** Po zapisaniu dwóch połączeń w projekcie włącz XNAV i na mapie 2D porównaj A z C przyciskiem **Porównaj z projektem**. W CLI użyj `navigation preview --start 87969 5144 -10158 --end 87375 5093 -9844`. Pola `comparison`, `routeChecks` i `connections[].offMeshCm` pokazują warianty trasy, zgodność z projektem w obu kierunkach oraz miejsca wymagające kontroli.

**Pozostaje próba w grze.** Ten wcześniejszy test połączeń pomijał blokady stref. Osobną próbę z maską opisano w sekcji „Omijanie blokad XNAV w Ardei”. W obu silnikach trzeba zaobserwować wejście NPC do B i wyjście z B w obu kierunkach oraz obejście rzeczywistej przeszkody. Samo dotarcie do C nie rozstrzyga, czy NPC skorzystał z nowego przejścia.

### Gotha — powtarzające się światła i zgodność z XLMP 27 grudnia 2026 r.

`python -B test_lighting.py` porównuje teraz dwa warianty na tym samym zbiorze wierzchołków oświetlanych przez co najmniej dwa źródła bez aktywnego cienia. Wariant kontrolny liczy raz światła o identycznych współrzędnych, RGB, zasięgu i fladze `CastShadows`. Zgodność oznacza różnicę do 1 w każdym kanale RGB względem zapisanego XLMP. Każda próba objęła 782 komórki i 1 931 561 wierzchołków terenu. Opcję `--clean` zastosowano wyłącznie na GOG.

| Dane | Powtarzające się pary | Wszystkie źródła | Po zliczeniu powtórzeń raz | Poprawa / pogorszenie |
|---|---:|---:|---:|---:|
| Czysty GOG | 0 | 299/300 | 299/300 | 0 / 0 |
| Kopia dla Adanosa na V | 26 | 301/403 | 402/403 | 101 / 0 |
| Steam z modami | 26 | 301/403 | 402/403 | 101 / 0 |

W obu instalacjach z modami wszystkie pary wskazują na `g3_myrtana_01_outdoor_gotha_dynamic_objects_01_shyb.node` oraz `g3_myrtana_01_gotha_reb.node`. W kopii na V pierwsza warstwa ma status aktywny. Dla drugiej brak dopasowania w odczytanych SECDAT. W każdej z tych warstw 25 z 26 powtarzających się źródeł ma włączone cienie. Dla obu kopii z modami pozostał błąd odczytu `silden_citizen.secdat`.

**Ograniczenia.** Wynik wskazuje na możliwe podwójne zliczenie światła Gothy w symulacji. Nie ustala, które warstwy silnik aktywuje po zmianie stanu miasta. Brakuje wyjaśnienia jednego punktu w każdej próbie. Wariant kontrolny dotyczy tylko sumy RGB przy wielu źródłach bez aktywnego cienia. Nie przeliczano tą metodą cieni. Późniejszy pomiar widoczności opisano w sekcji „Podgląd światła po zmianie gruntu”. Studio zachowuje wszystkie źródła w danych. Testy nie zapisują XLMP i nie uruchamiają gry.

### Adanos 1.3.1 — pomiar w silniku 27 grudnia 2026 r.

**Wynik.** W osobnej kopii GOG w `V:\RisenDev\BeliarQA` silnik 1.3.1 (1e5bb572) wykonał dwie zakończone sesje z limitem trzech klatek każda. Pierwsze wywołanie z istniejącym folderem wyjściowym zakończyło się przed wczytaniem gry. Do właściwych pomiarów użyto nowych katalogów wynikowych. Projekt `BeliarArdeaGround` zmienia grunt w promieniu 9 m przy (87671, 5110, −10002). Oba pomiary korzystały z tego samego katalogu `User\AppData\Local\Adanos\NavmeshCache` w kopii QA.

| Pomiar | Dziennik w BeliarQA | Wielokąty NPC | Budowa NPC | Wysokość NavMesh w środku |
|---|---|---:|---:|---:|
| Baza z 26 grudnia, inna pamięć | `base\viewer.log` | 464 794 | 145,959 s | 5118,19 cm |
| Grunt podniesiony o 90 cm | `raised-same-cache\capture\viewer.log` | 464 788 | 143,957 s | 5204,74 cm |
| Powrót do bazowego gruntu przy pozostawionej siatce podniesionego terenu | `base-after-raised\viewer.log` | 464 794 | 73,543 s | 5118,19 cm |

**Co potwierdza automatyczną odbudowę.** Przed ostatnim uruchomieniem w katalogu były wyłącznie pliki nowego gruntu dla ludzi, dużych stworzeń i zasięgu światła. Na czas tej próby w kopii QA zmieniono nazwę `_compiledMesh.mod`. Silnik nie zamontował tej warstwy, zgłosił `built` i zapisał oddzielne pliki. Stara siatka ludzi pozostała bez zmian. SHA-256 odtworzonej siatki ludzi i osobno siatki dużych stworzeń zgadzają się z bazą z 26 grudnia. Po zakończeniu przywrócono nazwę warstwy i zweryfikowano jej SHA-256 oraz projekt względem manifestu wdrożenia. Sprawdzono reakcję na wyłączenie warstwy. Zakres pracy wewnętrznej silnika przy budowie poszczególnych kafli pozostaje nieznany.

**Geometria i symulacja.** Spośród 11 261 zapisanych kafli ludzi tylko `151,101,0` zmienił powierzchnię (270 trójkątów przed podniesieniem, 284 po nim). Wysokość zmieniła się o 86,55 cm. Kafle `150,101,0`, `151,102,0` i `152,101,0` miały inne dane binarne przy identycznej geometrii. Detour wyznaczył drogę A–C o długości 6,733 m w obu kierunkach na bazie i 6,752 m po podniesieniu terenu. Nie obserwowano NPC na tej trasie. Wcześniejsze sesje kopii z modami porównane przez `--all-tiles` dały 9 zmian powierzchni i 9 pozostałych różnic wśród 12 887 kafli.

**Zasięg światła dziennego.** Dzienniki potwierdzają przeliczenie `Daylight reach`. W bazie odczytano 125 067 bloków, po podniesieniu gruntu 125 066. Po dopasowaniu współrzędnych zmieniło się sześć bloków, a blok (−4, −1, 1) zniknął. Oba pomiary bazowe mają identyczne dane wszystkich bloków mimo różnej kolejności w pliku. Jest to mechanizm Adanosa. Pozostaje ustalić sposób zapisu cieni w XLMP klasycznej gry. We wspólnej pamięci instalacji z modami brakowało starszego pliku z 125 292 blokami. Dwie sesje z 125 300 blokami przypisano do tego samego pliku.

Powtórzenie analizy zapisanych danych z katalogu Studio bez uruchamiania gry

```powershell
$qa = 'V:\RisenDev\BeliarQA'
$cache = "$qa\User\AppData\Local\Adanos\NavmeshCache"
$env:BELIAR_ADANOS_DIR = "$qa\Adanos"
python -B app.py cli --game "$qa\Gothic 3" --projects-dir "$qa\Projekty" -p BeliarArdeaGround navigation compare --before "$qa\raised-same-cache\capture\viewer.log" --after "$qa\base-after-raised\viewer.log" --before-cache "$cache" --after-cache "$cache" --all-tiles --daylight --start 87969 5144 -10158 --end 87375 5093 -9844
```

Wynik w tej kolejności pokazuje obniżenie powierzchni o 86,55 cm. `test_deployment.py` sprawdza m.in. niezgodne ścieżki, zmiany poza geometrią, zmianę danych w trakcie odczytu i niejednoznaczne bloki światła. Przeszły też `test_adanos_nav.py`, `test_cli.py` i `node test_viewport.js`.

### Wcześniejsza kontrola z 27 grudnia 2026 r. bez ponownego uruchamiania gry

**Co potwierdził silnik 26 grudnia.** Adanos 1.3.1 (1e5bb572) otworzył osobną kopię GOG w `V:\RisenDev\BeliarQA\Gothic 3`. W `base\viewer.log` widać 4591 dialogów, 570 zadań i 22 241 tekstów. Silnik zgłosił budowę nawigacji ludzi w 145 959 ms i zakończył sesję po limicie klatek. Zbudował siatkę z 464 794 wielokątami. W trybie `built` dziennik podaje pojemność 37 635 kafli (193 × 195). W pliku BIN odczytano 11 261 zapisanych kafli. Studio uwzględnia tę różnicę. Dla trybu `cache` porównuje liczbę zapisanych kafli.

**Próba po zmianie gruntu.** Projekt QA `BeliarArdeaGround` podniósł teren w komórce 155 w punkcie (87671, 5110, −10002) o 90 cm. Wysokość XCMSH zmieniła się z 5109,82 na 5199,82 cm. Studio wdrożyło wyłącznie w kopii QA warstwę `_compiledMesh.mod` (1 596 441 bajtów). W `raised\viewer.log` silnik zgłosił jej zamontowanie i rozpoczęcie pracy nad NavMesh. Dziennik urywa się na etapie materiałów. Brak wyniku budowy i końcowego pliku siatki z tej sesji. Dodatkowo pierwsza sesja użyła `BeliarQA\Local\Adanos`, a druga `BeliarQA\User\AppData\Local\Adanos`. Taki test nie potwierdza automatycznej odbudowy po zmianie terenu. Przy kolejnym teście wykorzystać ten sam katalog pamięci i zachować siatkę bazową. Nie zmieniano oryginalnej instalacji GOG ani projektów użytkownika. Przywrócono nazwy dzienników po sprawdzeniu ich zawartości.

**Weryfikacja plików i symulacji.** CLI rozpoznało pełną sesję bazową i odrzuciło porównanie z niekompletną próbą, wskazując obie przyczyny. Detour na siatce bazowej wyznaczył drogę A–C z Ardei o długości 6,733 m w obu kierunkach. Na dwóch wcześniejszych zapisanych siatkach kopii z modami odtworzono 9 zmienionych kafli i zmiany wysokości w 88 z 93 porównywalnych punktów. Droga kontrolna A–C zachowała długość 6,733 m. Dla odcinka przez zmodyfikowany grunt wyznaczono poniższe trasy. Punkty początkowe i końcowe po dopasowaniu do siatki różniły się od zadanych o mniej niż 1 cm.

| Symulacja na danych `Adanos_World_Test` | `viewer-4.log` | `viewer-1.log` |
|---|---:|---:|
| (79500, 4707, −10000) → (84500, 4817, −10000) | 50,538 m | 64,476 m |
| Kierunek odwrotny | 50,543 m | 64,479 m |
| Największe odchylenie w osi Z od linii prostej | 0,814 m | 13,186 m |

Obie starsze sesje raportują `cache`. Te pomiary pokazują zmianę przebiegu tras w symulacji. Pozostaje sprawdzić w grze ruch rzeczywistego NPC i zachowanie przy przeszkodach. Porównanie w edytorze 3D pokazuje obie linie z przełącznikiem kierunku. Wiersz poleceń zwraca ich punkty w centymetrach i oddzielne błędy dla obu kierunków.

```powershell
python -B app.py cli --game "V:\RisenDev\Gothic 3" -p Adanos_World_Test navigation compare --before viewer-4.log --after viewer-1.log --start 79500 4707 -10000 --end 84500 4817 -10000
```

**Klasyczny G3.** Na czystych danych GOG ponownie przeszły `test_compatibility.py --clean --g3dit` w obu trybach balansu, `test_landscape.py` i `test_native_navigation.py --integration`. W obu profilach g3dit wczytał 4592 dialogi po dodaniu jednego wpisu. Testy obejmują archiwa oraz symulację stref i przeszkód. W tej serii nie uruchomiono Gothic3.exe ani Adanosa. Potwierdzenie rozgrywki w klasycznym G3 pozostaje otwarte.

**Wybór dzienników.** Numery `viewer-N.log` zmieniają się po kolejnych uruchomieniach. Przed powtórzeniem polecenia sprawdź sesje w Studio. Siatki z tabeli mają 475 503 i 475 515 wielokątów. Powtórzenie z `viewer-2.log` jako drugim plikiem dało te same wyniki. Studio poprawnie oddzieliło od nich sesję Steam z 475 489 wielokątami we współdzielonym katalogu.

### Warianty miast i cienie 27 grudnia 2026 r.

**Zmiana w edytorze.** Filtr archiwów pomijał scenografię z nazwami takimi jak `G3_World_01_x55000y0z55000_CStat_Faring_Orc.node`. Studio rozpoznaje teraz również przyrostki po `_CStat` i stosuje do nich reguły SECDAT oraz Sector.List. Na kopii z Adanosem na V i na Steam było po 18 aktywnych i 18 wyłączonych wariantów dla Faring, Gothy, Geldern, Kap Dun, Montery, Silden i Trelis. W każdej kopii do edytora trafiło 14 308 obiektów z tych aktywnych warstw. Czysta gra nadal używa 2177 zwykłych warstw CStat.

**Zabezpieczenie projektów.** Zbiory wariantów orków i rebeliantów współdzielą 14 815 GUID-ów obiektów poza korzeniami hierarchii. Przy otwieraniu projektu ze źródłami `worldSources` Studio sprawdza, czy obiekt statyczny nadal należy do jednej z zapisanych warstw. Po zmianie na inną warstwę zatrzymuje odczyt i wskazuje bieżącą ścieżkę. Starsze projekty bez listy źródeł nie dają tej kontroli. Eksport informuje o zasięgu zmiany w wariancie. Stan początkowy według konfiguracji może się różnić od stanu miasta w zapisie gracza.

**Testy plików.** `python -B test_world.py --g3dit` sprawdza odczyt przez g3dit warstwy dynamicznej i zwykłej warstwy CStat. Opcja `--variants` dla obu kopii z modami dodatkowo sprawdza wybór wariantów. Test w pamięci skopiował obiekt w Faring, przesunął go o 25 cm i odczytał nowy GUID oraz położenie z jedynego pliku w archiwum, warstwy orków. Czytnik Studio sprawdził też odrzucenie przypisania tej zmiany do innej warstwy. Testy `test_release.py`, `test_cli.py`, `test_deployment.py` i `node test_viewport.js` przeszły. Nie instalowano paczek w grze.

**Próba cieni na plikach.** `python -B test_lighting.py --shadows` (na referencyjnym GOG także `--clean`) pomija sektory wyłączone w konfiguracji, w tym alternatywne stany miasta. Stąd różnica względem wcześniejszej inwentaryzacji wszystkich źródeł. W kopiach z modami `Silden_Citizen.secdat` zawiera indeks 1 przy jednej nazwie w tabeli. Test pokazuje plik w `sectorErrors`. Nie ustalono powiązań z tej uszkodzonej listy. Nie połączono identycznych wpisów świateł wyłącznie na podstawie ich parametrów.

Poniższe porównanie obejmuje wierzchołki w zasięgu dokładnie jednego światła z włączonym cieniem, dla których przewidywany najjaśniejszy kanał bez cienia przekracza 1,5. Zgodność oznacza błąd najwyżej 1 w każdym z trzech kanałów. Wszystkie trzy metody porównano na tych samych punktach w obrębie danej instalacji.

| Instalacja | Źródła po filtracji | Badane punkty | Bez przesłaniania | Jeden promień | Cztery promienie |
|---|---:|---:|---:|---:|---:|
| Czysty GOG | 5077 | 54 934 | 23 011 | 43 660 | 44 924 (81,8%) |
| Kopia z Adanosem na V | 5122 | 53 729 | 22 362 | 42 618 | 43 832 (81,6%) |
| Steam z modami | 5122 | 53 729 | 22 362 | 42 618 | 43 832 (81,6%) |

W pliku gry `IP_CreateLightmaps.fx` cztery odczyty widoczności mają po 25% wagi. Po dopasowaniu najlepszego z pięciu poziomów do **znanej** próbki XLMP wszystkie badane punkty mieszczą się w tolerancji. To potwierdza zgodność poziomów. Samodzielna prognoza widoczności osiąga wyniki z ostatniej kolumny. Test przecina promienie z trójkątami terenu i statycznymi XCMSH/XLMSH z CStat, pomija wyłączone `CastShadows`. Odsunięcie głębokości o 25 cm i rozstaw próbek o 7 cm od osi dobrano empirycznie na GOG. Oryginalne macierze filtra, rozdzielczość mapy cieni, przezroczystości, SpeedTree i obiekty spoza CStat pozostają do sprawdzenia.

**Kilka źródeł.** Gdy światło padało z przynajmniej dwóch źródeł, a żadne z oświetlających źródeł nie rzucało cienia, suma kierunków ważonych osłabieniem z odległości odtworzyła kierunek XLMP w 299/299 nieczarnych punktów na GOG i po 401/401 w kopiach z modami (iloczyn skalarny powyżej 0,999999). Suma RGB zmieściła się w tolerancji w 299/300 i po 301/403 punktach łącznie z czarnymi. Wynik wymaga dalszej kontroli dla kilku nakładających się cieni, zmian geometrii i kanału alfa. Eksperyment pozostaje tylko w teście. Studio nie zapisuje przybliżonych cieni. W tej serii nie uruchamiano gry.

### Oświetlenie terenu 27 grudnia 2026 r. przed filtrowaniem sektorów

**Zachowanie próbek przy eksporcie.** W komórkach 202, 230 i 240 w Varancie część wierzchołków ma identyczną pozycję i normalną, ale różny kanał alfa. Studio sprawdza teraz również tę wartość przy przypisywaniu próbek XLMP. Po zmianie materiału i UV w każdej z tych trzech komórek odwrotne przypisanie odtworzyło oryginalny XLMP bajt po bajcie. Przy zmianie geometrii lub niepewnym dopasowaniu Studio pozostawia oryginalne oświetlenie. Test odtworzenia bez zmian przeszedł dla 782 z 782 plików w każdej instalacji (2549 grup i 1 931 561 wierzchołków na instalację).

**Próba obliczenia światła.** `python -B test_lighting.py` odczytuje dane z instalacji wskazanej przez `GOTHIC3_DIR`. Opcja `--clean` sprawdza również liczby referencyjne czystej kopii GOG. Uwzględniono aktywne archiwa w standardowym balansie, bez dodatkowego wyboru paczek z Mods. Test rozpoznaje też 91 świateł w starszej warstwie GENOMEDL 56 świątyni Mora Sul. We wszystkich trzech kopiach każdy z 85 255 wierzchołków z niezerowym RGB miał w zasięgu przynajmniej jedno źródło światła.

| Dane | Źródła | Jedno źródło bez cieni, RGB identyczne | Bez cieni, błąd ≤ 1 na kanał | Jedno źródło z cieniami, błąd ≤ 1 na kanał |
|---|---:|---:|---:|---:|
| Czysty GOG | 5095 | 17 246 / 19 477 | 19 477 / 19 477 | 57 693 / 89 766 |
| Kopia z modami na V | 5457 | 17 144 / 19 347 | 19 347 / 19 347 | 55 505 / 85 980 |
| Steam z modami | 5457 | 17 144 / 19 347 | 19 347 / 19 347 | 55 505 / 85 980 |

W tabeli ujęto również czarne próbki. W grupie bez cieni niezerowe RGB miało 7120 wierzchołków na GOG i po 7018 w kopiach z modami. Test stosuje kierunek do źródła, normalną, osłabienie `1 − (odległość / zasięg)²` i empiryczny mnożnik 128. Nie oblicza widoczności źródła za przeszkodą. Wynik przy włączonych cieniach pokazuje skalę błędu tego uproszczenia. Do ustalenia pozostają przesłanianie, łączenie wielu źródeł, kierunki i kanał alfa po zmianie gruntu. Eksperyment nie zapisuje nowych próbek. Nie potwierdzono wyglądu w grze.

### Wyniki kontroli z 26 grudnia 2026 r.

Badane kopie Steam i testowa mają klasyczny Gothic 3 z CP 1.75.20108.14, Adanosa 1.3.1 i mody. Testy na tych danych obejmują odczyt, eksport do pamięci oraz symulacje. Testy wdrożenia i wycofania korzystają z katalogów tymczasowych. W tej serii nie zmieniano instalacji, zapisów ani projektów użytkownika. Nie uruchamiano rozgrywki.

1. **Ruch NPC.** `python -B test_native_navigation.py --integration` sprawdza Ardeę na danych obu kopii. Po ponownym odczycie `.node` i XNAV trasy A → B → C oraz C → B → A przechodzą przez nową strefę, każde przejście ma dwa połączenia i zerowe przerwy na końcach. Test obejmuje również podniesienie gruntu i maskę zakazu. Przy analizie brakowało modeli tarcz `g3_armor_shield_tower_03.xcmsh` i `g3_armor_shield_tower_05.xcmsh`. Detour na istniejącej siatce Adanosa wyznaczył odcinki 3,373 m i 3,361 m w obu kierunkach. Na osobnej trasie między punktami oddalonymi o 13,75 m wyznaczył drogę 21,103 m w każdą stronę. Dłuższa trasa sama w sobie nie dowodzi omijania przeszkody przez NPC.
2. **Pamięć Adanosa.** W wersji 1.3.1 Studio odczytuje wspólne `%LOCALAPPDATA%\Adanos\NavmeshCache`. Dziennik wskazywał kopię testową i wcześniej zapisaną siatkę NPC z 475 515 wielokątami w 12 887 kaflach. Dla kopii Steam Studio odrzuciło to dopasowanie. `test_deployment.py` sprawdza na danych testowych zgodność instalacji, niejednoznaczność wyboru, nowy zapis dziennika bez zmian kafli, zmianę kafla oraz wycofanie wdrożenia. Porównanie dotyczy kafli z wybranymi punktami projektu. Pozostaje sprawdzić wynik po rzeczywistej zmianie geometrii.
3. **Klasyczny G3.** Po wstępnej symulacji na przefiltrowanych danych Steam wykonano testy na osobnej instalacji GOG z CP 1.75.20108.14. Zakończono testy edytora i odczytu archiwów w obu trybach balansu. Do zamknięcia punktu potrzebne jest jeszcze uruchomienie wyeksportowanych zmian w grze.
4. **Modpacki.** `python -B test_compatibility.py` wykonał osiem udanych prób wczytania, eksportu i ponownego odczytu archiwów. Tabela poniżej porównuje pierwotną kolejność presetu i kolejność z zależnościami na początku. Próby korzystały z lokalnego Data, więc wynik zależy także od obecnych tam warstw.
5. **Teren.** `test_sculpt.py` i `test_landscape.py` na obu kopiach potwierdziły przesunięcie o 40 cm we wspólnym punkcie czterech komórek Myrtany i zgodność XCMSH z XNVMSH. W komórkach 302 i 325 przesunął się dolny z trzech poziomów o wspólnym X/Z. Dwa wyższe zachowały wysokość. Pominięcie jednej komórki w próbie kontrolnej wywołało ostrzeżenie. Raport `terrain.newOpenEdges` porównuje otwarte krawędzie wyeksportowanego obszaru z oryginałem po zaokrągleniu do 1 mm. Nowa krawędź może też oznaczać celową zmianę obrysu. Sprawdzić w grze przejście przez styk, szczególnie przy piętrach odległych o mniej niż 10 m, bo pędzel może objąć oba.
6. **Światło i cienie.** W badanym zbiorze 782 plików terenu XLMP liczebności wszystkich 2549 grup pasują do wierzchołków XCMSH. Zidentyfikowano strumienie po 4 i 12 bajtów na wierzchołek. Raport `terrain.lighting` wykrywa różnice liczebności i ostrzega o możliwej zmianie kolejności po przebudowie. Test podziału trójkąta z nowym materiałem wykrył rozbieżność. Do ustalenia pozostaje znaczenie kanałów i sposób obliczenia światła po zmianie geometrii. Po edycji materiału lub UV bez zmiany geometrii Studio przenosi jednoznaczne próbki do nowego układu indeksów w warstwie Lightmaps. Po deformacji lub podziale pozostawia XLMP bez zmian. Cienie widoczne w czasie gry nie potwierdzają przeliczenia XLMP.
7. **Konflikty.** Raport `worldConflicts` wskazuje kolejne źródła i wersję użytą do edycji zastępowanych warstw świata, sieci AI i siatek. Identyczne kolejne kopie nie tworzą kolejnego konfliktu. Powtórzenie ścieżki w dwóch archiwach wyjściowych blokuje eksport. Przykład z obu wersji warstwy `x85000y0z-15000_CStat.node` w `Projects_compiled.pak` i `Projects_compiled.m03` pokazuje, że pliki tej samej długości mogą mieć różną zawartość.

| Preset | Mody | Pary modów w konflikcie przed / po | Zmiana źródła zasobu | W tym warstwy świata |
|---|---:|---:|---:|---:|
| EasyGame | 59 | 92 / 90 | 447 | 11 |
| UltimateModPack | 66 | 158 / 161 | 18 | 0 |
| ZlidenModPack_&_NewBalance_Hard | 92 | 155 / 156 | 12 | 0 |
| ZlidenModPack_&_NewBalance_Light | 92 | 156 / 157 | 12 | 0 |

Zmiana źródła oznacza inny końcowy plik dostarczający zasób `.node`, `.lrentdat`, `.xnav`, `.quest`, `.info` lub `.tple`. Nie każda zmiana źródła zmienia treść. Kolejność zależności może zwiększyć liczbę konfliktów.

### Dodatkowe ustalenia techniczne

- **Nawigacja przy przeszkodach.** Na danych GOG i kopii testowej z Adanosem Recast w Studio wyznaczył drogę A–C o długości 6,757 m. Po dodaniu do symulacji pnia o przekroju 1 × 1 m w punkcie B długość wzrosła do 7,190 m w obu kierunkach. Minimalny odstęp linii od obrysu wyniósł 53,99 cm. Dane geometrii pochodziły z gry. Pień dodano wyłącznie w pamięci na potrzeby testu.
- **Duplikat ukryty w XNAV.** W próbie eksportu bezpośredniej ścieżki A–C podgląd po odczycie wybrał wcześniejszą trasę przez przeszkodę. Ścieżka `B86AB003F715BB4081E50FB377C84A8300000000` miała w odczycie .node jako koniec własny identyfikator, a w XNAV identyfikator strefy zewnętrznej. Na GOG odczytano 1939 rozbieżnych par, w tym 1824 z oboma końcami XNAV w znanych strefach. Liczby opisują różnice odczytu. Nie ustalono, ile z nich wpływa na grę. Studio odrzuca duplikaty według obu źródeł i podaje GUID. Maska o promieniu 110 cm w B odebrała w symulacji 6,96 m² powierzchni. Zidentyfikowano przeciętą ścieżkę, ale nie powstała blokada gry. Przy samodzielnym eksporcie takiej maski komunikat wskazuje ścieżkę do sprawdzenia. Przy eksporcie innych zmian sprawdzić `navigation.interrupted` i `navigation.inconsistent`.
- **Kontrola po zapisie.** Przy nowej ścieżce A–B i pniu o przekroju 40 × 40 cm w (87844, 5130, −10092) symulacja wyznaczyła 3,812 m w obu kierunkach. Po odczycie .node i XNAV odstęp linii ścieżki od obrysu wynosił 40,04 cm. Pełne trasy w obu kierunkach zachowały odstęp co najmniej 35 cm. Przy A podgląd dojścia ze strefy odbiegał od Recast o 24 cm, przy B o 0 cm. Wyniki na obu kopiach były zgodne.
- **Ryzyko skrótu wewnątrz strefy.** W dodatkowej próbie GOG z pniem o przekroju 50 × 50 cm w (87856, 5131, −10099) sama ścieżka w .node zachowała odstęp 41,92 cm, ale droga z punktu startowego do wejścia XNAV w podglądzie tylko 28,84 cm. Raport `approachOffsetCm` wskazał 39,2 cm odchylenia przy A i 0,2 cm przy B. Studio ostrzega powyżej 10 cm odchylenia w poziomie. Odchylenie mierzy różnicę przebiegu tras, nie odległość od przeszkody. Ruch NPC w silnikach nadal wymaga obserwacji.

- **Adanos.** Studio porównuje także kafle przecinające koło pędzla i maski. W teście Ardei w istniejącej pamięci znaleziono 5 takich kafli. Dziennik pozostał bez zmian i wynik porównania był niedostępny. Przy zmianie układu siatki, braku kafli w obu próbach lub braku punktów Studio zwraca `changedTiles = null`. W przypadku połączeń A–B i przesunięć obiektów sprawdza punkty projektu. Dziennik z kilkoma uruchomieniami jest rozpatrywany od ostatniego wpisu gry.
- **Granice.** W komórce 155 po podniesieniu terenu o 70 cm przesunęło się 12 istniejących otwartych krawędzi. Kontrola uwzględnia teraz ich pierwotne indeksy przy pracy pędzlem wysokości. Wynik wynosi 0 nowych krawędzi. Przy przebudowie trójkątów pozycje są porównywane geometrycznie. Przesunięcie istniejącego otwartego brzegu może wówczas wywołać ostrzeżenie.
- **XLMP.** W 1 931 561 rekordach drugi strumień zawierał wektory zerowe albo jednostkowe z dokładnością 0,0001. W `Materials.pak/ge_default.fx` wariant `XFX_VERTEXLIGHTMAP` pobiera kolor, skaluje RGB czterokrotnie, wykorzystuje kierunek padania i składową alfa do światła otoczenia. `IP_CreateLightmaps.fx` zawiera obliczenia dla źródeł punktowych i stożkowych z opcjonalnym cieniem. Pozostaje ustalić przypisanie kanałów XLMP i sposób obliczania składowej otoczenia dla wierzchołków terenu. W Adanosie 1.3.1 `shaders/world.hlsl` wykorzystuje alfę koloru wierzchołka przy obliczaniu światła otoczenia i osobno uwzględnia widoczność słońca. Źródło tej alfy w silniku wymaga sprawdzenia.
- **Przypisanie oświetlenia.** W komórce 155 po edycji zachowało się 13 605 zgodnych pozycji i normalnych pod tym samym indeksem, a 104 wierzchołki nie miały dokładnego odpowiednika. Raport wskazuje również dopasowania pod innym indeksem i różne próbki dla tej samej geometrii. Nawet przy zgodnych indeksach zmiana przeszkód może zmienić cień. Następny test wymaga referencyjnego wyniku obliczenia światła dla kontrolowanej zmiany geometrii.
- **Kontrola zgodności XLMP z XCMSH.** W czystym GOG i na Steam dla wszystkich 1 931 561 wierzchołków najwyższy bajt strumienia 5 był równy najwyższemu bajtowi koloru XLMP. Dolne 24 bity strumienia 5 były zerowe, w XLMP były niezerowe w 85 255 przypadkach. Na Steam znaleziono 24 przypadki różnych próbek pod tym samym kluczem pozycji i normalnej. Próba zapisu bez zmian na GOG i na kopii z Adanosem dała dla każdej kopii 779 z 782 plików identycznych bajt po bajcie. Dla trzech komórek pominięto przenoszenie próbek.
- **Zmiana materiału w komórce 155.** Studio porównuje wszystkie trójkąty z zachowaniem kolejności narożników, pozycji i normalnych. Weryfikuje kanał alfa i przypisuje oryginalny kolor oraz kierunek do nowego indeksu. W planach zapisanych wyłącznie w pamięci na GOG powstały warstwy `_compiledMesh.mod` i `Lightmaps.mod`, w alternatywnym balansie odpowiednie NOD. Dla Adanosa powstały `_compiledMesh.m04` i `Lightmaps.mod`. Każdy plan zawierał 1 629 119 i 220 011 bajtów. W każdym przypadku ponowne dopasowanie do starej siatki odtworzyło oryginalny XLMP, a rozmiary i daty plików w Data pozostały bez zmian. `test_landscape.py` sprawdza każdą próbkę po zmianie materiału, odmowę dla niezgodnej alfy i podziału trójkąta. Status `remapped` w `terrain.lighting` potwierdza przeniesienie próbek. Nie potwierdzono w silnikach odczytu warstwy ani poprawności oświetlenia po edycji. Odbudowa cieni po zmianie kształtu gruntu nadal wymaga ustalenia sposobu obliczeń.
- **Kontrola eksportu.** `python -B test_world.py --g3dit` potwierdził odczyt zmodyfikowanych warstw statycznych i dynamicznych przez drugi czytnik. `node test_viewport.js` sprawdził także polskie i angielskie komunikaty raportu terenu. To kontrola danych i funkcji interfejsu bez uruchamiania gry.

### Czysta instalacja GOG i zgodność z CP 1.75

Studio wykryło wskazaną kopię `V:\TestyG\Gothic 3`. Zawiera 6 filmów w Data/Video, puste katalogi Data/_compiledImage i Data/_Intern oraz bazowe archiwa z poprawkami CP. Nie wykryto Mods, presetów ani archiwów MOD/Mxx i NOD/Nxx. Studio odczytało 2418 stref i 4159 ścieżek. W oryginalnym `Projects_compiled.pak` pozostały dwa rodzaje ograniczeń odczytu Genome obejmujące odpowiednio 10 i 8 plików.

- Według rozdziałów 1.1.2–1.1.4 pliku `CP_1_7x_Manual_Addendum_for_Modders.pdf` z instalacji GOG klasyczny G3 przy standardowym balansie pomija CPT/Cxx i NOD/Nxx. Poprawiono kolejność archiwów w indeksie i bibliotekach zasobów. Przykład kontrolny `It_Bow_Deathbringer` ma wartość 25 000 w Templates.pak i 52 000 w Templates.cpt. Starszy projekt z zapisanym zestawem źródeł może wymagać porównania i przypisania bieżących plików do kopii pod nowym ID.
- Bezpośrednie wdrożenie planuje oddzielne warstwy MOD/Mxx dla balansu standardowego i NOD/Nxx dla alternatywnego. Zachowano rozpoznawanie wcześniejszych manifestów Pxx przy wycofaniu. Ponowiono osiem prób z modpackami po korekcie CPT. Liczby w tabeli pozostały bez zmian.
- `python -B test_compatibility.py --clean --g3dit` z `GOTHIC3_DIR` wskazującym na GOG wczytał oryginalne archiwa w obu trybach. Studio utworzyło projekty QA w katalogu tymczasowym i ponownie odczytało pięć zaplanowanych warstw z pamięci. Sprawdzono zadanie, dialog, przedmiot, NPC, tekst PL/EN oraz 22 241 istniejących kluczy. Porównano rozmiary i daty modyfikacji plików Data przed i po próbie. Wdrożenie i wycofanie przetestowano na danych syntetycznych, w tym widoczność zmian NOD wyłącznie w trybie alternatywnym.
- Przy bezpośrednim wdrażaniu tłumaczeń do klasycznego G3 Studio aktualizuje również istniejący `stringtable.bin` w nowej warstwie Projects_compiled. Próbny zapis bez zmiany tekstów był identyczny bajt po bajcie z czterema tabelami P00, MOD, M00 i M03. Test potwierdził też zachowanie pliku świata w tym samym archiwum. Paczki launchera nadal zawierają wyłącznie poprawki tekstów.
- Przy bezpośrednim wdrażaniu dialogów do klasycznego G3 Studio aktualizuje istniejący `compiledinfos_G3_World_01.bin` w tej samej warstwie. Na czystej instalacji odtworzono bajt po bajcie wszystkie 4591 wpisów zarówno w P00, jak i w CPT. Wszystkie 109 odwołań do umiejętności powiązano z identyfikatorami szablonów. g3dit niezależnie odczytał wynik testu z dodatkowym dialogiem Hamlara w obu profilach. Przy braku bazowej tabeli plan ostrzega o konieczności weryfikacji dialogów w grze.
- W projekcie `Przyklad_Ardea` dodano w pamięci dialogi `G3S_HamlarApple_Start` i `G3S_HamlarApple_Finish`. g3dit odczytał po zmianie 4593 wpisy P00 i CPT, 5211 MOD, 5212 M00 i 5680 M03. W testach z modami 1397 nazw ze źródeł tekstowych na Steam i 1466 w kopii testowej nie występowało w aktywnej tabeli M03. Raport `missingInfos` pokazuje liczbę i do pięciu przykładów. Różnice mogą być celowe. Przed wdrożeniem sprawdzić kolejność i zgodność wersji Infos i Projects_compiled. Studio wprowadza wyłącznie zmiany z projektu.
- Dla Adanosa plan tego projektu zawierał Strings.m06, Quests.m02 i Infos.m05 o łącznym rozmiarze 26 731 237 bajtów. W istniejącym dzienniku widniało 7146 dialogów i 685 zadań przy 5678 wpisach w BIN. To obserwacja z wcześniejszej sesji. Działanie zmienionych dialogów w Adanosie wymaga osobnego sprawdzenia.
- Na danych GOG przeszły również `test_native_navigation.py --integration`, `test_world.py --g3dit`, `test_map.py`, `test_sculpt.py` i `test_landscape.py`. g3dit odczytał m.in. skopiowany przedmiot, Hamlara i chatę. W Ardei nadal brakuje dwóch modeli tarcz w symulacji. Testy nie obejmowały renderowania ani sterowania NPC w silniku.

Próba `python -B app.py cli --game "V:\TestyG\Gothic 3" -p Przyklad_Ardea deploy plan --engine classic` zwróciła plan czterech warstw MOD o łącznym rozmiarze 39 261 836 bajtów. Źródłem obu tabel było Projects_compiled.p00. Plan nie zgłosił ostrzeżeń. Dla tego przykładu trzeba jeszcze sprawdzić w grze rozpoczęcie zadania u Hamlara, oddanie jabłka i zakończenie rozmowy.

### Porównanie dwóch sesji Adanosa 1.3.1

Wcześniejsze dzienniki `viewer-4.log` i `viewer-1.log` dotyczą tej samej wersji 1e5bb572 i tej samej kopii testowej. Lista zamontowanych warstw zmieniła się wyłącznie o `_compiledMesh.m03`. Wspólne warstwy zachowały kolejność. Zapisany projekt `Adanos_World_Test` zawiera 239 operacji terenu. Zgodność źródeł z GOG potwierdzono sumami kontrolnymi. Ponowny eksport w pamięci na podstawie tych źródeł odtworzył dokładnie wszystkie sześć plików aktywnej warstwy, w tym modele i kolizje komórek 131, 154 i 155.

| Obserwacja | Wynik |
|---|---|
| Liczba wielokątów podłoża NPC przed i po | 475 503 → 475 515 przy 12 887 kaflach |
| Kafle w zasięgu pędzla | 10 ze zmianą bajtów, 9 ze zmianą geometrii trójkątów podłoża |
| Środki pędzla z przejściem w pionowym zakresie ±5 m | 93 w obu siatkach, 73 tylko przed, 39 tylko po, 34 w żadnej |
| Różnica wysokości przejścia ≥ 1 cm | 88 z 93 porównywalnych punktów |
| Kierunek zmiany położenia podłoża NPC zgodny z przesunięciem modelu terenu ≥ 50 cm | 65 z 68 porównywalnych punktów, mediana bezwzględnej różnicy przesunięć 9,93 cm |

Brak powierzchni w zakresie pomiaru może wynikać z pionowego przesunięcia lub piętrowej geometrii. Obie sesje zgłaszają `cache`. Dowodzi to użycia różnych siatek odpowiadających zmianie terenu. Sam moment generowania pozostaje niepotwierdzony. Nie zarejestrowano ruchu NPC po nowych połączeniach. Nazwy dzienników mogą zmieniać się po kolejnych uruchomieniach.

```powershell
python -B app.py cli --game "V:\RisenDev\Gothic 3" -p Adanos_World_Test navigation compare --before viewer-4.log --after viewer-1.log
```

### Co potwierdzić podczas rozgrywki

- W osobnym środowisku QA w CP zacząć od drugiej trasy XNAV pod Ardeą, a w Adanosie sprawdzić również drugi cel kontrolny podniesionego terenu z tabeli na początku planu. Dla każdego silnika nagrać tego samego NPC idącego w obu kierunkach przed dodaniem strefy i po dodaniu połączeń. Porównać dwa pliki TSV. Powtórzyć z przeszkodą i odnotować obejście, zatrzymanie albo przejście przez przeszkodę. Pierwszą trasę XNAV zachować do próby krótkich przejść z szybszym zapisem. Współrzędne na bazowym gruncie w cm to A = (87969, 5144, −10158), B = (87671, 5110, −10002), C = (87375, 5093, −9844).
- W Adanosie wczytać obszar przed wdrożeniem, zamknąć grę i sprawdzić dopasowanie siatki. Po kontrolowanej zmianie dostępności przejścia wrócić do obszaru i porównać tryb w dzienniku, `deploy verify`, `cache.changedTiles`, trasę oraz ruch NPC. Sam nowy plik lub późniejszy zapis dziennika nie dowodzi odbudowy.
- Dla czystej kopii G3 odnotować wersję i aktywne archiwa, wczytać projekt, sprawdzić odczyt testowego moda w grze, a następnie wycofanie zmian. Porównać cienie na tej samej powierzchni przy tej samej porze dnia.

## Edytor świata

- [ ] Generować całą sieć nawigacji NPC dla zaznaczonego obszaru.
- [ ] Umożliwić ręczną edycję wierzchołków stref AI i szerokości ścieżek.
- [ ] Umożliwić zaznaczanie stref i połączeń AI bezpośrednio w widoku 3D.
- [ ] Automatycznie dopasowywać położenie obiektów po zmianie wysokości terenu.
- [ ] Dodać edycję poziomu wody, jezior i rzek.
- [ ] Dodać pędzel do rozmieszczania roślinności z regulacją zagęszczenia.
- [ ] Umożliwić grupowanie obiektów i zapisywanie własnych zestawów budynków.
- [ ] Poprawić dokładność podglądu tekstur, materiałów i oświetlenia.

## Narzędzia moderskie

| Obszar | Proponowane rozszerzenie |
| --- | --- |
| Zadania | Wizualne tworzenie zadań przez łączenie węzłów |
| Dialogi | Edytor drzew dialogowych z warunkami i konsekwencjami |
| NPC | Podgląd wyglądu w 3D i wizualna edycja rutyn dziennych |
| Przedmioty | Podgląd wyposażenia na postaci |
| Handel | Edytor asortymentu i ekonomii |
| Potwory | Edytor grup przeciwników i obszarów ich występowania |
| Tłumaczenia | Porównywanie wersji językowych i wykrywanie nieaktualnych tłumaczeń |
| Balans | Symulacja obrażeń, działania pancerzy, zdobywania doświadczenia i rozwoju postaci |

## Przygotowanie do wydania

- [ ] Przygotować kreator pierwszego uruchomienia.
- [ ] Rozszerzyć automatyczne wykrywanie brakujących zależności.
- [ ] Skrócić czas indeksowania archiwów.
- [ ] Dodać pasek postępu i możliwość anulowania długotrwałych operacji.
- [ ] Rozbudować odzyskiwanie projektów po awarii.
- [ ] Przygotować raport kompatybilności moda z wybraną instalacją.
- [ ] Przejrzeć cały angielski interfejs.
- [ ] Zaktualizować dokumentację i repozytorium GitHub.
- [ ] Sprawdzić instalację na komputerze bez środowiska programistycznego.

## Proponowana kolejność prac

1. Dokończyć nawigację AI, w tym generowanie sieci dla całego obszaru, ręczną edycję i diagnostykę.
2. Dokończyć edytor terenu, w tym wodę, cienie, tekstury, kolizje i dopasowywanie obiektów.
3. Rozbudować edytor NPC i rutyn.
4. Rozbudować wizualny edytor zadań i dialogów.
5. Rozszerzyć kontrolę kompatybilności modów.
6. Zoptymalizować Studio i przygotować pierwszą publiczną wersję beta.

## Najbliższy cel

Po zaznaczeniu terenu nowej osady użytkownik wybiera **Generuj nawigację NPC**. Studio wyznacza dostępne obszary, przejścia między budynkami i połączenia z istniejącą siecią świata. Użytkownik może sprawdzić wynik i poprawić go przed eksportem.
