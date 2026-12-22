# 🏫 Schulmanager Online – Home Assistant Integration

Bringt Stundenplan, Arbeiten, Hausaufgaben und Noten aus Schulmanager Online direkt in Home Assistant.

[![HACS](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/hacs/integration)
[![GitHub Release](https://img.shields.io/github/v/release/MrIcemanLE/Schulmanager-homeassistant)](https://github.com/MrIcemanLE/Schulmanager-homeassistant/releases)

## ✨ Funktionen

- **📅 Kalender pro Schüler** – Stundenplan, Arbeiten/Klausuren und Schultermine (z.B. Schulball, BLF)
- **📝 Hausaufgaben** – Als To‑Do‑Listen mit Status-Verwaltung
- **🧮 Noten** – Pro Fach und Gesamtdurchschnitt mit detaillierten Zusammenfassungen, inkl. Punktesystem der gymnasialen Oberstufe (Sek II, 0–15 Punkte)
- **🔔 Ereignisse** – Bei neuen Hausaufgaben oder Noten
- **✉️ Elternbriefe & Nachrichten** – Anzahl ungelesener Elternbriefe und Messenger-Nachrichten (ohne etwas als gelesen zu markieren)
- **🤒 Krankmeldungen** *(Beta)* – Ob ein Kind heute krankgemeldet ist, als Binärsensor und Kalender (ab Werk aus)
- **👩‍🏫 Lehrkräfte** *(Beta)* – Mit einem Lehrerkonto: eigener Stundenplan mit Vertretungen als Kalender und Sensoren, dazu ungelesene Nachrichten
- **🏫 Multi-School Support** – Automatische Verwaltung bei Kindern an mehreren Schulen

## 🔧 Installation

### Über HACS (empfohlen)
1. HACS öffnen → ⋮ (Menü oben rechts) → **Benutzerdefinierte Repositories**
2. Repository `https://github.com/MrIcemanLE/Schulmanager-homeassistant` mit Typ **Integration** hinzufügen
3. In HACS nach „Schulmanager Online“ suchen und herunterladen
4. Home Assistant neu starten

Voraussetzung: Home Assistant 2026.5 oder neuer (ab 0.16.0b3; Version 0.15.x läuft ab Home Assistant 2025.12).

### Manuelle Installation
1. Dateien aus `custom_components/schulmanager` nach `<config>/custom_components/schulmanager/` kopieren
2. Home Assistant neu starten

## ⚙️ Einrichtung

1. **Integration hinzufügen**
   - Einstellungen → Geräte & Dienste → Integration hinzufügen
   - "Schulmanager Online" auswählen
   - Zugangsdaten (E-Mail + Passwort) eingeben
   - Ist für das Schulmanager-Konto die Zwei-Faktor-Anmeldung aktiv, fragt Home Assistant danach einmal nach dem Code aus der Authenticator-App oder der E-Mail (ab v0.13.0)
   - Danach fragt Home Assistant je Kind nach zusätzlichen Kalendern (freiwillig, siehe [Zusätzliche Kalender](#-zusätzliche-kalender-beta)). Felder leer lassen zum Überspringen (ab v0.16.0b3)

2. **Multi-School Accounts**
   - Bei Kindern an mehreren Schulen werden automatisch alle Kinder eingebunden
   - Jede Schule hat bei Schulmanager ein eigenes Konto. Damit alle Kinder erscheinen, brauchen alle Schulkonten dasselbe Passwort. Ist bei einem Schulkonto die Zwei-Faktor-Anmeldung aktiv, wird der Code für diese Schule einzeln abgefragt. Klappt eine Schule nicht, zeigt Home Assistant unter Einstellungen → Reparaturen einen Hinweis an
   - Jeder Schüler erhält einen "Schule"-Sensor zur Identifikation

3. **Konfiguration anpassen**
   - Einstellungen → Geräte & Dienste → Schulmanager Online → **Konfigurieren**

## 🎛️ Konfigurationsparameter

### Datenquellen aktivieren/deaktivieren
| Parameter | Standard | Beschreibung |
|-----------|----------|--------------|
| **Stundenplan abrufen** | ✅ Ein | Stundenplan-Kalender und Stundenplan-Sensoren |
| **Arbeiten abrufen** | ✅ Ein | Kalender für Klausuren/Tests |
| **Hausaufgaben abrufen** | ✅ Ein | To-Do-Listen für Hausaufgaben |
| **Noten abrufen** | ✅ Ein | Noten-Sensoren pro Fach und Gesamtdurchschnitt |
| **Ungelesene Elternbriefe abrufen** | ✅ Ein | Sensor mit Anzahl und Details ungelesener Elternbriefe |
| **Ungelesene Nachrichten abrufen** | ✅ Ein | Sensor mit Anzahl ungelesener Messenger-Nachrichten und betroffenen Unterhaltungen |
| **Klassenbucheinträge abrufen** | ❌ Aus | Kalender, Zähler und Ereignis mit Logbucheintrag bei neuen Einträgen ([Details](#-klassenbuch)) |
| **Krankmeldungen abrufen** *(Beta)* | ❌ Aus | Binärsensor „Krank heute“ und Kalender mit den Krankmeldungen ([Details](#-krankmeldungen-beta)) |

### Stundenplan-Einstellungen
| Parameter | Standard | Beschreibung |
|-----------|----------|--------------|
| **Stundenplan Wochen im Voraus** | 2 | Wie viele Wochen ab der laufenden Woche geladen werden (1-3). Am Samstag und Sonntag kommt eine Woche dazu, weil die laufende Woche dann vorbei ist |
| **Emoji-Hervorhebung** | ✅ Ein | Markiert Änderungen: ❌ Entfall, 🔁 Vertretung/geänderter Unterricht, 🚪 Raumwechsel, 📝 Prüfung |
| **Ausfälle ausblenden** | ❌ Aus | Versteckt Ausfälle wenn Emoji-Hervorhebung deaktiviert ist |

### Aktualisierung
| Parameter | Standard | Beschreibung |
|-----------|----------|--------------|
| **Abkühlzeit für manuelle Aktualisierung** | 5 Min | Mindestabstand zwischen zwei manuellen Aktualisierungen (5–30 Min) |
| **Tage in der Vergangenheit** | 30 | Zeitraum für rückwirkend abgerufene Daten (z.B. Arbeiten/Schultermine) |
| **Tage in der Zukunft** | 180 | Zeitraum für im Voraus abgerufene Daten (z.B. Arbeiten/Schultermine) |

## 📊 Entitäten

Die Integration legt pro Schüler ein Gerät an, dazu das Gerät „Schulmanager Online“ für den Zugang. Alle Geräte werden dem Bereich „Schule“ zugeordnet.

> **Entity-IDs:** Home Assistant bildet neue Entity-IDs seit Version 2026.8 aus Bereich, Gerät und Name. Neu angelegte Entitäten beginnen deshalb mit `schule_`, z. B. `sensor.schule_max_mustermann_stundenplan_heute`. Entitäten, die schon vorher existierten, behalten ihre ID ohne Präfix – bei länger bestehenden Installationen kann es also beides geben. Die Liste unten zeigt die IDs ohne Präfix für Home Assistant auf Deutsch – die tatsächlichen IDs findest du am einfachsten über das jeweilige Gerät.

### Kalender
- `calendar.<schüler>_stundenplan` – Wöchentlicher Stundenplan mit Änderungen
- `calendar.<schüler>_arbeiten` – Klausuren und Tests
- `calendar.<schüler>_schultermine` – Schulweite Events (z.B. Schulball, BLF)
- `calendar.<schüler>_klassenbuch` – Klassenbucheinträge als ganztägige Termine (nur wenn aktiviert)
- `calendar.<schüler>_krankmeldungen` – Krankmeldungen als ganztägige Termine über den ganzen Zeitraum (nur wenn aktiviert, Beta)

### Binärsensoren
- `binary_sensor.<schüler>_krank_heute` – An, solange eine Krankmeldung den heutigen Tag abdeckt (nur wenn aktiviert, Beta; bei englischer Spracheinstellung `…_sick_today`)

### Sensoren
- `sensor.<schüler>_aktuelle_stunde` – Aktuelle Unterrichtsstunde (Echtzeit, Minutenaktualisierung). Entfallene Stunden werden übersprungen. Attribute: `current_subject`, `current_subject_full`, `current_subject_label`, `current_teacher`, `current_room`, `lesson_end`, `next_subject`, `next_lesson_start`
- `sensor.<schüler>_stundenplan_heute` – Stundenplan heute (Attribute `html`, `plain` und `raw`)
- `sensor.<schüler>_stundenplan_morgen` – Stundenplan morgen
- `sensor.<schüler>_stundenplan_anderungen` – Änderungen für heute/morgen
- `sensor.<schüler>_wochenplan_json` – Wochenplan als JSON (für [Stundenplan Card](https://github.com/fabel-smith/stundenplan-card))
- `sensor.<schüler>_tage_bis_nachste_arbeit` – Tage bis zur nächsten Arbeit
- `sensor.<schüler>_noten_<fachkürzel>` – Noten pro Fach (z. B. `noten_ma`, `noten_de`)
- `sensor.<schüler>_noten_gesamt` – Gesamtdurchschnitt
- `sensor.<schüler>_klassenbuch` – Anzahl der Klassenbucheinträge im laufenden Schuljahr (nur wenn aktiviert)
- `sensor.<schüler>_schule` – Schulname (Diagnose)
- `sensor.<schüler>_schul_id` – Schul-ID (Diagnose)

Im Punktesystem der Oberstufe (0–15) haben die Noten-Sensoren die Einheit „Punkte“, klassische Noten (1–6) haben keine Einheit. Das Attribut `grading_system` nennt das Notensystem mit der Bezeichnung aus Schulmanager („Noten 1 bis 6“ bzw. „Notenpunkte 0 bis 15“).

Pro Zugang am Gerät „Schulmanager Online“:
- **Ungelesene Elternbriefe** – Anzahl ungelesener Elternbriefe; Attribut `letters` mit `title`, `sent`, `deadline`, `students`, `text` (gekürzt) und `attachments`
- **Ungelesene Nachrichten** – Anzahl ungelesener Messenger-Nachrichten; Attribut `threads` mit `subject`, `sender`, `recipients`, `unread` und `last`

Die Entity-IDs lauten z. B. `sensor.schule_schulmanager_online_ungelesene_elternbriefe` (bzw. ohne `schule_`, wenn sie vor Home Assistant 2026.8 angelegt wurden). Hat die Schule das Elternbrief- bzw. Messenger-Modul nicht freigeschaltet, wird der jeweilige Sensor nicht angelegt.

> **Datenschutz/Lesestatus:** Für Elternbriefe wird nur die Liste *ungelesener* Briefe abgefragt (wie das Widget auf der Startseite des Portals) – kein Brief wird geöffnet. Beim Messenger werden nur Zähler und Unterhaltungen geladen, **keine Nachrichtentexte**, damit keine Lesebestätigungen ausgelöst werden. Briefinhalte, Namen und Unterhaltungen werden nicht in der Verlaufsdatenbank von Home Assistant gespeichert.

### To-Do Listen
- `todo.<schüler>_hausaufgaben` – Hausaufgaben mit Status-Verwaltung

Schulmanager selbst kennt kein „erledigt“. Häkchen und Löschen gelten nur in Home Assistant (Erledigt-Zeitpunkt und Löschen ab 0.15.0):

- **Abhaken** merkt sich den Zeitpunkt. Home Assistant zeigt ihn beim Öffnen der Hausaufgabe als „Erledigt …“ an, die Aktion `todo.get_items` liefert ihn als `completed`. Wird das Häkchen wieder entfernt, fällt der Zeitpunkt weg.
- **Löschen** blendet die Hausaufgabe dauerhaft aus, auch wenn Schulmanager sie weiter liefert. Das geht einzeln über **Eintrag löschen** oder für alle abgehakten auf einmal über das Menü im Abschnitt „Erledigt“ → **Erledigte Einträge entfernen**. Zurückholen lässt sich eine gelöschte Hausaufgabe nicht.

#### Erledigte Hausaufgaben automatisch aufräumen

Damit die erledigten Hausaufgaben nicht überquellen, gibt es einen Blueprint, der jeden Tag alle Hausaufgaben entfernt, die seit einer bestimmten Zahl von Tagen abgehakt sind (Standard: 14 Tage, um 3 Uhr nachts).

[![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FMrIcemanLE%2FSchulmanager-homeassistant%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fschulmanager%2Fhausaufgaben_aufraeumen.yaml)

1. Auf den Button klicken und den Blueprint importieren. Ohne den Button: **Einstellungen → Automationen & Szenen → Blueprints → Blueprint importieren** und diese Adresse eingeben: `https://github.com/MrIcemanLE/Schulmanager-homeassistant/blob/main/blueprints/automation/schulmanager/hausaufgaben_aufraeumen.yaml`
2. Beim Blueprint **Schulmanager – erledigte Hausaufgaben aufräumen** auf **Automatisierung erstellen** klicken.
3. Die Hausaufgabenlisten der Kinder auswählen, bei Bedarf Tage und Uhrzeit anpassen, speichern.

Hausaufgaben, die vor Version 0.15.0 abgehakt wurden, gelten als am Tag des Updates erledigt und werden also frühestens nach Ablauf der Frist entfernt.

### Button
- `button.schulmanager_online_jetzt_aktualisieren` – Manuelle Aktualisierung (am Gerät „Schulmanager Online“)

## 🔔 Ereignisse & Automatisierungen

### Neue Hausaufgaben
```yaml
trigger:
  - platform: event
    event_type: schulmanager_homework_new
action:
  - service: notify.mobile_app
    data:
      message: "Neue Hausaufgabe für {{ trigger.event.data.student_name }}: {{ trigger.event.data.item.subject }} - {{ trigger.event.data.item.homework }}"
```

### Neue Noten
```yaml
trigger:
  - platform: event
    event_type: schulmanager_grade_new
action:
  - service: notify.mobile_app
    data:
      message: "Neue Note für {{ trigger.event.data.student_name }} in {{ trigger.event.data.subject_name }}: {{ trigger.event.data.grade.display_value }}"
```

Beide Ereignisse enthalten `student_id` und `student_name`. `schulmanager_homework_new` liefert die Hausaufgabe unter `item` (u. a. `date`, `subject`, `homework`), `schulmanager_grade_new` zusätzlich `subject_id`, `subject_name` und unter `grade` die Note (u. a. `display_value` wie „2-“ oder „11“, `date`, `topic`).

### Neue Klassenbucheinträge
```yaml
trigger:
  - platform: event
    event_type: schulmanager_classbook_new
action:
  - service: notify.mobile_app
    data:
      title: "Klassenbuch {{ trigger.event.data.student_name }}: {{ trigger.event.data.type }}"
      message: "{{ trigger.event.data.subject }} ({{ trigger.event.data.teacher }}): {{ trigger.event.data.text }}"
```

Nur bestimmte Eintragsarten melden, zum Beispiel keine Sportbefreiungen:
```yaml
trigger:
  - platform: event
    event_type: schulmanager_classbook_new
    event_data:
      type: Fehlverhalten
```

Mehr dazu unter [Klassenbuch](#-klassenbuch).

### Stundenplan-Benachrichtigung
```yaml
trigger:
  - platform: time
    at: "07:00:00"
action:
  - service: notify.mobile_app
    data:
      title: "Stundenplan heute"
      message: |
        {{ state_attr('sensor.schueler_beispiel_stundenplan_heute', 'plain') }}
```

Das `plain`-Attribut enthält eine lesbare Version des Stundenplans mit Emoji-Markierung.

## 📅 Stundenplan Card

Mit dem `wochenplan_json`-Sensor lässt sich die [Stundenplan Card](https://github.com/fabel-smith/stundenplan-card) direkt mit Echtzeitdaten aus dem Schulmanager befüllen:

1. Stundenplan Card installieren (HACS → [fabel-smith/stundenplan-card](https://github.com/fabel-smith/stundenplan-card))
2. Karte hinzufügen → Datenquelle: **„Beliebiger Sensor (JSON)“**
3. Sensor auswählen: `sensor.<schüler>_wochenplan_json`, Attribut: `plan`

Jede Zelle enthält mehrzeilig Fach, Lehrkraft und Raum (die Karte muss Zeilenumbrüche darstellen). Änderungen werden direkt an der betroffenen Zeile markiert, der bisherige Wert steht in Klammern: `rei (ber) 🔁` bei Vertretung/Lehrkraftwechsel, `U04 (Ch) 🚪` bei Raumwechsel, `Ma (D) ⚠️` bei geändertem Fach, `E ❌` bei Entfall, `M 📝` bei Prüfung. Sonderstunden und sonstige Änderungen ohne erkennbaren Unterschied erhalten ein `⚠️` am Fach. Fehlt die Lehrkraft- bzw. Raumangabe, steht `🔁` bzw. `🚪` am Fach. Mehrere Stunden in derselben Zelle werden durch eine Leerzeile getrennt. Am Wochenende wird automatisch die nächste Woche angezeigt.

## 🛠️ Aktionen (Dienste)

### `schulmanager.refresh`
Löst eine manuelle Aktualisierung aus (respektiert Cooldown).

```yaml
service: schulmanager.refresh
```

### `schulmanager.clear_cache`
Löscht Sitzungsdaten/Cache der Integration (z.B. bei Login-Problemen).

```yaml
service: schulmanager.clear_cache
```

### `schulmanager.clear_debug`
Löscht alle Debug-Dateien im Integrationsordner, auch solche aus älteren Versionen. Nur für Administratoren.

```yaml
service: schulmanager.clear_debug
```

### `schulmanager.get_schedule`
Liefert den Stundenplan aller Kinder strukturiert als Antwort, gedacht für Karten und Integrationen wie die [Stundenplan Suite](https://github.com/fabel-smith/stundenplan-suite). Die Aktion fragt Schulmanager nicht neu ab, sondern gibt die zuletzt abgerufenen Daten zurück. Optional lässt sie sich mit `config_entry_id` auf einen Schulmanager-Eintrag und mit `student_id` auf ein Kind einschränken.

Das Format trägt `schema_version: 1`. Neue Angaben kommen nur als zusätzliche Felder hinzu. Ändert sich ein bestehendes Feld, steigt `schema_version`.

```yaml
action: schulmanager.get_schedule
data:
  student_id: "1234567"   # optional
response_variable: stundenplan
```

Pro Kind enthält die Antwort einen `status` (`ok`, `stale` = letzter Abruf fehlgeschlagen, ältere Daten, `unavailable` = noch keine Daten), den abgerufenen Zeitraum, die Stundenzeiten und für jeden Tag die Stunden mit Fach, Kurs bzw. Gruppe, Lehrkräften, Räumen und Änderungen. Liefert die Schule mehrere Kurse in derselben Stunde, erscheint jeder Kurs einzeln.

Lehrkräfte stehen mit in der Liste. Das Feld `role` sagt, wessen Stundenplan es ist (`student` oder `teacher`, ab 0.16.0b2). `student_id` lautet bei Lehrkräften `teacher_<id>`.

Neben Fachkürzel (`subject`) und Fachname (`subject_full`) enthält jede Stunde die Bezeichnung, die die Schule für den Kurs vergibt (`subject_label`, z. B. „WU Klettern“ statt „Sport (mw)“). Ohne Bezeichnung ist das Feld leer. Dieselbe Angabe steht im Attribut `raw` der Stundenplan-Sensoren, in den Stundenplanänderungen und als `current_subject_label` im Sensor „Aktuelle Stunde“.

Sobald sich der Stundenplan eines Kindes ändert, löst die Integration das Ereignis `schulmanager_schedule_updated` aus (mit `config_entry_id` und `student_ids`).

## 📒 Klassenbuch

Zeigt die Einträge, die Eltern im Portal unter **Berichte → Einträge** sehen. Dafür muss die Schule sie für Eltern freigeben. Verfügbar ab Version 0.14.0. Die Funktion ist ab Werk aus und lässt sich in den Optionen der Integration mit **Klassenbucheinträge abrufen** einschalten.

> **Datenschutz:** Die Texte können sensibel sein (etwa bei Fehlverhalten) und sind für alle Benutzer deiner Home-Assistant-Installation sichtbar. Ereignisse und Logbucheinträge samt Text landen in der Verlaufsdatenbank, das Attribut `entries` des Sensors nicht. Diagnose-Downloads enthalten weder die Texte noch die Namen der Lehrkräfte.

### Ereignis `schulmanager_classbook_new`

Wird für jeden neuen Eintrag einmal ausgelöst, auch wenn der Eintrag entstanden ist, während Home Assistant aus war. Beim ersten Abruf gibt es keine Ereignisse, die vorhandenen Einträge gelten dann als bekannt. Neue Einträge werden beim stündlichen Abruf erkannt.

| Feld | Inhalt |
|------|--------|
| `student_id`, `student_name` | Kind |
| `config_entry_id` | Zugang in Home Assistant |
| `entity_id` | Klassenbuch-Kalender des Kindes |
| `date` | Datum des Eintrags (`2026-09-25`) |
| `type` | Eintragsart, von der Schule festgelegt (z. B. `Fehlverhalten`) |
| `subject`, `subject_abbreviation` | Fach (kann leer sein) |
| `teacher` | Lehrkraft (kann leer sein) |
| `text` | Text des Eintrags (kann leer sein) |

Das Portal vergibt keine Kennung für Einträge. Ändert eine Lehrkraft einen Eintrag nachträglich, zählt er deshalb als neu und löst das Ereignis noch einmal aus. Beispiele für Automationen stehen unter [Ereignisse & Automatisierungen](#-ereignisse--automatisierungen).

### Logbuch

Jeder neue Eintrag erscheint im Logbuch von Home Assistant, zum Beispiel: *Max Mustermann Klassenbuch: Fehlverhalten (Geographie, Eva Meier): Text des Eintrags*. Die Logbuch-Karte zeigt die Einträge eines Kindes, wenn sie auf dessen Kalender zeigt:

```yaml
type: logbook
title: Klassenbuch
hours_to_show: 240
target:
  entity_id: calendar.schueler_beispiel_klassenbuch
```

Das Logbuch enthält nur Einträge, die seit dem Einschalten neu dazugekommen sind, und Home Assistant behält seinen Verlauf standardmäßig 10 Tage (`purge_keep_days`). Für einen vollständigen Überblick eignet sich die Karte im nächsten Abschnitt.

### Übersicht mit Filter fürs Dashboard

Das Attribut `entries` des Sensors enthält alle Einträge des laufenden Schuljahres, das Attribut `counts` die Anzahl je Eintragsart. Damit lässt sich eine filterbare Liste bauen:

1. Unter **Einstellungen → Geräte & Dienste → Helfer** einen Helfer vom Typ **Dropdown** mit dem Namen `Klassenbuch Art` anlegen. Als Optionen `Alle` und die Eintragsarten deiner Schule eintragen. Die Namen stehen im Attribut `counts`.
2. Diese Karte ins Dashboard einfügen und die Sensor-ID anpassen:

```yaml
type: vertical-stack
cards:
  - type: entities
    entities:
      - input_select.klassenbuch_art
  - type: markdown
    title: Klassenbuch
    content: |
      {% set art = states('input_select.klassenbuch_art') %}
      {% set eintraege = state_attr('sensor.schueler_beispiel_klassenbuch', 'entries') or [] %}
      {% if art != 'Alle' %}{% set eintraege = eintraege | selectattr('type', 'eq', art) | list %}{% endif %}
      {% for e in eintraege %}
      - **{{ strptime(e.date, '%Y-%m-%d').strftime('%d.%m.%Y') }} · {{ e.type }}**{{ ' · ' ~ e.subject if e.subject else '' }}{{ ': ' ~ e.text if e.text else '' }}
      {% else %}
      Keine Einträge
      {% endfor %}
```

Bei mehreren Kindern die Markdown-Karte pro Kind einmal einfügen.

## 📝 Beispiel Lovelace-Karte

```yaml
type: vertical-stack
cards:
  - type: calendar
    entities:
      - calendar.schueler_beispiel_stundenplan
  - type: todo-list
    entity: todo.schueler_beispiel_hausaufgaben
  - type: entities
    entities:
      - sensor.schueler_beispiel_noten_gesamt
      - sensor.schueler_beispiel_tage_bis_nachste_arbeit
```

## 📆 Zusätzliche Kalender (Beta)

Ab Version 0.16.0b3 lassen sich pro Kind zwei eigene Kalender hinterlegen, deren Termine zusätzlich zu denen der Schule erscheinen:

- **Eigene Schultermine** erscheinen im Kalender „Schultermine“ des Kindes.
- **Eigene Arbeiten** erscheinen im Kalender „Arbeiten“ und zählen bei **Tage bis nächste Arbeit** mit. Jeder Termin in diesem Kalender gilt als Arbeit. Ein Titel wie „Mathe: Bruchrechnen“ wird in Fach und Thema zerlegt.

Einstellen bei der Einrichtung oder später unter Einstellungen → Geräte & Dienste → Schulmanager Online → **Konfigurieren** → **Zusätzliche Kalender**. Beide Felder sind freiwillig; ein geleertes Feld entfernt den Kalender wieder.

Es geht jeder Kalender, den Home Assistant kennt, zum Beispiel ein [lokaler Kalender](https://www.home-assistant.io/integrations/local_calendar/), ein Google-Kalender oder CalDAV. Die Integration liest diese Kalender nur: Termine legst du im gewählten Kalender an und änderst sie dort. Änderungen erscheinen ohne Abruf beim Schulmanager. Die Kalender der Integration selbst stehen nicht zur Auswahl.

In den Attributen von **Tage bis nächste Arbeit** tragen eigene Arbeiten `type: Eigene Arbeit` und `own: true`, Arbeiten aus dem Schulmanager `own: false`.

> **Hinweis:** Berücksichtigt werden Termine im Zeitraum von **Tage in der Vergangenheit** bis **Tage in der Zukunft**.

## 🤒 Krankmeldungen (Beta)

Zeigt die Krankmeldungen, die im Schulmanager unter **Krankmeldungen** (Schulen können das Modul in „Absenzmeldung“ umbenennen) erfasst sind, egal ob von den Eltern oder von der Schule. Verfügbar ab Version 0.16.0b1 als Beta. Die Funktion ist ab Werk aus und lässt sich in den Optionen der Integration mit **Krankmeldungen abrufen** einschalten. Der Zeitraum richtet sich nach **Tage in der Vergangenheit** (Standard: 30 Tage), Krankmeldungen in der Zukunft werden immer mit abgerufen.

- **Binärsensor „Krank heute“:** an, solange eine Krankmeldung den heutigen Tag abdeckt. Der Wechsel auf den neuen Tag passiert um Mitternacht. Eine Krankmeldung ab einer Uhrzeit (Kind wird mittags abgeholt) zählt für den ganzen Tag.
- **Kalender „Krankmeldungen“:** jede Krankmeldung als ganztägiger Termin über ihren ganzen Zeitraum. Die Beschreibung nennt die Uhrzeit, den Stand der Entschuldigung und wer die Krankmeldung erfasst hat.

Attribute des Binärsensors:

| Attribut | Bedeutung |
|----------|-----------|
| `start_date`, `end_date` | Zeitraum der heutigen Krankmeldung (nur wenn der Sensor an ist) |
| `start_time` | Uhrzeit, ab der das Kind krank ist, falls angegeben (nur wenn an) |
| `excused` | `true`, sobald die Schule die Entschuldigung entgegengenommen hat (Schulmanager-Feld `handedInCertificate`, nur wenn an) |
| `source` | Wer die Krankmeldung erfasst hat, z. B. `Parent` (Eltern) oder `Internal` (Schule) (nur wenn an) |
| `unexcused_count` | Anzahl der Krankmeldungen im Zeitraum, deren Entschuldigung noch offen ist |
| `notes` | Liste der Krankmeldungen im Zeitraum, neueste zuerst (wird nicht in der Historie gespeichert) |

Beispiel: Morgens keine Schulansage, wenn das Kind krank ist:

```yaml
conditions:
  - condition: state
    entity_id: binary_sensor.schule_max_mustermann_krank_heute
    state: "off"
```

> **Hinweis zur Entschuldigung:** Schulen können in Schulmanager einstellen, Online-Krankmeldungen automatisch zu entschuldigen. Ob `excused` dann sofort `true` ist, konnte ich nicht prüfen (an der Testschule ist die Einstellung aus). Bitte melden, falls `unexcused_count` bei dir dauerhaft hochzählt.

> **Datenschutz:** Krankmeldungen sind Gesundheitsdaten und für alle Benutzer deiner Home-Assistant-Installation sichtbar. Der Kommentar, den Eltern zur Krankmeldung schreiben können, wird bewusst nicht übernommen. Der Zustand des Binärsensors und seine Attribute außer `notes` landen wie bei jeder Entität in der Verlaufsdatenbank.

## 👩‍🏫 Lehrkräfte (Beta)

Ab Version 0.16.0b2 lässt sich die Integration auch mit einem Lehrerkonto einrichten. Die Lehrkraft erscheint als eigenes Gerät (Modell „Lehrkraft“) und bekommt ihren eigenen Stundenplan, so wie ihn die Web-App unter **Stundenplan** zeigt, mit Vertretungen, Entfall und Raumänderungen:

- `calendar.<lehrkraft>_stundenplan`
- `sensor.<lehrkraft>_aktuelle_stunde`
- `sensor.<lehrkraft>_stundenplan_heute` und `sensor.<lehrkraft>_stundenplan_morgen`
- `sensor.<lehrkraft>_stundenplan_anderungen`
- `sensor.<lehrkraft>_wochenplan_json` (für die Stundenplan Card)
- die Diagnose-Sensoren „Schule“ und „Schul-ID“

Die Anzahl ungelesener Messenger-Nachrichten kommt wie bei Eltern über den Sensor am Gerät „Schulmanager Online“. Hausaufgaben, Noten, Arbeiten, Klassenbuch und Krankmeldungen gehören zu einem Schüler und gibt es für Lehrkräfte nicht. Ist dasselbe Konto zugleich Elternkonto, erscheinen Kinder und Lehrkraft nebeneinander. Krankmeldungen fragt die Integration auch dann nur für die eigenen Kinder ab.

> **Beta:** Ich habe kein Lehrerkonto und habe die Abfrage aus der Web-App übernommen. Erprobt wird sie gerade mit einem Lehrer (#32). Wenn Stunden fehlen oder falsch angezeigt werden, hilft ein Issue mit den Debug-Dateien (siehe [Fehlersuche](#-fehlersuche)).

## ❓ Häufige Fragen

**Q: Warum werden keine Noten angezeigt?**
A: Stelle sicher, dass "Noten abrufen" in den Optionen aktiviert ist. Die API liefert nur Noten, die auch im Schulmanager-Portal sichtbar sind.

**Q: Kann ich beide Schulen meiner Kinder nutzen?**
A: Ja! Ab v0.6.0 werden automatisch alle Schulen eingebunden. Jeder Schüler hat einen Diagnose-Sensor, der die Schulzugehörigkeit zeigt.

**Q: Kann ich mehrere Schulmanager-Accounts verwenden?**
A: Ja! Die Integration kann mehrfach eingerichtet werden. Füge einfach die Integration erneut hinzu und verwende andere Zugangsdaten.

**Q: Was bedeuten die Emojis im Stundenplan?**
A: ❌ = Entfall, 🔁 = Vertretung/Sonderstunde/Lehrerwechsel/geänderter Unterricht, 🚪 = Raumwechsel, 📝 = Prüfung

**Q: Wie oft aktualisiert die Integration?**
A: Automatisch einmal pro Stunde. Zusätzlich lässt sich jederzeit manuell aktualisieren (Button oder Dienst `schulmanager.refresh`), mit einstellbarer Wartezeit zwischen zwei manuellen Abrufen (Standard: 5 Min).

**Q: Werden Noten im Punktesystem der gymnasialen Oberstufe (Sek II) unterstützt?**
A: Ja, ab v0.10.0. Kurse mit dem 0–15-Punkte-System werden automatisch erkannt und korrekt dargestellt – keine Konfiguration nötig. Der Gesamtdurchschnitt wird im Notensystem berechnet, in dem die meisten Fächer benotet sind (beide Systeme werden nie gemischt), und trägt im Punktesystem die Einheit „Punkte“. Er ist ein einfacher Mittelwert der Kurse, keine Abitur-Prognose.

**Q: Funktioniert die Zwei-Faktor-Anmeldung von Schulmanager?**
A: Ja, ab v0.13.0. Bei der Einrichtung gibst du den Code einmal ein. Schulmanager merkt sich Home Assistant danach wie die Schulmanager-App als Gerät, weitere Anmeldungen brauchen keinen Code. Läuft das Gerät ab oder wird es entfernt, erscheint unter Einstellungen → System → Reparaturen der Hinweis „Zwei-Faktor-Code nötig“. Ein Klick darauf öffnet einen Dialog, in dem du nur den aktuellen Code eingibst. Entfernst du die Integration, wird das Gerät auch aus deinem Schulmanager-Konto gelöscht.

**Q: Was passiert, wenn sich mein Schulmanager-Passwort ändert?**
A: Home Assistant zeigt automatisch eine Reauth-Benachrichtigung an, über die du die neuen Zugangsdaten eingeben kannst, ohne die Integration neu einzurichten.

**Q: Was passiert, wenn Schulmanager gerade nicht erreichbar ist?**
A: Die betroffenen Entitäten zeigen „Nicht verfügbar“, bis der nächste Abruf klappt (automatisch nach spätestens einer Stunde oder über „Jetzt aktualisieren“). Scheitert nur ein Teil, etwa die Noten, bleiben Stundenplan, Hausaufgaben und Co. normal verfügbar. Die Hausaufgabenliste behält ihre Einträge und Häkchen.

## 🗑️ Entfernen

1. Einstellungen → Geräte & Dienste → Schulmanager Online → ⋮ → **Löschen**
2. Optional in HACS: Schulmanager Online → ⋮ → **Entfernen**, danach Home Assistant neu starten

Beim Löschen entfernt die Integration auch ihre gespeicherten Daten (abgehakte Hausaufgaben, bekannte Klassenbucheinträge) und das gemerkte Gerät aus deinem Schulmanager-Konto, falls du die Zwei-Faktor-Anmeldung nutzt.

## 🐛 Fehlersuche

### Debug-Protokollierung
1. Einstellungen → Geräte & Dienste → Schulmanager Online → ⋮ → **Debug-Protokoll aktivieren**
2. Das Problem nachstellen (z. B. über den Button „Jetzt aktualisieren“)
3. Über dasselbe Menü **Debug-Protokoll deaktivieren** – Home Assistant lädt das Log automatisch herunter

Solange die Debug-Protokollierung aktiv ist, speichert die Integration zusätzlich die API-Antworten unter `<config>/custom_components/schulmanager/debug/`. Mit dem Dienst `schulmanager.clear_debug` lassen sie sich wieder löschen.

### Diagnose-Download
Einstellungen → Geräte & Dienste → Schulmanager Online → ⋮ → **Diagnosedaten herunterladen** liefert einen Datenexport für Fehlerberichte.

### Datenschutz bei Fehlerberichten
Logs, Debug-Dateien und Diagnose werden automatisch pseudonymisiert: Namen der Kinder und Eltern, E-Mail-Adresse, Schüler-IDs sowie Name und Adresse der Schule erscheinen als Platzhalter wie `<Kind 1>` oder `<Schule>`. Die Diagnose enthält außerdem keine Freitexte (Elternbriefe, Hausaufgaben, Nachrichten). Debug-Dateien können in Freitexten noch Namen anderer Personen enthalten – bitte vor dem Teilen kurz durchsehen.

## 🤝 Beitragen

Issues und Pull Requests sind willkommen: https://github.com/MrIcemanLE/Schulmanager-homeassistant

## 📄 Lizenz

MIT License – siehe [LICENSE](LICENSE)

---

**Hinweis**: Diese Integration ist nicht offiziell von Schulmanager Online unterstützt.
