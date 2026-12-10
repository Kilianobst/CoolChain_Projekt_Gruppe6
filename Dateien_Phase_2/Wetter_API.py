## @file Prüfung_Übergabezeit_mit_Wetter.py
## @brief Prüfung auf ungekühlte Zeiträume (> 10 min) inkl. Außentemperatur-Abfrage.

from datetime import timedelta
import os
import requests

_wetter_cache = {}


## @brief Ermittelt die historische Außentemperatur über die Visual-Crossing-API.
## @param plz Postleitzahl des Auslagerungsortes.
## @param zeitstempel Auslagerungszeitpunkt (datetime).
## @param api_key API-Schlüssel für Visual Crossing (optional, nutzt sonst Umgebungsvariable).
## @return Infotext mit Außentemperatur oder Hinweismeldung.
def hole_aussentemperatur(plz, zeitstempel, api_key=""):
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

    except requests.exceptions.HTTPError as e:
        return f"Wetter-API Fehler (HTTP {e.response.status_code})"
    except Exception as e:
        return f"Wetterabfrage fehlgeschlagen: {e}"


## @brief Überprüft, ob ungekühlte Übergabezeiten zwischen Stationen maximal 10 Minuten betragen.
## @details Berechnet für jedes Auschecken ('out') und darauffolgende Einchecken ('in')
## die Zeitdifferenz. Bei Überschreitung von 10 Minuten wird die Außentemperatur am
## Auslagerungsort ermittelt.
## @param bewegungen Chronologisch sortierte Liste von Bewegungs-Dictionaries.
## @param stationen Dictionary mit Stations-ID als Schlüssel und Stationsdaten als Wert.
## @param api_key API-Schlüssel für Visual Crossing.
## @return Liste mit Meldungs-Dictionaries (Kriterium, Fehlerstatus, Beschreibung).
def pruefe_ungekuehlte_uebergaenge(bewegungen, stationen, api_key=""):
    verstoesse = []
    letzter_ausgang = None

    for eintrag in bewegungen:
        if eintrag["richtung"] == "out":
            letzter_ausgang = eintrag

        elif eintrag["richtung"] == "in" and letzter_ausgang is not None:
            dauer_min = (eintrag["zeitstempel"] - letzter_ausgang["zeitstempel"]).total_seconds() / 60.0

            if dauer_min > 10.0:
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
# LOKALER TESTBLOCK (wird beim Import im Hauptprogramm automatisch ignoriert)
# ==============================================================================
if __name__ == "__main__":
    import DB_Zugriff_V1_0 as db

    test_ids = [
        "72359278599178561029675",  # Erwartet: keine Fehler
        "15668407856331648336231",  # Erwartet: Übergabe > 10 min
        "77631003455214677542311",  # Erwartet: Übergabe > 10 min (PLZ 0 -> Transportfahrzeug)
        "84552276793340958450995",  # Erwartet: Übergabe > 10 min
    ]

    api_key = os.getenv("VISUAL_CROSSING_API_KEY", "").strip()
    if not api_key:
        api_key = input("Visual-Crossing API-Key eingeben (Enter zum Überspringen): ").strip()

    company_id = db.finde_company_id("Food Solution Hildesheim")
    stationen = db.hole_stationen()

    for tid in test_ids:
        bewegungen = db.hole_bewegungen(tid, company_id=company_id)
        ergebnis = pruefe_ungekuehlte_uebergaenge(bewegungen, stationen, api_key=api_key)
        print(f"ID {tid}: {ergebnis if ergebnis else 'OK (alle Übergaben <= 10 min)'}")