# IoT-Kühlkettenüberwachung – Gruppe 6

## 1. Allgemeine Projektinformationen

| Information | Beschreibung |
|---|---|
| Projektname | CoolChain – IoT-Kühlkettenüberwachung |
| Schule | BZTG Oldenburg |
| Projektgruppe | Gruppe 6 |
| Klasse | ETS25 |
| Version | 3.0 - Finaler Abgabestand |
| Stand | 30.12.2026 |
| Autoren | Kilian Obst, Kai Meiners, Simon Tegeler |
| Programmiersprache | Python |
| Entwicklungsumgebung | Visual Studio Code |
| Versionsverwaltung | Git und GitHub |
| Dokumentation | Doxygen |

## 2. Projektbeschreibung

Im Rahmen des Projekts wurde eine Python-Anwendung zur
automatisierten Überwachung von Kühlketten entwickelt.

Die Anwendung greift auf eine zentrale SQL-Datenbank zu,
verarbeitet die gespeicherten Lieferketteninformationen
und überprüft diese anhand verschiedener Kriterien.

Ziel ist es, Unterbrechungen der Kühlkette, fehlerhafte
Transportabläufe und Überschreitungen festgelegter
Grenzwerte zu erkennen und verständlich darzustellen.

## 3. Projektziele

- Automatisierte Auswertung von Transportdaten
- Erkennung fehlerhafter Kühlkettenabläufe
- Überwachung festgelegter Zeit- und Temperaturgrenzen
- Verarbeitung verschlüsselter Stammdaten
- Einbindung historischer Wetterdaten
- Benutzerfreundliche Darstellung der Prüfergebnisse
- Modularer und nachvollziehbarer Programmaufbau

## 4. Projektstufe 1 – Grundfunktionen

### 4.1 Stimmigkeitsprüfung

Die Stimmigkeitsprüfung untersucht die chronologische
Reihenfolge der Ein- und Auscheckvorgänge eines Transports.

Dabei werden unter anderem fehlende, doppelte oder
unplausible Transportereignisse erkannt und gemeldet.

### 4.2 Überwachung der Übergabezeiten

Bei der Übergabe zwischen zwei Kühlstationen darf die
ungekühlte Zeit maximal 10 Minuten betragen.

Das Programm berechnet die jeweiligen Übergabezeiten
und meldet Überschreitungen des zulässigen Grenzwertes.

### 4.3 Überwachung der Transportdauer

Die maximale zulässige Transportdauer beträgt 48 Stunden.

Das Programm ermittelt anhand des ersten und letzten
gespeicherten Zeitstempels die bisherige Transportdauer.

Überschreitungen werden als Fehler ausgegeben.
Noch nicht abgeschlossene Transporte sowie fehlende
Transportdaten werden gesondert berücksichtigt.

## 5. Projektstufe 2 – Zusatzfunktionen

### 5.1 Temperaturüberwachung

Die Temperaturüberwachung wertet die gespeicherten
Temperaturmesswerte der Kühlhäuser und Kühltransporter aus.

Der zulässige Temperaturbereich liegt zwischen
+2 °C und +4 °C.

Temperaturwerte außerhalb dieses Bereichs werden
als Abweichungen erkannt und gemeldet.

Fehlende Temperaturmesswerte werden als Hinweis ausgegeben.
Eine vollständige Temperaturprüfung ist in diesen Fällen nicht möglich.
Es werden keine fehlenden Messwerte durch Schätzwerte ersetzt.

### 5.2 Lieferdatenverschlüsselung

Die verschlüsselten Firmen- und Stationsdaten werden
mithilfe des AES-Verfahrens im CBC-Modus entschlüsselt.

Hierfür wird die Python-Bibliothek Pycryptodome verwendet.

Die entschlüsselten Stammdaten werden anschließend
für die weitere Verarbeitung der Transportinformationen
bereitgestellt.

Dadurch können auch verschlüsselte Lieferketteninformationen
innerhalb der Anwendung verarbeitet werden.

### 5.3 Wetterdatenabfrage

Bei Überschreitungen der maximal zulässigen ungekühlten
Übergabezeit werden ergänzend historische Wetterdaten
über die Visual Crossing Weather API abgefragt.

Die Abfrage berücksichtigt den Auslagerungsort und
den entsprechenden Zeitpunkt.

Die Außentemperatur dient als zusätzliche Information
zur Beurteilung einer Kühlkettenunterbrechung.

Bereits abgefragte Wetterdaten werden zwischengespeichert,
um wiederholte API-Abfragen zu reduzieren.

## 6. Programmarchitektur

Das Programm ist modular aufgebaut und besteht
in der zusammengeführten Projektversion aus drei
zentralen Python-Dateien.

| Datei | Aufgabe |
|---|---|
| db_zugriff.py | Datenbankverbindung, Datenabfragen und AES-Entschlüsselung |
| verarbeitung.py | Verarbeitung der Transportdaten und Durchführung der Prüfungen |
| main.py | Programmsteuerung, Benutzereingaben und Ergebnisausgabe |

### 6.1 Programmablauf

1. Aufbau der Verbindung zur SQL-Datenbank
2. Laden und Entschlüsseln der Stammdaten
3. Auswahl des zu überprüfenden Transports
4. Laden der zugehörigen Bewegungsdaten
5. Durchführung der einzelnen Prüffunktionen
6. Abfrage ergänzender Temperatur- und Wetterdaten
7. Zusammenfassung und Ausgabe der Prüfergebnisse

