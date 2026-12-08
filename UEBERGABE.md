# Findino – Übergabe an die native App (TappinoApps/Findino)

Stand: 8. Dezember 2026. Dieses Repo ist der Prototyp (Web/Capacitor). Die native Android-App entsteht in **TappinoApps/Findino** (Kotlin, Aufbau wie TappinoApps/Pintino).

## Was hier liegt und übernommen werden soll

| Pfad | Inhalt |
|---|---|
| `www/levels/levels.json` | 33 Bildpaare: id, name, w/h (1280×720), Bilder a/b, ages, diffs (x, y, r in Pixeln des Bildes, text, op) |
| `www/levels/*_a.jpg / *_b.jpg` | Original und Version mit Unterschieden |
| `www/audio/*.mp3` + `clips.json` | 108 Sprachaufnahmen (ElevenLabs, Stimme Andy), IDs wie im Spiel (`p0`–`p6`, `op_color`, `op_remove`, `left_N`, `story_iN`, `story_oN`, …) |
| `www/index.html` | Web-Version: Spiellogik, Texte (PH-Tabelle), Geschichte (STORY mit Feld `p` = Bildpaar), Sticker, Elternbereich |
| `tools/bildpaar.py` | Baut Bildpaare aus `tools/bilder.json` (Farbänderung pro Box, Entfernen per Inpainting, `fill: rows` für gleichmässigen Himmel). Braucht numpy, pillow, opencv |
| `tools/bilder.json` | Rezepte aller Unterschiede (Box, Farbauswahl, Änderung, Text) |
| `tools/quelle/*.png` | Ausgangsbilder 1280×720 |

Altersgruppen in `ages`: `mini`/`kids` = einfach (6 Unterschiede), `pro`/`expert` = detailliert (8–9), `story` = Geschichte (Kapitel 1–9: k1, hof1, k2, meer1, k3, k4, all1, k5, k6).

## Beschlossene Verbesserungen (für die native App)

1. **Zoom**: Pinch und Doppeltipp, beide Bilder synchron (gleicher Ausschnitt), Tipps im gezoomten Bild.
2. **Fips' Lupe**: Finger halten zeigt eine Vergrösserungs-Lupe über dem Finger.
3. **Vollbild beim Spielen**: schmale Kopfzeile, Textzeile nur kurz einblenden.
4. **Neue Bilder im Format 4:3** (passt im Hochformat besser) und in höherer Auflösung (2048 px Breite statt 1280).
5. **Navigation**: Wer spielt? → Welten als Karten (Bauernhof & Alpen, Meer, Weltraum, Jahreszeiten …) → Weg mit Stationen, Sterne, «Neu»-Marke, nur Bilder der gewählten Stufe. Geschichte, Sticker-Album und Elternbereich bleiben.

## Bilder mit Gemini erstellen (ohne Klicks)

- Chrome mit Claude-Erweiterung, bei Gemini angemeldet (Konto «Plus»). Chat «Unterwasser-Detektiv Fips» enthält alle Stil-Prompts (Kinderbuch, europäisches Comic-Album, Aquarell, Tuschelinien; Fips = junger Rotfuchs-Detektiv mit violetter karierter Mütze; Wusel = weisse Wolke mit Gesicht).
- Bild herunterladen: im Gemini-Tab per JavaScript das letzte `img` (naturalWidth > 1000) in ein Canvas zeichnen und als `findino_<name>.jpg` über einen `<a download>`-Link speichern (Chrome speichert ohne Rückfrage in `C:\Users\marce\Downloads`). Für volle Auflösung stattdessen den Download-Knopf von Gemini nutzen (Datei `Gemini_Generated_Image_*.jpg`, 2688 px).
- Abholen: `device_stage_files` auf `C:\Users\marce\Downloads\findino_<name>.jpg`.
- Unterschiede nur dort entfernen, wo der Hintergrund ruhig ist (Wasser, Himmel ohne Leuchten). Mond, Sonne, Kometen hinterlassen einen Schein → lieber umfärben. Bei Wiesen oder Laub umfärben statt entfernen.

## Kosten und Lizenzen

ElevenLabs-Gratisplan (Stimmen) ist nicht für kommerzielle Nutzung; vor einem Store-Release prüfen, ebenso die Nutzungsbedingungen der Gemini-Bilder.
