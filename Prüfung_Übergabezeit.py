## @file pruefungen.py
## @brief Modul zur Überprüfung der Kühlketten-Kriterien (Stufe 1 & 2).

from wetter_service import hole_aussentemperatur

## @brief Überprüft, ob ungekühlte Übergabezeiten zwischen Stationen maximal 10 Minuten betragen.
## @details Berechnet für jedes Auschecken ('out') und darauffolgende Einchecken ('in')
## die Zeitdifferenz. Bei Überschreitung von 10 Minuten wird über den Wetter-Service
## die Außentemperatur am Auslagerungsort ermittelt.
## @param bewegungen Chronologisch sortierte Liste von Bewegungs-Dictionaries.
## @param stationen Dictionary mit Stations-ID als Schlüssel und Stationsdaten als Wert.
## @param api_key API-Schlüssel für Visual Crossing.
## @return Liste mit Meldungs-Dictionaries (Kriterium, Status, Details).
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
                    "beschreibung": f"Übergabe > 10 min ({dauer_min:.1f} min) bei {name} ({wetter_info})"
                })

            letzter_ausgang = None

    return verstoesse