Die Trennung von Datenbankzugriff, Datenverarbeitung
und Programmsteuerung erleichtert die Wartung,
Fehlersuche und Erweiterung des Programms.

## 7. Grenzwerte der Kühlkettenüberwachung

| Prüfkriterium | Zulässiger Grenzwert |
|---|---|
| Ungekühlte Übergabezeit | Maximal 10 Minuten |
| Transportdauer | Maximal 48 Stunden |
| Minimale Kühltemperatur | +2 °C |
| Maximale Kühltemperatur | +4 °C |
| Temperaturmessintervall | 15 Minuten |

## 8. Verwendete Technologien

| Technologie | Verwendungszweck |
|---|---|
| Python | Entwicklung der Anwendung |
| Microsoft SQL Server | Speicherung der Lieferkettendaten |
| pyodbc | Zugriff auf die SQL-Datenbank |
| Pycryptodome | AES-CBC-Entschlüsselung |
| Requests | Kommunikation mit der Wetter-API |
| Visual Crossing | Bereitstellung historischer Wetterdaten |
| CustomTkinter | Grafische Benutzeroberfläche (Desktop-App) |
| Matplotlib | Darstellung der Temperaturverläufe als Diagramm |
| Visual Studio Code | Entwicklungsumgebung |
| Git | Versionsverwaltung |
| GitHub | Gemeinsame Projektentwicklung |
| Doxygen | Automatisierte Programmdokumentation |

## 9. Installation und Voraussetzungen

Für die Ausführung des Python-Programms werden
folgende Komponenten benötigt:

- Python
- Microsoft ODBC Driver 17 oder 18 for SQL Server
- Internetverbindung
- Berechtigter Zugriff auf die SQL-Datenbank
- Optional: API-Schlüssel für die Wetterdatenabfrage (Visual Crossing)

Die benötigten Python-Bibliotheken können mit folgendem Befehl installiert werden:

    py -m pip install pyodbc pycryptodome requests customtkinter matplotlib

## 10. Bedienung des Programms

### Programmstart

Die Anwendung kann direkt über die bereitgestellte
**CoolChain_Ueberwachung.exe** im Ordner Abgabe gestartet werden.

Alternativ kann das Python-Hauptprogramm gestartet werden:

    py Abgabe/main.py

### Benutzeroberfläche

Nach dem Start verbindet sich die grafische Oberfläche automatisch
mit der Datenbank. Transport-IDs lassen sich direkt eingeben oder
über **„ID wählen…“** aussuchen; zusätzlich stehen Sammelprüfungen
für die 20 Referenz-IDs und alle Datenbank-IDs zur Verfügung.

Ein Visual-Crossing-API-Key kann optional ergänzt werden.

Links zeigt die farblich markierte Übersichtstabelle alle Ergebnisse
samt Filter (**Alle / Fehler / OK / Sonstige**). Rechts bieten die
Tabs **„Prüfbericht“** und **„Temperaturverlauf“** alle Details sowie
das Diagramm. Oben rechts lässt sich zwischen **Dark** und **Light**
wechseln.

## 11. Test und Qualitätssicherung

Für die Überprüfung der Grundfunktionen stehen
20 vorgegebene Transport-IDs zur Verfügung.

Diese umfassen sowohl fehlerfreie Transporte
als auch verschiedene fehlerhafte Transportabläufe.

Zu den überprüften Fällen gehören:

- Fehlerfreie Transporte
- Überschrittene Übergabezeiten
- Überschrittene Transportdauer
- Fehlende Ein- oder Auscheckvorgänge
- Doppelte Transportereignisse
- Noch nicht abgeschlossene Transporte
- Transporte ohne gespeicherte Bewegungsdaten

Die Zusatzfunktionen werden durch geeignete
Temperatur-, Entschlüsselungs- und Wetterdatentests
überprüft.

## 12. Projektorganisation

Die Entwicklung erfolgt gemeinsam innerhalb
der Projektgruppe 6.

Die einzelnen Aufgaben werden auf die Gruppenmitglieder
verteilt und anschließend in einer gemeinsamen
Anwendung zusammengeführt.

GitHub dient der gemeinsamen Versionsverwaltung
und der Nachverfolgung von Programmänderungen.

Die Projektorganisation orientiert sich an der
agilen Projektmanagementmethode SCRUM.

## 13. Technische Dokumentation

Diese Dokumentation wurde mithilfe von Doxygen
automatisch aus dem Python-Quellcode erstellt.

Sie beinhaltet:

- Übersicht der Programmmodule
- Beschreibung der einzelnen Funktionen
- Dokumentation der Eingabeparameter
- Beschreibung der Rückgabewerte
- Übersicht der dokumentierten Variablen
- Navigation zwischen den Programmbestandteilen

Nach Änderungen am Quellcode kann die Dokumentation
mithilfe des bereitgestellten PowerShell-Skripts
erneut generiert werden.

## 14. Fazit

Das CoolChain-Projekt verbindet Datenbankzugriff,
automatisierte Datenverarbeitung, Verschlüsselung
und externe Wetterdaten zu einer gemeinsamen
Anwendung zur Kühlkettenüberwachung.

Durch den modularen Programmaufbau können die
einzelnen Funktionen unabhängig voneinander
gewartet, überprüft und erweitert werden.

Die Anwendung unterstützt die Erkennung von
Kühlkettenunterbrechungen und ermöglicht eine
strukturierte Auswertung der Transportinformationen.

---

**CoolChain – Gruppe 6**

**BZTG Oldenburg | IoT-Kühlkettenüberwachung**