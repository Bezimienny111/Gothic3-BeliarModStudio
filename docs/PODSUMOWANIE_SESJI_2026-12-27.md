# Gothic3 Beliar Mod Studio — podsumowanie sesji z 27 grudnia 2026 r.

**Prace wstrzymane na prośbę użytkownika.** Zadanie ciągłe ma status `paused`. Zatrzymano trwające testy. Wdrożono aktualizację przypisań przeszkód po zmianie wysokości ścieżki i dodano próbę częściowego przeliczenia XLMP w pamięci. W tej części sesji nie uruchamiano gry, nie zmieniano instalacji ani projektów użytkownika i nie tworzono wydania.

## Cel zadania ciągłego

Celem było zrealizowanie **wszystkich pozycji z sekcji „Priorytety krytyczne”** w [planie rozwoju Gothic3 Beliar Mod Studio](PLAN_ROZWOJU.md). Każdą poprawkę należało wdrożyć i sprawdzić zarówno w klasycznym Gothic 3, jak i w Adanosie, a wyniki oraz pozostałe ograniczenia zapisać w planie.

Należało ograniczać samodzielne uruchamianie gry do minimum i wyraźnie oddzielać wyniki testów plików i symulacji od obserwacji potwierdzonych w grze. Prace miały zachować projekty użytkownika i instalacje gry. Przygotowanie paczki wydania było poza zakresem zadania.

Projekt jest w `V:\RisenDev\G3Studio`. Szczegółowe wyniki i lista priorytetów są w [planie rozwoju](PLAN_ROZWOJU.md). [Instrukcja polska](../README.md) i [instrukcja angielska](../README.en.md) opisują obsługę edytora i CLI. Podsumowanie solucji znajduje się poza repozytorium edytora w pliku `G3Solucja/STAN_SOLUCJI.md`.

## Co działa w Studio

- **Nawigacja NPC.** Mapa i CLI porównują trasy przed eksportem i po nim. Symulator omija przeszkody kołowe w strefach i na łączących je ścieżkach. Na ścieżce uwzględnia zmienny promień, nachylenie, wzrost NPC i dostępne granice wysokości obiektu. Gdy nie znajduje obejścia, sprawdza inne połączenia. Raport wskazuje współrzędne problemu i kierunek marszu.
- **Eksport XNAV.** Przy włączonych opcjach **Zapisz nawigację G3 w paczce** i **Obiekty i pnie drzew** Studio aktualizuje przeszkody przesuwanych obiektów, tworzy wpisy dla kopii i dopisuje istniejącym przeszkodom przypisania do nowych stref i ścieżek. Sprawdza wynik po ponownym odczycie. Brak powierzchni pod nową strefą daje komunikat o konieczności przesunięcia B.
- **Światło i cienie.** Na mapie 2D opcja **Sprawdź światło otoczenia** oraz CLI `query sky` porównują do 32 próbek gruntu w promieniu 10 m. Widać wpływ budynków, błąd względem XLMP i miejsce największej zmiany. Próbne przeliczenia światła pozostają w pamięci. Eksport może przenieść istniejące próbki po zmianie kolejności wierzchołków przy potwierdzonej zgodności geometrii.
- **Zadania i zapisy gry.** Dla projektu `Przyklad_Ardea` sprawdzono odczyt wyeksportowanych warstw, dialogów i tekstów. Narzędzie `save-check` pozwala porównać stan zadania, ekwipunek i doświadczenie w zapisach. W klasycznym G3 wartość PD jest oszacowaniem.

## Co potwierdzono

Testy plików i symulacji przeprowadzono na czystym GOG w `V:\TestyG\Gothic 3` i kopii Adanosa w `V:\RisenDev\Gothic 3`. Poniższe wyniki dotyczą obliczeń Studio.

| Próba | Czysty GOG | Kopia Adanosa |
|---|---:|---:|
| Ścieżki z odczytanym promieniem | 4159 | 4159 |
| Połączenia sprawdzone z przypisanymi przeszkodami | 414 | 414 |
| Obliczone lokalne obejścia | 29 | 29 |
| Brak obejścia w granicach danej ścieżki | 98 | 99 |
| Ardea, dwie nowe ścieżki i jedna strefa, w każdą stronę | 6,742 m | 6,742 m |
| Ardea, trasa Recast obok wiadra, w każdą stronę | 3,938 m | 3,938 m |
| Strefa testowa celowo umieszczona na wiadrze, bez przypisania → z przypisaniem | 3,778 m → blokada | 3,778 m → blokada |

Różnica jednego przejścia dotyczy Vengardu. W aktywnej warstwie CStat z `Projects_compiled.m03` w kopii Adanosa brakuje identyfikatorów wiadra i worków obecnych w PAK. W XNAV ich wpisy pozostały. Nie ustalono, czy obiekty występują w grze pod innymi identyfikatorami. Symulacja nie dodaje odstępu na promień NPC.

