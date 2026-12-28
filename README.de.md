# Star Projector Infrared

[English](README.md)

Home-Assistant-Integration für den Sternenhimmel-Projektor **BL-XK01**: die schwarze
Schale mit farbigem LED-Nebel, Lasersternen und Bluetooth-Lautsprecher. Es gibt ihn unter
verschiedenen Markennamen. Sein Licht lässt sich nur mit der Infrarot-Fernbedienung
steuern, und genau die übernimmt diese Integration.

Sie nutzt die Infrarot-Unterstützung von Home Assistant und funktioniert deshalb mit
jedem Infrarot-Sender, den Home Assistant kennt, zum Beispiel einem ESPHome-Gerät.

## Ist das dein Projektor?

- Auf der Unterseite steht `Model: BL-XK01`.
- Die Fernbedienung hat 21 Tasten, darunter LED, LASER, R, G, B, W, S+, S−, FADE 1,
  FADE 2, 1H, 2H und MUSIC.

Andere Projektoren mit derselben Fernbedienung können auch funktionieren. Die
Einrichtung sendet eine Testtaste, du siehst es also sofort.

## Was du brauchst

- Home Assistant 2026.12 oder neuer
- Einen Infrarot-Sender in Home Assistant mit freier Sicht zum Projektor.
  [esphome/ir-gateway.yaml](esphome/ir-gateway.yaml) ist eine Vorlage für einen eigenen
  ESP32. Wenn du eine Klimaanlagen-Steuerung mit BC7215 hast, lies
  [esphome/bc7215](esphome/bc7215/README.md).
- Optional: einen Infrarot-Empfänger, damit Home Assistant die Original-Fernbedienung
  mitbekommt
- Optional: eine schaltbare Steckdose für den Projektor

## Installation

1. Öffne in HACS das Menü, wähle **Benutzerdefinierte Repositories** und füge
   `https://github.com/Berlinologe86/ha-star-projector-ir` als **Integration** hinzu.
2. Lade **Star Projector Infrared** herunter und starte Home Assistant neu.
3. Gehe zu **Einstellungen > Geräte & Dienste > Integration hinzufügen** und wähle
   **Star Projector Infrared**.

## Entitäten

| Entität | Funktion |
|---|---|
| Licht *Nebel* | Ein und aus, vier Einzelfarben, sechs Zweifarben-Mischungen und beide Farbwechsel als Effekte |
| Schalter *Laser* | Lasersterne ein und aus |
| Schalter *Laser pulsiert* | Pulsierende oder ruhige Sterne |
| Tasten | Helligkeit, Geschwindigkeit, Musikmodus, Musik, Lautstärke, Titel, Timer |
| Ereignis *Fernbedienung* | Tasten der Original-Fernbedienung (nur mit Empfänger) |
| Tasten *Zustand … korrigieren* | Drehen den angezeigten Zustand um, ohne etwas zu senden |

## Gut zu wissen

- **Der Projektor meldet seinen Zustand nie.** LED und LASER sind Umschalttasten, Home
  Assistant zählt also mit. Geht ein Befehl verloren, stimmt die Anzeige nicht, bis du
  *Zustand Nebel korrigieren* oder *Zustand Laser korrigieren* drückst. Mit Empfänger und
  schaltbarer Steckdose passiert das viel seltener.
- **Automatische Abschaltung:** Laut Anleitung schaltet sich der Projektor nach 4 Stunden
  selbst ab. Home Assistant zeigt ihn dann ebenfalls als aus. Verhält sich deiner anders,
  ändere die Zeit in der Integration, 0 schaltet sie ab.
- **Beim Wählen einer Farbe** ist kurz der Farbwechsel zu sehen. Nur über FADE 1 gibt es
  einen eindeutigen Ausgangspunkt.
- **Andere Geräte könnten mitreagieren.** Die Fernbedienung sendet dieselben Codes wie die
  verbreitete „Car MP3“-Fernbedienung aus Bastelsets.
- Der Projektor enthält einen Laser der Klasse 2. Nicht in den Strahl blicken.

Die Code-Tabelle steht in der [englischen Anleitung](README.md#codes).

## Getestet mit

Einem BL-XK01 mit einer Klimaanlagen-Steuerung mit BC7215 als Sender und Empfänger, unter
Home Assistant 2026.12.3. Das ESPHome-Beispiel
mit Infrarot-LED folgt der ESPHome-Dokumentation, wurde mit diesem Projektor aber noch
nicht ausprobiert. Rückmeldungen gern als Issue.

## Lizenz

[MIT](LICENSE)
