# BasketPoint 1.0

PWA na bazie MatchLab 0.44. Wyłącznie suma punktów w całym meczu (w tym dogrywki). SportAPI.ai: X-Api-Key, sekret SPORTAPI_KEY. GitHub Pages: Source GitHub Actions. Wgraj wszystkie pliki wraz z ukrytym katalogiem .github/workflows. Jeśli przeglądarka nie pozwala wgrać katalogu .github, utwórz plik .github/workflows/update.yml osobno, kopiując zawartość.

Pierwszy przebieg pobiera 100 dni historii i 7 dni przyszłych, następnie odświeża co godzinę. Zwykle około 110 zapytań dziennie, zależnie od uruchomień ręcznych. Limity z nagłówków API są sprawdzane, błędy zatrzymują publikację. Wyniki live są migawką, nie transmisją na żywo. Dane demonstracyjne są fikcyjne. Dane rzeczywiste pojawią się po udanym przebiegu Actions. Nie udostępniaj klucza.

Model: ważona forma 5/10/15/20 spotkań w tej samej lidze, punkty zdobyte i stracone, przewaga własnego parkietu, niewielka korekta H2H, rozkład normalny z minimalnym odchyleniem 10 pkt. Over = floor do linii x.5 po odjęciu 2.5, Under = ceil do linii x.5 po dodaniu 3.5. Procenty są szacunkami, nie zweryfikowanymi prawdopodobieństwami. Skuteczność globalna dotyczy zapisanych przed meczem propozycji, nie retrospektywnych symulacji. Odwołane mecze nie są automatycznie rozliczane. Powiadomienia push nie są dostępne, tak jak w przesłanej wersji MatchLab.

Testy lokalne: składnia JS i Python, syntetyczny przykład prognozy. Weryfikacja rzeczywistego API i wdrożenia wymaga uruchomienia workflow z sekretem użytkownika.
