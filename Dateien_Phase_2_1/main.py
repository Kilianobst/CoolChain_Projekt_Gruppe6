"""!
@file main.py
@brief Hauptprogramm zur Benutzeroberfläche der Kühlkettenüberwachung.
@details Steuert die Benutzereingaben, ruft die zentrale Verarbeitungslogik
auf und stellt die Prüfergebnisse übersichtlich auf der Konsole dar.
"""

from collections import Counter
import os
import verarbeitung

HERSTELLER = "Food Solution Hildesheim"

REFERENZ_TRANSPORT_IDS = [
    "72359278599178561029675",
    "15668407856331648336231",
    "73491878556297128760578",
    "99346757838434834886542",
    "46204863139457546291334",
    "77631003455214677542311",
    "34778534098134729847267",
    "64296734612883933474299",
    "84356113249506843372979",
    "23964376768701928340034",
    "55638471099438572108556",
    "84552276793340958450995",
    "96853785349211053482893",
    "68345254400506854834562",
    "67424886737245693583645",
    "85746762813849598680239",
    "56993454245564893300000",
    "95662334024905944384522",
    "13456783852887496020345",
    "76381745965049879836902",
]


def zeige_kopf():
    """! @brief Gibt die Programmüberschrift aus."""
    print("\n" + "=" * 70)
    print("               IoT-KÜHLKETTENÜBERWACHUNG")
    print("                        GRUPPE 6")
    print(f"              {HERSTELLER}")
    print("=" * 70)


def gib_einzelergebnis_aus(ergebnis):
    """! @brief Gibt das Prüfergebnis eines einzelnen Transports formatiert aus.
    @param ergebnis Ergebnis-Dictionary aus verarbeitung.verarbeite_transport().
    """
    print("\n" + "-" * 70)
    print(f"Transport-ID: {ergebnis['transport_id']}")
    print("-" * 70)

    if ergebnis["anzahl_buchungen"] > 0:
        print(f"Anzahl der Buchungen        : {ergebnis['anzahl_buchungen']}")
    if ergebnis["dauer_text"]:
        print(f"Dokumentierte Transportdauer: {ergebnis['dauer_text']}")
    print()

    for block in ergebnis["pruefungen"]:
        kriterium = block["kriterium"]

        if block["technischer_fehler"]:
            print(f"[PRÜFFEHLER] {kriterium}: {block['technischer_fehler']}")
            continue

        if not block["meldungen"]:
            print(f"[OK] {kriterium}")
            continue

        for meldung in block["meldungen"]:
            praefix = "[FEHLER]" if meldung["fehler"] else "[HINWEIS]"
            print(f"{praefix} {kriterium}: {meldung['beschreibung']}")

    print("-" * 70)
    status_texte = {
        "OK": "Kühlkette eingehalten.",
        "FEHLER": "Kühlkette nicht eingehalten.",
        "HINWEIS": "Keine abschließende Bewertung (Transport läuft noch).",
        "KEINE DATEN": "Nicht überprüfbar (keine Daten vorhanden).",
        "PRÜFFEHLER": "Prüfung technisch unvollständig.",
    }
    print(f"GESAMTERGEBNIS: {status_texte.get(ergebnis['gesamtstatus'], ergebnis['gesamtstatus'])}")


def gib_gesamtauswertung_aus(ergebnisse, statistik):
    """! @brief Gibt eine tabellarische Übersicht und Statistik über mehrere Transporte aus.
    @param ergebnisse Liste von Ergebnis-Dictionaries.
    @param statistik Counter-Objekt mit den gezählten Gesamtstatus.
    """
    print("\n" + "=" * 70)
    print("                     GESAMTAUSWERTUNG")
    print("=" * 70)

    for nummer, eintrag in enumerate(ergebnisse, start=1):
        print(f"{nummer:02d}. {eintrag['transport_id']} | {eintrag['gesamtstatus']}")

    print("-" * 70)
    print(f"Bearbeitete Transport-IDs : {len(ergebnisse)}")
    print(f"Fehlerfreie Transporte    : {statistik['OK']}")
    print(f"Fehlerhafte Transporte    : {statistik['FEHLER']}")
    print(f"Offene/unklare Transporte : {statistik['HINWEIS']}")
    print(f"Fehlende Transportdaten   : {statistik['KEINE DATEN']}")
    print(f"Technische Prüffehler     : {statistik['PRÜFFEHLER']}")
    print("=" * 70)


def main():
    """! @brief Startet die Konsolenanwendung."""
    zeige_kopf()

    api_key = os.getenv("VISUAL_CROSSING_API_KEY", "").strip()

    try:
        print("Stammdaten werden geladen ...")
        company_id, stationen = verarbeitung.initialisiere_stammdaten(HERSTELLER)
        print("[OK] Initialisierung erfolgreich.")
    except Exception as exc:
        print(f"[FEHLER] Start fehlgeschlagen: {exc}")
        return

    while True:
        zeige_kopf()
        print("[1] Alle 20 Referenz-Transport-IDs überprüfen")
        print("[2] Einzelne Transport-ID überprüfen")
        print("[3] Alle Transport-IDs aus der Datenbank überprüfen")
        print("[4] Visual-Crossing API-Key setzen / ändern")
        print("[0] Programm beenden")

        auswahl = input("\nBitte Auswahl eingeben: ").strip()

        if auswahl == "1":
            ergebnisse = []
            for nummer, tid in enumerate(REFERENZ_TRANSPORT_IDS, start=1):
                print(f"\nTransport {nummer:02d} von {len(REFERENZ_TRANSPORT_IDS)}")
                res = verarbeitung.verarbeite_transport(tid, company_id, stationen, api_key=api_key)
                gib_einzelergebnis_aus(res)
                ergebnisse.append(res)

            statistik = Counter(res["gesamtstatus"] for res in ergebnisse)
            gib_gesamtauswertung_aus(ergebnisse, statistik)
            input("\nEnter drücken, um fortzufahren ...")

        elif auswahl == "2":
            transport_id = input("\nTransport-ID eingeben: ").strip()
            if not (len(transport_id) == 23 and transport_id.isascii() and transport_id.isdigit()):
                print("[FEHLER] Ungültige Transport-ID (23 Ziffern erwartet).")
                continue

            res = verarbeitung.verarbeite_transport(transport_id, company_id, stationen, api_key=api_key)
            gib_einzelergebnis_aus(res)
            input("\nEnter drücken, um fortzufahren ...")

        elif auswahl == "3":
            alle_ids = verarbeitung.hole_datenbank_transport_ids(company_id)
            ergebnisse, statistik = verarbeitung.verarbeite_transportliste(
                alle_ids, company_id, stationen, api_key=api_key
            )
            gib_gesamtauswertung_aus(ergebnisse, statistik)
            input("\nEnter drücken, um fortzufahren ...")

        elif auswahl == "4":
            api_key = input("\nVisual-Crossing API-Key eingeben: ").strip()
            print("[OK] API-Key für diese Sitzung gespeichert.")

        elif auswahl == "0":
            print("\nProgramm beendet.")
            break

        else:
            print("[FEHLER] Bitte eine gültige Ziffer (0–4) eingeben.")


if __name__ == "__main__":
    main()