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
# Stand:   30.12.2026
#
# Beschreibung:
# Hauptprogramm zur Überprüfung und Visualisierung
# der Kühlkette von Transportlieferungen.
# ============================================================

"""!
@file main.py
@brief Grafische Benutzeroberfläche (CustomTkinter) für die IoT-Kühlkettenüberwachung.
@details Stellt eine zweigeteilte Oberfläche mit interaktiver Übersichtstabelle,
Filterfunktion, ID-Auswahldialog und detaillierten Prüfkarten bereit.
Greift ausschließlich auf die Schnittstellen von verarbeitung.py zu.
"""

import os
import threading
import tkinter as tk
from tkinter import messagebox, ttk
import customtkinter as ctk
from datetime import timedelta
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.dates as mdates
from matplotlib.figure import Figure
import verarbeitung

HERSTELLER = "Food Solution Hildesheim"

# Ein einziger einheitlicher Akzentfarbton (helles Smaragd-Teal)
AKZENT_FARBE = "#0f766e"
AKZENT_HOVER = "#115e59"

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

STATUS_KONFIG = {
    "OK": {
        "kurz": "OK",
        "titel": "Kühlkette eingehalten",
        "farbe": "#2ecc71",
        "badge_bg": "#1b4332",
    },
    "FEHLER": {
        "kurz": "FEHLER",
        "titel": "Kühlkette nicht eingehalten",
        "farbe": "#ff6b6b",
        "badge_bg": "#591c21",
    },
    "HINWEIS": {
        "kurz": "HINWEIS",
        "titel": "Hinweis / nicht vollständig prüfbar",
        "farbe": "#f39c12",
        "badge_bg": "#5c3d0c",
    },
    "KEINE DATEN": {
        "kurz": "KEINE DATEN",
        "titel": "Keine Einträge in der Datenbank",
        "farbe": "#95a5a6",
        "badge_bg": "#343a40",
    },
    "PRÜFFEHLER": {
        "kurz": "PRÜFFEHLER",
        "titel": "Technischer Prüffehler",
        "farbe": "#e056fd",
        "badge_bg": "#4a1959",
    },
}


class IdAuswahlDialog(ctk.CTkToplevel):
    """! @brief Modaler Dialog zur komfortablen Auswahl einer Transport-ID aus einer Übersicht."""

    def __init__(self, master, referenz_ids, db_ids, on_auswahl):
        """! @brief Erstellt das Auswahlfenster mit Suchfeld, Quellen-Umschalter und Tabelle."""
        super().__init__(master)
        self.title("Transport-ID auswählen")
        self.geometry("520x540")
        self.minsize(420, 400)
        self.transient(master)
        self.grab_set()

        self.on_auswahl = on_auswahl
        self.referenz_ids = list(referenz_ids)
        self.db_ids = list(db_ids)
        self.quelle = "Referenz"

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            self,
            text="Transport-ID aus Übersicht wählen",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 8))

        filter_zeile = ctk.CTkFrame(self, fg_color="transparent")
        filter_zeile.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 8))
        filter_zeile.grid_columnconfigure(0, weight=1)

        self.such_entry = ctk.CTkEntry(
            filter_zeile,
            placeholder_text="ID filtern (Ziffern eingeben)...",
            height=32,
        )
        self.such_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.such_entry.bind("<KeyRelease>", lambda _e: self._befuelle_liste())

        self.quelle_switch = ctk.CTkSegmentedButton(
            filter_zeile,
            values=["Referenz", "Alle DB"],
            selected_color=AKZENT_FARBE,
            selected_hover_color=AKZENT_HOVER,
            command=self._wechsle_quelle,
        )
        self.quelle_switch.set("Referenz")
        self.quelle_switch.grid(row=0, column=1)

        list_container = ctk.CTkFrame(self, corner_radius=8)
        list_container.grid(row=2, column=0, sticky="nsew", padx=16, pady=(0, 10))
        list_container.grid_columnconfigure(0, weight=1)
        list_container.grid_rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            list_container,
            columns=("nr", "tid"),
            show="headings",
            selectmode="browse",
        )
        self.tree.heading("nr", text="Nr.")
        self.tree.heading("tid", text="Transport-ID")
        self.tree.column("nr", width=52, anchor="center", stretch=False)
        self.tree.column("tid", width=340, anchor="w", stretch=True)

        scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(4, 0), pady=4)
        scrollbar.grid(row=0, column=1, sticky="ns", pady=4, padx=(0, 4))
        self.tree.bind("<Double-1>", lambda _e: self._uebernehmen(sofort_pruefen=True))

        button_zeile = ctk.CTkFrame(self, fg_color="transparent")
        button_zeile.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 14))
        button_zeile.grid_columnconfigure(0, weight=1)

        self.info_label = ctk.CTkLabel(
            button_zeile,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray70"),
        )
        self.info_label.grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            button_zeile,
            text="Abbrechen",
            width=100,
            height=32,
            fg_color=("gray70", "gray30"),
            hover_color=("gray60", "gray40"),
            text_color=("gray10", "gray95"),
            command=self.destroy,
        ).grid(row=0, column=1, padx=(0, 8))

        ctk.CTkButton(
            button_zeile,
            text="Übernehmen",
            width=110,
            height=32,
            fg_color=AKZENT_FARBE,
            hover_color=AKZENT_HOVER,
            command=lambda: self._uebernehmen(sofort_pruefen=False),
        ).grid(row=0, column=2, padx=(0, 8))

        ctk.CTkButton(
            button_zeile,
            text="Auswählen & Prüfen",
            width=145,
            height=32,
            fg_color=AKZENT_FARBE,
            hover_color=AKZENT_HOVER,
            command=lambda: self._uebernehmen(sofort_pruefen=True),
        ).grid(row=0, column=3)

        self._befuelle_liste()

    def _wechsle_quelle(self, wert):
        """! @brief Wechselt zwischen den 20 Referenz-IDs und allen geladenen DB-IDs."""
        self.quelle = wert
        self._befuelle_liste()

    def _befuelle_liste(self):
        """! @brief Filtert und aktualisiert die angezeigten Transport-IDs in der Liste."""
        for item in self.tree.get_children():
            self.tree.delete(item)

        basis = self.referenz_ids if self.quelle == "Referenz" else self.db_ids
        suchtext = self.such_entry.get().strip()
        gefiltert = [tid for tid in basis if suchtext in tid]

        for idx, tid in enumerate(gefiltert, start=1):
            self.tree.insert("", tk.END, iid=tid, values=(f"{idx:02d}", tid))

        if self.quelle == "Alle DB" and not self.db_ids:
            self.info_label.configure(text="Noch keine DB-IDs geladen.")
        else:
            self.info_label.configure(text=f"{len(gefiltert)} ID(s) angezeigt")

    def _uebernehmen(self, sofort_pruefen=False):
        """! @brief Übernimmt die markierte ID und startet optional direkt die Prüfung."""
        auswahl = self.tree.selection()
        if not auswahl:
            messagebox.showinfo("Hinweis", "Bitte zuerst eine Transport-ID in der Liste markieren.", parent=self)
            return
        tid = auswahl[0]
        self.destroy()
        self.on_auswahl(tid, sofort_pruefen)


