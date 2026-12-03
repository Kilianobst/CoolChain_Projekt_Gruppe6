"""!
@file main.py
@brief Hauptprogramm zur Überprüfung der Kühlkette.
@details Verbindet die Stimmigkeitsprüfung, Übergabezeitprüfung
und Transportdauerprüfung zu einer gemeinsamen Anwendung.
"""

from collections import Counter
from contextlib import redirect_stdout
from datetime import datetime
import io
import os

import pyodbc
import DB_Zugriff_V1_0 as db

from Stimmigkeit import pruefe_stimmigkeit
from Prüfung_Übergabezeit_mit_Wetter import (
    pruefe_ungekuehlte_uebergaenge
)
from Transportdauer import (
    check_transport_duration,
    format_duration
)


# ============================================================
# Projekt: IoT-Kühlkettenüberwachung – Gruppe 6
# Aufgabe: Zusammenführung der drei Prüffunktionen
# ============================================================

HERSTELLER = "Food Solution Hildesheim"

TRANSPORT_IDS = [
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
    "76381745965049879836902"
]


def zeige_kopf():
    """! @brief Gibt die Programmüberschrift aus."""

    print("\n" + "=" * 70)
    print("               IoT-KÜHLKETTENÜBERWACHUNG")
    print("                        GRUPPE 6")
    print(f"              {HERSTELLER}")
    print("=" * 70)


def bereinige_bewegungen(bewegungen):
    """! @brief Bereinigt und sortiert die Bewegungsdaten.
    @param bewegungen Bewegungsdaten aus der Datenbank.
    @return Bereinigte und chronologisch sortierte Daten.
    """

    for eintrag in bewegungen:

        eintrag["richtung"] = (
            str(eintrag["richtung"])
            .strip()
            .strip("'\"")
            .strip()
            .lower()
        )

        if eintrag["richtung"] not in ("in", "out"):
            raise ValueError("Unbekannter Richtungswert.")

        if not isinstance(eintrag["zeitstempel"], datetime):
            raise ValueError("Ungültiger Zeitstempel.")

    return sorted(
        bewegungen,
        key=lambda eintrag: eintrag["zeitstempel"]
    )


def zeige_meldungen(kriterium, meldungen):
    """! @brief Gibt die Ergebnisse einer Prüffunktion aus.
    @param kriterium Name des Prüfkriteriums.
    @param meldungen Liste der Prüfergebnisse.
    @return Fehler- und Hinweisstatus.
    """

    fehler = False
    hinweis = False

    if not meldungen:
        print(f"[OK] {kriterium}")
        return fehler, hinweis

    for meldung in meldungen:

        if meldung["fehler"]:
            print(
                f"[FEHLER] {kriterium}: "
                f"{meldung['beschreibung']}"
            )
            fehler = True

        else:
            print(
                f"[HINWEIS] {kriterium}: "
                f"{meldung['beschreibung']}"
            )
            hinweis = True

    return fehler, hinweis


def pruefe_transport(transport_id, company_id, stationen):
    """! @brief Führt alle drei Kühlkettenprüfungen durch.
    @param transport_id Eindeutige Transport-ID.
    @param company_id ID des Herstellers.
    @param stationen Informationen über die Kühlstationen.
    @return Gesamtstatus des Transports.
    """

    print("\n" + "-" * 70)
    print(f"Transport-ID: {transport_id}")
    print("-" * 70)

    try:

        # Zentraler Datenbankzugriff von Kai
        bewegungen = db.hole_bewegungen(
            transport_id,
            company_id=company_id
        )

        if not bewegungen:
            print("[HINWEIS] Keine Transportdaten vorhanden.")
            print("GESAMTERGEBNIS: Nicht überprüfbar.")
            return "KEINE DATEN"

        bewegungen = bereinige_bewegungen(bewegungen)

        for eintrag in bewegungen:
            if eintrag["station_id"] not in stationen:
                raise ValueError("Stationsinformationen fehlen.")

        print(f"Anzahl der Buchungen: {len(bewegungen)}")
        print()

        fehler_vorhanden = False
        hinweis_vorhanden = False
        technischer_fehler = False

        # ====================================================
        # TSK-06 – Stimmigkeitsprüfung (Kai)
        # ====================================================

        try:

            stimmigkeit = pruefe_stimmigkeit(
                bewegungen,
                stationen
            )

            fehler, hinweis = zeige_meldungen(
                "Stimmigkeit",
                stimmigkeit
            )

            fehler_vorhanden |= fehler
            hinweis_vorhanden |= hinweis

        except Exception as e:
            print(f"[PRÜFFEHLER] Stimmigkeit: {e}")
            technischer_fehler = True

        # ====================================================
        # TSK-07 – Übergabezeitprüfung (Kilian)
        # ====================================================

        try:

            uebergaenge = pruefe_ungekuehlte_uebergaenge(
                bewegungen,
                stationen,
                api_key=""
            )

            fehler, hinweis = zeige_meldungen(
                "Übergabezeit (max. 10 Minuten)",
                uebergaenge
            )

            fehler_vorhanden |= fehler
            hinweis_vorhanden |= hinweis

        except Exception as e:
            print(f"[PRÜFFEHLER] Übergabezeit: {e}")
            technischer_fehler = True

        # ====================================================
        # TSK-08 – Transportdauerprüfung (Simon)
        # ====================================================

        try:

            # Kais Datenformat an Simons Funktion anpassen
            rows = [
                (
                    eintrag["zeitstempel"],
                    eintrag["richtung"]
                )
                for eintrag in bewegungen
            ]

            # Separate Konsolenausgabe der Funktion unterdrücken
            with redirect_stdout(io.StringIO()):
                status, meldung = check_transport_duration(rows)

            if len(rows) >= 2:

                dauer = rows[-1][0] - rows[0][0]

                print(
                    "Dokumentierte Transportdauer: "
                    f"{format_duration(dauer)}"
                )

            if status is True:
                print(f"[OK] Transportdauer: {meldung}")

            elif status is False:
                print(f"[FEHLER] Transportdauer: {meldung}")
                fehler_vorhanden = True

            else:
                print(f"[HINWEIS] Transportdauer: {meldung}")
                hinweis_vorhanden = True

        except Exception as e:
            print(f"[PRÜFFEHLER] Transportdauer: {e}")
            technischer_fehler = True

        # ====================================================
        # Gemeinsame Bewertung der drei Prüfkriterien
        # ====================================================

        print("-" * 70)

        if fehler_vorhanden:

            print("GESAMTERGEBNIS: Kühlkette nicht eingehalten.")

            if technischer_fehler:
                print("[HINWEIS] Weitere Prüfungen fehlgeschlagen.")

            return "FEHLER"

        elif technischer_fehler:

            print("GESAMTERGEBNIS: Prüfung unvollständig.")
            return "PRÜFFEHLER"

        elif hinweis_vorhanden:

            print("GESAMTERGEBNIS: Keine abschließende Bewertung.")
            return "HINWEIS"

        else:

            print("GESAMTERGEBNIS: Kühlkette eingehalten.")
            return "OK"

    except pyodbc.Error as e:

        print(f"[DATENBANKFEHLER] {e}")
        return "PRÜFFEHLER"

    except Exception as e:

        print(f"[PRÜFFEHLER] {e}")
        return "PRÜFFEHLER"


