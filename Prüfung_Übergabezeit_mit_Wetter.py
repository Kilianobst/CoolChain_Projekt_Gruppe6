## @file Prüfung_Übergabezeit.py
## @brief Prüfung auf ungekühlte Zeiträume (> 10 min) inkl. Außentemperatur-Abfrage.

from datetime import timedelta
import requests

_wetter_cache = {}

## @brief Ermittelt die historische Außentemperatur über die Visual-Crossing-API.
## @param plz Postleitzahl des Auslagerungsortes.
## @param zeitstempel Auslagerungszeitpunkt (datetime).
## @param api_key API-Schlüssel für Visual Crossing.
## @return Infotext mit Außentemperatur oder Hinweismeldung.
def hole_aussentemperatur(plz, zeitstempel, api_key=""):
    if not api_key or not api_key.strip():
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

    timestamp_str = stunde_gerundet.strftime('%Y-%m-%dT%H:%M:%S')
    url = f"https://weather.visualcrossing.com/VisualCrossingWebServices/rest/services/timeline/{plz_sauber},DE/{timestamp_str}"

    try:
        antwort = requests.get(
            url,
            params={'unitGroup': 'metric', 'key': api_key.strip(), 'include': 'hours'},
            timeout=10
        )
        antwort.raise_for_status()
        daten = antwort.json()

        temp = daten["days"][0]["hours"][0].get("temp")
        if temp is None:
            temp = daten["days"][0].get("temp")

        ergebnis = f"Außentemperatur: {temp} °C" if temp is not None else "Temperaturwert nicht verfügbar"
        _wetter_cache[cache_key] = ergebnis
        return ergebnis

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
                    "beschreibung": f"Übergabe > 10 min ({dauer_min:.1f} min) bei {name} ({wetter_info})"
                })

            letzter_ausgang = None

    return verstoesse


# ==============================================================================
# LOKALER TESTBLOCK (wird beim Import im Hauptprogramm automatisch ignoriert)
# ==============================================================================
if __name__ == "__main__":
    import pyodbc
    from Crypto.Cipher import AES
    from Crypto.Util.Padding import unpad

    conn_str = (
        'DRIVER={ODBC Driver 18 for SQL Server};'
        'SERVER=tcp:sc-db-server1.database.windows.net,1433;'
        'DATABASE=supplychain;'
        'UID=rse;'
        'PWD=Pa$$w0rd;'
        'Encrypt=yes;'
        'TrustServerCertificate=yes;'
        'Connection Timeout=30;'
    )

    def entschluessele(daten):
        if not daten:
            return ""
        cipher = AES.new(b'mysecretpassword', AES.MODE_CBC, b'passwort-salzen!')
        return unpad(cipher.decrypt(daten), AES.block_size).decode("utf-8").strip("'")

    # Test-IDs aus dem Skript (inkl. erwarteter Verstöße und Gegenprobe)
    test_ids = [
        "72359278599178561029675",  # Erwartet: keine Fehler
        "15668407856331648336231",  # Erwartet: Übergabe > 10 min
        "77631003455214677542311",  # Erwartet: Übergabe > 10 min
        "84552276793340958450995",  # Erwartet: Übergabe > 10 min
    ]

    with pyodbc.connect(conn_str) as conn:
        cursor = conn.cursor()

        # 1. Stationen laden & entschlüsseln
        stationen = {}
        cursor.execute("SELECT transportstationID, transportstation, category, plz FROM dbo.transportstation_crypt")
        for row in cursor.fetchall():
            stationen[row[0]] = {
                "name": entschluessele(row[1]),
                "kategorie": entschluessele(row[2]).upper(),
                "plz": entschluessele(row[3])
            }

        # 2. Test-IDs prüfen
        for tid in test_ids:
            cursor.execute(
                "SELECT transportstationID, direction, datetime FROM dbo.coolchain WHERE transportID = ? ORDER BY datetime",
                tid
            )
            bewegungen = [
                {
                    "station_id": r[0],
                    "richtung": str(r[1]).strip().strip("'").lower(),
                    "zeitstempel": r[2]
                }
                for r in cursor.fetchall()
            ]

            ergebnis = pruefe_ungekuehlte_uebergaenge(bewegungen, stationen, api_key="")
            print(f"ID {tid}: {ergebnis if ergebnis else 'OK (alle Übergaben <= 10 min)'}")