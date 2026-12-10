
"""!
@file Lieferdatenverschluesselung.py
@brief Überprüfung der Lieferdatenverschlüsselung.
@details Projektphase 2 - Abschnitt 5.2.
Dieses Programm überprüft die AES-CBC-Entschlüsselung
sowie die Verarbeitung verschlüsselter Firmen- und
Stationsdaten aus der SQL-Datenbank.
"""

import os
import pyodbc
import DB_Zugriff_V1_0 as db

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad


# Konstanten
HERSTELLER = "Food Solution Hildesheim"
TRENNLINIE = "=" * 65


def bereinige_text(wert):
    """!
    @brief Wandelt einen Datenbankwert in Text um.
    @param wert Zu verarbeitender Datenbankwert.
    @return Bereinigter Text.
    """

    if wert is None:
        return ""

    return str(wert).strip()


def pruefe_aes():
    """!
    @brief Überprüft die AES-CBC-Entschlüsselung
    anhand eines bekannten Testtextes.
    @return True bei erfolgreicher Entschlüsselung.
    """

    print("\n" + TRENNLINIE)
    print("1. AES-CBC-FUNKTIONSTEST")
    print(TRENNLINIE)

    testtext = HERSTELLER

    # AES-CBC-Verschlüsselung initialisieren
    cipher = AES.new(
        db.AES_KEY,
        AES.MODE_CBC,
        db.AES_IV
    )

    # Testtext verschlüsseln
    verschluesselt = cipher.encrypt(
        pad(testtext.encode("utf-8"), AES.block_size)
    )

    # Vorhandene Entschlüsselungsfunktion verwenden
    entschluesselt = db._entschluessele_feld(
        verschluesselt
    )

    print(f"Original:       {testtext}")
    print(f"Verschlüsselt:  {verschluesselt.hex()}")
    print(f"Entschlüsselt:  {entschluesselt}")

    if entschluesselt == testtext:
        print("\n[OK] AES-CBC-Entschlüsselung erfolgreich.")
        return True

    print("\n[FEHLER] Entschlüsselung fehlgeschlagen.")
    return False


def pruefe_firmendaten():
    """!
    @brief Überprüft die entschlüsselten Firmendaten
    aus der Tabelle company_crypt.
    @return True bei erfolgreicher Prüfung.
    """

    print("\n" + TRENNLINIE)
    print("2. ENTSCHLÜSSELTE FIRMENDATEN")
    print(TRENNLINIE)

    firmen = db.hole_firmen()

    if not firmen:
        print("[FEHLER] Keine Firmendaten gefunden.")
        return False

    print(f"Anzahl der Firmen: {len(firmen)}")

    hersteller_gefunden = False
    fehler = 0

    for company_id, daten in firmen.items():

        name = bereinige_text(daten.get("name"))
        strasse = bereinige_text(daten.get("strasse"))
        ort = bereinige_text(daten.get("ort"))
        plz = bereinige_text(daten.get("plz"))

        print("\n" + "-" * 45)
        print(f"Firmen-ID: {company_id}")
        print(f"Name:      {name}")
        print(f"Straße:    {strasse}")
        print(f"Ort:       {ort}")
        print(f"PLZ:       {plz}")

        if not name:
            print("[FEHLER] Firmenname fehlt.")
            fehler += 1

        if not strasse:
            print("[FEHLER] Straße fehlt.")
            fehler += 1

        if not ort:
            print("[FEHLER] Ort fehlt.")
            fehler += 1

        if not (plz.isdigit() and len(plz) in (4, 5)):
            print("[FEHLER] Ungültiges PLZ-Format.")
            fehler += 1

        if name.casefold() == HERSTELLER.casefold():
            hersteller_gefunden = True

    print("\n" + "-" * 45)

    if hersteller_gefunden:
        print(f"[OK] {HERSTELLER} gefunden.")
    else:
        print(f"[FEHLER] {HERSTELLER} nicht gefunden.")

    print(f"Gefundene Auffälligkeiten: {fehler}")

    if hersteller_gefunden and fehler == 0:
        print("[OK] Firmendaten erfolgreich geprüft.")
        return True

    return False