class CoolChainApp(ctk.CTk):
    """! @brief Hauptfenster der grafischen Kühlkettenüberwachung."""

    def __init__(self):
        """! @brief Initialisiert Fenster, Layout, Tabellen-Styling und Datenbankverbindung."""
        super().__init__()

        self.title("IoT-Kühlkettenüberwachung – Gruppe 6")
        self.geometry("1260x790")
        self.minsize(1060, 680)

        self.company_id = None
        self.stationen = {}
        self.db_transport_ids = []
        self.pruefung_laeuft = False

        # Speichert alle Prüfergebnisse in der Reihenfolge der Ausführung
        self.ergebnis_liste = []
        self.ergebnis_map = {}

        self.aktuelle_detail_id = None
        self._baue_oberflaeche()
        self._konfiguriere_tabellen_style()
        self._verbinde_datenbank_async()

    # ==========================================================================
    # UI-Aufbau
    # ==========================================================================

    def _baue_oberflaeche(self):
        """! @brief Erstellt alle Bereiche der Benutzeroberfläche."""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # 1. Kopfbereich
        header = ctk.CTkFrame(self, corner_radius=10)
        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 8))
        header.grid_columnconfigure(0, weight=1)

        titel_box = ctk.CTkFrame(header, fg_color="transparent")
        titel_box.grid(row=0, column=0, sticky="w", padx=16, pady=12)

        ctk.CTkLabel(
            titel_box,
            text="IoT-Kühlkettenüberwachung",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(anchor="w")

        ctk.CTkLabel(
            titel_box,
            text=f"Qualitätssicherung • {HERSTELLER} • Gruppe 6",
            font=ctk.CTkFont(size=13),
            text_color=("gray40", "gray70"),
        ).pack(anchor="w", pady=(2, 0))

        rechts_header = ctk.CTkFrame(header, fg_color="transparent")
        rechts_header.grid(row=0, column=1, sticky="e", padx=16, pady=12)

        self.db_badge = ctk.CTkLabel(
            rechts_header,
            text="● Verbinde mit Datenbank...",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#f39c12",
        )
        self.db_badge.pack(side="left", padx=(0, 12))

        self.reconnect_btn = ctk.CTkButton(
            rechts_header,
            text="Neu verbinden",
            width=115,
            height=28,
            fg_color=AKZENT_FARBE,
            hover_color=AKZENT_HOVER,
            command=self._verbinde_datenbank_async,
        )

        self.theme_switch = ctk.CTkSegmentedButton(
            rechts_header,
            values=["Dark", "Light"],
            width=110,
            selected_color=AKZENT_FARBE,
            selected_hover_color=AKZENT_HOVER,
            command=self._wechsle_design,
        )
        self.theme_switch.set("Dark")
        self.theme_switch.pack(side="left")

        # 2. Steuerungsleiste (Eingabe, Auswahl, Sammelprüfung, API-Key)
        steuerung = ctk.CTkFrame(self, corner_radius=10)
        steuerung.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 10))
        steuerung.grid_columnconfigure(1, weight=1)

        # Zeile A: Einzel-ID & Sammelaktionen
        ctk.CTkLabel(
            steuerung,
            text="Transport-ID:",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=(16, 8), pady=(12, 6))

        eingabe_zeile = ctk.CTkFrame(steuerung, fg_color="transparent")
        eingabe_zeile.grid(row=0, column=1, sticky="ew", padx=(0, 16), pady=(12, 6))
        eingabe_zeile.grid_columnconfigure(0, weight=1)

        self.id_entry = ctk.CTkEntry(
            eingabe_zeile,
            placeholder_text="23-stellige Transport-ID eingeben oder über „ID wählen…“ aussuchen...",
            height=34,
        )
        self.id_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.id_entry.bind("<Return>", lambda _e: self.on_einzeln_pruefen())

        self.btn_id_auswahl = ctk.CTkButton(
            eingabe_zeile,
            text="ID wählen…",
            width=105,
            height=34,
            fg_color=AKZENT_FARBE,
            hover_color=AKZENT_HOVER,
            command=self.on_id_auswahl_oeffnen,
        )
        self.btn_id_auswahl.grid(row=0, column=1, padx=(0, 8))

        self.btn_einzeln = ctk.CTkButton(
            eingabe_zeile,
            text="Einzeln prüfen",
            width=125,
            height=34,
            fg_color=AKZENT_FARBE,
            hover_color=AKZENT_HOVER,
            command=self.on_einzeln_pruefen,
        )
        self.btn_einzeln.grid(row=0, column=2, padx=(0, 8))

        self.btn_referenz = ctk.CTkButton(
            eingabe_zeile,
            text="20 Referenz-IDs prüfen",
            width=165,
            height=34,
            fg_color=AKZENT_FARBE,
            hover_color=AKZENT_HOVER,
            command=self.on_referenz_pruefen,
        )
        self.btn_referenz.grid(row=0, column=3, padx=(0, 8))

        self.btn_alle_db = ctk.CTkButton(
            eingabe_zeile,
            text="Alle DB-IDs prüfen",
            width=145,
            height=34,
            fg_color=AKZENT_FARBE,
            hover_color=AKZENT_HOVER,
            command=self.on_alle_db_pruefen,
        )
        self.btn_alle_db.grid(row=0, column=4, padx=(0, 8))

        self.btn_clear = ctk.CTkButton(
            eingabe_zeile,
            text="Zurücksetzen",
            width=105,
            height=34,
            fg_color=("gray70", "gray30"),
            hover_color=("gray60", "gray40"),
            text_color=("gray10", "gray95"),
            command=self.on_zuruecksetzen,
        )
        self.btn_clear.grid(row=0, column=5)

        # Zeile B: Visual-Crossing API-Key
        ctk.CTkLabel(
            steuerung,
            text="Wetter API-Key:",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=1, column=0, sticky="w", padx=(16, 8), pady=(4, 12))

        api_zeile = ctk.CTkFrame(steuerung, fg_color="transparent")
        api_zeile.grid(row=1, column=1, sticky="ew", padx=(0, 16), pady=(4, 12))
        api_zeile.grid_columnconfigure(0, weight=1)

        self.api_entry = ctk.CTkEntry(
            api_zeile,
            placeholder_text="Optional: Visual-Crossing API-Key für Außentemperatur bei Übergabe > 10 Min.",
            show="*",
            height=32,
        )
        self.api_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        env_key = os.getenv("VISUAL_CROSSING_API_KEY", "").strip()
        if env_key:
            self.api_entry.insert(0, env_key)

        self.api_sichtbar = False
        self.btn_api_toggle = ctk.CTkButton(
            api_zeile,
            text="Anzeigen",
            width=95,
            height=32,
            fg_color=("gray70", "gray30"),
            hover_color=("gray60", "gray40"),
            text_color=("gray10", "gray95"),
            command=self._toggle_api_sichtbarkeit,
        )
        self.btn_api_toggle.grid(row=0, column=1)

        # 3. Hauptbereich (Links: Tabelle | Rechts: Detailansicht)
        hauptbereich = ctk.CTkFrame(self, fg_color="transparent")
        hauptbereich.grid(row=2, column=0, sticky="nsew", padx=16, pady=(0, 10))
        hauptbereich.grid_columnconfigure(0, weight=42)
        hauptbereich.grid_columnconfigure(1, weight=58)
        hauptbereich.grid_rowconfigure(0, weight=1)

        # Linke Karte: Übersichtstabelle
        links_card = ctk.CTkFrame(hauptbereich, corner_radius=10)
        links_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        links_card.grid_columnconfigure(0, weight=1)
        links_card.grid_rowconfigure(1, weight=1)

        tab_kopf = ctk.CTkFrame(links_card, fg_color="transparent")
        tab_kopf.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 8))
        tab_kopf.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            tab_kopf,
            text="Prüfübersicht",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).grid(row=0, column=0, sticky="w")

        self.filter_selector = ctk.CTkSegmentedButton(
            tab_kopf,
            values=["Alle", "Fehler", "OK", "Sonstige"],
            selected_color=AKZENT_FARBE,
            selected_hover_color=AKZENT_HOVER,
            command=lambda _v: self._aktualisiere_tabelle(),
        )
        self.filter_selector.set("Alle")
        self.filter_selector.grid(row=0, column=1, sticky="e")

        tab_container = ctk.CTkFrame(links_card, fg_color="transparent")
        tab_container.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        tab_container.grid_columnconfigure(0, weight=1)
        tab_container.grid_rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            tab_container,
            columns=("nr", "transport_id", "status"),
            show="headings",
            selectmode="browse",
        )
        self.tree.heading("nr", text="Nr.")
        self.tree.heading("transport_id", text="Transport-ID")
        self.tree.heading("status", text="Status")

        self.tree.column("nr", width=48, minwidth=45, anchor="center", stretch=False)
        self.tree.column("transport_id", width=230, minwidth=190, anchor="w", stretch=True)
        self.tree.column("status", width=115, minwidth=100, anchor="center", stretch=False)

        scrollbar = ttk.Scrollbar(tab_container, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<<TreeviewSelect>>", self._on_zeile_ausgewaehlt)

        # Rechte Karte: Detailansicht
        rechts_card = ctk.CTkFrame(hauptbereich, corner_radius=10)
        rechts_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        rechts_card.grid_columnconfigure(0, weight=1)
        rechts_card.grid_rowconfigure(2, weight=1)

        detail_kopf = ctk.CTkFrame(rechts_card, fg_color="transparent")
        detail_kopf.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))
        detail_kopf.grid_columnconfigure(0, weight=1)

        self.detail_titel = ctk.CTkLabel(
            detail_kopf,
            text="Detailprüfung",
            font=ctk.CTkFont(size=16, weight="bold"),
        )
        self.detail_titel.grid(row=0, column=0, sticky="w")

        self.detail_status_pill = ctk.CTkLabel(
            detail_kopf,
            text="BEREIT",
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=6,
            padx=10,
            pady=4,
            fg_color=("gray75", "gray28"),
        )
        self.detail_status_pill.grid(row=0, column=1, sticky="e")

        self.detail_meta = ctk.CTkLabel(
            rechts_card,
            text="Wähle links einen Transport aus oder starte eine Prüfung.",
            font=ctk.CTkFont(size=13),
            text_color=("gray40", "gray70"),
            anchor="w",
        )
        self.detail_meta.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 8))

        self.detail_tabs = ctk.CTkTabview(
            rechts_card,
            corner_radius=8,
            segmented_button_selected_color=AKZENT_FARBE,
            segmented_button_selected_hover_color=AKZENT_HOVER,
        )
        self.detail_tabs.grid(
            row=2, column=0, sticky="nsew",
            padx=14, pady=(0, 14),
        )

        bericht_tab = self.detail_tabs.add("Prüfbericht")
        self.diagramm_frame = self.detail_tabs.add("Temperaturverlauf")
        self.detail_tabs.set("Prüfbericht")

        bericht_tab.grid_columnconfigure(0, weight=1)
        bericht_tab.grid_rowconfigure(0, weight=1)

        self.detail_scroll = ctk.CTkScrollableFrame(
            bericht_tab, corner_radius=8
        )
        self.detail_scroll.grid(row=0, column=0, sticky="nsew")
        self.detail_scroll.grid_columnconfigure(0, weight=1)

        self._zeige_platzhalter_details(
            "Noch keine Prüfdaten geladen",
            "Starte oben eine Einzelprüfung (Eingabe oder „ID wählen…“) oder prüfe alle 20 Referenz-Transport-IDs.",
        )

        # 4. Fußzeile: KPI-Zähler & Ladebalken
        footer = ctk.CTkFrame(self, corner_radius=10)
        footer.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 14))
        footer.grid_columnconfigure(1, weight=1)

        self.kpi_label = ctk.CTkLabel(
            footer,
            text="Geprüft: 0   |   OK: 0   |   Fehler: 0   |   Offen / Leer: 0",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.kpi_label.grid(row=0, column=0, sticky="w", padx=16, pady=10)

        self.progressbar = ctk.CTkProgressBar(footer, height=12, progress_color=AKZENT_FARBE)
        self.progressbar.grid(row=0, column=1, sticky="ew", padx=16, pady=10)
        self.progressbar.set(0)

        self.status_text = ctk.CTkLabel(
            footer,
            text="Initialisiere...",
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray70"),
        )
        self.status_text.grid(row=0, column=2, sticky="e", padx=16, pady=10)

    def _konfiguriere_tabellen_style(self):
        """! @brief Passt das Design der ttk.Treeview-Tabelle an Dark- und Light-Mode an."""
        style = ttk.Style()
        style.theme_use("clam")

        ist_dark = ctk.get_appearance_mode().lower() == "dark"
        bg = "#2b2b2b" if ist_dark else "#f5f5f5"
        fg = "#f2f2f2" if ist_dark else "#1a1a1a"
        head_bg = "#1f1f1f" if ist_dark else "#e0e0e0"

        style.configure(
            "Treeview",
            background=bg,
            foreground=fg,
            fieldbackground=bg,
            rowheight=30,
            borderwidth=0,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Treeview.Heading",
            background=head_bg,
            foreground=fg,
            relief="flat",
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
            "Treeview",
            background=[("selected", AKZENT_FARBE)],
            foreground=[("selected", "#ffffff")],
        )

        for status_key, cfg in STATUS_KONFIG.items():
            farbe = cfg["farbe"] if ist_dark else self._dunklere_schriftfarbe(status_key)
            self.tree.tag_configure(status_key, foreground=farbe)

    @staticmethod
    def _dunklere_schriftfarbe(status_key):
        """! @brief Liefert kontrastreiche Statusfarben für den Light-Mode."""
        farben = {
            "OK": "#1e8449",
            "FEHLER": "#c0392b",
            "HINWEIS": "#b9770e",
            "KEINE DATEN": "#566573",
            "PRÜFFEHLER": "#8e44ad",
        }
        return farben.get(status_key, "#1a1a1a")

    def _wechsle_design(self, modus):
        """! @brief Schaltet zwischen Dark- und Light-Mode um und zeichnet Details neu."""
        ctk.set_appearance_mode(modus)
        self._konfiguriere_tabellen_style()
        if self.aktuelle_detail_id and self.aktuelle_detail_id in self.ergebnis_map:
            self._zeige_detailbericht(self.ergebnis_map[self.aktuelle_detail_id])

    def _toggle_api_sichtbarkeit(self):
        """! @brief Blendet den eingegebenen API-Key ein oder aus."""
        self.api_sichtbar = not self.api_sichtbar
        self.api_entry.configure(show="" if self.api_sichtbar else "*")
        self.btn_api_toggle.configure(text="Verbergen" if self.api_sichtbar else "Anzeigen")

    # ==========================================================================
    # Datenbank-Initialisierung
    # ==========================================================================

    def _verbinde_datenbank_async(self):
        """! @brief Lädt Hersteller-ID und Stationsstammdaten im Hintergrund."""
        self.db_badge.configure(text="● Verbinde mit Datenbank...", text_color="#f39c12")
        self.status_text.configure(text="Lade Stammdaten...")
        self.reconnect_btn.pack_forget()
        self._setze_buttons_aktiv(False)

        def worker():
            try:
                cid, stationen = verarbeitung.initialisiere_stammdaten(HERSTELLER)
                try:
                    db_ids = verarbeitung.hole_datenbank_transport_ids(cid)
                except Exception:
                    db_ids = []
                self.after(0, lambda: self._on_db_verbunden(cid, stationen, db_ids))
            except Exception as exc:
                self.after(0, lambda err=str(exc): self._on_db_fehler(err))

        threading.Thread(target=worker, daemon=True).start()

    def _on_db_verbunden(self, company_id, stationen, db_ids=None):
        """! @brief Callback nach erfolgreicher Datenbankinitialisierung."""
        self.company_id = company_id
        self.stationen = stationen
        self.db_transport_ids = list(db_ids) if db_ids else []
        self.db_badge.configure(
            text=f"● Verbunden ({len(stationen)} Stationen)",
            text_color="#2ecc71",
        )
        self.status_text.configure(text="Bereit")
        self._setze_buttons_aktiv(True)

    def _on_db_fehler(self, fehlermeldung):
        """! @brief Callback bei Verbindungsfehler zum Datenbankserver."""
        self.company_id = None
        self.db_badge.configure(text="● Keine DB-Verbindung", text_color="#ff6b6b")
        self.status_text.configure(text="Datenbankfehler")
        self.reconnect_btn.pack(side="left", padx=(0, 12))
        self._zeige_platzhalter_details(
            "Datenbankverbindung fehlgeschlagen",
            f"Es konnte keine Verbindung zur Lieferkettendatenbank aufgebaut werden:\n\n{fehlermeldung}",
            ist_fehler=True,
        )

    def _setze_buttons_aktiv(self, aktiv):
        """! @brief Aktiviert oder deaktiviert die Prüf-Buttons während laufender Abfragen."""
        zustand = "normal" if aktiv else "disabled"
        self.btn_id_auswahl.configure(state=zustand)
        self.btn_einzeln.configure(state=zustand)
        self.btn_referenz.configure(state=zustand)
        self.btn_alle_db.configure(state=zustand)

    # ==========================================================================
    # Prüfaktionen
    # ==========================================================================

    def on_id_auswahl_oeffnen(self):
        """! @brief Öffnet den Dialog zur Auswahl einer Transport-ID aus einer Übersicht."""
        if self.pruefung_laeuft or self.company_id is None:
            return

        def uebernehme(tid, sofort_pruefen):
            self.id_entry.delete(0, tk.END)
            self.id_entry.insert(0, tid)
            if sofort_pruefen:
                self._starte_prueflauf([tid], liste_leeren=False)

        IdAuswahlDialog(
            self,
            referenz_ids=REFERENZ_TRANSPORT_IDS,
            db_ids=self.db_transport_ids,
            on_auswahl=uebernehme,
        )

    def on_einzeln_pruefen(self):
        """! @brief Startet die Prüfung für eine manuell eingegebene oder ausgewählte Transport-ID."""
        if self.pruefung_laeuft or self.company_id is None:
            return

        tid = self.id_entry.get().strip()
        if not (len(tid) == 23 and tid.isascii() and tid.isdigit()):
            messagebox.showwarning(
                "Ungültige Eingabe",
                "Bitte eine gültige Transport-ID mit exakt 23 Ziffern eingeben oder über „ID wählen…“ aussuchen.",
            )
            return

        self._starte_prueflauf([tid], liste_leeren=False)

    def on_referenz_pruefen(self):
        """! @brief Startet die Sammelprüfung für die 20 vorgegebenen Referenz-IDs."""
        if self.pruefung_laeuft or self.company_id is None:
            return
        self._starte_prueflauf(REFERENZ_TRANSPORT_IDS, liste_leeren=True)

    def on_alle_db_pruefen(self):
        """! @brief Lädt alle Transport-IDs der Firma aus der Datenbank und prüft sie."""
        if self.pruefung_laeuft or self.company_id is None:
            return

        self.pruefung_laeuft = True
        self._setze_buttons_aktiv(False)
        self.status_text.configure(text="Lade Transport-IDs aus Datenbank...")

        def lade_und_starte():
            try:
                alle_ids = verarbeitung.hole_datenbank_transport_ids(self.company_id)
                self.db_transport_ids = list(alle_ids)
                self.after(0, lambda: self._starte_prueflauf(alle_ids, liste_leeren=True, bereits_gesperrt=True))
            except Exception as exc:
                self.after(0, lambda err=str(exc): self._beende_lauf_mit_fehler(err))

        threading.Thread(target=lade_und_starte, daemon=True).start()

    def _starte_prueflauf(self, transport_ids, liste_leeren=True, bereits_gesperrt=False):
        """! @brief Führt die Prüfung für eine Liste von IDs im Hintergrund-Thread aus."""
        if not transport_ids:
            self.pruefung_laeuft = False
            self._setze_buttons_aktiv(True)
            self.status_text.configure(text="Keine Transport-IDs gefunden.")
            return

        if not bereits_gesperrt:
            self.pruefung_laeuft = True
            self._setze_buttons_aktiv(False)

        if liste_leeren:
            self.ergebnis_liste.clear()
            self.ergebnis_map.clear()
            self._aktualisiere_tabelle()
            self._aktualisiere_kpis()

        api_key = self.api_entry.get().strip()
        gesamt = len(transport_ids)
        self.progressbar.set(0)

        def worker():
            for index, tid in enumerate(transport_ids, start=1):
                self.after(
                    0,
                    lambda i=index, g=gesamt, t=tid: self.status_text.configure(
                        text=f"Prüfe {i}/{g}: {t}"
                    ),
                )
                res = verarbeitung.verarbeite_transport(
                    tid,
                    self.company_id,
                    self.stationen,
                    api_key=api_key,
                )
                self.after(0, lambda r=res, i=index, g=gesamt: self._verarbeite_einzelresultat(r, i, g))

            self.after(0, self._prueflauf_abgeschlossen)

        threading.Thread(target=worker, daemon=True).start()

    def _verarbeite_einzelresultat(self, ergebnis, index, gesamt):
        """! @brief Nimmt ein fertiges Teilergebnis entgegen und aktualisiert Tabelle & KPIs."""
        tid = ergebnis["transport_id"]
        if tid in self.ergebnis_map:
            for pos, alt in enumerate(self.ergebnis_liste):
                if alt["transport_id"] == tid:
                    self.ergebnis_liste[pos] = ergebnis
                    break
        else:
            self.ergebnis_liste.append(ergebnis)

        self.ergebnis_map[tid] = ergebnis
        self.progressbar.set(index / gesamt)
        self._aktualisiere_tabelle(auswahl_id=tid if gesamt == 1 else None)
        self._aktualisiere_kpis()

        if index == 1 or gesamt == 1:
            self._zeige_detailbericht(ergebnis)

    def _prueflauf_abgeschlossen(self):
        """! @brief Schließt den Prüflauf ab und gibt die Bedienelemente wieder frei."""
        self.pruefung_laeuft = False
        self._setze_buttons_aktiv(True)
        self.status_text.configure(text=f"Abgeschlossen ({len(self.ergebnis_liste)} geprüft)")

    def _beende_lauf_mit_fehler(self, fehlermeldung):
        """! @brief Setzt den Zustand nach einem unerwarteten Fehler sauber zurück."""
        self.pruefung_laeuft = False
        self._setze_buttons_aktiv(True)
        self.status_text.configure(text="Fehler bei der Abfrage")
        messagebox.showerror("Fehler", fehlermeldung)

    def on_zuruecksetzen(self):
        """! @brief Leert Eingabefeld, Tabelle und Detailansicht."""
        if self.pruefung_laeuft:
            return
        self.id_entry.delete(0, tk.END)
        self.filter_selector.set("Alle")
        self.ergebnis_liste.clear()
        self.ergebnis_map.clear()
        self._aktualisiere_tabelle()
        self._aktualisiere_kpis()
        self.progressbar.set(0)
        self.status_text.configure(text="Bereit")
        self._zeige_platzhalter_details(
            "Ansicht zurückgesetzt",
            "Gib eine Transport-ID ein, wähle eine über „ID wählen…“ oder starte eine Sammelprüfung.",
        )

    # ==========================================================================
    # Darstellung: Tabelle, KPIs & Detailkarten
    # ==========================================================================

    def _aktualisiere_tabelle(self, auswahl_id=None):
        """! @brief Befüllt die Übersichtstabelle entsprechend dem aktiven Filter."""
        aktive_auswahl = auswahl_id
        if aktive_auswahl is None and self.tree.selection():
            aktive_auswahl = self.tree.selection()[0]

        for item in self.tree.get_children():
            self.tree.delete(item)

        filter_modus = self.filter_selector.get()

        for nummer, eintrag in enumerate(self.ergebnis_liste, start=1):
            status = eintrag["gesamtstatus"]

            if filter_modus == "Fehler" and status != "FEHLER":
                continue
            if filter_modus == "OK" and status != "OK":
                continue
            if filter_modus == "Sonstige" and status in ("OK", "FEHLER"):
                continue

            tid = eintrag["transport_id"]
            self.tree.insert(
                "",
                tk.END,
                iid=tid,
                values=(f"{nummer:02d}", tid, status),
                tags=(status,),
            )

        if aktive_auswahl and self.tree.exists(aktive_auswahl):
            self.tree.selection_set(aktive_auswahl)
            self.tree.see(aktive_auswahl)

    def _aktualisiere_kpis(self):
        """! @brief Aktualisiert die Zähler in der Fußzeile."""
        gesamt = len(self.ergebnis_liste)
        ok = sum(1 for e in self.ergebnis_liste if e["gesamtstatus"] == "OK")
        fehler = sum(1 for e in self.ergebnis_liste if e["gesamtstatus"] == "FEHLER")
        sonstige = gesamt - ok - fehler

        self.kpi_label.configure(
            text=f"Geprüft: {gesamt}   |   OK: {ok}   |   Fehler: {fehler}   |   Offen / Leer: {sonstige}"
        )

    def _on_zeile_ausgewaehlt(self, _event):
        """! @brief Zeigt beim Anklicken einer Tabellenzeile rechts den Detailbericht an."""
        auswahl = self.tree.selection()
        if not auswahl:
            return
        tid = auswahl[0]
        if tid in self.ergebnis_map:
            self._zeige_detailbericht(self.ergebnis_map[tid])

    def _leere_detailbereich(self, mit_diagramm_platzhalter=True):
        """! @brief Entfernt alle bestehenden Karten und optional das Diagramm."""
        for widget in self.detail_scroll.winfo_children():
            widget.destroy()

        for widget in self.diagramm_frame.winfo_children():
            widget.destroy()

        if mit_diagramm_platzhalter:
            ctk.CTkLabel(
                self.diagramm_frame,
                text="Bitte eine Lieferung auswählen.",
            ).pack(pady=30)

    def _zeige_platzhalter_details(self, ueberschrift, beschreibung, ist_fehler=False):
        """! @brief Zeigt eine Hinweiskarte im leeren oder fehlerhaften Zustand an."""
        self._leere_detailbereich()
        self.aktuelle_detail_id = None
        self.detail_titel.configure(text="Detailprüfung")
        self.detail_status_pill.configure(
            text="FEHLER" if ist_fehler else "BEREIT",
            fg_color="#591c21" if ist_fehler else ("gray75", "gray28"),
            text_color="#ff6b6b" if ist_fehler else ("gray10", "gray95"),
        )
        self.detail_meta.configure(text="")

        karte = ctk.CTkFrame(self.detail_scroll, corner_radius=8)
        karte.grid(row=0, column=0, sticky="ew", padx=6, pady=6)

        ctk.CTkLabel(
            karte,
            text=ueberschrift,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color="#ff6b6b" if ist_fehler else ("gray10", "gray95"),
        ).pack(anchor="w", padx=14, pady=(12, 4))

        ctk.CTkLabel(
            karte,
            text=beschreibung,
            font=ctk.CTkFont(size=13),
            justify="left",
            wraplength=540,
        ).pack(anchor="w", padx=14, pady=(0, 12))


    def _zeige_temperaturdiagramm(self, ergebnis):
        """! @brief Zeigt den Temperaturverlauf einer Lieferung passend zum aktiven Design."""
        daten = sorted(
            ergebnis.get("temperaturverlauf", []),
            key=lambda d: d["zeitstempel"],
        )

        fenster = self.diagramm_frame
        for widget in fenster.winfo_children():
            widget.destroy()

        if not daten:
            ctk.CTkLabel(
                fenster,
                text="Keine Temperaturmesswerte vorhanden.",
                text_color=("gray30", "gray75"),
            ).pack(pady=40)
            return

        zeiten = [d["zeitstempel"] for d in daten]
        temperaturen = [d["temperatur"] for d in daten]

        ist_dark = ctk.get_appearance_mode().lower() == "dark"
        fig_bg = "#242424" if ist_dark else "#dbdbdb"
        ax_bg = "#292929" if ist_dark else "#ffffff"
        text_farbe = "#f2f2f2" if ist_dark else "#1a1a1a"
        spine_farbe = "#555555" if ist_dark else "#b0b0b0"
        linie_farbe = "#39b8cf" if ist_dark else "#0f766e"
        ok_farbe = "#2ecc71" if ist_dark else "#1e8449"
        warn_farbe = "#ff6b6b" if ist_dark else "#c0392b"
        kalt_farbe = "#60baff" if ist_dark else "#1f6aa5"
        frost_farbe = "#8bdcff" if ist_dark else "#1f6aa5"

        # Kopfzeile kompakt halten, damit Diagramm und Statistik vollständig Platz finden
        ctk.CTkLabel(
            fenster,
            text="Temperaturverlauf der Lieferung",
            font=ctk.CTkFont(size=15, weight="bold"),
            height=20,
        ).pack(pady=(6, 0))

        ctk.CTkLabel(
            fenster,
            text=f"Transport-ID: {ergebnis['transport_id']}",
            font=ctk.CTkFont(size=12),
            text_color=("gray35", "gray70"),
            height=16,
        ).pack(pady=(0, 4))

        # Statistik zuerst unten fixieren, damit der Canvas sie nicht verdrängt
        statistik = (
            f"Min.: {min(temperaturen):.1f} °C"
            f"   |   Schnitt: {sum(temperaturen) / len(temperaturen):.1f} °C"
            f"   |   Max.: {max(temperaturen):.1f} °C"
            f"   |   Messwerte: {len(daten)}"
        )
        ctk.CTkLabel(
            fenster,
            text=statistik,
            font=ctk.CTkFont(size=12, weight="bold"),
            height=20,
        ).pack(side="bottom", fill="x", pady=(2, 6))

        fig = Figure(figsize=(6, 3.0), dpi=100, facecolor=fig_bg)
        ax = fig.add_subplot(111)
        ax.set_facecolor(ax_bg)

        ax.axhspan(2, 4, color=ok_farbe, alpha=0.18, label="Sollbereich 2–4 °C")
        ax.axhline(2, color=ok_farbe, linestyle="--", linewidth=1.0)
        ax.axhline(4, color=ok_farbe, linestyle="--", linewidth=1.0)
        ax.axhline(0, color=kalt_farbe, linestyle=":", linewidth=1.0, alpha=0.8, label="Frostgrenze 0 °C")

        ax.plot(zeiten, temperaturen, color=linie_farbe, linewidth=1.4, alpha=0.85)

        letzte_frostmarke = None
        for zeit, temp in zip(zeiten, temperaturen):
            farbe = (
                kalt_farbe if temp < 2 else
                warn_farbe if temp > 4 else
                ok_farbe
            )
            ax.scatter(zeit, temp, color=farbe, s=20, zorder=4)

            # Schneeflocken nur mit zeitlichem Abstand zeichnen, damit sie sich nicht überlagern
            if temp < 0 and (letzte_frostmarke is None or (zeit - letzte_frostmarke) >= timedelta(hours=3)):
                ax.annotate(
                    "\u2744",
                    (zeit, temp),
                    xytext=(0, 8),
                    textcoords="offset points",
                    ha="center",
                    color=frost_farbe,
                    fontsize=12,
                    fontfamily="DejaVu Sans",
                )
                letzte_frostmarke = zeit

        ax.set_ylabel("Temperatur (°C)", color=text_farbe, fontsize=9)
        ax.set_xlabel("Datum und Uhrzeit", color=text_farbe, fontsize=9)
        ax.tick_params(colors=text_farbe, labelsize=8)
        ax.grid(color=text_farbe, alpha=0.12)

        for spine in ax.spines.values():
            spine.set_color(spine_farbe)

        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m. %H:%M"))
        ax.legend(
            facecolor=ax_bg,
            edgecolor=spine_farbe,
            labelcolor=text_farbe,
            fontsize=8,
            loc="best",
            ncol=2,
        )
        fig.autofmt_xdate(rotation=25)
        fig.tight_layout(pad=0.9)

        canvas = FigureCanvasTkAgg(fig, master=fenster)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(0, 2))

    def _zeige_detailbericht(self, ergebnis):
        """! @brief Rendert alle Prüfkriterien eines ausgewählten Transports als kompakte Karten."""
        self._leere_detailbereich(mit_diagramm_platzhalter=False)

        tid = ergebnis["transport_id"]
        self.aktuelle_detail_id = tid
        status = ergebnis["gesamtstatus"]
        cfg = STATUS_KONFIG.get(status, STATUS_KONFIG["PRÜFFEHLER"])

        self.detail_titel.configure(text=f"Transport-ID: {tid}")
        self.detail_status_pill.configure(
            text=f"  {cfg['titel'].upper()}  ",
            fg_color=cfg["badge_bg"],
            text_color=cfg["farbe"],
        )

        dauer = ergebnis["dauer_text"] or "nicht berechenbar"
        self.detail_meta.configure(
            text=f"Buchungen: {ergebnis['anzahl_buchungen']}   •   Dokumentierte Transportdauer: {dauer}"
        )

        self._zeige_temperaturdiagramm(ergebnis)
        hat_temp_daten = bool(ergebnis.get("temperaturverlauf"))
        ist_dark = ctk.get_appearance_mode().lower() == "dark"

        for row_idx, block in enumerate(ergebnis["pruefungen"]):
            kriterium = block["kriterium"]
            meldungen = block["meldungen"]
            tech_err = block["technischer_fehler"]

            if tech_err:
                icon = "✖"
                akzent = "#e056fd" if ist_dark else "#8e44ad"
                zeilen = [f"Technischer Fehler: {tech_err}"]
            elif not meldungen:
                icon = "✔"
                akzent = "#2ecc71" if ist_dark else "#1e8449"
                zeilen = ["Alle Vorgaben für dieses Kriterium wurden eingehalten."]
            else:
                hat_verstoss = any(m["fehler"] for m in meldungen)
                icon = "✖" if hat_verstoss else "⚠"
                if hat_verstoss:
                    akzent = "#ff6b6b" if ist_dark else "#c0392b"
                else:
                    akzent = "#f39c12" if ist_dark else "#b9770e"
                zeilen = [f"• {m['beschreibung']}" for m in meldungen]

            karte = ctk.CTkFrame(self.detail_scroll, corner_radius=8)
            karte.grid(row=row_idx, column=0, sticky="ew", padx=6, pady=4)
            karte.grid_columnconfigure(1, weight=1)

            zeige_button = kriterium.startswith("Temperatur") and hat_temp_daten

            # height=10 überschreibt die 200-px-Standardhöhe von CTkFrame
            streifen = ctk.CTkFrame(karte, width=5, height=10, corner_radius=3, fg_color=akzent)
            streifen.grid(
                row=0,
                column=0,
                rowspan=3 if zeige_button else 2,
                sticky="ns",
                padx=(8, 10),
                pady=6,
            )

            ctk.CTkLabel(
                karte,
                text=f"{icon}  {kriterium}",
                font=ctk.CTkFont(size=14, weight="bold"),
                text_color=akzent,
                anchor="w",
                height=18,
            ).grid(row=0, column=1, sticky="ew", padx=(0, 12), pady=(6, 1))

            ctk.CTkLabel(
                karte,
                text="\n".join(zeilen),
                font=ctk.CTkFont(size=13),
                justify="left",
                anchor="w",
                wraplength=540,
                height=16,
            ).grid(row=1, column=1, sticky="ew", padx=(0, 12), pady=(0, 6))

            if zeige_button:
                ctk.CTkButton(
                    karte,
                    text="Temperaturverlauf anzeigen",
                    fg_color=AKZENT_FARBE,
                    hover_color=AKZENT_HOVER,
                    height=30,
                    font=ctk.CTkFont(size=12, weight="bold"),
                    command=lambda: self.detail_tabs.set("Temperaturverlauf"),
                ).grid(
                    row=2, column=1, sticky="ew",
                    padx=(0, 12), pady=(0, 8),
                )


def main():
    """! @brief Startet die CustomTkinter-Anwendung."""
    ctk.set_appearance_mode("Dark")
    ctk.set_default_color_theme("green")

    app = CoolChainApp()
    app.mainloop()


if __name__ == "__main__":
    main()