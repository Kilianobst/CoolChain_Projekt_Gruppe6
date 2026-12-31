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
# Stand:   31.12.2026
#
# Beschreibung:
# SQL-Datenbankzugriff, AES-Entschlüsselung und Datenabruf.
# ============================================================

"""!
@file db_zugriff.py
@brief Zentrale Schnittstelle für den Zugriff auf die SQL-Lieferkettendatenbank.
@details Stellt Verbindungsfunktionen sowie Abfragen für Bewegungsdaten,
entschlüsselte Stammdaten (Firmen und Stationen) und Temperaturwerte bereit.
"""

import pyodbc
from Crypto.Cipher import AES
from Crypto.Util.Padding import unpad

# Verbindungsdaten zum SQL-Server
DB_SERVER = "tcp:sc-db-server1.database.windows.net,1433"
DB_NAME = "supplychain"
DB_USER = "rse"
DB_PASSWORD = "Pa$$w0rd"

# AES-Parameter für die verschlüsselten Stammdaten-Tabellen
AES_KEY = b"mysecretpassword"
AES_IV = b"passwort-salzen!"


def _ermittle_odbc_treiber():
    """! @brief Wählt automatisch einen installierten SQL-Server-ODBC-Treiber aus.
    @return Name des verfügbaren ODBC-Treibers als String.
    """
    installierte_treiber = pyodbc.drivers()
    for kandidat in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server"):
        if kandidat in installierte_treiber:
            return kandidat
    raise RuntimeError(f"Kein passender SQL-ODBC-Treiber gefunden. Vorhanden: {installierte_treiber}")


def baue_verbindung():
    """! @brief Öffnet eine neue Verbindung zur SQL-Datenbank.
    @return Aktives pyodbc-Connection-Objekt.
    """
    treiber = _ermittle_odbc_treiber()
    conn_str = (
        f"DRIVER={{{treiber}}};"
        f"SERVER={DB_SERVER};"
        f"DATABASE={DB_NAME};"
        f"UID={DB_USER};"
        f"PWD={DB_PASSWORD};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
        "Connection Timeout=30;"
    )
    return pyodbc.connect(conn_str)


def _entschluessele_feld(rohdaten):
    """! @brief Entschlüsselt einen binären AES-CBC-Datenbankwert in Klartext.
    @param rohdaten Verschlüsselte Bytes aus der Datenbank oder None.
    @return Bereinigter Klartext-String.
    """
    if not rohdaten:
        return ""
    cipher = AES.new(AES_KEY, AES.MODE_CBC, AES_IV)
    klartext = unpad(cipher.decrypt(rohdaten), AES.block_size).decode("utf-8")
    return klartext.strip().strip("'")


def hole_firmen():
    """! @brief Lädt und entschlüsselt alle Firmen aus dbo.company_crypt.
    @return Dictionary mit companyID als Schlüssel und Firmendaten als Wert.
    """
    firmen = {}
    abfrage = "SELECT companyID, company, strasse, ort, plz FROM dbo.company_crypt"

    with baue_verbindung() as conn:
        cursor = conn.cursor()
        cursor.execute(abfrage)
        for row in cursor.fetchall():
            firmen[row[0]] = {
                "name": _entschluessele_feld(row[1]),
                "strasse": _entschluessele_feld(row[2]),
                "ort": _entschluessele_feld(row[3]),
                "plz": _entschluessele_feld(row[4]),
            }
    return firmen


def finde_company_id(firmenname="Food Solution Hildesheim"):
    """! @brief Ermittelt die companyID zu einem gegebenen Firmennamen.
    @param firmenname Gesuchter Firmenname im Klartext.
    @return Passende companyID oder None, falls nicht gefunden.
    """
    for cid, daten in hole_firmen().items():
        if daten["name"].lower() == firmenname.strip().lower():
            return cid
    return None


def hole_stationen():
    """! @brief Lädt und entschlüsselt alle Kühlstationen aus dbo.transportstation_crypt.
    @return Dictionary mit transportstationID als Schlüssel und Stationsinfos als Wert.
    """
    stationen = {}
    abfrage = "SELECT transportstationID, transportstation, category, plz FROM dbo.transportstation_crypt"

    with baue_verbindung() as conn:
        cursor = conn.cursor()
        cursor.execute(abfrage)
        for row in cursor.fetchall():
            stationen[row[0]] = {
                "name": _entschluessele_feld(row[1]),
                "kategorie": _entschluessele_feld(row[2]).upper(),
                "plz": _entschluessele_feld(row[3]),
            }
    return stationen