def pruefe_stationsdaten():
    """!
    @brief Überprüft die entschlüsselten Stationsdaten
    aus der Tabelle transportstation_crypt.
    @details Deutsche und belgische Postleitzahlen
    sowie Transportfahrzeuge werden berücksichtigt.
    @return True bei erfolgreicher Prüfung.
    """

    print("\n" + TRENNLINIE)
    print("3. ENTSCHLÜSSELTE STATIONSDATEN")
    print(TRENNLINIE)

    stationen = db.hole_stationen()

    if not stationen:
        print("[FEHLER] Keine Stationsdaten gefunden.")
        return False

    print(f"Anzahl der Stationen: {len(stationen)}")

    fehler = 0
    kuehlhaeuser = 0
    transportfahrzeuge = 0

    for station_id, daten in stationen.items():

        name = bereinige_text(daten.get("name"))
        kategorie = bereinige_text(
            daten.get("kategorie")
        ).upper()
        plz = bereinige_text(daten.get("plz"))

        print("\n" + "-" * 45)
        print(f"Stations-ID: {station_id}")
        print(f"Name:        {name}")
        print(f"Kategorie:   {kategorie}")
        print(f"PLZ:         {plz}")

        # Stationsname überprüfen
        if not name:
            print("[FEHLER] Stationsname fehlt.")
            fehler += 1

        # Stationskategorie überprüfen
        if not kategorie:
            print("[FEHLER] Stationskategorie fehlt.")
            fehler += 1

        # Kühlhäuser und Transportfahrzeuge zählen
        if kategorie == "GVZ":
            kuehlhaeuser += 1

        elif kategorie == "KT":
            transportfahrzeuge += 1

        # Postleitzahlen überprüfen
        # Deutschland: 5 Stellen
        # Belgien: 4 Stellen
        # Transportfahrzeuge: PLZ 0

        if plz == "0":

            if kategorie != "KT":
                print(
                    "[FEHLER] PLZ 0 bei einer "
                    "Station ohne Kategorie KT."
                )
                fehler += 1

        elif not (
            plz.isdigit() and len(plz) in (4, 5)
        ):
            print("[FEHLER] Ungültiges PLZ-Format.")
            fehler += 1

    print("\n" + TRENNLINIE)
    print("ZUSAMMENFASSUNG DER STATIONSDATEN")
    print(TRENNLINIE)

    print(f"Stationen insgesamt:     {len(stationen)}")
    print(f"Kühlhäuser (GVZ):        {kuehlhaeuser}")
    print(f"Transportfahrzeuge (KT): {transportfahrzeuge}")
    print(f"Auffälligkeiten:         {fehler}")

    if fehler == 0:
        print("[OK] Stationsdaten erfolgreich geprüft.")
        return True

    print("[FEHLER] Auffälligkeiten in den Stationsdaten.")
    return False


def main():
    """!
    @brief Hauptfunktion des Testprogramms.
    @details Führt alle Prüfungen unabhängig
    voneinander aus und erstellt ein Gesamtergebnis.
    """

    print(TRENNLINIE)
    print("       IOT-KÜHLKETTENÜBERWACHUNG - GRUPPE 6")
    print("       PROJEKTPHASE 2")
    print("       LIEFERDATENVERSCHLÜSSELUNG")
    print(TRENNLINIE)

    # Optionales Datenbankpasswort aus der Umgebung
    passwort = os.getenv("COOLCHAIN_DB_PASSWORD")

    if passwort:
        db.DB_PASSWORD = passwort

    # Alle durchzuführenden Prüfungen
    tests = [
        ("AES-CBC-Entschlüsselung", pruefe_aes),
        ("Firmendaten", pruefe_firmendaten),
        ("Stationsdaten", pruefe_stationsdaten)
    ]

    ergebnisse = {}

    # Prüfungen unabhängig voneinander ausführen
    for name, funktion in tests:

        try:
            ergebnisse[name] = funktion()

        except pyodbc.Error as fehler:
            print(f"\n[FEHLER] Datenbankfehler: {fehler}")
            ergebnisse[name] = False

        except Exception as fehler:
            print(f"\n[FEHLER] Prüffehler: {fehler}")
            ergebnisse[name] = False

    # Gesamtergebnis ausgeben
    print("\n" + TRENNLINIE)
    print("GESAMTERGEBNIS")
    print(TRENNLINIE)

    for name, status in ergebnisse.items():

        meldung = "OK" if status else "FEHLER"

        print(f"{name:<30} {meldung}")

    bestanden = sum(ergebnisse.values())
    anzahl_tests = len(tests)

    print("\n" + "-" * 65)
    print(f"Bestandene Prüfungen: {bestanden}/{anzahl_tests}")

    if all(ergebnisse.values()):

        print("\n[OK] Alle vorgesehenen Tests bestanden.")
        print("[OK] Lieferdaten erfolgreich entschlüsselt.")

    else:

        print("\n[FEHLER] Mindestens eine Prüfung")
        print("ist fehlgeschlagen.")

    print(TRENNLINIE)


# Programmstart
if __name__ == "__main__":
    main()
