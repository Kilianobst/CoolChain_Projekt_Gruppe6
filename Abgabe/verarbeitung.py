# ============================================================
# Projekt: IoT-Kühlkettenüberwachung - Gruppe 6
# Schule:  BZTG Oldenburg
# Klasse:  ETS25
#
# Autoren:
#   Kilian Obst
#   Kai Meiners
#   Simon Tegeler
#
# Version: 3.0
# Stand:   30.12.2026
#
# Beschreibung:
# Prüflogik für Stimmigkeit, Übergabezeiten (inkl. Wetter-API), Dauer und Temperatur.
# ============================================================

"""!
@file verarbeitung.py
@brief Zentrale Verarbeitungs- und Prüflogik der Kühlkettenüberwachung.
@details Enthält die Prüfungen für Stimmigkeit, ungekühlte Übergabezeiten inkl.
Wetterabfrage, Gesamttransportdauer sowie Kühltemperaturen und bündelt die
Ergebnisse für das Hauptprogramm.
"""

from collections import Counter
from datetime import datetime, timedelta
import os
import requests

import db_zugriff as db

HERSTELLER_STANDARD = "Food Solution Hildesheim"
MAX_TRANSPORTDAUER = timedelta(hours=48)
MAX_UEBERGABE_MIN = 10.0
TEMP_MIN = 2.0
TEMP_MAX = 4.0

_wetter_cache = {}


# ==============================================================================
# Stammdaten & Hilfsfunktionen
# ==============================================================================

def initialisiere_stammdaten(hersteller=HERSTELLER_STANDARD):
    """! @brief Lädt Hersteller-ID und Stationsstammdaten über db_zugriff.
    @param hersteller Name des zu prüfenden Unternehmens.
    @return Tuple aus (company_id, stationen_dict).
    """
    company_id = db.finde_company_id(hersteller)
    if company_id is None:
        raise ValueError(f"Hersteller '{hersteller}' wurde in der Datenbank nicht gefunden.")

    stationen = db.hole_stationen()
    if not stationen:
        raise ValueError("Keine Stationsdaten in der Datenbank vorhanden.")

    return company_id, stationen


def hole_datenbank_transport_ids(company_id):
    """! @brief Liefert alle in der Datenbank hinterlegten Transport-IDs einer Firma.
    @param company_id Eindeutige ID des Herstellers.
    @return Liste aller Transport-IDs als Strings.
    """
    return db.hole_alle_transport_ids(company_id=company_id)


def _bereinige_bewegungen(bewegungen, stationen):
    """! @brief Bereinigt Richtungsangaben, prüft Datentypen und sortiert chronologisch.
    @param bewegungen Rohe Bewegungsliste aus der Datenbank.
    @param stationen Dictionary mit allen bekannten Stations-IDs.
    @return Chronologisch sortierte Liste von Bewegungs-Dictionaries.
    """
    for eintrag in bewegungen:
        if eintrag["station_id"] not in stationen:
            raise ValueError(f"Unbekannte Stations-ID: {eintrag['station_id']}")

        eintrag["richtung"] = str(eintrag["richtung"]).strip().strip("'\"").strip().lower()
        if eintrag["richtung"] not in ("in", "out"):
            raise ValueError(f"Unbekannter Richtungswert: {eintrag['richtung']}")

        if not isinstance(eintrag["zeitstempel"], datetime):
            raise ValueError("Ungültiger Zeitstempel in den Bewegungsdaten.")

    return sorted(bewegungen, key=lambda eintrag: eintrag["zeitstempel"])


def formatiere_dauer(dauer):
    """! @brief Formatiert eine Zeitdauer lesbar in Stunden, Minuten und Sekunden.
    @param dauer Zeitdauer als timedelta.
    @return Formatierte Zeitdauer als String.
    """
    sekunden = int(dauer.total_seconds())

    stunden = sekunden // 3600
    minuten = (sekunden % 3600) // 60
    sekunden = sekunden % 60

    return f"{stunden} Std. {minuten} Min. {sekunden} Sek."


def _fuege_meldung_hinzu(meldungen, kriterium, text, ist_fehler=True):
    """! @brief Fügt eine Meldung hinzu, sofern sie noch nicht in der Liste steht.
    @param meldungen Zielliste für Meldungs-Dictionaries.
    @param kriterium Name des Prüfkriteriums.
    @param text Beschreibung der Auffälligkeit.
    @param ist_fehler True bei Regelverstoß, False bei reinem Statushinweis.
    """
    if not any(m["beschreibung"] == text for m in meldungen):
        meldungen.append({
            "kriterium": kriterium,
            "fehler": ist_fehler,
            "beschreibung": text,
        })


