# Findino

Suchbild-Spiel für Kinder und Eltern: Zwei fast gleiche Bilder liegen nebeneinander, und man tippt auf die Unterschiede. Fips, der Detektiv-Fuchs, begleitet durch das Spiel.

## Was drin ist

- Vier Altersstufen: Mini (3 bis 5), Kinder (6 bis 8), Profis (9 bis 12) und Eltern mit Stoppuhr
- Drei Welten: Bauernhof, Unterwasser und Weltraum, jedes Bild wird neu zusammengesetzt
- Geschichte «Fips und die Zauberkamera» in neun Kapiteln
- Spielen zu zweit, Rätsel-Baukasten, Sticker-Album
- Vorlesestimme und Wörter auf Französisch oder Englisch
- Elternbereich mit Rechenaufgabe und Spielzeit-Grenze

## Aufbau

- `www/index.html`: das ganze Spiel in einer Datei (HTML, CSS, JavaScript, Grafiken als SVG)
- `capacitor.config.json`: Einstellungen für die Android-App (Capacitor)
- `assets/`: App-Icon und Startbild
- `.github/workflows/android.yml`: baut bei jedem Push automatisch eine Test-APK

## Test-APK aufs Handy

1. Auf GitHub im Repository auf **Releases** gehen (rechte Spalte) und die neueste «Findino Test»-Version öffnen.
2. `Findino.apk` auf dem Android-Handy herunterladen.
3. Beim Öffnen erlauben, dass der Browser oder die Dateien-App Apps installieren darf.
4. Installieren und Findino starten.

Die APK ist ein Debug-Build zum Testen. Für den Play Store braucht es später einen signierten Release-Build (AAB).

## Lokal bauen (optional)

Voraussetzungen: Node.js 20, Java 17 und Android Studio.

```bash
npm install
npx cap add android
npx cap sync android
npx cap open android
```
