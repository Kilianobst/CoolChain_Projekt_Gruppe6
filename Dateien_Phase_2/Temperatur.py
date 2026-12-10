#########################################################################################
# Datei: Temperatur.py
# Beschreibung: Modul zur Überprüfung der Kühltemperaturen in allen durchlaufenen Stationen.
# Funktion:
# Liest für jeden Aufenthaltszeitraum (zwischen 'in' und 'out') die
# 15-Minuten-Sensordaten aus dbo.tempdata aus und prüft, ob alle Werte im
# zulässigen Bereich von +2,0 °C bis +4,0 °C liegen.
#########################################################################################

import DB_Zugriff_V1_0 as db

TEMP_MIN = 2.0
TEMP_MAX = 4.0


def pruefe_temperatur(bewegungen, stationen):
    """! @brief Prüft die Einhaltung der Temperaturgrenzen (+2 °C bis +4 °C) je Station.
    @param bewegungen Chronologisch sortierte Liste von Bewegungs-Dictionaries.
    @param stationen Dictionary mit Stations-ID als Schlüssel und Stationsinfos als Wert.
    @return Liste mit Meldungs-Dictionaries (leer, wenn alle Temperaturen im Soll liegen).
    """
    meldungen = []

    if not bewegungen:
        return meldungen

    verbrauchte_outs = set()

    for idx, eintrag in enumerate(bewegungen):
        if eintrag["richtung"] != "in":
            continue

        sid = eintrag["station_id"]
        startzeit = eintrag["zeitstempel"]
        endzeit = None

        # Passendes nächstes 'out' derselben Station suchen
        for folge_idx in range(idx + 1, len(bewegungen)):
            if folge_idx in verbrauchte_outs:
                continue
            folge_eintrag = bewegungen[folge_idx]
            if folge_eintrag["station_id"] == sid and folge_eintrag["richtung"] == "out":
                endzeit = folge_eintrag["zeitstempel"]
                verbrauchte_outs.add(folge_idx)
                break

        messwerte = db.hole_temperaturdaten(sid, startzeit, endzeit)
        station_name = stationen.get(sid, {}).get("name", f"Station {sid}")

        for wert in messwerte:
            temp = wert["temperatur"]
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


if __name__ == "__main__":
    # Lokaler Selbsttest gegen ausgewählte Transport-IDs
    test_ids = [
        "72359278599178561029675",
        "15668407856331648336231",
        "99346757838434834886542",
        "84356113249506843372979",
    ]

    cid = db.finde_company_id("Food Solution Hildesheim")
    stationen = db.hole_stationen()

    for tid in test_ids:
        bewegungen = db.hole_bewegungen(tid, company_id=cid)
        verstoesse = pruefe_temperatur(bewegungen, stationen)
        print(f"ID {tid}:")
        if not verstoesse:
            print(" -> [OK] Alle Temperaturen im Bereich 2,0 °C bis 4,0 °C\n")
        else:
            for v in verstoesse:
                print(f" -> [FEHLER] {v['beschreibung']}")
            print()