# ==============================================================================
# Stimmigkeitsprüfung der Kühlketteninformationen
# ==============================================================================

def pruefe_stimmigkeit(bewegungen, stationen):
    """! @brief Prüft die Bewegungsdaten eines Transports auf logische und zeitliche Konsistenz.
    @param bewegungen Chronologisch sortierte Liste von Bewegungs-Dictionaries.
    @param stationen Dictionary mit Stations-ID als Schlüssel und Stationsinfos als Wert.
    @return Liste mit Meldungs-Dictionaries (leer, wenn alles stimmig ist).
    """
    meldungen = []

    if not bewegungen:
        _fuege_meldung_hinzu(meldungen, "Stimmigkeit", "Es gibt gar keinen Eintrag", ist_fehler=True)
        return meldungen

    offene_checkins = {}
    abgeschlossene_stationen = set()
    letzte_buchung = {}

    for eintrag in bewegungen:
        sid = eintrag["station_id"]
        richtung = eintrag["richtung"]
        zeit = eintrag["zeitstempel"]
        kategorie = stationen.get(sid, {}).get("kategorie", "")

        if richtung == "in":
            # Einchecken in Kühllager (GVZ), während LKW (KT) noch nicht ausgecheckt hat
            if kategorie == "GVZ":
                lkw_noch_aktiv = any(
                    stationen.get(offene_sid, {}).get("kategorie") == "KT"
                    for offene_sid in offene_checkins
                )
                if lkw_noch_aktiv:
                    _fuege_meldung_hinzu(
                        meldungen,
                        "Stimmigkeit",
                        "Einchecken Kühllager liegt zeitlich vor Auschecken LKW",
                        ist_fehler=True,
                    )

            # Mehrfaches Einchecken im selben Kühllager prüfen
            if kategorie == "GVZ" and sid in abgeschlossene_stationen:
                _fuege_meldung_hinzu(
                    meldungen,
                    "Stimmigkeit",
                    "Aus und wieder Einchecken im gleichen Kühllager",
                    ist_fehler=True,
                )

            offene_checkins[sid] = zeit
            letzte_buchung[sid] = ("in", zeit)

        elif richtung == "out":
            # Doppeltes Auschecken hintereinander an derselben Station prüfen
            if sid in letzte_buchung and letzte_buchung[sid][0] == "out":
                abstand_min = int(round((zeit - letzte_buchung[sid][1]).total_seconds() / 60))
                _fuege_meldung_hinzu(
                    meldungen,
                    "Stimmigkeit",
                    f"Doppelter Auscheck-Zeitpunkt (Abstand {abstand_min} min)",
                    ist_fehler=True,
                )

            if sid in offene_checkins:
                del offene_checkins[sid]
                abgeschlossene_stationen.add(sid)

            letzte_buchung[sid] = ("out", zeit)

    # Offene Check-ins ohne Auscheck-Buchung prüfen
    letzter_eintrag = bewegungen[-1]
    for sid in offene_checkins:
        ist_allerletzter_vorgang = (
            letzter_eintrag["station_id"] == sid and letzter_eintrag["richtung"] == "in"
        )
        if ist_allerletzter_vorgang:
            _fuege_meldung_hinzu(
                meldungen,
                "Stimmigkeit",
                "Auscheck-Zeitpunkt fehlt am Ende (kein Fehler, da nicht abgeschlossen)",
                ist_fehler=False,
            )
        else:
            _fuege_meldung_hinzu(
                meldungen,
                "Stimmigkeit",
                "Auscheck-Zeitpunkt fehlt in der Mitte",
                ist_fehler=True,
            )

    return meldungen


# ==============================================================================
# Zeiträume ohne Kühlung und Wetterabfrage
# ==============================================================================

