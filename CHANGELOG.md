# Schulmanager Integration – Changelog

## 0.16.0b3 (2026-12-22) – Beta

> ⚠️ **Ab dieser Beta ist Home Assistant 2026.5 oder neuer nötig.** Mit älteren Versionen bleib bei 0.15.1.

**Kurz gesagt:** Neu: Pro Kind lassen sich eigene Kalender für zusätzliche Schultermine und Arbeiten hinterlegen. Enthält außerdem die Krankmeldungen aus 0.16.0b1 und den Lehrerzugang aus 0.16.0b2.

### ✨ Neu

- **Zusätzliche Kalender (Danke an @GitMensch, Issues #29 und #30):**
  - Pro Kind lassen sich zwei Kalender hinterlegen: einer für **eigene Schultermine** und einer für **eigene Arbeiten**. Ihre Termine erscheinen zusätzlich zu denen der Schule in den Kalendern „Schultermine“ und „Arbeiten“ des Kindes.
  - Eigene Arbeiten zählen bei **Tage bis nächste Arbeit** mit. Ein Titel wie „Mathe: Bruchrechnen“ wird in Fach und Thema zerlegt.
  - Einstellen bei der Einrichtung oder später unter **Konfigurieren** → **Zusätzliche Kalender**. Es geht jeder Kalender, den Home Assistant kennt, zum Beispiel ein lokaler Kalender, Google oder CalDAV. Die Integration liest diese Kalender nur.
  - Die Funktion ist eine Beta. Rückmeldungen gern im Issue #30.

### 🔧 Geändert

- **Konfigurieren** öffnet jetzt ein Menü: **Allgemeine Einstellungen** (die bisherigen Optionen) und **Zusätzliche Kalender**.
- **Tage bis nächste Arbeit:** Jede Arbeit in `upcoming_exams` hat das neue Feld `own` (`true` für eigene Arbeiten). `upcoming_exams` ist jetzt immer vorhanden, auch als leere Liste.

---

## 0.16.0b2 (2026-12-18) – Beta

**Kurz gesagt:** Neu: Die Integration lässt sich jetzt auch mit einem Lehrerkonto einrichten und zeigt den eigenen Stundenplan mit Vertretungen. Enthält außerdem die Krankmeldungen aus 0.16.0b1.

### ✨ Neu

- **Lehrkräfte (Danke an @thokabitter, Issue #32):**
  - Eigenes Gerät pro Lehrkraft mit Kalender „Stundenplan“, „Aktuelle Stunde“, „Stundenplan heute/morgen“, „Stundenplanänderungen“ und „Wochenplan JSON“.
  - Ungelesene Messenger-Nachrichten kommen wie bei Eltern über das Gerät „Schulmanager Online“.
  - Hausaufgaben, Noten, Arbeiten, Klassenbuch und Krankmeldungen gehören zu einem Schüler und gibt es für Lehrkräfte nicht.
  - **Beta, noch nicht mit einem Lehrerkonto erprobt:** Die Abfrage ist aus der Web-App übernommen. Rückmeldungen gern im Issue #32.
  - `schulmanager.get_schedule` enthält jetzt pro Eintrag das Feld `role` (`student` oder `teacher`).

### 🔒 Geändert

- **Krankmeldungen:** Die Integration fragt nur noch die Krankmeldungen der eigenen Kinder ab. Vorher kam die Antwort für das ganze Konto, was bei einem Konto mit Lehrerrechten auch fremde Meldungen hätte enthalten können (ungeprüft). Wer als Lehrkraft mit eigenem Kind die 0.16.0b1 mit Debug-Logging genutzt hat, sollte die Datei `calls_response_sick_notes.json` im Debug-Ordner löschen.

---

## 0.16.0b1 (2026-12-15) – Beta

**Kurz gesagt:** Neu: Krankmeldungen pro Kind als Binärsensor „Krank heute“ und als Kalender, zum Beispiel für Heizung oder Schulansagen an Krankheitstagen. Die Funktion ist ab Werk aus.

### ✨ Neu

- **Krankmeldungen (Danke an @heisenbugcoder, Issue #33):**
  - **Binärsensor „Krank heute“** pro Kind: an, solange eine Krankmeldung den heutigen Tag abdeckt, mit Wechsel um Mitternacht. Attribute: Zeitraum (`start_date`, `end_date`), `start_time`, `excused` (Entschuldigung entgegengenommen), `source`, `unexcused_count` und die Liste `notes`.
  - **Kalender „Krankmeldungen“** pro Kind: jede Krankmeldung als ganztägiger Termin über ihren ganzen Zeitraum.
  - Einschalten in den Optionen mit **Krankmeldungen abrufen**. Der Zeitraum richtet sich nach **Tage in der Vergangenheit**. Der Kommentar der Eltern wird nicht übernommen.
  - Ob `excused` bei Schulen mit „Online-Krankmeldungen automatisch entschuldigen“ sofort `true` ist, ist ungeprüft (Rückmeldung willkommen).
  - Die Funktion ist eine Beta: Namen und Attribute können sich noch ändern. Rückmeldungen gern im Issue #33.

---

## 0.15.1 (2026-12-14)

### 🐛 Bugfixes

- **Stundenplan heute/morgen nach Mitternacht (Folge aus Issue #28, danke an @GitMensch):** „Stundenplan heute“, „Stundenplan morgen“ und „Stundenplanänderungen“ zeigten nach Mitternacht bis zum nächsten Abruf (bis zu einer Stunde) noch den Vortag. Sie wechseln jetzt genau um Mitternacht auf den neuen Tag.
- **Tage bis nächste Arbeit** zählt jetzt ebenfalls um Mitternacht herunter und nicht erst beim nächsten Abruf.

---

## 0.15.0 (2026-12-13)

> ⚠️ **Kein Zurück auf 0.14.x:** Diese Version stellt die gespeicherten Häkchen der Hausaufgabenlisten auf ein neues Format um, das ältere Versionen nicht lesen können. Wer danach wieder eine 0.14.x installiert, hat keine Hausaufgabenlisten mehr, bis die Datei `.storage/schulmanager.<ID>.todo_statuses` gelöscht ist (dabei gehen die Häkchen verloren). Vor dem Update am besten ein Backup machen. Außerdem braucht die Integration jetzt **Home Assistant 2025.12** oder neuer.

**Kurz gesagt:** Abgehakte Hausaufgaben lassen sich jetzt löschen, und ein Blueprint räumt erledigte Hausaufgaben nach einer einstellbaren Zahl von Tagen automatisch auf. Außerdem zeigt der Sensor „Aktuelle Stunde“ entfallene Stunden nicht mehr als Unterricht an.

### ✨ Neu

- **Erledigte Hausaufgaben aufräumen (Danke an @firebirder78-a11y fürs Vorschlagen und Testen, Issue #24):**
  - **Erledigt-Zeitpunkt:** Beim Abhaken merkt sich Home Assistant den Zeitpunkt und zeigt ihn beim Öffnen der Hausaufgabe als „Erledigt …“ an. Wird das Häkchen wieder entfernt, fällt der Zeitpunkt weg. Hausaufgaben, die schon vor dem Update abgehakt waren, gelten als am Tag des Updates erledigt.
  - **Löschen:** Hausaufgaben lassen sich jetzt über **Eintrag löschen** oder im Abschnitt „Erledigt“ über **Erledigte Einträge entfernen** löschen. Sie bleiben in Schulmanager erhalten und werden in Home Assistant dauerhaft ausgeblendet.
  - **Blueprint „Schulmanager – erledigte Hausaufgaben aufräumen“:** entfernt jeden Tag Hausaufgaben, die seit einer einstellbaren Zahl von Tagen abgehakt sind (Standard: 14 Tage). Import per Button, Anleitung in der README.

### 🐛 Bugfixes

- **Aktuelle Stunde zeigte Ausfall als Unterricht (Danke an @GitMensch, Issue #28):** Entfallene Stunden zählten als Unterricht. Fielen etwa die ersten Stunden aus, zeigte der Sensor „Unterricht“ statt „Unterricht ab 11:05 Uhr“. Fallen alle Stunden eines Tages aus, zeigt er jetzt „Schulfrei“.
- **Aktuelle Stunde nach Mitternacht:** Bis zum nächsten Abruf galt noch der Stundenplan vom Vortag. Der Sensor richtet sich jetzt sofort nach dem neuen Tag.
- **Attribute der aktuellen Stunde:** `current_subject`, `current_subject_label`, `next_subject`, `next_lesson_start` und die übrigen Attribute des Sensors „Aktuelle Stunde“ fehlten bisher immer.
- **Ausfälle im Stundenplan-Kalender** hießen immer „❌ Unterricht“. Jetzt stehen dort Fach und Raum der entfallenen Stunde, die Beschreibung nennt die Lehrkraft.

---

## 0.15.0b1 (2026-12-01) – Beta

> ⚠️ **Kein Zurück auf 0.14.x:** Diese Version stellt die gespeicherten Häkchen der Hausaufgabenlisten auf ein neues Format um, das ältere Versionen nicht lesen können. Wer danach wieder eine 0.14.x installiert, hat keine Hausaufgabenlisten mehr, bis die Datei `.storage/schulmanager.<ID>.todo_statuses` gelöscht ist (dabei gehen die Häkchen verloren). Vor dem Update am besten ein Backup machen. Außerdem braucht die Integration jetzt **Home Assistant 2025.12** oder neuer.

**Kurz gesagt:** Abgehakte Hausaufgaben lassen sich jetzt löschen, und Home Assistant merkt sich, wann eine Hausaufgabe abgehakt wurde. Ein neuer Blueprint räumt damit erledigte Hausaufgaben nach einer einstellbaren Zahl von Tagen automatisch auf.

### ✨ Neu

- **Erledigte Hausaufgaben aufräumen (Danke an @firebirder78-a11y, Issue #24):**
  - **Erledigt-Zeitpunkt:** Beim Abhaken merkt sich Home Assistant den Zeitpunkt und zeigt ihn beim Öffnen der Hausaufgabe als „Erledigt …“ an. Wird das Häkchen wieder entfernt, fällt der Zeitpunkt weg. Hausaufgaben, die schon vor dem Update abgehakt waren, gelten als am Tag des Updates erledigt.
  - **Löschen:** Hausaufgaben lassen sich jetzt über **Eintrag löschen** oder im Abschnitt „Erledigt“ über **Erledigte Einträge entfernen** löschen. Sie bleiben in Schulmanager erhalten und werden in Home Assistant dauerhaft ausgeblendet.
  - **Blueprint „Schulmanager – erledigte Hausaufgaben aufräumen“:** entfernt jeden Tag Hausaufgaben, die seit einer einstellbaren Zahl von Tagen abgehakt sind (Standard: 14 Tage). Import per Button, Anleitung in der README.

---

## 0.14.1 (2026-12-01)

**Kurz gesagt:** Die Anmeldung funktioniert wieder. Schulmanager hat Ende November die Anmeldung umgestellt, seitdem scheiterte sie mit „get_salt_failed:404“. Außerdem enthält die Version die verlässlichere Fehlerbehandlung aus der Testversion 0.14.1b1: Antwortet Schulmanager einmal nicht, zeigen die Entitäten „Nicht verfügbar“ statt eines leeren Stundenplans, und ein geändertes Passwort meldet Home Assistant zuverlässig als erneute Anmeldung.

### 🐛 Bugfixes

- **Anmeldung schlug fehl (Danke an @xsasx für Analyse und Fix, PR #26, und an @Boinix1, @Fireblade900rr und @Grindrand, Issue #25):** Schulmanager hat einen Schritt der Anmeldung abgeschafft, den die Integration noch benutzt hat. Seitdem scheiterte jede Anmeldung mit `get_salt_failed:404`, in allen Versionen, und alle Entitäten waren nicht verfügbar. Die Integration meldet sich jetzt so an wie die Schulmanager-Webseite. Konten mit Zwei-Faktor-Anmeldung waren nur betroffen, wenn eine neue Anmeldung mit Passwort nötig wurde.
- **Störung sah aus wie „keine Daten“:** Schlug ein Abruf fehl, zeigten die Stundenplan-Sensoren „Schulfrei“, die Hausaufgabenliste war leer, und Kalender und „Tage bis nächste Arbeit“ zeigten nichts. Jetzt werden nur die betroffenen Entitäten nicht verfügbar, und die Hausaufgabenliste behält Einträge und Häkchen.
- **Geändertes Passwort:** Home Assistant bittet jetzt um eine erneute Anmeldung. Bisher lieferte die Integration still leere Daten oder versuchte es beim Start endlos neu. Das betraf vor allem Konten mit Kindern an mehreren Schulen und ältere Installationen.
- **Erneute Anmeldung:** Ein Verbindungsfehler erscheint nicht mehr als „Ungültige Anmeldedaten“. Zugangsdaten eines anderen Schulmanager-Kontos werden abgelehnt, statt den Eintrag unbemerkt umzustellen.
- **Datum um Mitternacht:** „Wochenende“, „Tage bis nächste Arbeit“ und die Kalenderwoche richten sich jetzt nach der Zeitzone von Home Assistant. In Docker-Installationen ohne eingestellte Zeitzone waren sie bis 1 bzw. 2 Uhr nachts noch auf dem Vortag.
- **Weniger Anfragen beim Start:** Beim Laden der Integration wurden bisher bis zu zwei zusätzliche komplette Abrufe ausgelöst.
- **Button „Jetzt aktualisieren“:** Während der Wartezeit zwischen zwei manuellen Abrufen passierte beim Drücken nichts. Jetzt erscheint eine Meldung mit der verbleibenden Zeit.
- **Diagnose:** zeigt den Anmeldestatus wieder richtig an.

### ✨ Verbesserungen

- **Kalender** aktualisieren sich sofort mit neuen Daten statt bis zu einer Minute später. Der Stundenplan-Kalender hängt jetzt am Gerät des Kindes. Namen und Entity-IDs bleiben gleich.
- **Aktionen** (`schulmanager.refresh` usw.) sind immer vorhanden und haben übersetzte Namen. `schulmanager.refresh` aktualisiert alle Einträge, auch wenn einer gerade in der Wartezeit ist.
- **Abgehakte Hausaufgaben** werden pro Integrationseintrag gespeichert und beim Löschen der Integration entfernt. Häkchen von Hausaufgaben, die Schulmanager nicht mehr liefert, werden vergessen. Bestehende Häkchen werden übernommen.
- **Geräte von Kindern,** die das Konto nicht mehr hat, lassen sich jetzt löschen.
- **Kleinere Datenbank:** Große Attribute (`raw`, `html`, `plain` der Stundenplan-Sensoren, `plan` des Wochenplans) landen nicht mehr im Verlauf. Live sind sie unverändert da, Karten und Vorlagen funktionieren weiter.

### ℹ️ Gut zu wissen

- Das Attribut `last_updated` an den Noten-, Prüfungs- und Stundenplanänderungs-Sensoren entfällt. Es änderte sich bei jedem Abruf und erzeugte stündlich neue Einträge in der Datenbank. Den Zeitpunkt der letzten Änderung zeigt Home Assistant am Zustand selbst.
- Voraussetzung ist jetzt Home Assistant 2024.11. Ältere Versionen funktionierten technisch schon seit einiger Zeit nicht mehr.
- Die README beschreibt jetzt auch, wie man die Integration entfernt.

---

## 0.14.1b1 (2026-11-25) – Beta

**Kurz gesagt:** Testversion mit verlässlicherer Fehlerbehandlung. Antwortet Schulmanager einmal nicht, zeigen die Entitäten „Nicht verfügbar“ statt eines leeren Stundenplans oder einer geleerten Hausaufgabenliste. Ein geändertes Passwort meldet Home Assistant jetzt zuverlässig als erneute Anmeldung.

### 🐛 Bugfixes

- **Störung sah aus wie „keine Daten“:** Schlug ein Abruf fehl, zeigten die Stundenplan-Sensoren „Schulfrei“, die Hausaufgabenliste war leer, und Kalender und „Tage bis nächste Arbeit“ zeigten nichts. Jetzt werden nur die betroffenen Entitäten nicht verfügbar, und die Hausaufgabenliste behält Einträge und Häkchen.
- **Geändertes Passwort:** Home Assistant bittet jetzt um eine erneute Anmeldung. Bisher lieferte die Integration still leere Daten oder versuchte es beim Start endlos neu. Das betraf vor allem Konten mit Kindern an mehreren Schulen und ältere Installationen.
- **Erneute Anmeldung:** Ein Verbindungsfehler erscheint nicht mehr als „Ungültige Anmeldedaten“. Zugangsdaten eines anderen Schulmanager-Kontos werden abgelehnt, statt den Eintrag unbemerkt umzustellen.
- **Datum um Mitternacht:** „Wochenende“, „Tage bis nächste Arbeit“ und die Kalenderwoche richten sich jetzt nach der Zeitzone von Home Assistant. In Docker-Installationen ohne eingestellte Zeitzone waren sie bis 1 bzw. 2 Uhr nachts noch auf dem Vortag.
- **Weniger Anfragen beim Start:** Beim Laden der Integration wurden bisher bis zu zwei zusätzliche komplette Abrufe ausgelöst.
- **Button „Jetzt aktualisieren“:** Während der Wartezeit zwischen zwei manuellen Abrufen passierte beim Drücken nichts. Jetzt erscheint eine Meldung mit der verbleibenden Zeit.
- **Diagnose:** zeigt den Anmeldestatus wieder richtig an.

### ✨ Verbesserungen

- **Kalender** aktualisieren sich sofort mit neuen Daten statt bis zu einer Minute später. Der Stundenplan-Kalender hängt jetzt am Gerät des Kindes. Namen und Entity-IDs bleiben gleich.
- **Aktionen** (`schulmanager.refresh` usw.) sind immer vorhanden und haben übersetzte Namen. `schulmanager.refresh` aktualisiert alle Einträge, auch wenn einer gerade in der Wartezeit ist.
- **Abgehakte Hausaufgaben** werden pro Integrationseintrag gespeichert und beim Löschen der Integration entfernt. Häkchen von Hausaufgaben, die Schulmanager nicht mehr liefert, werden vergessen. Bestehende Häkchen werden übernommen.
- **Geräte von Kindern,** die das Konto nicht mehr hat, lassen sich jetzt löschen.
- **Kleinere Datenbank:** Große Attribute (`raw`, `html`, `plain` der Stundenplan-Sensoren, `plan` des Wochenplans) landen nicht mehr im Verlauf. Live sind sie unverändert da, Karten und Vorlagen funktionieren weiter.

### ℹ️ Gut zu wissen

- Das Attribut `last_updated` an den Noten-, Prüfungs- und Stundenplanänderungs-Sensoren entfällt. Es änderte sich bei jedem Abruf und erzeugte stündlich neue Einträge in der Datenbank. Den Zeitpunkt der letzten Änderung zeigt Home Assistant am Zustand selbst.
- Voraussetzung ist jetzt Home Assistant 2024.11. Ältere Versionen funktionierten technisch schon seit einiger Zeit nicht mehr.
- Die README beschreibt jetzt auch, wie man die Integration entfernt.

---

## 0.14.0 (2026-11-25)

**Kurz gesagt:** Klassenbucheinträge lassen sich jetzt als Kalender und Zähler abrufen, mit Ereignis und Logbucheintrag bei neuen Einträgen. Außerdem zeigt der Stundenplan die Kursbezeichnung der Schule, etwa „WU Klettern“ statt nur „Sport (mw)“.

### ✨ Neu

- **Klassenbucheinträge (Danke an @Crajs20, Issue #20):** Die neue Option **Klassenbucheinträge abrufen** holt die Einträge, die Eltern im Portal unter **Berichte → Einträge** sehen. Dafür muss die Schule sie für Eltern freigeben.
  - **Kalender** `Klassenbuch` pro Kind: jeder Eintrag als ganztägiger Termin.
  - **Sensor** `Klassenbuch` pro Kind: Anzahl der Einträge im laufenden Schuljahr, aufgeschlüsselt nach Eintragsart. Das Attribut `entries` enthält alle Einträge, damit lässt sich eine filterbare Liste fürs Dashboard bauen.
  - **Ereignis** `schulmanager_classbook_new` bei jedem neuen Eintrag, mit Text, Art, Fach, Lehrkraft und Datum. Auch Einträge, die entstanden sind, während Home Assistant aus war, werden gemeldet.
  - **Logbucheintrag** bei jedem neuen Eintrag.
  - Beispiele für Benachrichtigung, Logbuch-Karte und Dashboard stehen in der [README](https://github.com/MrIcemanLE/Schulmanager-homeassistant#-klassenbuch).
  - Die Option ist ab Werk aus, weil die Texte sensibel sein können und für alle Benutzer deiner Home-Assistant-Installation sichtbar sind.
- **Kursbezeichnung im Stundenplan (Danke an @martinschaller, Issue #22, und @bfs2021, PR #23):** Viele Schulen geben Kursen eine eigene Bezeichnung, etwa „WU Klettern“ für Sport oder „NAWI 1“ für Natur und Technik. Sie steht jetzt als `subject_label` in der Aktion `schulmanager.get_schedule`, im Attribut `raw` der Stundenplan-Sensoren und in den Stundenplanänderungen, dazu als `current_subject_label` im Sensor „Aktuelle Stunde“. Fachkürzel und Fachname bleiben unverändert.

### ℹ️ Gut zu wissen

- Das Portal vergibt keine Kennung für Klassenbucheinträge. Ändert eine Lehrkraft einen Eintrag nachträglich, zählt er als neu und löst das Ereignis noch einmal aus.
- Wer die Beta 0.14.0b1 nutzt, bekommt mit dieser Version auch die Korrektur der fehlenden Einzelnoten aus 0.13.1.

---

## 0.13.1 (2026-11-07)

**Kurz gesagt:** Noten, die eine Lehrkraft nur für ein einzelnes Kind einträgt, zum Beispiel für eine nachgeholte Leistung, fehlten bisher. Jetzt sind sie da, und die Durchschnitte stimmen mit der Schulmanager-App überein.

### 🐛 Bugfixes

- **Fehlende Einzelnoten (Danke an @larsp123, Issue #21):** Trägt eine Lehrkraft eine Note nur für ein Kind ein statt für die ganze Klasse, etwa für eine nachgeholte Leistung oder als Zusatznote, fehlte sie in den Notensensoren und im Durchschnitt. Jetzt zählt sie mit.
- **Nachgeschriebene Arbeiten:** Eine Note, die in der Schulmanager-App mit „n“ für „nachgeschrieben“ markiert ist, hat bisher alle anderen Noten derselben Art im Fach aus dem Durchschnitt genommen. Jetzt zählt sie wie in der App ganz normal mit.

### ℹ️ Gut zu wissen

- Durchschnitte können sich nach dem Update ändern.
- Für Noten, die es schon vor dem Update gab, kommt kein Ereignis `schulmanager_grade_new` und damit keine Benachrichtigung.
- Wer die Beta 0.14.0b1 nutzt, bekommt diese Korrektur mit der nächsten Version aus der 0.14-Reihe.

---

## 0.14.0b1 (2026-11-05) – Beta

**Kurz gesagt:** Testversion mit Klassenbucheinträgen als Kalender und Zähler, dazu ein Ereignis und ein Logbucheintrag bei neuen Einträgen, etwa für Benachrichtigungen. Die Funktion ist ab Werk aus und lässt sich in den Optionen einschalten.

### 🧪 Neu (Beta)

- **Klassenbucheinträge (Danke an @Crajs20, Issue #20):** Die neue Option **Klassenbucheinträge abrufen** holt die Einträge, die Eltern im Portal unter **Berichte → Einträge** sehen. Dafür muss die Schule sie für Eltern freigeben.
  - **Kalender** `Klassenbuch` pro Kind: jeder Eintrag als ganztägiger Termin.
  - **Sensor** `Klassenbuch` pro Kind: Anzahl der Einträge, aufgeschlüsselt nach Eintragsart. Das Attribut `entries` enthält alle Einträge, damit lässt sich eine filterbare Liste fürs Dashboard bauen.
  - **Ereignis** `schulmanager_classbook_new` bei jedem neuen Eintrag, mit Text, Art, Fach, Lehrkraft und Datum. Auch Einträge, die entstanden sind, während Home Assistant aus war, werden gemeldet.
  - **Logbucheintrag** bei jedem neuen Eintrag.
  - Beispiele für Benachrichtigung, Logbuch-Karte und Dashboard stehen in der [README](https://github.com/MrIcemanLE/Schulmanager-homeassistant#-klassenbuch).
- Die Option ist ab Werk aus, weil die Texte sensibel sein können und für alle Benutzer deiner Home-Assistant-Installation sichtbar sind.

### ℹ️ Gut zu wissen

- Das Portal vergibt keine Kennung für Einträge. Ändert eine Lehrkraft einen Eintrag nachträglich, zählt er als neu und löst das Ereignis noch einmal aus.
- Getestet mit einer Schule, die die Einträge freigibt. Wie sich die Funktion ohne Freigabe verhält, ist noch offen. Rückmeldungen dazu sind willkommen.

---

## 0.13.0 (2026-11-04)

**Kurz gesagt:** Schulmanager-Konten mit Zwei-Faktor-Anmeldung funktionieren jetzt. Neu ist außerdem die Aktion `schulmanager.get_schedule`, die den Stundenplan strukturiert für Karten wie die Stundenplan Suite liefert, und am Wochenende wird eine Woche mehr Stundenplan geladen.

### ✨ Neu

- **Zwei-Faktor-Anmeldung (Danke an @apfelbasti, Issue #16)**
  - Einrichtung und erneute Anmeldung fragen den Code ab, bei mehreren Schulen für jede betroffene Schule einzeln.
  - Danach merkt sich Schulmanager Home Assistant wie die Schulmanager-App als Gerät. Weitere Anmeldungen brauchen weder Code noch Passwort.
  - Läuft das Gerät ab oder wird es entfernt, erscheint unter Einstellungen → Reparaturen der Hinweis „Zwei-Faktor-Code nötig“. Ein Klick öffnet einen Dialog, der nur den aktuellen Code abfragt.
  - Entfernst du die Integration, wird das gemerkte Gerät auch aus deinem Schulmanager-Konto gelöscht.
  - Getestet mit einer Authenticator-App. Ein Code per E-Mail sollte genauso funktionieren, ist aber noch ungetestet. Rückmeldungen dazu sind willkommen.
- **Aktion `schulmanager.get_schedule` (abgestimmt mit @fabel-smith für die Stundenplan Suite):** Liefert den zuletzt abgerufenen Stundenplan aller Kinder als strukturierte Antwort, mit Zeitraum, Stundenzeiten und pro Tag allen Stunden mit Fach, Kurs bzw. Gruppe, Lehrkräften, Räumen und Änderungen. Ein auf mehrere Räume aufgeteilter Kurs kommt als ein Eintrag mit allen Räumen. Das Format trägt `schema_version: 1` und bleibt stabil.
- **Ereignis `schulmanager_schedule_updated`**, sobald sich der Stundenplan eines Kindes ändert.
- **Mehr Vorschau am Wochenende (Danke an Larry, stundenplan-card #16):** Am Samstag und Sonntag lädt die Integration eine Woche mehr, weil die laufende Woche dann vorbei ist. Mit der Standardeinstellung von 2 Wochen sind am Wochenende also die nächste und die übernächste Woche da.

### 🐛 Bugfixes

- **Parallele Kurse im Stundenplan-Kalender (Danke an @heilbreitenbach und @fabel-smith):** Liefert die Schule mehrere Kurse in derselben Stunde, etwa in der Oberstufe, zeigte der Kalender nur den ersten an. Jetzt erscheinen alle. Ein Entfall wird nur noch mit der Ersatzstunde desselben Kurses zusammengefasst.
- **Nächster Termin chronologisch (Danke an @KoenigMjr, PR #19):** Die Kalender „Arbeiten“ und „Schultermine“ zeigen als nächsten Termin jetzt wirklich den frühesten, und die Termine kommen nach Beginn sortiert.
- Kann sich die Integration bei keiner Schule anmelden, weil ein Code fehlt, versucht sie es nicht mehr ständig erneut, sondern wartet auf den Code.
- Ältere Einträge kannten nur „School 12345“ statt des Schulnamens. Nach der nächsten erfolgreichen Anmeldung wird der echte Name gespeichert.

---

## 0.13.0b5 (2026-10-31) – Beta

**Kurz gesagt:** Die Kalender „Arbeiten“ und „Schultermine“ zeigen als nächsten Termin jetzt wirklich den frühesten. Am Format von `get_schedule` hat sich nichts geändert.

### 🐛 Bugfixes

- **Nächster Termin chronologisch (Danke an @KoenigMjr, PR #19):** Bisher galt der erste noch nicht beendete Eintrag in der Reihenfolge, in der Schulmanager die Termine liefert. Dadurch zeigten die Attribute teils einen späteren Termin, und der Kalender blieb „aus“, obwohl gerade eine Arbeit lief. Jetzt zählt der früheste noch nicht beendete Termin, und die Termine kommen nach Beginn sortiert.

---

## 0.13.0b4 (2026-10-30) – Beta

**Kurz gesagt:** Ein Kurs, der auf mehrere Räume aufgeteilt ist, kommt in `get_schedule` jetzt als ein Eintrag mit allen Räumen an.

### 🐛 Bugfixes

- **Aufgeteilte Kurse (Danke an Larry und @fabel-smith, stundenplan-card #16):** Schulmanager kennt pro Stunde nur einen Raum und schickt deshalb für jeden Raum einen eigenen Eintrag. Diese Einträge werden jetzt zu einem zusammengefasst, z. B. mit `rooms: ["EDV1", "EDV2"]`. Die ID bleibt die der Stunde, der Zusatz `-2` fällt weg. Unterscheiden sich die Einträge in mehr als dem Raum, bleiben sie wie bisher getrennt.

---

## 0.13.0b3 (2026-10-30) – Beta

**Kurz gesagt:** Schulmanager-Konten mit Zwei-Faktor-Anmeldung funktionieren jetzt. Der Code wird einmal abgefragt, danach meldet sich die Integration wie die Schulmanager-App über ein gemerktes Gerät an. Am Format von `get_schedule` hat sich nichts geändert.

### 🧪 Neu (Beta)

- **Zwei-Faktor-Anmeldung (Danke an @apfelbasti, Issue #16)**
  - Einrichtung und erneute Anmeldung fragen den Code ab, bei mehreren Schulen für jede betroffene Schule einzeln.
  - Danach merkt sich Schulmanager Home Assistant als Gerät, weitere Anmeldungen brauchen weder Code noch Passwort.
  - Getestet mit einer Authenticator-App. Ein Code per E-Mail sollte genauso funktionieren, ist aber noch ungetestet.
- **Reparaturhinweis „Zwei-Faktor-Code nötig“:** Er erscheint, wenn das gemerkte Gerät abläuft oder entfernt wurde oder die Zwei-Faktor-Anmeldung neu eingeschaltet wurde. Ein Klick öffnet einen Dialog, der nur den aktuellen Code abfragt.
- Entfernst du die Integration, wird das gemerkte Gerät auch aus deinem Schulmanager-Konto gelöscht.
- Der Geräteschlüssel und der Code werden in Protokollen und Diagnosedaten geschwärzt.

### 🐛 Bugfixes

- Kann sich die Integration bei keiner Schule anmelden, weil ein Code fehlt, versucht sie es nicht mehr ständig erneut, sondern wartet auf den Code.
- Ältere Einträge kannten nur „School 12345“ statt des Schulnamens. Nach der nächsten erfolgreichen Anmeldung wird der echte Name gespeichert.

---

## 0.13.0b2 (2026-10-29) – Beta

**Kurz gesagt:** Die Beta enthält jetzt auch die Bugfixes aus 0.12.2. Am Format von `get_schedule` hat sich nichts geändert.

### 🐛 Bugfixes

- Alle Bugfixes aus 0.12.2: doppelte Hausaufgaben lassen sich abhaken, Stundenplanänderungen sind nach Stunde sortiert.

---

## 0.13.0b1 (2026-10-29) – Beta

**Kurz gesagt:** Testversion mit der neuen Aktion `schulmanager.get_schedule`, die den Stundenplan strukturiert für Karten wie die Stundenplan Suite liefert. Außerdem zeigt der Stundenplan-Kalender jetzt alle parallelen Kurse einer Stunde.

### 🧪 Neu (Beta)

- **Aktion `schulmanager.get_schedule`** liefert den zuletzt abgerufenen Stundenplan aller Kinder als strukturierte Antwort: Zeitraum, Stundenzeiten und pro Tag alle Stunden mit Fach, Kurs bzw. Gruppe, Lehrkräften, Räumen und Änderungen. Ein Status zeigt, ob die Daten aktuell sind. Das Format ist mit der Stundenplan Suite abgestimmt, kann sich bis Version 0.13.0 aber noch ändern.
- **Ereignis `schulmanager_schedule_updated`**, sobald sich der Stundenplan eines Kindes ändert.

### 🐛 Bugfixes

- **Parallele Kurse im Stundenplan-Kalender (Danke an @heilbreitenbach und @fabel-smith):** Liefert die Schule mehrere Kurse in derselben Stunde, etwa in der Oberstufe, zeigte der Kalender nur den ersten an. Jetzt erscheinen alle. Ein Entfall wird nur noch mit der Ersatzstunde desselben Kurses zusammengefasst.

---

## 0.12.2 (2026-10-29)

**Kurz gesagt:** Doppelt eingetragene Hausaufgaben lassen sich wieder abhaken, und Stundenplanänderungen erscheinen in der Reihenfolge der Schulstunden.

### 🐛 Bugfixes

- **Doppelte Hausaufgaben (Danke an @micbuh, PR #18):** Wurde eine Aufgabe zweimal mit demselben Text eingetragen, ließ sich keine der beiden abhaken. Jetzt bekommt jeder Eintrag eine eigene Kennung. Bereits gesetzte Häkchen bleiben erhalten. Nur bei Hausaufgaben, deren Text am Anfang oder Ende ein Leerzeichen hat, muss das Häkchen nach dem Update einmal neu gesetzt werden.
- **Stundenplanänderungen nach Stunde sortiert (Danke an @KoenigMjr, PR #17):** Die Änderungen für heute und morgen kamen bisher in der Reihenfolge, in der Schulmanager sie liefert, etwa 5., 2., 1. Stunde. Jetzt sind sie nach Stunde sortiert, auch in der Zusammenfassung.

---

## 0.12.1 (2026-10-28)

**Kurz gesagt:** Bei Kindern an mehreren Schulen fehlt kein Kind mehr stillschweigend. Kann sich die Integration bei einer Schule nicht anmelden, zeigt Home Assistant unter Einstellungen → Reparaturen einen Hinweis mit der Schule und dem Grund an, etwa eine aktive Zwei-Faktor-Anmeldung.

### 🐛 Bugfixes

- **Kinder an mehreren Schulen (Danke an @apfelbasti, Issue #16)**
  - Bei Schulmanager hat jede Schule ein eigenes Konto, auch bei gleicher E-Mail-Adresse. Passwort und Zwei-Faktor-Anmeldung gelten pro Konto.
  - Ist für das Konto einer Schule die Zwei-Faktor-Anmeldung aktiv, erscheint jetzt ein Reparaturhinweis. Die Integration unterstützt die Zwei-Faktor-Anmeldung noch nicht. Schalte sie für das Konto dieser Schule aus, damit die Kinder erscheinen.
  - Lehnt eine Schule das Passwort ab, erscheint ebenfalls ein Reparaturhinweis.
  - Die Anmeldung bei mehreren Schulen läuft jetzt genau wie in der Schulmanager-Weboberfläche. Die Integration macht keine überflüssigen Fehlversuche mehr.
- **Klarere Fehler bei der Einrichtung:** Ein falsches Passwort meldet jetzt „Anmeldung fehlgeschlagen“ statt „Verbindung fehlgeschlagen“. Für Konten mit aktiver Zwei-Faktor-Anmeldung gibt es eine eigene Meldung.

---

## 0.12.0 (2026-10-14)

**Kurz gesagt:** Der Wochenplan für die Stundenplan Card zeigt jetzt Fach, Lehrkraft und Raum untereinander und markiert Änderungen genau dort, wo sie passieren – mit dem bisherigen Wert in Klammern. Die Markierungen sind dieselben Emojis wie im Kalender.

### ✨ Verbesserungen

- **Ausführlicherer Wochenplan (Sensor „Wochenplan JSON“, Danke an @KoenigMjr, PR #15)**
  - Jede Zelle enthält mehrzeilig Fach, Lehrkraft und Raum statt nur des Fachkürzels
  - Änderungen werden an der betroffenen Zeile markiert, der bisherige Wert steht in Klammern: `rei (ber) 🔁` bei Vertretung/Lehrkraftwechsel, `U04 (Ch) 🚪` bei Raumwechsel, `Ma (D) ⚠️` bei geändertem Fach, `E ❌` bei Entfall (mit Lehrkraft und Raum der entfallenen Stunde), `M 📝` bei Prüfung
  - Sonderstunden und sonstige Änderungen ohne erkennbaren Unterschied erhalten weiterhin ein `⚠️` am Fach; fehlt die Angabe zu Lehrkraft oder Raum, steht `🔁` bzw. `🚪` direkt am Fach
  - Mehrere Stunden in derselben Zelle werden durch eine Leerzeile getrennt, Entfälle stehen zuerst

### ⚠️ Geändertes Format

- Die Markierungen im Wochenplan ändern sich von `✗` / `↔` / `⚠` zu `❌` / `🔁` / `🚪` / `📝` / `⚠️`, mehrere Stunden pro Zelle werden nicht mehr mit ` → ` verbunden. Wer eigene Vorlagen oder Styles auf die alten Zeichen gebaut hat, muss sie anpassen.
- Die Stundenplan Card stellt die mehrzeiligen Zellen in der aktuellen Version korrekt dar. Entity-ID und Attribut `plan` bleiben unverändert.

---

## 0.11.1 (2026-10-14)

**Kurz gesagt:** Namen und Kontaktdaten werden in Logs und Diagnose-Dateien automatisch durch Platzhalter ersetzt – Fehlerberichte lassen sich so deutlich unbedenklicher teilen. Debug-Dateien entstehen nur noch bei aktivierter Debug-Protokollierung. Außerdem behoben: Änderungen in den Optionen werden wieder zuverlässig übernommen, und Noten im Punktesystem tragen die Einheit „Punkte“.

### 🔒 Datenschutz

- **Namen und Kontaktdaten werden aus Logs und Diagnose entfernt**
  - Namen der Kinder und Eltern, E-Mail-Adresse, Schüler-IDs sowie Name und Adresse der Schule werden in Logs, Debug-Dateien und im Diagnose-Download automatisch durch Platzhalter wie `<Kind 1>` oder `<Schule>` ersetzt
  - Die Zuordnung bleibt erhalten (Kind 1 bleibt Kind 1), damit Fehlermeldungen weiterhin nachvollziehbar sind
  - Der Diagnose-Download lässt zusätzlich Freitexte weg (Elternbriefe, Hausaufgaben, Nachrichten)
  - In Home Assistant selbst ändert sich nichts – Geräte und Sensoren zeigen weiterhin die echten Namen

- **Debug-Dateien nur noch bei aktivierter Debug-Protokollierung**
  - Die Option „Debug-Dumps schreiben“ entfällt; sie war bisher standardmäßig eingeschaltet, und beim Einrichten wurden immer Debug-Dateien geschrieben
  - Debug-Dateien entstehen jetzt nur, solange unter *Einstellungen → Geräte & Dienste → Schulmanager Online → ⋮ → Debug-Protokoll aktivieren* eingeschaltet ist
  - Ältere Debug-Dateien bleiben bestehen und können mit dem Dienst „Debug-Ordner leeren“ gelöscht werden; dieser Dienst steht jetzt nur Administratoren zur Verfügung

### ✨ Verbesserungen

- **Noten im Punktesystem mit Einheit**
  - Fach- und Gesamtdurchschnitte im Punktesystem der Oberstufe (0–15) haben jetzt die Einheit „Punkte“, klassische Noten bleiben ohne Einheit
  - Neues Attribut `grading_system` mit der Bezeichnung aus Schulmanager („Noten 1 bis 6“ bzw. „Notenpunkte 0 bis 15“)

### 🐛 Bugfixes

- **Änderungen in den Optionen wurden teilweise nicht übernommen**
  - Problem: Wurde eine vorher ausgeschaltete Funktion (z. B. Hausaufgaben) eingeschaltet, schlug das Neuladen der Integration fehl; ausgeschaltete Funktionen blieben bis zum Neustart sichtbar
  - Lösung: Optionen werden jetzt zuverlässig übernommen, ohne Neustart

- **Doppelter Punkt bei der Stundennummer („5.. Std“, aus Issue #10)**
  - Problem: Bei Schulen, die die Stundennummer als „5.“ liefern, stand im Stundenplan „5.. Std“; auch die Zuordnung der Uhrzeit im Kalender konnte fehlschlagen
  - Lösung: Die Stundennummer wird überall einheitlich ohne Punkt verwendet

---

## 0.11.0 (2026-10-14)

**Kurz gesagt:** Neue Sensoren zeigen ungelesene Elternbriefe und Messenger-Nachrichten an, ohne etwas als gelesen zu markieren. Geänderte Stunden sind im Wochenplan jetzt mit ⚠ markiert, und Home Assistant wird beim Abruf nicht mehr ausgebremst.

### ✨ Neues

- **Ungelesene Elternbriefe (PR #13, danke an @sbiela)**
  - Neuer Sensor „Ungelesene Elternbriefe“ am Gerät „Schulmanager Online“: Anzahl ungelesener Briefe, dazu Titel, Versanddatum, Rückmeldefrist, betroffene Kinder, Textauszug und Anzahl der Anhänge
  - Briefe werden dabei nicht geöffnet und bleiben in App und Portal ungelesen
  - In den Optionen abschaltbar („Ungelesene Elternbriefe abrufen“)

- **Ungelesene Messenger-Nachrichten (PR #13, danke an @sbiela)**
  - Neuer Sensor „Ungelesene Nachrichten“ mit Anzahl und den betroffenen Unterhaltungen (Betreff, Absender, Empfänger, Anzahl, Zeitpunkt)
  - Nachrichtentexte werden bewusst nicht geladen, damit keine Lesebestätigungen ausgelöst werden
  - In den Optionen abschaltbar („Ungelesene Nachrichten abrufen“)

- **Hinweise zu beiden Sensoren**
  - Hat die Schule das Elternbrief- oder Messenger-Modul nicht freigeschaltet, wird der jeweilige Sensor gar nicht erst angelegt
  - Briefinhalte, Namen und Unterhaltungen werden nicht in der Verlaufsdatenbank von Home Assistant gespeichert, nur die Anzahl
  - Die Werte werden wie alle anderen Daten stündlich aktualisiert (oder sofort über den Button „Jetzt aktualisieren“)

- **Diagnose-Sensor „Schule“ zeigt den echten Schulnamen**
  - Bisher stand dort nur ein Platzhalter wie „School 12345“

- **Neuer Diagnose-Sensor „Schul-ID“ pro Schüler:in**

- **Eigenes Icon für die Integration**
  - Neu gestaltetes Icon (Doktorhut über aufgeschlagenem Buch), das ab Home Assistant 2026.3 direkt in der Integrationsübersicht angezeigt wird

### 🐛 Bugfixes

- **Geänderte Stunden im Wochenplan nicht markiert (Issue #12)**
  - Problem: Im Sensor „Wochenplan JSON“ (für die Stundenplan Card) waren nur Ausfälle (`✗`) und Vertretungen (`↔`) erkennbar – geänderter Unterricht, Raumwechsel und Sonderstunden sahen aus wie normale Stunden
  - Lösung: Diese Stunden erscheinen jetzt als `Fach ⚠`

- **Originaldaten fehlten im Sensor „Stundenplan Änderungen“ (Issue #12)**
  - Problem: Ursprüngliches Fach, Lehrkraft und Raum wurden nur bei Ausfällen angezeigt, bei allen anderen Änderungen blieben sie leer
  - Lösung: Die Originaldaten werden jetzt für alle Änderungsarten befüllt, genau wie im Sensor „Stundenplan heute“

- **Geänderter Unterricht ohne Hervorhebung**
  - Im Stundenplan-Kalender und im Text des Sensors „Stundenplan heute“ fehlte bei geändertem Unterricht das 🔁

- **Home Assistant hing bei jeder Aktualisierung kurz**
  - Problem: Die Anmeldung bei Schulmanager blockierte Home Assistant bei jedem Abruf für etwa eine halbe Sekunde
  - Lösung: Die Anmeldung läuft jetzt im Hintergrund, ohne Home Assistant auszubremsen

- **Kompatibilität mit kommenden Home-Assistant-Versionen**
  - Eine Warnung im Log zu einer veralteten Geräteverknüpfung ist behoben (wäre ab Home Assistant 2027.8 ein Fehler geworden)

---

## 0.10.2 (2026-09-20)

### 🐛 Bugfixes

- **Ganztägige Schultermine zeigten 02:00 Uhr statt "ganztägig" (Folgefehler von v0.10.1)**
  - Problem: Nach dem Zeitzonen-Fix in v0.10.1 wurden ganztägige Termine (z.B. bewegliche Ferientage, mehrtägige Events) im Kalender mit einer Uhrzeit wie "02:00" statt als ganztägiger Eintrag angezeigt
  - Lösung: Ganztägige Termine werden jetzt korrekt erkannt und wieder ohne Uhrzeit dargestellt – normale Termine mit Uhrzeit sind vom v0.10.1-Fix weiterhin unberührt

- **Kein Gesamtdurchschnitt für Schüler:innen im Punktesystem der gymnasialen Oberstufe**
  - Problem: Schüler:innen, die ausschließlich im 0–15-Punktesystem benotet werden, hatten nie einen Gesamtdurchschnitt – das Feld blieb leer
  - Lösung: Der Gesamtdurchschnitt wird jetzt auch für das Punktesystem korrekt berechnet

---

## 0.10.1 (2026-09-20)

### 🐛 Bugfixes

- **Schulweite Termine bis zu 2 Stunden zu früh im Kalender (Issue #11)**
  - Problem: Bei manchen Schulmanager-Konten wurden Uhrzeiten von schulweiten Terminen (z.B. Elternabende, Veranstaltungen) im Kalender bis zu 2 Stunden zu früh angezeigt
  - Lösung: Die Zeitzonen-Behandlung für diese Termine wurde robuster gemacht – betrifft nur Termine, keine regulären Unterrichtsstunden

---

## 0.10.0 (2026-09-20)

### ✨ Neues

- **Unterstützung für das Punktesystem der gymnasialen Oberstufe**
  - Endnoten werden jetzt auch für Kurse mit dem 0–15-Punkte-System (Sek II) korrekt dargestellt, nicht nur für die klassische 1–6-Notenskala
  - Funktioniert automatisch für alle entsprechend eingestellten Kurse – keine Konfiguration nötig

### 🐛 Bugfixes

- **Noten teilweise für falsches Schuljahr abgerufen**
  - Problem: Ein interner, veralteter Kennwert führte in seltenen Fällen dazu, dass Noten aus einem vergangenen statt dem aktuellen Schuljahr geladen wurden
  - Lösung: Das aktuelle Schuljahr wird jetzt automatisch korrekt ermittelt

- **Updates an bestehenden Installationen liefen teilweise nicht durch**
  - Problem: Ein interner Fehler verhinderte, dass fällige Aktualisierungsschritte bei bestehenden Installationen ausgeführt wurden
  - Lösung: Wird beim nächsten Update automatisch nachgeholt, keine Aktion nötig

- **Sensoren/Kalender konnten bei mehreren Zugängen zum selben Schüler verschwinden**
  - Problem: War derselbe Schüler über mehr als einen Zugang eingebunden, konnten Sensoren und Kalender des zusätzlichen Zugangs kommentarlos verschwinden
  - Lösung: Behoben – bestehende Dashboards und Automatisierungen bleiben unverändert erhalten

---

## 0.9.1 (2026-05-13)

### ✨ Neues

- **Sensor „Wochenplan JSON" – Kompatibel mit der [Stundenplan Card](https://github.com/fabel-smith/stundenplan-card) (Issue #7)**
  - Neuer Sensor pro Schüler: `sensor.<schüler>_wochenplan_json`
  - Liefert den aktuellen Wochenplan als JSON – direkt nutzbar mit der beliebten [Stundenplan Card](https://github.com/fabel-smith/stundenplan-card) von fabel-smith
  - Einrichtung in der Stundenplan Card: Datenquelle → „Beliebiger Sensor (JSON)" → diesen Sensor auswählen
  - Ausfälle und Vertretungen werden automatisch markiert (Ausfall: `Fach ✗`, Vertretung: `Fach ↔`)
  - Am Wochenende wird automatisch der Plan für die nächste Woche angezeigt
  - Sensor-Zustand zeigt die aktuelle Kalenderwoche und das Montag-Datum (z.B. `KW 19 (2026-05-04)`)
  - Danke an @8R3N38 für die Idee und den Tipp zur Stundenplan Card! 🙏

### 🐛 Bugfixes

- **Erledigte Hausaufgaben nach Neustart zurückgesetzt**
  - Problem: Hausaufgaben, die als „erledigt" markiert waren, wurden nach jedem Neustart von Home Assistant wieder auf „offen" gesetzt
  - Ursache: Der Status war nur im Arbeitsspeicher gespeichert und ging beim Neustart verloren
  - Lösung: Der Erledigt-Status wird jetzt dauerhaft im HA-Storage gespeichert und überlebt Neustarts, Integrations-Updates und HA-Updates

---

## 0.9.0 (2026-03-24)

### ✨ Neues

- **Sensor „Aktuelle Stunde"**
  - Neuer Sensor pro Schüler: `sensor.<schüler>_aktuelle_stunde`
  - Zeigt in Echtzeit an, was gerade in der Schule passiert
  - Mögliche Zustände: aktuelles Fach (z.B. „Mathematik – 3. Stunde"), Pause mit Endzeit, nächste Stunde mit Startzeit, Unterricht beendet, Schulfrei oder Wochenende
  - Aktualisiert sich automatisch jede Minute – kein manueller Refresh nötig
  - Attribute: aktuelles Fach, Lehrer, Raum, Ende der Stunde, nächstes Fach, nächste Startzeit
  - Beispielautomatisierung: Dashboard-Karte die immer die aktuelle Unterrichtsstunde anzeigt

- **Echte Schulzeiten direkt vom Server (Issue #6)**
  - Stundenzeiten (z.B. wann Stunde 3 beginnt und endet) werden jetzt direkt von deiner Schule abgerufen statt hardcodiert zu sein
  - Unterstützt automatisch unterschiedliche Zeiten je Wochentag (z.B. kürzere Stunden am Mittwoch)
  - Kein Konfigurationsaufwand – funktioniert für jede Schule automatisch

### 🐛 Bugfixes

- **Kritischer Fehler im Log alle 60 Sekunden behoben**
  - Jede Minute erschien ein `RuntimeError` im Home-Assistant-Log bezüglich `async_write_ha_state`
  - Betraf den neuen „Aktuelle Stunde"-Sensor
  - Behoben: Callback korrekt als event-loop-sicher markiert

---

## 0.8.2 (2026-03-12)

### 🐛 Bugfixes
- **Stundenplan-Sensoren zeigten nach ca. 1 Stunde „Schulfrei" (Issue #5)**
  - Problem: Nach einem Neustart funktionierten alle Sensoren korrekt. Nach genau einer Stunde zeigten Stundenplan Heute, Morgen und Änderungen fälschlicherweise leere Werte – ein weiterer Neustart stellte die Daten wieder her
  - Ursache: Der Schulmanager-Server gibt JWT-Tokens aus, die nach ~1 Stunde ablaufen. Die Integration erneuerte das Token nur beim ersten Login, nicht bei jedem stündlichen Datenabruf. Der abgelaufene Token führte intern zu einem HTTP-401-Fehler, der still geschluckt wurde und leere Daten hinterließ
  - Lösung: Die Integration erneuert das Authentifizierungs-Token jetzt bei jedem automatischen Datenabruf
  - Betrifft auch: Der „Jetzt aktualisieren"-Button war aus demselben Grund wirkungslos

---

## 0.8.1 (2026-03-11)

### 🐛 Bugfixes
- **Stundenplan-Sensor zeigte fälschlicherweise „Schulfrei" bei Sonderstunden**
  - Problem: Wenn für einen Schultag Sonderstunden ohne Raumangabe im Stundenplan hinterlegt waren (z.B. Exkursionen, Soziales Lernen), schlug der Datenabruf intern fehl
  - Folge: Sowohl der heutige als auch der morgige Stundenplan-Sensor zeigten „Schulfrei", obwohl tatsächlich Unterricht oder Aktivitäten stattfanden
  - Ursache: Ein JSON-`null`-Wert im Raumfeld (`"room": null`) wurde als Python-`None` übergeben, worauf dann `.get()` aufgerufen wurde → Absturz
  - Lösung: Alle betroffenen Stellen nun null-sicher; `"room": null` wird korrekt als „kein Raum" behandelt

---

## 0.8.0 (2026-03-03)

### 🐛 Bugfixes
- **Irreführende Warnung im Log behoben**
  - Single-School-Nutzer sahen fälschlicherweise die Meldung: *"Using deprecated get_students(); please migrate client to get_all_students()"*
  - Diese Warnung war falsch – `get_students()` ist für Single-School-Accounts die korrekte Methode
  - Behoben in: `calendar.py`, `todo.py`

- **Stiller Datenverlust nach HA-Neustart behoben**
  - Problem: Nach einem Neustart von Home Assistant konnten in bestimmten Konstellationen alle Entitäten leer bleiben, ohne dass ein Fehler angezeigt wurde
  - Ursache: Fehlgeschlagene Logins wurden intern still geschluckt; der Coordinator meldete fälschlicherweise „Erfolg" mit leeren Daten
  - Lösung: Fehlgeschlagene Logins lösen jetzt sichtbare Fehler aus – Entitäten zeigen „Nicht verfügbar" statt falscher leerer Daten
  - Behoben in: `api_client.py`, `coordinator.py`

### 🔧 Verbesserungen (intern)
- **Vereinheitlichte Client-Architektur**
  - Single-School- und Multi-School-Login werden jetzt von einer einzigen Klasse verwaltet
  - Keine sichtbare Verhaltensänderung – alle Entitäten und Funktionen bleiben identisch
  - Verbessert die langfristige Wartbarkeit der Integration

---

## 0.7.0 (2026-02-24)

### ✨ Verbesserungen
- **Multi‑School Login zuverlässiger**
  - Stabilere Anmeldung bei Konten mit mehreren Schulen

- **„Tage bis zur nächsten Arbeit“ genauer**
  - Schulweite Termine werden nicht mehr mitgezählt

### 📝 Hinweise
- Keine

---

## 0.6.1 (2026-02-24)

### ✨ Features
- **Schulweite Events in eigenem Kalender**
  - Neuer Kalender `calendar.<schüler>_schultermine` für schulweite Events (z.B. Schulball, BLF, Projektwochen)
  - Der Arbeiten‑Kalender enthält jetzt nur noch reguläre Klassenarbeiten/Klausuren

### 🐛 Bugfixes
- **API wieder funktionsfähig trotz Website‑Änderung**
  - Fallback für `bundleVersion`, damit die API‑Calls wieder zuverlässig funktionieren

### ⚠️ Hinweise
- Nach dem Update Home Assistant neu starten, damit die neuen Kalender‑Entitäten angelegt werden

---

## 0.6.0 (2025-10-29)

### 🎯 Wichtige Verbesserungen

**Multi-School Support komplett überarbeitet**
- **Automatische Verwaltung aller Schulen**: Bei Accounts mit Kindern an mehreren Schulen werden jetzt automatisch alle Kinder eingebunden – ohne manuelle Schulauswahl
- **Neuer Diagnose-Sensor**: Jeder Schüler erhält einen "Schule"-Sensor, der anzeigt, zu welcher Schule er gehört
- **Behebt Login-Problem aus v0.5.3**: Der manuelle Schulauswahl-Dialog von v0.5.3 führte bei einigen Nutzern zu Anmeldefehlern (Status 401). Diese Probleme sind jetzt behoben – die Integration loggt sich parallel zu allen Schulen ein
- **Automatische Migration**: Bestehende Installationen werden beim Update automatisch migriert, keine Neueinrichtung nötig

**Noten werden jetzt korrekt angezeigt**
- Noten mit Tendenz (z.B. 3+, 2-, 4+) werden nun sauber dargestellt
- Die API liefert manchmal das Format "0~3+" – die Integration zeigt jetzt einfach "3+" an
- Die Durchschnittsberechnung behandelt 3+, 3 und 3- alle gleich als 3.0
- Betroffene Sensoren: Alle Noten-Sensoren pro Fach und Gesamtdurchschnitt

**Neues "plain" Attribut für Benachrichtigungen**
- Stundenplan-Sensoren (heute/morgen) haben jetzt ein zusätzliches `plain`-Attribut
- Perfekt für Benachrichtigungen und Sprachausgabe
- Verwendet die gleiche Emoji-Logik wie der Kalender (❌ Entfall, 🔁 Vertretung, 🚪 Raumwechsel, 📝 Prüfung)
- Beispiel: `"1. Std: 🔁 Mathematik – Raum 204 (Vertretung, Hr. Müller)"`

### 🐛 Fehlerbehebungen
- Verwaiste Übersetzungen für den entfernten Schulauswahl-Dialog entfernt
- Schule-Sensor hatte fehlende Entitäts-Attribute

### ⚠️ Wichtige Hinweise
- Falls Sie v0.5.3 nutzen und Multi-School-Probleme hatten: Nach dem Update auf v0.6.0 sollten alle Kinder automatisch sichtbar sein
- Die automatische Migration kann ein paar Sekunden dauern beim ersten Start nach dem Update

---

## 0.5.3 (2025-10-27)

### Funktionen
- **Mehrschul-Auswahl** (Issue #2): Vollständige Unterstützung für Multi-School-Accounts
  - Bei Accounts mit Kindern an mehreren Schulen erscheint nun ein Auswahl-Dialog im Config Flow
  - Die API gibt bei solchen Accounts ein `multipleAccounts`-Array zurück statt eines JWT-Tokens
  - Nach der Schulauswahl erfolgt ein zweiter Login mit der gewählten `institutionId`
  - Der Re-Authentication-Flow behält die gespeicherte `institutionId` bei
  - Neue Übersetzungen für den Schulauswahl-Schritt in `strings.json`

### Fehlerbehebungen
- **Multi-School-Login**: Der bisherige Ansatz (v0.5.2) versuchte, die `institutionId` aus der Login-Response zu extrahieren, aber bei Multi-School-Accounts fehlt das `user`-Objekt komplett. Jetzt wird stattdessen eine explizite Schulauswahl durch den Nutzer ermöglicht.

**Hinweis**: v0.5.3 hatte bei einigen Nutzern Login-Probleme (Status 401). Bitte auf v0.6.0 updaten.

## 0.5.2 (2025-10-20)

### Funktionen
- **Mehrschul-Unterstützung** (Issue #2): Konten mit Kindern an mehreren Schulen werden zuverlässig verarbeitet
  - `institutionId` wird nach erfolgreichem Login automatisch extrahiert und gespeichert
  - Bei Re-Authentication kommt die gespeicherte `institutionId` erneut zum Einsatz
  - Der Config Flow aktiviert nach erfolgreichem Login automatisch Debug-Dumps

## 0.5.1 (2025-10-20)

### Fehlerbehebungen
- **Schedule-Sensor Tabellen-Sortierung**: Stunden werden nun chronologisch nach Stundennummer angezeigt
- **Nächtliche Validierung entfernt**: Workflow gestrichen, um Fehlermeldungen während der Beta-Phase zu vermeiden

## 0.5.0

- Pro Schüler eigene Kalender (Stundenplan & Arbeiten)
- Emoji-Hervorhebung für Stundenplanänderungen (optional)
- Konfigurierbare Wochenvorschau (1–3 Wochen)
- Manuelle Aktualisierung mit Cooldown
- Ereignisse für neue Hausaufgaben und Noten

## 0.4.0 und älter

- Initiale Versionen mit Hausaufgaben, Stundenplan, Prüfungen und Noten-Sensoren
- Diagnostik-Unterstützung
- TypedDicts und verbesserte Typisierung
