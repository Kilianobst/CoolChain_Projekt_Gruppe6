"""!
@file stimmigkeit.py
@brief Modul zur Überprüfung der fachlichen Stimmigkeit einer Kühlkette.
@details Prüft Vollständigkeit von Ein- und Auscheck-Buchungen, doppelte
Buchungen, Mehrfachaufenthalte im selben Kühllager sowie zeitliche Überschneidungen
zwischen Kühltransporter (KT) und Güterverteilzentrum (GVZ).
"""


def _fuege_meldung_hinzu(meldungen, text, ist_fehler=True):
    """! @brief Fügt eine Meldung hinzu, sofern der identische Text noch nicht existiert.
    @param meldungen Zielliste für die Meldungs-Dictionaries.
    @param text Beschreibung der Auffälligkeit.
    @param ist_fehler True bei Regelverstoß, False bei reinem Statushinweis.
    """
    if not any(m["beschreibung"] == text for m in meldungen):
        meldungen.append({
            "kriterium": "Stimmigkeit",
            "fehler": ist_fehler,
            "beschreibung": text,
        })


def pruefe_stimmigkeit(bewegungen, stationen):
    """! @brief Prüft die Bewegungsdaten eines Transports auf logische und zeitliche Konsistenz.
    @param bewegungen Chronologisch sortierte Liste von Bewegungs-Dictionaries.
    @param stationen Dictionary mit Stations-ID als Schlüssel und Stationsinfos als Wert.
    @return Liste mit Meldungs-Dictionaries (leer, wenn alles stimmig ist).
    """
    meldungen = []

    # 1. Sonderfall: Transport-ID existiert nicht in der Datenbank
    if not bewegungen:
        _fuege_meldung_hinzu(meldungen, "Es gibt gar keinen Eintrag", ist_fehler=True)
        return meldungen

    offene_checkins = {}          # station_id -> datetime des aktuellen 'in'
    abgeschlossene_stationen = set()  # station_ids mit bereits beendetem 'in' -> 'out'
    letzte_buchung = {}           # station_id -> (richtung, datetime)

    for eintrag in bewegungen:
        sid = eintrag["station_id"]
        richtung = eintrag["richtung"]
        zeit = eintrag["zeitstempel"]
        kategorie = stationen.get(sid, {}).get("kategorie", "")

        if richtung == "in":
            # Prüfung: Wird in ein Kühllager (GVZ) eingecheckt, während noch ein LKW (KT) aktiv ist?
            if kategorie == "GVZ":
                lkw_noch_aktiv = any(
                    stationen.get(offene_sid, {}).get("kategorie") == "KT"
                    for offene_sid in offene_checkins
                )
                if lkw_noch_aktiv:
                    _fuege_meldung_hinzu(
                        meldungen,
                        "Einchecken Kühllager liegt zeitlich vor Auschecken LKW",
                        ist_fehler=True,
                    )

            # Prüfung: Wurde die Ware in diesem Kühllager schon einmal aus- und wieder eingecheckt?
            if kategorie == "GVZ" and sid in abgeschlossene_stationen:
                _fuege_meldung_hinzu(
                    meldungen,
                    "Aus und wieder Einchecken im gleichen Kühllager",
                    ist_fehler=True,
                )

            offene_checkins[sid] = zeit
            letzte_buchung[sid] = ("in", zeit)

        elif richtung == "out":
            # Prüfung: Doppeltes Auschecken hintereinander an derselben Station
            if sid in letzte_buchung and letzte_buchung[sid][0] == "out":
                vorherige_zeit = letzte_buchung[sid][1]
                abstand_min = int(round((zeit - vorherige_zeit).total_seconds() / 60))
                _fuege_meldung_hinzu(
                    meldungen,
                    f"Doppelter Auscheck-Zeitpunkt (Abstand {abstand_min} min)",
                    ist_fehler=True,
                )

            # Regulären Aufenthalt abschließen
            if sid in offene_checkins:
                del offene_checkins[sid]
                abgeschlossene_stationen.add(sid)

            letzte_buchung[sid] = ("out", zeit)

    # Prüfung auf offene Check-ins ohne Auscheck-Buchung
    letzter_eintrag = bewegungen[-1]
    for sid in offene_checkins:
        ist_allerletzter_vorgang = (
            letzter_eintrag["station_id"] == sid and letzter_eintrag["richtung"] == "in"
        )
        if ist_allerletzter_vorgang:
            _fuege_meldung_hinzu(
                meldungen,
                "Auscheck-Zeitpunkt fehlt am Ende (kein Fehler, da nicht abgeschlossen)",
                ist_fehler=False,
            )
        else:
            _fuege_meldung_hinzu(
                meldungen,
                "Auscheck-Zeitpunkt fehlt in der Mitte",
                ist_fehler=True,
            )

    return meldungen


if __name__ == "__main__":
    # Lokaler Testlauf gegen die relevanten Test-IDs aus der Aufgabenstellung
    from db_zugriff import finde_company_id, hole_stationen, hole_bewegungen

    test_faelle = [
        ("72359278599178561029675", "korrekt"),
        ("64296734612883933474299", "Auscheck-Zeitpunkt fehlt am Ende"),
        ("23964376768701928340034", "Auscheck-Zeitpunkt fehlt in der Mitte"),
        ("55638471099438572108556", "Einchecken Kühllager vor Auschecken LKW"),
        ("68345254400506854834562", "Aus und wieder Einchecken im gleichen Kühllager"),
        ("67424886737245693583645", "Doppelter Auscheck-Zeitpunkt (12 min)"),
        ("56993454245564893300000", "Es gibt gar keinen Eintrag"),
    ]

    company_id = finde_company_id("Food Solution Hildesheim")
    stationen = hole_stationen()

    for tid, erwartung in test_faelle:
        bewegungen = hole_bewegungen(tid, company_id=company_id)
        ergebnis = pruefe_stimmigkeit(bewegungen, stationen)
        ausgabe = [e["beschreibung"] for e in ergebnis] if ergebnis else ["korrekt"]
        print(f"ID {tid} (Soll: {erwartung})")
        print(f" -> Ist : {', '.join(ausgabe)}\n")