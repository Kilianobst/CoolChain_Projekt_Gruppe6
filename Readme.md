# IoT-Kühlkettenüberwachung – Gruppe 6 (ETS-CoolChain-Project)

> Automatisierte Verifikation und Qualitätssicherung der Kühlkette für Bio-Dönerspieße der **Food Solution Hildesheim** (Projektstufe 1 & 2).

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Database](https://img.shields.io/badge/SQL_Server-pyodbc-lightgrey)
![Encryption](https://img.shields.io/badge/AES--CBC-pycryptodome-green)
![Docs](https://img.shields.io/badge/Docs-Doxygen-orange)

---

## 1. Projektbeschreibung & Rahmendaten

Im Rahmen des ETS-Python-Projekts am **BZTG Oldenburg** (Abteilung Elektrotechnik) wurde ein Python-System zur automatisierten Überprüfung von Transport- und Kühlkettendaten entwickelt. Jedes Produkt der **Food Solution Hildesheim** erhält eine eindeutige, 23-stellige `transportID` und durchläuft verschiedene Kühlstationen (`KT` = Kühltransporter, `GVZ` = Güterverteilzentrum).

Das Programm prüft für beliebige Transport-IDs sowie für die 20 vorgegebenen Referenz-IDs alle rechtlichen und fachlichen Vorgaben aus **Projektstufe 1** und **Projektstufe 2**:

* **Stimmigkeit der Kühlketteninformationen:** Vollständigkeit von Ein- und Auscheck-Buchungen (`in`/`out`), zeitliche Überschneidungen zwischen LKW und Kühllager, Mehrfachaufenthalte im selben Kühllager sowie doppelte Buchungen.
* **Zeiträume ohne Kühlung:** Die Übergabezeit zwischen Auschecken (`out`) und darauffolgendem Einchecken (`in`) darf **10 Minuten** nicht überschreiten.
* **Gesamttransportdauer:** Die dokumentierte Transportdauer zwischen erstem und letztem Eintrag darf **48 Stunden** nicht überschreiten.
* **Temperaturüberwachung (`dbo.tempdata`):** Alle 15-Minuten-Sensordaten je Station müssen während des Aufenthalts im zulässigen Bereich von **+2,0 °C bis +4,0 °C** liegen.
* **Verschlüsselte Stammdaten:** Automatisches Entschlüsseln der Tabellen `dbo.company_crypt` und `dbo.transportstation_crypt` via **AES-CBC**.
* **Historische Wetterdatenabfrage:** Bei Überschreitung der 10-Minuten-Übergabezeit wird über die **Visual-Crossing-API** die historische Außentemperatur am Auslagerungsort (PLZ) ermittelt.

---

## 2. Team, Rollen & Projektmanagement (SCRUM)

Die Projektorganisation erfolgte agil nach **SCRUM** über Trello.

| Name | Rolle | Verantwortungsbereich |
| :--- | :--- | :--- |
| *Kai Meiners* | Product Owner | Anforderungen, Backlog-Pflege, Abgleich mit Vorgaben |
| *Kilian Obst* | SCRUM Master | Prozess, Trello-Board, Koordination & Kommunikation mit Lehrkraft |
| *Simon Tegeler* | Developer | Entwicklung, Testing, Dokumentation |

* **Projektmanagement-Tool:** Trello *(Zugriff für Lehrkraft freigegeben: `stefan.rosemann@bztg-oldenburg.de`)*
* **Repository-Link:** `https://github.com/Kilianobst/CoolChain_Projekt_Gruppe6`

---

## 3. Grundidee & Programmstruktur (Architektur)

Das Projekt ist sauber in drei Module unterteilt, um Datenbankzugriff, Prüflogik und Benutzeroberfläche strikt voneinander zu trennen:

```text
CoolChain_Projekt_Gruppe6/
├── db_zugriff.py       # Datenschicht: SQL-Verbindung, AES-CBC-Entschlüsselung & Abfragen
├── verarbeitung.py     # Logikschicht: Alle 4 Prüfmodule + Wetter-API + Gesamtauswertung
├── main.py             # Darstellungsschicht: Konsolen-Menü & formatierte Ergebnisausgabe
├── Doxyfile            # Konfiguration zur Generierung der Doxygen-HTML-Dokumentation
└── README.md           # Projektdokumentation
```

### Datenfluss: Wo wird gelesen, übergeben, ausgewertet und dargestellt?

1. **Lesen (`db_zugriff.py`):**
   Stellt die Verbindung zum Microsoft SQL-Server (`supplychain`) her, wählt automatisch `ODBC Driver 18` oder `17` und lädt die verschlüsselten Stammdaten (`company_crypt`, `transportstation_crypt`) sowie die Bewegungsdaten (`coolchain`) und Temperaturdaten (`tempdata`).
2. **Übergeben (`verarbeitung.py`):**
   `initialisiere_stammdaten()` und `verarbeite_transport()` übernehmen die bereinigten Daten, sortieren die Bewegungen chronologisch und übergeben sie an die einzelnen Prüffunktionen.
3. **Auswerten (`verarbeitung.py`):**
   * `pruefe_stimmigkeit()` – logische & zeitliche Konsistenz
   * `pruefe_ungekuehlte_uebergaenge()` + `hole_aussentemperatur()` – 10-Minuten-Regel inkl. Visual-Crossing-API & Cache
   * `pruefe_transportdauer()` – 48-Stunden-Regel
   * `pruefe_temperatur()` – 2,0 °C bis 4,0 °C in `dbo.tempdata`
   Anschließend wird ein strukturierter Gesamtstatus (`OK`, `FEHLER`, `HINWEIS`, `KEINE DATEN`, `PRÜFFEHLER`) berechnet.
4. **Darstellen (`main.py`):**
   Bietet ein interaktives Menü für den Endanwender und gibt sowohl Einzelergebnisse als auch eine tabellarische Gesamtauswertung mit Statistik aus.

---

## 4. Installation & Einrichtung

### Voraussetzungen
* **Python 3.10** oder neuer
* **Microsoft ODBC Driver 18** (oder **17**) **for SQL Server** installiert
* Internetzugang für den SQL-Server sowie optional für die Visual-Crossing-Wetter-API

### Schritt 1: Repository klonen
```bash
git clone https://github.com/Kilianobst/CoolChain_Projekt_Gruppe6.git
cd CoolChain_Projekt_Gruppe6
```

### Schritt 2: Benötigte Python-Bibliotheken installieren
```bash
python -m pip install pyodbc pycryptodome requests
```

### Schritt 3: Umgebungsvariablen (optional, empfohlen)
Für die historische Wetterdatenabfrage wird ein kostenloser API-Key von [Visual Crossing](https://www.visualcrossing.com/) benötigt. Dieser kann als Umgebungsvariable gesetzt oder direkt im Programm über Menüpunkt `[4]` eingegeben werden:

**Windows (PowerShell):**
```powershell
$env:VISUAL_CROSSING_API_KEY="DEIN_API_KEY"
```

**macOS / Linux:**
```bash
export VISUAL_CROSSING_API_KEY="DEIN_API_KEY"
```

*(Hinweis: Das Datenbankpasswort sollte im Produktivbetrieb ebenfalls über eine Umgebungsvariable statt im Klartext hinterlegt werden.)*

---

## 5. Programm starten & Bedienen

Starte das Hauptprogramm über das Terminal oder Visual Studio Code:

```bash
python main.py
```

### Verfügbare Menüoptionen
* **`[1]` Alle 20 Referenz-Transport-IDs überprüfen:** Prüft alle 20 IDs aus der Aufgabenstellung inklusive Einzeldetails und abschließender Statistik.
* **`[2]` Einzelne Transport-ID überprüfen:** Prüft eine manuell eingegebene 23-stellige Transport-ID (inkl. Eingabevalidierung).
* **`[3]` Alle Transport-IDs aus der Datenbank überprüfen:** Liest alle eindeutigen IDs der Firma dynamisch aus `dbo.coolchain` aus und erstellt eine Gesamtauswertung.
* **`[4]` Visual-Crossing API-Key setzen / ändern:** Hinterlegt den API-Key für die laufende Sitzung.
* **`[0]` Programm beenden:** Beendet die Anwendung sauber.

---

## 6. Dokumentation mit Doxygen

Der gesamte Quellcode ist durchgängig im **Doxygen-Format** (`"""! @brief ... @param ... @return ..."""`) dokumentiert.

### HTML-Dokumentation lokal erzeugen
1. [Doxygen](https://www.doxygen.nl/) installieren.
2. Im Projektverzeichnis folgenden Befehl ausführen:
   ```bash
   doxygen Doxyfile
   ```
3. Anschließend die generierte Übersichtsseite im Browser öffnen:
   ```text
   html/index.html
   ```

---

## 7. Lizenz / Hinweis

Dieses Projekt wurde im Rahmen der Weiterbildung zum staatlich geprüften Techniker am **BZTG Oldenburg** (ETS Python – IoT-Kühlkettenüberwachung V1.2) erstellt.