def hole_bewegungen(transport_id, company_id=None):
    """! @brief Lädt alle Ein- und Auscheck-Ereignisse eines Transports chronologisch.
    @param transport_id Zu prüfende 23-stellige Transport-ID.
    @param company_id Optionale Einschränkung auf eine bestimmte Firma.
    @return Chronologisch sortierte Liste von Bewegungs-Dictionaries.
    """
    bewegungen = []

    with baue_verbindung() as conn:
        cursor = conn.cursor()
        if company_id is not None:
            abfrage = """
                SELECT companyID, transportstationID, direction, datetime
                FROM dbo.coolchain
                WHERE transportID = ? AND companyID = ?
                ORDER BY datetime ASC
            """
            cursor.execute(abfrage, str(transport_id).strip(), company_id)
        else:
            abfrage = """
                SELECT companyID, transportstationID, direction, datetime
                FROM dbo.coolchain
                WHERE transportID = ?
                ORDER BY datetime ASC
            """
            cursor.execute(abfrage, str(transport_id).strip())

        for row in cursor.fetchall():
            bewegungen.append({
                "company_id": row[0],
                "station_id": row[1],
                "richtung": str(row[2]).strip().strip("'").lower(),
                "zeitstempel": row[3],
            })
    return bewegungen


def hole_alle_transport_ids(company_id=None):
    """! @brief Liest alle eindeutigen Transport-IDs aus dbo.coolchain aus.
    @param company_id Optionale Einschränkung auf eine bestimmte Firma.
    @return Sortierte Liste aller Transport-IDs als Strings.
    """
    with baue_verbindung() as conn:
        cursor = conn.cursor()
        if company_id is not None:
            cursor.execute(
                "SELECT DISTINCT transportID FROM dbo.coolchain WHERE companyID = ? ORDER BY transportID",
                company_id,
            )
        else:
            cursor.execute("SELECT DISTINCT transportID FROM dbo.coolchain ORDER BY transportID")
        return [str(row[0]).strip() for row in cursor.fetchall()]


def hole_temperaturdaten(station_id, startzeit, endzeit=None):
    """! @brief Lädt Temperaturmesswerte einer Station für einen Aufenthaltszeitraum (Stufe 2).
    @param station_id ID der Kühlstation (GVZ oder KT).
    @param startzeit Zeitpunkt des Eincheckens (datetime).
    @param endzeit Zeitpunkt des Auscheckens (datetime) oder None bei offenem Ende.
    @return Liste von Dictionaries mit Zeitstempel und Temperatur in °C.
    """
    messwerte = []

    with baue_verbindung() as conn:
        cursor = conn.cursor()
        if endzeit is None:
            abfrage = """
                SELECT datetime, temperature
                FROM dbo.tempdata
                WHERE transportstationID = ? AND datetime >= ?
                ORDER BY datetime ASC
            """
            cursor.execute(abfrage, station_id, startzeit)
        else:
            abfrage = """
                SELECT datetime, temperature
                FROM dbo.tempdata
                WHERE transportstationID = ? AND datetime >= ? AND datetime < ?
                ORDER BY datetime ASC
            """
            cursor.execute(abfrage, station_id, startzeit, endzeit)

        for row in cursor.fetchall():
            if row[1] is None:
                continue
            messwerte.append({
                "zeitstempel": row[0],
                "temperatur": float(row[1]),
            })
    return messwerte


if __name__ == "__main__":
    # Kurzer Selbsttest der Datenbankfunktionen
    cid = finde_company_id("Food Solution Hildesheim")
    alle_stationen = hole_stationen()
    alle_ids = hole_alle_transport_ids(company_id=cid)
    print(f"Firma 'Food Solution Hildesheim' -> ID: {cid}")
    print(f"Geladene Stationen: {len(alle_stationen)}")
    print(f"Gefundene Transport-IDs: {len(alle_ids)}")