W Ardei po przesunięciu magazynu prognoza światła zmieniła się w 17 z 32 punktów w obu kopiach. Średni błąd alfy po uwzględnieniu budynków wzrósł do 70,12 z 0,94 w GOG i 1,06 w kopii Adanosa. Model nie odtwarza wartości poniżej 178. Automatyczny zapis tak wyliczonych cieni byłby przedwczesny.

**Potwierdzenie w silniku.** Wcześniejszy pomiar w osobnej kopii `V:\RisenDev\BeliarQA` wykazał odbudowę NavMesh przez Adanosa 1.3.1 po zmianie gruntu w Ardei. Nie potwierdzono jeszcze ruchu NPC na nowych ścieżkach. W końcowej serii testów nie uruchamiano gry, nie instalowano modów i nie zapisywano projektów użytkownika. Nie przygotowano wydania.

## Zmiana wysokości ścieżek i przeszkody XNAV

Wyłącznie na danych czystego GOG wybrano 90 pobliskich wpisów NegCircle. W pamięci wymuszono ponowne obliczenie ich przypisań przez g3dit przy niezmienionych pozycjach obiektów. Wszystkie punkty trzech ścieżek sprawdzono na pierwotnej wysokości oraz po przesunięciu o 500 cm w obie strony. Tabela podaje liczbę kół przypisanych przez bibliotekę do danej ścieżki.

| Ścieżka w plikach świata | Pierwotna wysokość | +500 cm | −500 cm |
|---|---:|---:|---:|
| Silden, `3B9D2C9A9E643647BF8EA4A4C573213C` | 1 | 1 | 0 |
| Ardea, `048515773BB548438544B664AB1EE2E5` | 19 | 3 | 15 |
| Silden, `3831BED2AEF094479A2CC5EE07CE235E` | 1 | 0 | 0 |

Po pierwszej próbie wdrożono porównanie zapisanych przypisań XNAV z obliczeniami g3dit przed i po edycji w `native_navigation.py` i `native_nav.js`. Włącz **Zapisz nawigację G3 w paczce** i **Obiekty i pnie drzew**. Raport PL/EN i CLI pokazują powiązania dodane, usunięte i zachowane z powodu wcześniejszej rozbieżności. Zaktualizowano obie instrukcje.

Test `python -B test_native_navigation.py --heights` odtworzył wyniki tabeli na obu zestawach danych. W Ardei po podniesieniu ścieżki z 19 poprzednich przypisań pozostało jedno i pojawiły się dwa inne. Przy wyłączonym przypisywaniu tabela pozostała identyczna bajt po bajcie. Po kolejnym podniesieniu o 1 cm z włączonym przypisywaniem Studio zachowało wszystkie 21 celowo wprowadzonych rozbieżności. Test obejmował odczyt eksportu i oba kierunki w grafie. To wciąż symulacja.

## Częściowe przeliczenie oświetlenia

W panelu **Próbny XLMP w pamięci** i CLI w `cells[].trialXLMP.local` widać liczbę przeliczonych i pominiętych próbek lamp. Po zmianie gruntu w Ardei i Gocie w każdej kopii przeliczono 467 z 539 próbek, a po przesunięciu magazynu w oddzielnej próbie 13 z 16. Pozostałe próbki zachowano ze względu na wcześniejszą rozbieżność koloru. Alfa pozostała bez zmian. Testy `test_lighting.py --preview terrain` i `--preview building` zakończyły się poprawnie w obu kopiach. Wynik nie trafia do paczki. Wygląd cieni po zmianie pozostaje niepotwierdzony.

## Od czego wznowić po decyzji użytkownika

1. Dokończyć przerwane testy po ustawieniu `GOTHIC3_DIR` na odpowiednią kopię. Powtórzyć `python -B test_native_navigation.py --assignments` dla Adanosa. Na GOG test ukończono, a na kopii Adanosa przerwano przed potwierdzeniem blokady na wiadrze z włączonym przypisywaniem. Wyniki w pierwszej tabeli obejmują wcześniejszą serię.
2. Ponowić `python -B test_native_navigation.py --integration` na GOG i Adanosie. Bieżącą serię zatrzymano podczas pierwszej instalacji. Sprawdzić także `--circles` dla przesuwanych i kopiowanych obiektów. Testy syntetyczne nawigacji, `python -B test_cli.py` i `node test_viewport.js` przeszły.
3. Pozostają trzy otwarte priorytety krytyczne — rzeczywisty ruch NPC i omijanie przeszkód w obu silnikach, próba wyeksportowanego moda w czystej grze oraz wiarygodne przeliczanie zapisywanego oświetlenia. Przy najbliższej próbie w grze sprawdzić również dialogi Hamlara i oddanie jabłka. Ograniczać liczbę uruchomień, chronić instalacje i projekty, nie przygotowywać paczki wydania.
