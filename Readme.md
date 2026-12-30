# IoT-Kühlkettenüberwachung – Gruppe 6

**Version 3.0 | Finaler Abgabestand | 30.12.2026**

![Version](https://img.shields.io/badge/Version-3.0-green)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![GUI](https://img.shields.io/badge/GUI-CustomTkinter-blue)
![Database](https://img.shields.io/badge/SQL_Server-pyodbc-lightgrey)
![Encryption](https://img.shields.io/badge/AES--CBC-pycryptodome-green)
![Docs](https://img.shields.io/badge/Docs-Doxygen-orange)

## 1. Projektbeschreibung

Im Rahmen der Weiterbildung zum staatlich geprüften Techniker
am BZTG Oldenburg wurde eine Anwendung zur automatisierten
Überwachung der Kühlkette von Bio-Dönerspießen der
Food Solution Hildesheim entwickelt.

Die Anwendung verarbeitet Transport-, Stations- und Temperaturdaten
aus einer zentralen SQL-Datenbank. Fehlerhafte Transportabläufe,
Grenzwertüberschreitungen und fehlende Informationen werden erkannt
und in einer grafischen Benutzeroberfläche dargestellt.

| Projektinformation | Beschreibung |
|---|---|
| Projekt | ETS-CoolChain-Project |
| Schule | BZTG Oldenburg |
| Klasse | ETS25 |
| Gruppe | 6 |
| Version | 3.0 |
| Stand | 30.12.2026 |
| Programmiersprache | Python |
| Entwicklungsumgebung | Visual Studio Code |

## 2. Projektteam und SCRUM

Die Projektorganisation erfolgte nach der agilen
Projektmanagementmethode SCRUM mithilfe von Trello.

| Name | Rolle | Verantwortungsbereich |
|---|---|---|
| Kai Meiners | Product Owner | Anforderungen, Backlog und Entwicklung |
| Kilian Obst | SCRUM Master | Koordination, Projektorganisation und Entwicklung |
| Simon Tegeler | Developer | Entwicklung, Testing und Dokumentation |

Die Entwicklung erfolgte gemeinsam über Git und GitHub.

- Projektmanagement: Trello
- Versionsverwaltung: GitHub
- Zugriff für die Lehrkraft: gemäß Projektorganisation

## 3. Fachliche Anforderungen

### Projektstufe 1

| Prüfkriterium | Anforderung |
|---|---|
| Stimmigkeit | Plausible und vollständige Ein- und Auscheckvorgänge |
| Übergabezeit | Maximal 10 Minuten ohne Kühlung |
| Transportdauer | Maximal 48 Stunden |

### Projektstufe 2

| Funktion | Anforderung |
|---|---|
| Temperaturüberwachung | +2 °C bis +4 °C einschließlich der Grenzwerte |
| Messintervall | 15 Minuten |
| Lieferdatenentschlüsselung | AES-CBC |
| Wetterdatenabfrage | Historische Außentemperatur bei Übergaben über 10 Minuten |

Fehlende Temperaturmesswerte werden als Hinweis berücksichtigt.
Sie werden nicht durch erfundene Messwerte ersetzt.

## 4. Programmarchitektur

Die Anwendung besteht aus drei zentralen Python-Modulen.

| Datei | Aufgabe |
|---|---|
| db_zugriff.py | SQL-Datenbankzugriff und AES-CBC-Entschlüsselung |
| verarbeitung.py | Fachliche Prüfungen, Wetterabfrage und Gesamtauswertung |
| main.py | Grafische Benutzeroberfläche und Programmsteuerung |

### Programmablauf

1. Verbindung zur SQL-Datenbank herstellen.
2. Firmen- und Stationsdaten laden und entschlüsseln.
3. Transport-ID auswählen.
4. Bewegungs- und Temperaturdaten abrufen.
5. Stimmigkeit, Übergabezeit, Transportdauer und Temperatur prüfen.
6. Bei Bedarf historische Wetterdaten abrufen.
7. Ergebnisse zusammenfassen und grafisch darstellen.

## 5. Repository- und Abgabestruktur

Der Ordner Abgabe enthält die finale Projektversion.

    CoolChain_Projekt_Gruppe6/
    |
    +-- Abgabe/
    |   +-- CoolChain_Ueberwachung.exe
    |   +-- main.py
    |   +-- db_zugriff.py
    |   +-- verarbeitung.py
    |   +-- Doxyfile
    |   +-- Hauptseite.md
    |   +-- Dokumentation_erstellen.ps1
    |   +-- Dokumentation/
    |       +-- html/
    |           +-- index.html
    |
    +-- Dateien_Phase_2/
    +-- Dateien_Phase_2_1/
    +-- Readme.md

Die weiteren Projektordner dokumentieren frühere
Entwicklungsstände und die Entstehung der Anwendung.

## 6. Verwendete Technologien

| Technologie | Verwendung |
|---|---|
| Python | Programmentwicklung |
| Microsoft SQL Server | Speicherung der Lieferkettendaten |
| pyodbc | Datenbankzugriff |
| Pycryptodome | AES-CBC-Entschlüsselung |
| Requests | Kommunikation mit der Wetter-API |
| Visual Crossing | Historische Wetterdaten |
| CustomTkinter | Grafische Benutzeroberfläche |
| Matplotlib | Temperaturdiagramme |
| Visual Studio Code | Entwicklungsumgebung |
| Git und GitHub | Versionsverwaltung |
| Trello | SCRUM-Projektmanagement |
| Doxygen | Technische Dokumentation |

## 7. Installation und Programmstart

### Variante A – Windows-Anwendung (EXE)

Die fertige Anwendung befindet sich im Abgabeordner:

[CoolChain_Ueberwachung.exe](Abgabe/CoolChain_Ueberwachung.exe)

Die Datei kann unter Windows per Doppelklick gestartet werden.
Eine separate Python-Installation ist für die EXE nicht erforderlich.

Voraussetzungen:

- Microsoft ODBC Driver 17 oder 18 for SQL Server
- Internetverbindung
- Berechtigter Zugriff auf die SQL-Datenbank
- Optional: Visual-Crossing-API-Key

### Variante B – Python-Quellcode

Repository herunterladen:

```bash
git clone https://github.com/Kilianobst/CoolChain_Projekt_Gruppe6.git
cd CoolChain_Projekt_Gruppe6
```

Benötigte Bibliotheken installieren:

```powershell
py -m pip install pyodbc pycryptodome requests customtkinter matplotlib
```

Hauptprogramm starten:

```powershell
py .\Abgabe\main.py
```

## 8. Grafische Benutzeroberfläche

Die finale Version verfügt über eine grafische
Desktop-Anwendung mit folgenden Funktionen:

- Automatischer Aufbau der Datenbankverbindung
- Manuelle Eingabe einer 23-stelligen Transport-ID
- Auswahl vorhandener Transport-IDs
- Prüfung einzelner Transporte
- Prüfung aller 20 Referenz-IDs
- Prüfung aller verfügbaren Datenbank-IDs
- Farbliche Kennzeichnung der Prüfergebnisse
- Filterung nach Ergebnisstatus
- Detaillierte Prüfberichte
- Grafische Temperaturverläufe
- Fortschrittsanzeige und Ergebnisstatistik
- Dark- und Light-Modus
- Optionale Eingabe eines Wetter-API-Keys

### Ergebnisstatus

| Status | Bedeutung |
|---|---|
| OK | Keine Beanstandung bei den durchgeführten Prüfungen |
| FEHLER | Mindestens ein Prüfkriterium wurde verletzt |
| HINWEIS | Unvollständige oder nicht vollständig prüfbare Daten |
| KEINE DATEN | Keine Bewegungsdaten zur Transport-ID vorhanden |
| PRÜFFEHLER | Technischer Fehler während der Prüfung |

## 9. Temperaturdiagramm

Das integrierte Temperaturdiagramm visualisiert die
vorhandenen Messwerte eines ausgewählten Transports.

Dargestellt werden:

- Temperaturverlauf mit Datum und Uhrzeit
- Zulässiger Temperaturbereich von +2 °C bis +4 °C
- Farblich gekennzeichnete Temperaturabweichungen
- Frostgrenze bei 0 °C
- Minimaltemperatur
- Durchschnittstemperatur
- Maximaltemperatur
- Anzahl der verfügbaren Messwerte

Sind keine Messwerte vorhanden, wird dies ausdrücklich
angezeigt. Fehlende Messwerte erlauben keine vollständige
Beurteilung der Temperatur während des Transports.

## 10. Historische Wetterdaten

Bei ungekühlten Übergabezeiten von mehr als 10 Minuten
kann die historische Außentemperatur über die
Visual Crossing Weather API abgefragt werden.

Der API-Key kann direkt in der Benutzeroberfläche
eingegeben werden.

Alternativ kann die Umgebungsvariable gesetzt werden:

```powershell
$env:VISUAL_CROSSING_API_KEY="DEIN_API_KEY"
```

Ein API-Key ist erhältlich unter:

https://www.visualcrossing.com/

Die Außentemperatur dient als ergänzende Information.
Sie ersetzt keine Temperaturmessung innerhalb der Kühlkette.

## 11. Datenbank und Verschlüsselung

Die Anwendung verarbeitet folgende Datenbanktabellen:

| Tabelle | Inhalt |
|---|---|
| dbo.coolchain | Transportbewegungen |
| dbo.tempdata | Temperaturmesswerte |
| dbo.company_crypt | Verschlüsselte Firmendaten |
| dbo.transportstation_crypt | Verschlüsselte Stationsdaten |

Die verschlüsselten Stammdaten werden mittels AES-CBC
entschlüsselt und für die weitere Verarbeitung bereitgestellt.

Zugangsdaten, API-Schlüssel und kryptografische Schlüssel
sollten im Produktivbetrieb außerhalb des Quellcodes
gespeichert und nicht öffentlich weitergegeben werden.

## 12. Test und Qualitätssicherung

Die 20 Referenz-Transport-IDs wurden mit der grafischen
Anwendung der finalen Projektversion geprüft.

### Beobachtete Testergebnisse

| Ergebnis | Anzahl |
|---|---:|
| Geprüfte Transporte | 20 |
| OK | 4 |
| FEHLER | 8 |
| HINWEIS | 7 |
| KEINE DATEN | 1 |
| Gesamt | 20 |

Die Ergebnisse berücksichtigen zusätzlich zu den
Grundfunktionen die Temperaturüberwachung und
fehlende Temperaturmesswerte.

### Weitere durchgeführte Funktionstests

- Datenbankverbindung und Laden von 50 Transportstationen
- AES-CBC-Entschlüsselung der Stammdaten
- Prüfung der Transportdauer
- Erkennung fehlerhafter Übergabezeiten
- Erkennung von Temperaturabweichungen
- Darstellung vorhandener Temperaturmesswerte
- Behandlung fehlender Temperaturmesswerte
- Wechsel zwischen Dark- und Light-Modus
- Historische Wetterdatenabfrage

Bei einem getesteten Transport wurde eine Übergabezeit
von 10,5 Minuten mit einer historischen Außentemperatur
von 17,2 °C im Prüfbericht angezeigt.

Die Ergebnisse dokumentieren den beobachteten Teststand.
Sie stellen keine vollständige Zertifizierung der Anwendung dar.

## 13. Technische Dokumentation mit Doxygen

Die technische Dokumentation enthält Beschreibungen
der Programmmodule, Funktionen, Parameter und Rückgabewerte.

### Vorhandene Dokumentation öffnen

[HTML-Dokumentation](Abgabe/Dokumentation/html/index.html)

Für die vollständige Darstellung sollte die Dokumentation
lokal im Browser geöffnet werden.

### Dokumentation neu erstellen

Doxygen installieren:

https://www.doxygen.nl/

Anschließend im Projektordner ausführen:

```powershell
powershell -ExecutionPolicy Bypass -File .\Abgabe\Dokumentation_erstellen.ps1
```

Alternativ:

```powershell
cd Abgabe
doxygen Doxyfile
```

Die generierte Dokumentation befindet sich unter:

    Abgabe/Dokumentation/html/index.html

## 14. Fazit

Mit Version 3.0 steht eine gemeinsame Anwendung zur
automatisierten Überprüfung von Kühlketteninformationen
zur Verfügung.

Die Kombination aus Datenbankzugriff, fachlichen Prüfungen,
AES-Entschlüsselung, historischen Wetterdaten und grafischer
Temperaturdarstellung ermöglicht eine übersichtliche
Auswertung der verfügbaren Transportinformationen.

Der modulare Aufbau erleichtert die Wartung,
Fehlersuche und zukünftige Erweiterungen.

---

**CoolChain – Gruppe 6**

Kilian Obst | Kai Meiners | Simon Tegeler

BZTG Oldenburg – ETS25

Version 3.0 – 30.12.2026

Dieses Projekt wurde im Rahmen der Weiterbildung zum
staatlich geprüften Techniker erstellt.