def pruefe_alle_transporte(company_id, stationen):
    """! @brief Überprüft alle 20 vorgegebenen Transport-IDs.
    @param company_id ID des Herstellers.
    @param stationen Informationen über die Kühlstationen.
    """

    ergebnisse = {}

    for nummer, transport_id in enumerate(
        TRANSPORT_IDS,
        start=1
    ):

        print(
            f"\nTransport {nummer:02d} "
            f"von {len(TRANSPORT_IDS)}"
        )

        ergebnisse[transport_id] = pruefe_transport(
            transport_id,
            company_id,
            stationen
        )

    # Ergebnisse zusammenzählen
    statistik = Counter(ergebnisse.values())

    print("\n" + "=" * 70)
    print("                     GESAMTAUSWERTUNG")
    print("=" * 70)

    for nummer, (transport_id, status) in enumerate(
        ergebnisse.items(),
        start=1
    ):

        print(f"{nummer:02d}. {transport_id} | {status}")

    print("-" * 70)

    print(f"Bearbeitete Transport-IDs : {len(ergebnisse)}")
    print(f"Fehlerfreie Transporte    : {statistik['OK']}")
    print(f"Fehlerhafte Transporte    : {statistik['FEHLER']}")
    print(f"Offene/unklare Transporte : {statistik['HINWEIS']}")
    print(f"Fehlende Transportdaten   : {statistik['KEINE DATEN']}")
    print(f"Technische Prüffehler     : {statistik['PRÜFFEHLER']}")

    print("=" * 70)


def main():
    """! @brief Startet das gemeinsame Hauptprogramm."""

    zeige_kopf()

    try:

        # Optional das lokal hinterlegte Passwort verwenden
        passwort = os.getenv("COOLCHAIN_DB_PASSWORD")

        if passwort:
            db.DB_PASSWORD = passwort

        print("Datenbankverbindung wird überprüft ...")

        company_id = db.finde_company_id(HERSTELLER)

        if company_id is None:
            print("[FEHLER] Hersteller wurde nicht gefunden.")
            return

        stationen = db.hole_stationen()

        if not stationen:
            print("[FEHLER] Keine Stationsdaten vorhanden.")
            return

        print("[OK] Datenbankzugriff erfolgreich.")

    except Exception as e:

        print(f"[DATENBANKFEHLER] {e}")
        return

    while True:

        zeige_kopf()

        print("[1] Alle 20 Transport-IDs überprüfen")
        print("[2] Einzelne Transport-ID überprüfen")
        print("[0] Programm beenden")

        auswahl = input("\nBitte Auswahl eingeben: ").strip()

        if auswahl == "1":

            pruefe_alle_transporte(
                company_id,
                stationen
            )

            input("\nEnter drücken, um fortzufahren ...")

        elif auswahl == "2":

            transport_id = input(
                "\nTransport-ID eingeben: "
            ).strip()

            if not (
                len(transport_id) == 23
                and transport_id.isascii()
                and transport_id.isdigit()
            ):
                print("[FEHLER] Ungültige Transport-ID.")
                continue

            pruefe_transport(
                transport_id,
                company_id,
                stationen
            )

            input("\nEnter drücken, um fortzufahren ...")

        elif auswahl == "0":

            print("\nProgramm beendet.")
            break

        else:

            print("[FEHLER] Bitte 1, 2 oder 0 eingeben.")


if __name__ == "__main__":
    main()