def hole_aussentemperatur(plz, zeitstempel, api_key=""):
    """! @brief Ermittelt die historische Außentemperatur über die Visual-Crossing-API.
    @param plz Postleitzahl des Auslagerungsortes.
    @param zeitstempel Auslagerungszeitpunkt (datetime).
    @param api_key API-Schlüssel für Visual Crossing (optional, nutzt sonst Umgebungsvariable).
    @return Infotext mit Außentemperatur oder Hinweismeldung.
    """
    key = (api_key or os.getenv("VISUAL_CROSSING_API_KEY", "")).strip()
    if not key:
        return "Kein API-Key hinterlegt"

    plz_sauber = str(plz).strip()
    if not plz_sauber or plz_sauber == "0":
        return "Keine PLZ (Transportfahrzeug)"

    # Zeitpunkt auf die nächste volle Stunde runden
    stunde_gerundet = zeitstempel.replace(minute=0, second=0, microsecond=0)
    if zeitstempel.minute >= 30:
        stunde_gerundet += timedelta(hours=1)

    cache_key = (plz_sauber, stunde_gerundet)
    if cache_key in _wetter_cache:
        return _wetter_cache[cache_key]

    timestamp_str = stunde_gerundet.strftime("%Y-%m-%dT%H:%M:%S")
    url = (
        f"https://weather.visualcrossing.com/VisualCrossingWebServices/rest/services/"
        f"timeline/{plz_sauber},DE/{timestamp_str}"
    )

    try:
        antwort = requests.get(
            url,
            params={"unitGroup": "metric", "key": key, "include": "current"},
            timeout=10,
        )
        antwort.raise_for_status()
        daten = antwort.json()

        # Exakten Stundenwert zum angefragten Zeitpunkt auslesen
        temp = daten.get("currentConditions", {}).get("temp")
        if temp is None:
            stundenliste = daten.get("days", [{}])[0].get("hours", [])
            ziel_stunde = stunde_gerundet.strftime("%H:00:00")
            for eintrag in stundenliste:
                if eintrag.get("datetime") == ziel_stunde:
                    temp = eintrag.get("temp")
                    break
        if temp is None:
            temp = daten.get("days", [{}])[0].get("temp")

        ergebnis = f"Außentemperatur: {temp} °C" if temp is not None else "Temperaturwert nicht verfügbar"
        _wetter_cache[cache_key] = ergebnis
        return ergebnis

    except requests.exceptions.HTTPError as exc:
        return f"Wetter-API Fehler (HTTP {exc.response.status_code})"
    except Exception as exc:
        return f"Wetterabfrage fehlgeschlagen: {exc}"


def pruefe_ungekuehlte_uebergaenge(bewegungen, stationen, api_key=""):
    """! @brief Überprüft, ob ungekühlte Übergabezeiten zwischen Stationen maximal 10 Minuten betragen.
    @details Berechnet für jedes Auschecken ('out') und darauffolgende Einchecken ('in')
    die Zeitdifferenz. Bei Überschreitung von 10 Minuten wird die Außentemperatur am
    Auslagerungsort ermittelt.
    @param bewegungen Chronologisch sortierte Liste von Bewegungs-Dictionaries.
    @param stationen Dictionary mit Stations-ID als Schlüssel und Stationsdaten als Wert.
    @param api_key API-Schlüssel für Visual Crossing.
    @return Liste mit Meldungs-Dictionaries.
    """
    verstoesse = []
    letzter_ausgang = None

    for eintrag in bewegungen:
        if eintrag["richtung"] == "out":
            letzter_ausgang = eintrag

        elif eintrag["richtung"] == "in" and letzter_ausgang is not None:
            dauer_min = (eintrag["zeitstempel"] - letzter_ausgang["zeitstempel"]).total_seconds() / 60.0

            if dauer_min > MAX_UEBERGABE_MIN:
                station_id = letzter_ausgang["station_id"]
                station_info = stationen.get(station_id, {})
                name = station_info.get("name", f"Station {station_id}")
                plz = station_info.get("plz", "0")

                wetter_info = hole_aussentemperatur(plz, letzter_ausgang["zeitstempel"], api_key)

                verstoesse.append({
                    "kriterium": "Übergabezeit",
                    "fehler": True,
                    "beschreibung": f"Übergabe > 10 min ({dauer_min:.1f} min) bei {name} ({wetter_info})",
                })

            letzter_ausgang = None

    return verstoesse


# ==============================================================================
# Prüfung der maximalen Transportdauer
# ==============================================================================

