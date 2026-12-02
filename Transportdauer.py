import pyodbc
from datetime import timedelta
import os


# ============================================================
# Projekt: IoT-Kühlkettenüberwachung – Gruppe 6
# Autor: Simon
# Aufgabe: Überprüfung der maximalen Transportdauer
# Grenzwert: 48 Stunden
# ============================================================

MAX_TRANSPORTDAUER = timedelta(hours=48)


def get_connection():
    """! @brief Stellt eine Verbindung zur SQL-Datenbank her.
    @return Datenbankverbindung
    """

    conn_str = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=tcp:sc-db-server1.database.windows.net,1433;"
        "DATABASE=supplychain;"
        "UID=rse;"
        f"PWD={os.environ['COOLCHAIN_DB_PASSWORD']};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
        "Connection Timeout=30;"
    )

    return pyodbc.connect(conn_str)


def get_transport_data(transport_id):
    """! @brief Ruft die Transportdaten aus der Datenbank ab.
    @param transport_id Eindeutige Transport-ID
    @return Chronologisch sortierte Transportdaten
    """

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT datetime, direction
            FROM dbo.v_coolchain
            WHERE transportID = ?
            AND company = ?
            ORDER BY datetime ASC
        """, transport_id, "Food Solution Hildesheim")

        return cursor.fetchall()

    finally:
        conn.close()


def format_duration(dauer):
    """! @brief Formatiert eine Zeitdauer.
    @param dauer Zeitdauer als timedelta
    @return Formatierte Zeitdauer als String
    """

    sekunden = int(dauer.total_seconds())

    stunden = sekunden // 3600
    minuten = (sekunden % 3600) // 60
    sekunden = sekunden % 60

    return f"{stunden} Std. {minuten} Min. {sekunden} Sek."


def check_transport_duration(rows):
    """! @brief Überprüft die maximale Transportdauer.
    @param rows Chronologisch sortierte Transportdaten
    @return Prüfergebnis und Beschreibung
    """

    # Vorhandene Transportdaten überprüfen
    if not rows:
        return None, "Keine Transportdaten gefunden."

    if len(rows) < 2:
        return None, "Nicht genügend Transportdaten vorhanden."

    # Ersten und letzten Zeitpunkt ermitteln
    startzeit = rows[0][0]
    endzeit = rows[-1][0]

    # Transportdauer berechnen
    dauer = endzeit - startzeit

    # Richtungswert bereinigen
    letzte_richtung = str(rows[-1][1]).strip().strip("'\"").strip().lower()

    # Transportinformationen ausgeben
    print("\n" + "=" * 60)
    print("              ERGEBNIS DER TRANSPORTPRÜFUNG")
    print("=" * 60)

    print(f"Transportbeginn : {startzeit:%d.%m.%Y %H:%M:%S}")
    print(f"Letzter Eintrag : {endzeit:%d.%m.%Y %H:%M:%S}")
    print(f"Transportdauer  : {format_duration(dauer)}")
    print("Maximale Dauer  : 48 Stunden")

    # Transportstatus anzeigen
    if letzte_richtung == "out":
        print("Transportstatus : Letzter Vorgang Auschecken")

    elif letzte_richtung == "in":
        print("Transportstatus : Noch nicht abgeschlossen")

    else:
        print("Transportstatus : Unbekannt")

    print("-" * 60)

    # Überschreitung der maximalen Transportdauer prüfen
    if dauer > MAX_TRANSPORTDAUER:

        ueberschreitung = dauer - MAX_TRANSPORTDAUER

        print(f"Überschreitung  : {format_duration(ueberschreitung)}")

        return False, "Maximale Transportdauer überschritten!"

    # Zeitreserve berechnen
    restzeit = MAX_TRANSPORTDAUER - dauer

    print(f"Zeitreserve     : {format_duration(restzeit)}")

    # Nicht abgeschlossenen Transport berücksichtigen
    if letzte_richtung == "in":
        return None, (
            "Transport noch nicht abgeschlossen. "
            "Bisher keine Überschreitung festgestellt."
        )

    # Dokumentierte Transportdauer bewerten
    elif letzte_richtung == "out":
        return True, "Dokumentierte Transportdauer wurde eingehalten."

    else:
        return None, (
            "Transportstatus unbekannt. "
            "Bisher keine Überschreitung festgestellt."
        )


def main():
    """! @brief Startet das Programm zur Transportdauerprüfung."""

    print("=" * 60)
    print("             IoT-KÜHLKETTENÜBERWACHUNG")
    print("                      GRUPPE 6")
    print("                 Transportdauerprüfung")
    print("=" * 60)

    while True:

        transport_id = input(
            "\nTransport-ID eingeben (0 = Beenden): "
        ).strip()

        # Programm beenden
        if transport_id == "0":
            print("\nProgramm beendet.")
            break

        # Benutzereingabe überprüfen
        if not transport_id.isdigit():
            print("[FEHLER] Bitte eine gültige Transport-ID eingeben.")
            continue

        try:
            print("\nTransportdaten werden abgerufen ...")

            rows = get_transport_data(transport_id)

            status, meldung = check_transport_duration(rows)

            if status is True:
                print(f"\n[OK] {meldung}")

            elif status is False:
                print(f"\n[FEHLER] {meldung}")

            else:
                print(f"\n[HINWEIS] {meldung}")

            print("=" * 60)

        except pyodbc.Error as e:
            print(f"\n[DATENBANKFEHLER] {e}")

        except KeyError:
            print("\n[FEHLER] Datenbankpasswort wurde nicht hinterlegt.")


if __name__ == "__main__":
    main()