def pruefe_transportdauer(bewegungen):
    """! @brief Überprüft, ob die Gesamttransportdauer 48 Stunden nicht überschreitet.
    @param bewegungen Chronologisch sortierte Transportdaten.
    @return Tuple aus (formatierte_dauer, liste_mit_meldungs_dicts).
    """
    if len(bewegungen) < 2:
        return None, [{
            "kriterium": "Transportdauer",
            "fehler": False,
            "beschreibung": "Nicht genügend Transportdaten vorhanden.",
        }]

    # Ersten und letzten Zeitpunkt ermitteln
    startzeit = bewegungen[0]["zeitstempel"]
    endzeit = bewegungen[-1]["zeitstempel"]

    # Transportdauer berechnen
    dauer = endzeit - startzeit
    dauer_text = formatiere_dauer(dauer)
    letzte_richtung = bewegungen[-1]["richtung"]

    # Überschreitung der maximalen Transportdauer prüfen
    if dauer > MAX_TRANSPORTDAUER:
        ueberschreitung = dauer - MAX_TRANSPORTDAUER
        return dauer_text, [{
            "kriterium": "Transportdauer",
            "fehler": True,
            "beschreibung": (
                f"Maximale Transportdauer überschritten "
                f"(+{formatiere_dauer(ueberschreitung)})!"
            ),
        }]

    # Nicht abgeschlossenen Transport berücksichtigen
    if letzte_richtung == "in":
        return dauer_text, [{
            "kriterium": "Transportdauer",
            "fehler": False,
            "beschreibung": (
                "Transport noch nicht abgeschlossen. "
                "Bisher keine Überschreitung festgestellt."
            ),
        }]

    return dauer_text, []


# ==============================================================================
# Temperaturüberwachung der Kühlstationen
# ==============================================================================

def pruefe_temperatur(bewegungen, stationen, temperaturverlauf=None):
    """! @brief Prüft die 15-Minuten-Temperaturdaten je Station auf +2 °C bis +4 °C.
    @param bewegungen Chronologisch sortierte Bewegungs-Dictionaries.
    @param stationen Dictionary mit Stationsstammdaten.
    @param temperaturverlauf Optionale Liste zum Sammeln der Messwerte für das Diagramm.
    @return Liste mit Meldungs-Dictionaries.
    """
    meldungen = []
    verbrauchte_outs = set()

    for idx, eintrag in enumerate(bewegungen):
        if eintrag["richtung"] != "in":
            continue

        sid = eintrag["station_id"]
        startzeit = eintrag["zeitstempel"]
        endzeit = None

        # Passendes Auschecken zur aktuellen Station suchen
        for folge_idx in range(idx + 1, len(bewegungen)):
            if folge_idx in verbrauchte_outs:
                continue
            folge = bewegungen[folge_idx]
            if folge["station_id"] == sid and folge["richtung"] == "out":
                endzeit = folge["zeitstempel"]
                verbrauchte_outs.add(folge_idx)
                break

        messwerte = db.hole_temperaturdaten(sid, startzeit, endzeit)
        station_name = stationen.get(sid, {}).get("name", f"Station {sid}")

        if not messwerte:
            meldungen.append({
                "kriterium": "Temperatur",
                "fehler": False,
                "beschreibung": (
                    f"Temperatur nicht prüfbar bei {station_name}: "
                    "Keine Temperaturmesswerte vorhanden."
                )
            })
            continue

        for wert in messwerte:
            temp = wert["temperatur"]
            if temperaturverlauf is not None:
                temperaturverlauf.append({
                    "zeitstempel": wert["zeitstempel"],
                    "temperatur": float(temp),
                    "station": station_name,
                    "station_id": sid,
                })
            if temp < TEMP_MIN or temp > TEMP_MAX:
                zeit_str = wert["zeitstempel"].strftime("%d.%m.%Y %H:%M")
                meldungen.append({
                    "kriterium": "Temperatur",
                    "fehler": True,
                    "beschreibung": (
                        f"Temperatur außerhalb 2–4 °C ({temp:.1f} °C) "
                        f"in {station_name} am {zeit_str}"
                    ),
                })

    return meldungen


# ==============================================================================
# Gesamtauswertung
# ==============================================================================

def verarbeite_transport(transport_id, company_id, stationen, api_key=""):
    """! @brief Führt Datenabruf und alle Kühlkettenprüfungen für eine Transport-ID durch.
    @param transport_id Zu prüfende 23-stellige Transport-ID.
    @param company_id ID des Herstellers.
    @param stationen Dictionary mit Stationsstammdaten.
    @param api_key Optionaler Visual-Crossing-API-Key.
    @return Ergebnisbericht als Dictionary für main.py.
    """
    ergebnis = {
        "transport_id": transport_id,
        "gesamtstatus": "OK",
        "anzahl_buchungen": 0,
        "dauer_text": None,
        "pruefungen": [],
        "temperaturverlauf": [],
    }

    try:
        bewegungen = db.hole_bewegungen(transport_id, company_id=company_id)

        if not bewegungen:
            ergebnis["gesamtstatus"] = "KEINE DATEN"
            ergebnis["pruefungen"].append({
                "kriterium": "Datenbestand",
                "meldungen": [{
                    "kriterium": "Datenbestand",
                    "fehler": False,
                    "beschreibung": "Es gibt gar keinen Eintrag",
                }],
                "technischer_fehler": None,
            })
            return ergebnis

        bewegungen = _bereinige_bewegungen(bewegungen, stationen)
        ergebnis["anzahl_buchungen"] = len(bewegungen)

        pruef_bloecke = [
            ("Stimmigkeit", lambda: pruefe_stimmigkeit(bewegungen, stationen)),
            ("Übergabezeit (max. 10 Min.)", lambda: pruefe_ungekuehlte_uebergaenge(bewegungen, stationen, api_key=api_key)),
            ("Temperatur (2–4 °C)", lambda: pruefe_temperatur(bewegungen, stationen, ergebnis["temperaturverlauf"])),
        ]

        for titel, funktion in pruef_bloecke:
            try:
                meldungen = funktion()
                ergebnis["pruefungen"].append({
                    "kriterium": titel,
                    "meldungen": meldungen,
                    "technischer_fehler": None,
                })
            except Exception as exc:
                ergebnis["pruefungen"].append({
                    "kriterium": titel,
                    "meldungen": [],
                    "technischer_fehler": str(exc),
                })

        try:
            dauer_text, dauer_meldungen = pruefe_transportdauer(bewegungen)
            ergebnis["dauer_text"] = dauer_text
            ergebnis["pruefungen"].append({
                "kriterium": "Transportdauer (max. 48 Std.)",
                "meldungen": dauer_meldungen,
                "technischer_fehler": None,
            })
        except Exception as exc:
            ergebnis["pruefungen"].append({
                "kriterium": "Transportdauer (max. 48 Std.)",
                "meldungen": [],
                "technischer_fehler": str(exc),
            })

        # Gesamtstatus aus allen Teilprüfungen bestimmen
        hat_fehler = any(
            m["fehler"] for b in ergebnis["pruefungen"] for m in b["meldungen"]
        )
        hat_tech_fehler = any(
            b["technischer_fehler"] is not None for b in ergebnis["pruefungen"]
        )
        hat_hinweis = any(
            not m["fehler"] for b in ergebnis["pruefungen"] for m in b["meldungen"]
        )

        if hat_fehler:
            ergebnis["gesamtstatus"] = "FEHLER"
        elif hat_tech_fehler:
            ergebnis["gesamtstatus"] = "PRÜFFEHLER"
        elif hat_hinweis:
            ergebnis["gesamtstatus"] = "HINWEIS"
        else:
            ergebnis["gesamtstatus"] = "OK"

        return ergebnis

    except Exception as exc:
        ergebnis["gesamtstatus"] = "PRÜFFEHLER"
        ergebnis["pruefungen"].append({
            "kriterium": "System / Datenbank",
            "meldungen": [],
            "technischer_fehler": str(exc),
        })
        return ergebnis


def verarbeite_transportliste(transport_ids, company_id, stationen, api_key=""):
    """! @brief Prüft mehrere Transport-IDs und gibt Ergebnisse samt Statistik zurück.
    @param transport_ids Liste der zu prüfenden Transport-IDs.
    @param company_id ID des Herstellers.
    @param stationen Dictionary mit Stationsstammdaten.
    @param api_key Optionaler Visual-Crossing-API-Key.
    @return Tuple aus (ergebnis_liste, status_counter).
    """
    ergebnisse = [
        verarbeite_transport(tid, company_id, stationen, api_key=api_key)
        for tid in transport_ids
    ]
    statistik = Counter(e["gesamtstatus"] for e in ergebnisse)
    return ergebnisse, statistik
