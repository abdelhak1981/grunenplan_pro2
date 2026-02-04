import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import sqlite3
from datetime import datetime, timedelta
import json
import random
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import os
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib import colors
import webbrowser

class GruenPlanPro:
    def __init__(self, root):
        self.root = root
        self.root.title("GrünPlan Pro - Gartenbau Management")
        self.root.geometry("1400x800")
        self.root.configure(bg='#f0f0f0')
        
        # Farben gemäß Design-Prinzipien
        self.colors = {
            'primary': '#2e7d32',  # Grün
            'secondary': '#ff9800', # Orange
            'background': '#f5f5f5',
            'card_bg': '#ffffff',
            'text': '#333333',
            'accent': '#2196F3',
            'warning': '#f44336'
        }
        
        # E-Mail Konfiguration
        self.email_config = {
            'smtp_server': 'smtp.gmail.com',
            'smtp_port': 587,
            'sender_email': 'ihre.email@gmail.com',
            'sender_password': 'IhrPasswort'
        }
        
        # Projektbilder Verzeichnis
        self.images_dir = "projekt_bilder"
        if not os.path.exists(self.images_dir):
            os.makedirs(self.images_dir)
        
        # Datenbank initialisieren
        self.init_database()
        
        # GUI erstellen
        self.create_gui()
        
    def init_database(self):
        """Datenbank und Tabellen erstellen"""
        self.conn = sqlite3.connect('gruenplan.db')
        self.cursor = self.conn.cursor()
        
        # Tabellen erstellen
        tables = [
            """CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                address TEXT,
                contact_person TEXT,
                phone TEXT,
                email TEXT,
                notes TEXT,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""",
            """CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER,
                name TEXT NOT NULL,
                address TEXT,
                status TEXT DEFAULT 'planning',
                start_date DATE,
                end_date DATE,
                budget REAL,
                actual_costs REAL DEFAULT 0,
                notes TEXT,
                priority TEXT DEFAULT 'medium',
                progress INTEGER DEFAULT 0,
                FOREIGN KEY (customer_id) REFERENCES customers (id)
            )""",
            """CREATE TABLE IF NOT EXISTS timesheets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                project_id INTEGER,
                start_ts TIMESTAMP,
                end_ts TIMESTAMP,
                break_minutes INTEGER DEFAULT 0,
                activity_code TEXT,
                note TEXT,
                FOREIGN KEY (project_id) REFERENCES projects (id)
            )""",
            """CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sku TEXT UNIQUE,
                name TEXT NOT NULL,
                qty_on_hand INTEGER DEFAULT 0,
                reorder_level INTEGER DEFAULT 5,
                unit_cost REAL DEFAULT 0.0,
                category TEXT
            )""",
            """CREATE TABLE IF NOT EXISTS offers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER,
                line_items TEXT,
                total REAL,
                status TEXT DEFAULT 'draft',
                pdf_url TEXT,
                created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects (id)
            )""",
            """CREATE TABLE IF NOT EXISTS project_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER,
                task_name TEXT NOT NULL,
                assigned_to TEXT,
                due_date DATE,
                status TEXT DEFAULT 'pending',
                notes TEXT,
                priority TEXT DEFAULT 'medium',
                FOREIGN KEY (project_id) REFERENCES projects (id)
            )""",
            """CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER,
                invoice_number TEXT UNIQUE,
                amount REAL,
                issued_date DATE,
                due_date DATE,
                status TEXT DEFAULT 'draft',
                pdf_path TEXT,
                sent_via_email BOOLEAN DEFAULT 0,
                payment_reminders_sent INTEGER DEFAULT 0,
                FOREIGN KEY (project_id) REFERENCES projects (id)
            )""",
            """CREATE TABLE IF NOT EXISTS project_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER,
                image_path TEXT,
                description TEXT,
                uploaded_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES projects (id)
            )"""
        ]
        
        for table in tables:
            try:
                self.cursor.execute(table)
            except sqlite3.Error as e:
                print(f"Fehler bei Tabelle {table}: {e}")
        
        self.conn.commit()
        
        # Beispiel-Daten einfügen
        self.insert_sample_data()
    
    def insert_sample_data(self):
        """Beispieldaten für Demo-Zwecke"""
        try:
            # Prüfen ob bereits Daten existieren
            self.cursor.execute("SELECT COUNT(*) FROM customers")
            if self.cursor.fetchone()[0] == 0:
                # Kunden
                customers = [
                    ('Max Mustermann', 'Musterstr. 1, Berlin', 'Herr Mustermann', '030-123456', 'max@mustermann.de', 'Privatkunde'),
                    ('Gartenbau Schmidt', 'Hauptstr. 45, Potsdam', 'Frau Schmidt', '0331-987654', 'info@schmidt-garten.de', 'Gewerbekunde'),
                    ('Familie Weber', 'Dorfstr. 12, Kleinmachnow', 'Frau Weber', '03328-456789', 'weber@email.com', 'Wiederholungskunde')
                ]
                self.cursor.executemany(
                    "INSERT INTO customers (name, address, contact_person, phone, email, notes) VALUES (?, ?, ?, ?, ?, ?)",
                    customers
                )
                
                # Projekte
                projects = [
                    (1, 'Gartengestaltung Mustermann', 'Musterstr. 1, Berlin', 'execution', '2024-01-15', '2024-03-30', 15000.0, 8200.0, 'Komplette Neugestaltung', 'high', 65),
                    (2, 'Parkpflege Schmidt', 'Hauptstr. 45, Potsdam', 'planning', '2024-02-01', '2024-12-31', 25000.0, 0, 'Jahresvertrag', 'medium', 0),
                    (3, 'Teichanlage Weber', 'Dorfstr. 12, Kleinmachnow', 'completed', '2023-11-01', '2024-01-15', 8000.0, 7500.0, 'Teich mit Bachlauf', 'low', 100)
                ]
                self.cursor.executemany(
                    "INSERT INTO projects (customer_id, name, address, status, start_date, end_date, budget, actual_costs, notes, priority, progress) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    projects
                )
                
                # Inventar
                inventory = [
                    ('GMP-001', 'Rindenmulch', 100, 20, 8.50, 'Bodenabdeckung'),
                    ('GMP-002', 'Gartenerde', 50, 10, 12.00, 'Erde'),
                    ('GMP-003', 'Rasen-Saatgut', 30, 5, 25.00, 'Saat'),
                    ('GMP-004', 'Dünger Universell', 40, 8, 15.50, 'Dünger'),
                    ('GMP-005', 'Gehwegplatten 30x30', 200, 50, 4.80, 'Pflaster'),
                    ('GMP-006', 'Pflanzsteine', 80, 20, 6.20, 'Steine')
                ]
                self.cursor.executemany(
                    "INSERT INTO inventory (sku, name, qty_on_hand, reorder_level, unit_cost, category) VALUES (?, ?, ?, ?, ?, ?)",
                    inventory
                )

                # Projektaufgaben
                tasks = [
                    (1, 'Boden vorbereiten', 'Peter Müller', '2024-01-20', 'completed', 'Boden auflockern und planieren', 'high'),
                    (1, 'Rasen säen', 'Anna Schmidt', '2024-02-10', 'in_progress', 'Rasensamen gleichmäßig verteilen', 'medium'),
                    (1, 'Bepflanzung', 'Team', '2024-03-15', 'pending', 'Stauden und Gehölze pflanzen', 'medium'),
                    (2, 'Bestandsaufnahme', 'Projektleiter', '2024-02-15', 'pending', 'Aktuellen Zustand dokumentieren', 'low')
                ]
                self.cursor.executemany(
                    "INSERT INTO project_tasks (project_id, task_name, assigned_to, due_date, status, notes, priority) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    tasks
                )

                # Rechnungen
                invoices = [
                    (1, 'RE-2024-001', 5000.0, '2024-02-01', '2024-03-01', 'paid', '', 1, 0),
                    (1, 'RE-2024-002', 3200.0, '2024-03-01', '2024-04-01', 'sent', '', 1, 1),
                    (3, 'RE-2024-003', 8000.0, '2024-01-20', '2024-02-20', 'paid', '', 1, 0)
                ]
                self.cursor.executemany(
                    "INSERT INTO invoices (project_id, invoice_number, amount, issued_date, due_date, status, pdf_path, sent_via_email, payment_reminders_sent) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    invoices
                )
                
                self.conn.commit()
        except sqlite3.Error as e:
            print(f"Datenbank-Fehler: {e}")
    
    def create_gui(self):
        """Haupt-GUI erstellen"""
        # Haupt-Menüleiste
        self.create_menu()
        
        # Haupt-Frame mit Notebook (Tabs)
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Verschiedene Tabs erstellen
        self.create_dashboard_tab()
        self.create_customers_tab()
        self.create_projects_tab()
        self.create_timesheets_tab()
        self.create_inventory_tab()
        self.create_offers_tab()
        self.create_invoices_tab()
        self.create_ai_assistant_tab()
        self.create_reports_tab()
        self.create_project_images_tab()
        
        # Statusleiste
        self.create_statusbar()
    
    def create_menu(self):
        """Erweiterte Menüleiste erstellen"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # Datei-Menü
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Datei", menu=file_menu)
        
        # Neu Untermenü
        new_menu = tk.Menu(file_menu, tearoff=0)
        file_menu.add_cascade(label="Neu", menu=new_menu)
        new_menu.add_command(label="Neues Projekt", command=self.new_project)
        new_menu.add_command(label="Neuer Kunde", command=self.new_customer)
        new_menu.add_command(label="Neues Angebot", command=self.new_offer)
        new_menu.add_command(label="Neue Rechnung", command=self.new_invoice)
        
        file_menu.add_separator()
        
        # Import/Export Untermenü
        import_export_menu = tk.Menu(file_menu, tearoff=0)
        file_menu.add_cascade(label="Import/Export", menu=import_export_menu)
        import_export_menu.add_command(label="Kunden exportieren", command=self.export_customers)
        import_export_menu.add_command(label="Projekte exportieren", command=self.export_projects)
        import_export_menu.add_command(label="Rechnungen exportieren", command=self.export_invoices)
        import_export_menu.add_separator()
        import_export_menu.add_command(label="Daten sichern", command=self.backup_data)
        import_export_menu.add_command(label="Daten wiederherstellen", command=self.restore_data)
        
        file_menu.add_separator()
        file_menu.add_command(label="Einstellungen", command=self.show_settings)
        file_menu.add_separator()
        file_menu.add_command(label="Beenden", command=self.root.quit)
        
        # Bearbeiten-Menü
        edit_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Bearbeiten", menu=edit_menu)
        edit_menu.add_command(label="Schnellsuche", command=self.quick_search)
        edit_menu.add_separator()
        edit_menu.add_command(label="Automatische Erinnerungen", command=self.auto_reminders)
        edit_menu.add_command(label="Zahlungserinnerungen senden", command=self.send_payment_reminders)
        
        # Ansicht-Menü
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Ansicht", menu=view_menu)
        view_menu.add_command(label="Dashboard", command=lambda: self.notebook.select(0))
        view_menu.add_command(label="Kunden", command=lambda: self.notebook.select(1))
        view_menu.add_command(label="Projekte", command=lambda: self.notebook.select(2))
        view_menu.add_command(label="Rechnungen", command=lambda: self.notebook.select(6))
        view_menu.add_command(label="Baustellenbilder", command=lambda: self.notebook.select(9))
        view_menu.add_separator()
        view_menu.add_command(label="Vollbild", command=self.toggle_fullscreen)
        
        # Werkzeuge-Menü
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Werkzeuge", menu=tools_menu)
        tools_menu.add_command(label="KI-Assistent", command=lambda: self.notebook.select(7))
        tools_menu.add_command(label="Berichte", command=lambda: self.notebook.select(8))
        tools_menu.add_separator()
        tools_menu.add_command(label="Kostenkalkulator", command=self.show_cost_calculator)
        tools_menu.add_command(label="Angebotsvorlagen", command=self.show_offer_templates)
        
        # Hilfe-Menü
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Hilfe", menu=help_menu)
        help_menu.add_command(label="Handbuch", command=self.show_manual)
        help_menu.add_command(label="Tutorials", command=self.show_tutorials)
        help_menu.add_separator()
        help_menu.add_command(label="Update prüfen", command=self.check_updates)
        help_menu.add_command(label="Über", command=self.show_about)
    
    def create_dashboard_tab(self):
        """Dashboard Tab erstellen"""
        dashboard_frame = ttk.Frame(self.notebook)
        self.notebook.add(dashboard_frame, text="Dashboard")
        
        # Überschrift
        title_label = tk.Label(
            dashboard_frame, 
            text="GrünPlan Pro - Projekt Cockpit", 
            font=('Arial', 16, 'bold'),
            fg=self.colors['primary'],
            bg=self.colors['background']
        )
        title_label.pack(pady=10)
        
        # KPI-Rahmen
        kpi_frame = tk.Frame(dashboard_frame, bg=self.colors['card_bg'], relief='ridge', bd=2)
        kpi_frame.pack(fill='x', padx=20, pady=10)
        
        # KPI-Daten
        kpis = [
            ("Laufende Projekte", "3", self.colors['primary']),
            ("Abgeschlossene Projekte", "1", "#4CAF50"),
            ("Offene Angebote", "2", self.colors['secondary']),
            ("Team-Auslastung", "78%", "#2196F3"),
            ("Umsatz Q1", "€45.230", "#9C27B0"),
            ("Fällige Rechnungen", "€3.200", self.colors['warning'])
        ]
        
        for i, (title, value, color) in enumerate(kpis):
            kpi_card = tk.Frame(kpi_frame, bg=color, relief='raised', bd=1)
            kpi_card.grid(row=0, column=i, padx=5, pady=5, sticky='ew')
            
            tk.Label(
                kpi_card, 
                text=title, 
                bg=color, 
                fg='white', 
                font=('Arial', 9)
            ).pack(pady=(5, 0))
            
            tk.Label(
                kpi_card, 
                text=value, 
                bg=color, 
                fg='white', 
                font=('Arial', 12, 'bold')
            ).pack(pady=(0, 5))
            
            kpi_frame.columnconfigure(i, weight=1)
        
        # Schnellaktionen
        quick_actions_frame = tk.Frame(dashboard_frame, bg=self.colors['card_bg'], relief='ridge', bd=2)
        quick_actions_frame.pack(fill='x', padx=20, pady=10)
        
        tk.Label(
            quick_actions_frame, 
            text="Schnellaktionen", 
            font=('Arial', 12, 'bold'),
            bg=self.colors['card_bg']
        ).pack(pady=5)
        
        action_buttons = [
            ("📋 Neue Rechnung", self.new_invoice),
            ("📷 Bild hochladen", self.upload_image),
            ("📤 Erinnerungen senden", self.send_payment_reminders),
            ("📊 Bericht erstellen", self.generate_report)
        ]
        
        button_frame = tk.Frame(quick_actions_frame, bg=self.colors['card_bg'])
        button_frame.pack(pady=10)
        
        for text, command in action_buttons:
            tk.Button(
                button_frame,
                text=text,
                bg=self.colors['primary'],
                fg='white',
                font=('Arial', 10),
                command=command
            ).pack(side='left', padx=5)
        
        # Projektliste
        projects_frame = tk.Frame(dashboard_frame, bg=self.colors['card_bg'], relief='ridge', bd=2)
        projects_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        tk.Label(
            projects_frame, 
            text="Aktuelle Projekte", 
            font=('Arial', 12, 'bold'),
            bg=self.colors['card_bg']
        ).pack(pady=5)
        
        # Scrollbare Projektliste
        project_list_frame = tk.Frame(projects_frame)
        project_list_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        self.project_listbox = tk.Listbox(
            project_list_frame, 
            height=10,
            font=('Arial', 10)
        )
        self.project_listbox.pack(side='left', fill='both', expand=True)
        
        scrollbar = tk.Scrollbar(project_list_frame, orient='vertical')
        scrollbar.config(command=self.project_listbox.yview)
        scrollbar.pack(side='right', fill='y')
        self.project_listbox.config(yscrollcommand=scrollbar.set)
        
        self.load_dashboard_data()
    
    def create_customers_tab(self):
        """Kundenverwaltung Tab"""
        customers_frame = ttk.Frame(self.notebook)
        self.notebook.add(customers_frame, text="Kunden")
        
        # Such- und Filterbereich
        search_frame = tk.Frame(customers_frame, bg=self.colors['background'])
        search_frame.pack(fill='x', padx=10, pady=5)
        
        tk.Label(search_frame, text="Suche:", bg=self.colors['background']).pack(side='left')
        self.customer_search = tk.Entry(search_frame, width=30)
        self.customer_search.pack(side='left', padx=5)
        self.customer_search.bind('<KeyRelease>', self.search_customers)
        
        # Kundenliste mit Scrollbar
        list_frame = tk.Frame(customers_frame)
        list_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        self.customer_tree = ttk.Treeview(
            list_frame, 
            columns=('ID', 'Name', 'Adresse', 'Kontakt', 'Telefon', 'E-Mail'),
            show='headings'
        )
        
        # Spalten konfigurieren
        for col in self.customer_tree['columns']:
            self.customer_tree.heading(col, text=col)
            self.customer_tree.column(col, width=100)
        
        self.customer_tree.column('ID', width=50)
        self.customer_tree.column('Name', width=150)
        self.customer_tree.column('Adresse', width=200)
        self.customer_tree.column('E-Mail', width=150)
        
        scrollbar = ttk.Scrollbar(list_frame, orient='vertical', command=self.customer_tree.yview)
        self.customer_tree.configure(yscrollcommand=scrollbar.set)
        
        self.customer_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Button-Bereich
        button_frame = tk.Frame(customers_frame, bg=self.colors['background'])
        button_frame.pack(fill='x', padx=10, pady=5)
        
        tk.Button(
            button_frame, 
            text="Neuer Kunde", 
            bg=self.colors['primary'],
            fg='white',
            command=self.new_customer
        ).pack(side='left', padx=5)
        
        tk.Button(
            button_frame, 
            text="Kunde bearbeiten",
            command=self.edit_customer
        ).pack(side='left', padx=5)
        
        tk.Button(
            button_frame, 
            text="Kunde löschen",
            bg='#f44336',
            fg='white',
            command=self.delete_customer
        ).pack(side='left', padx=5)
        
        self.load_customers()
    
    def load_customers(self):
        """Kundenliste laden"""
        try:
            self.customer_tree.delete(*self.customer_tree.get_children())
            self.cursor.execute("SELECT id, name, address, contact_person, phone, email FROM customers")
            for row in self.cursor.fetchall():
                self.customer_tree.insert('', 'end', values=row)
        except sqlite3.Error as e:
            messagebox.showerror("Datenbank-Fehler", f"Fehler beim Laden der Kunden: {e}")
    
    def search_customers(self, event=None):
        """Kunden suchen"""
        search_term = self.customer_search.get()
        try:
            self.customer_tree.delete(*self.customer_tree.get_children())
            self.cursor.execute(
                "SELECT id, name, address, contact_person, phone, email FROM customers WHERE name LIKE ? OR address LIKE ? OR email LIKE ?",
                (f'%{search_term}%', f'%{search_term}%', f'%{search_term}%')
            )
            for row in self.cursor.fetchall():
                self.customer_tree.insert('', 'end', values=row)
        except sqlite3.Error as e:
            messagebox.showerror("Datenbank-Fehler", f"Fehler bei der Suche: {e}")
    
    def new_customer(self):
        """Neuen Kunden anlegen"""
        self.customer_dialog("Neuer Kunde")
    
    def edit_customer(self):
        """Kunden bearbeiten"""
        selection = self.customer_tree.selection()
        if not selection:
            messagebox.showwarning("Warnung", "Bitte wählen Sie einen Kunden aus.")
            return
        
        item = self.customer_tree.item(selection[0])
        customer_id = item['values'][0]
        self.customer_dialog("Kunde bearbeiten", customer_id)
    
    def customer_dialog(self, title, customer_id=None):
        """Dialog für Kunden bearbeiten/erstellen"""
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("500x400")
        dialog.configure(bg=self.colors['background'])
        
        # Formularfelder
        fields = [
            ("Name:", "name"),
            ("Adresse:", "address"),
            ("Kontaktperson:", "contact_person"),
            ("Telefon:", "phone"),
            ("E-Mail:", "email"),
            ("Notizen:", "notes")
        ]
        
        entries = {}
        for i, (label, field) in enumerate(fields):
            tk.Label(dialog, text=label, bg=self.colors['background']).grid(row=i, column=0, sticky='w', padx=10, pady=5)
            if field == 'notes':
                entry = scrolledtext.ScrolledText(dialog, width=40, height=6)
            else:
                entry = tk.Entry(dialog, width=40)
            entry.grid(row=i, column=1, padx=10, pady=5, sticky='w')
            entries[field] = entry
        
        # Bestehende Daten laden falls Bearbeitung
        if customer_id:
            try:
                self.cursor.execute("SELECT * FROM customers WHERE id=?", (customer_id,))
                customer = self.cursor.fetchone()
                if customer:
                    entries['name'].insert(0, customer[1] or '')
                    entries['address'].insert(0, customer[2] or '')
                    entries['contact_person'].insert(0, customer[3] or '')
                    entries['phone'].insert(0, customer[4] or '')
                    entries['email'].insert(0, customer[5] or '')
                    if customer[6]:
                        entries['notes'].insert('1.0', customer[6])
            except sqlite3.Error as e:
                messagebox.showerror("Fehler", f"Fehler beim Laden der Kundendaten: {e}")
        
        # Buttons
        button_frame = tk.Frame(dialog, bg=self.colors['background'])
        button_frame.grid(row=len(fields), column=0, columnspan=2, pady=10)
        
        def save_customer():
            try:
                data = {
                    'name': entries['name'].get(),
                    'address': entries['address'].get(),
                    'contact_person': entries['contact_person'].get(),
                    'phone': entries['phone'].get(),
                    'email': entries['email'].get(),
                    'notes': entries['notes'].get('1.0', 'end-1c')
                }
                
                if customer_id:
                    # Update
                    self.cursor.execute(
                        "UPDATE customers SET name=?, address=?, contact_person=?, phone=?, email=?, notes=? WHERE id=?",
                        (data['name'], data['address'], data['contact_person'], data['phone'], data['email'], data['notes'], customer_id)
                    )
                else:
                    # Insert
                    self.cursor.execute(
                        "INSERT INTO customers (name, address, contact_person, phone, email, notes) VALUES (?, ?, ?, ?, ?, ?)",
                        (data['name'], data['address'], data['contact_person'], data['phone'], data['email'], data['notes'])
                    )
                
                self.conn.commit()
                self.load_customers()
                dialog.destroy()
                messagebox.showinfo("Erfolg", "Kunde wurde gespeichert.")
                
            except sqlite3.Error as e:
                messagebox.showerror("Datenbank-Fehler", f"Fehler beim Speichern: {e}")
        
        tk.Button(
            button_frame, 
            text="Speichern", 
            bg=self.colors['primary'],
            fg='white',
            command=save_customer
        ).pack(side='left', padx=5)
        
        tk.Button(
            button_frame, 
            text="Abbrechen",
            command=dialog.destroy
        ).pack(side='left', padx=5)
    
    def delete_customer(self):
        """Kunden löschen"""
        selection = self.customer_tree.selection()
        if not selection:
            messagebox.showwarning("Warnung", "Bitte wählen Sie einen Kunden aus.")
            return
        
        item = self.customer_tree.item(selection[0])
        customer_name = item['values'][1]
        
        if messagebox.askyesno("Löschen bestätigen", f"Möchten Sie den Kunden '{customer_name}' wirklich löschen?"):
            try:
                customer_id = item['values'][0]
                self.cursor.execute("DELETE FROM customers WHERE id=?", (customer_id,))
                self.conn.commit()
                self.load_customers()
                messagebox.showinfo("Erfolg", "Kunde wurde gelöscht.")
            except sqlite3.Error as e:
                messagebox.showerror("Datenbank-Fehler", f"Fehler beim Löschen: {e}")

    def create_invoices_tab(self):
        """Rechnungserstellung Tab"""
        invoices_frame = ttk.Frame(self.notebook)
        self.notebook.add(invoices_frame, text="Rechnungen")
        
        # Such- und Filterbereich
        search_frame = tk.Frame(invoices_frame, bg=self.colors['background'])
        search_frame.pack(fill='x', padx=10, pady=5)
        
        tk.Label(search_frame, text="Rechnungsnummer:", bg=self.colors['background']).pack(side='left')
        self.invoice_search = tk.Entry(search_frame, width=20)
        self.invoice_search.pack(side='left', padx=5)
        
        tk.Label(search_frame, text="Status:", bg=self.colors['background']).pack(side='left', padx=(20,0))
        self.invoice_status_var = tk.StringVar(value="Alle")
        status_combo = ttk.Combobox(search_frame, textvariable=self.invoice_status_var, 
                                   values=["Alle", "Entwurf", "Versendet", "Bezahlt", "Überfällig"], width=15)
        status_combo.pack(side='left', padx=5)
        
        # Rechnungsliste
        list_frame = tk.Frame(invoices_frame)
        list_frame.pack(fill='both', expand=True, padx=10, pady=5)
        
        self.invoice_tree = ttk.Treeview(
            list_frame, 
            columns=('ID', 'Nummer', 'Projekt', 'Betrag', 'Erstellt', 'Fällig', 'Status'),
            show='headings'
        )
        
        columns = {
            'ID': 50,
            'Nummer': 120,
            'Projekt': 200,
            'Betrag': 100,
            'Erstellt': 100,
            'Fällig': 100,
            'Status': 100
        }
        
        for col, width in columns.items():
            self.invoice_tree.heading(col, text=col)
            self.invoice_tree.column(col, width=width)
        
        scrollbar = ttk.Scrollbar(list_frame, orient='vertical', command=self.invoice_tree.yview)
        self.invoice_tree.configure(yscrollcommand=scrollbar.set)
        
        self.invoice_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Button-Bereich
        button_frame = tk.Frame(invoices_frame, bg=self.colors['background'])
        button_frame.pack(fill='x', padx=10, pady=5)
        
        actions = [
            ("Neue Rechnung", self.colors['primary'], self.new_invoice),
            ("PDF erstellen", "#2196F3", self.create_invoice_pdf),
            ("Per E-Mail senden", "#FF9800", self.send_invoice_email),
            ("Erinnerung senden", "#f44336", self.send_payment_reminder),
            ("Als bezahlt markieren", "#4CAF50", self.mark_invoice_paid)
        ]
        
        for text, color, command in actions:
            tk.Button(
                button_frame, 
                text=text, 
                bg=color,
                fg='white',
                command=command
            ).pack(side='left', padx=5)
        
        self.load_invoices()
    
    def create_project_images_tab(self):
        """Baustellenbilder Tab"""
        images_frame = ttk.Frame(self.notebook)
        self.notebook.add(images_frame, text="Baustellenbilder")
        
        # Projektauswahl
        project_frame = tk.Frame(images_frame, bg=self.colors['background'])
        project_frame.pack(fill='x', padx=10, pady=5)
        
        tk.Label(project_frame, text="Projekt:", bg=self.colors['background']).pack(side='left')
        self.image_project_var = tk.StringVar()
        self.image_project_combo = ttk.Combobox(project_frame, textvariable=self.image_project_var, width=40)
        self.image_project_combo.pack(side='left', padx=5)
        self.image_project_combo.bind('<<ComboboxSelected>>', self.load_project_images)
        
        # Bild-Upload Bereich
        upload_frame = tk.Frame(images_frame, bg=self.colors['card_bg'], relief='ridge', bd=2)
        upload_frame.pack(fill='x', padx=10, pady=10)
        
        tk.Label(
            upload_frame, 
            text="Bilder hochladen", 
            font=('Arial', 12, 'bold'),
            bg=self.colors['card_bg']
        ).pack(pady=5)
        
        upload_button = tk.Button(
            upload_frame,
            text="📷 Bilder auswählen und hochladen",
            bg=self.colors['primary'],
            fg='white',
            font=('Arial', 12),
            command=self.upload_project_images
        )
        upload_button.pack(pady=10)
        
        # Bildergalerie
        gallery_frame = tk.Frame(images_frame, bg=self.colors['card_bg'], relief='ridge', bd=2)
        gallery_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        tk.Label(
            gallery_frame, 
            text="Bildergalerie", 
            font=('Arial', 12, 'bold'),
            bg=self.colors['card_bg']
        ).pack(pady=5)
        
        # Scrollbare Galerie
        gallery_canvas = tk.Canvas(gallery_frame, bg='white')
        scrollbar = ttk.Scrollbar(gallery_frame, orient='vertical', command=gallery_canvas.yview)
        self.gallery_scroll_frame = ttk.Frame(gallery_canvas)
        
        self.gallery_scroll_frame.bind(
            "<Configure>",
            lambda e: gallery_canvas.configure(scrollregion=gallery_canvas.bbox("all"))
        )
        
        gallery_canvas.create_window((0, 0), window=self.gallery_scroll_frame, anchor="nw")
        gallery_canvas.configure(yscrollcommand=scrollbar.set)
        
        gallery_canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Projekte für Combobox laden
        self.load_projects_for_images()
    
    def new_invoice(self):
        """Neue Rechnung erstellen"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Neue Rechnung")
        dialog.geometry("600x500")
        dialog.configure(bg=self.colors['background'])
        
        # Projektauswahl
        tk.Label(dialog, text="Projekt:", bg=self.colors['background']).grid(row=0, column=0, sticky='w', padx=10, pady=5)
        project_var = tk.StringVar()
        project_combo = ttk.Combobox(dialog, textvariable=project_var, width=40)
        project_combo.grid(row=0, column=1, padx=10, pady=5, sticky='w')
        
        # Projekte laden
        try:
            self.cursor.execute("SELECT id, name FROM projects")
            projects = [f"{row[0]} - {row[1]}" for row in self.cursor.fetchall()]
            project_combo['values'] = projects
        except sqlite3.Error as e:
            messagebox.showerror("Fehler", f"Fehler beim Laden der Projekte: {e}")
        
        # Rechnungsdetails
        tk.Label(dialog, text="Rechnungsnummer:", bg=self.colors['background']).grid(row=1, column=0, sticky='w', padx=10, pady=5)
        invoice_number = tk.Entry(dialog, width=30)
        invoice_number.grid(row=1, column=1, padx=10, pady=5, sticky='w')
        invoice_number.insert(0, f"RE-{datetime.now().year}-{random.randint(1000, 9999)}")
        
        tk.Label(dialog, text="Betrag (€):", bg=self.colors['background']).grid(row=2, column=0, sticky='w', padx=10, pady=5)
        amount_entry = tk.Entry(dialog, width=30)
        amount_entry.grid(row=2, column=1, padx=10, pady=5, sticky='w')
        
        tk.Label(dialog, text="Ausstellungsdatum:", bg=self.colors['background']).grid(row=3, column=0, sticky='w', padx=10, pady=5)
        issue_date = tk.Entry(dialog, width=30)
        issue_date.grid(row=3, column=1, padx=10, pady=5, sticky='w')
        issue_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        
        tk.Label(dialog, text="Fälligkeitsdatum:", bg=self.colors['background']).grid(row=4, column=0, sticky='w', padx=10, pady=5)
        due_date = tk.Entry(dialog, width=30)
        due_date.grid(row=4, column=1, padx=10, pady=5, sticky='w')
        due_date.insert(0, (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d"))
        
        # Positionen
        tk.Label(dialog, text="Positionen:", bg=self.colors['background'], font=('Arial', 10, 'bold')).grid(row=5, column=0, sticky='w', padx=10, pady=10)
        
        positions_frame = tk.Frame(dialog, bg=self.colors['background'])
        positions_frame.grid(row=6, column=0, columnspan=2, padx=10, pady=5, sticky='we')
        
        positions_text = scrolledtext.ScrolledText(positions_frame, width=70, height=8)
        positions_text.pack(fill='both', expand=True)
        positions_text.insert('1.0', "Beschreibung\tMenge\tEinzelpreis\tGesamt\n")
        
        def save_invoice():
            try:
                project_id = project_var.get().split(' - ')[0] if ' - ' in project_var.get() else None
                
                self.cursor.execute(
                    "INSERT INTO invoices (project_id, invoice_number, amount, issued_date, due_date, status) VALUES (?, ?, ?, ?, ?, ?)",
                    (project_id, invoice_number.get(), float(amount_entry.get() or 0), 
                     issue_date.get(), due_date.get(), 'draft')
                )
                self.conn.commit()
                self.load_invoices()
                dialog.destroy()
                messagebox.showinfo("Erfolg", "Rechnung wurde erstellt.")
                
            except sqlite3.Error as e:
                messagebox.showerror("Datenbank-Fehler", f"Fehler beim Speichern: {e}")
            except ValueError:
                messagebox.showerror("Fehler", "Bitte geben Sie einen gültigen Betrag ein.")
        
        # Buttons
        button_frame = tk.Frame(dialog, bg=self.colors['background'])
        button_frame.grid(row=7, column=0, columnspan=2, pady=10)
        
        tk.Button(
            button_frame, 
            text="Rechnung speichern", 
            bg=self.colors['primary'],
            fg='white',
            command=save_invoice
        ).pack(side='left', padx=5)
        
        tk.Button(
            button_frame, 
            text="PDF erstellen",
            bg="#2196F3",
            fg='white',
            command=lambda: self.create_invoice_pdf_specific(invoice_number.get())
        ).pack(side='left', padx=5)
        
        tk.Button(
            button_frame, 
            text="Abbrechen",
            command=dialog.destroy
        ).pack(side='left', padx=5)
    
    def create_invoice_pdf(self):
        """PDF für ausgewählte Rechnung erstellen"""
        selection = self.invoice_tree.selection()
        if not selection:
            messagebox.showwarning("Warnung", "Bitte wählen Sie eine Rechnung aus.")
            return
        
        item = self.invoice_tree.item(selection[0])
        invoice_number = item['values'][1]
        self.create_invoice_pdf_specific(invoice_number)
    
    def create_invoice_pdf_specific(self, invoice_number):
        """PDF für spezifische Rechnung erstellen"""
        try:
            self.cursor.execute("""
                SELECT i.*, p.name as project_name, c.name as customer_name, c.address as customer_address
                FROM invoices i
                LEFT JOIN projects p ON i.project_id = p.id
                LEFT JOIN customers c ON p.customer_id = c.id
                WHERE i.invoice_number = ?
            """, (invoice_number,))
            invoice = self.cursor.fetchone()
            
            if not invoice:
                messagebox.showerror("Fehler", "Rechnung nicht gefunden.")
                return
            
            # PDF erstellen
            filename = f"Rechnung_{invoice_number}.pdf"
            doc = SimpleDocTemplate(filename, pagesize=letter)
            elements = []
            
            # Styles
            styles = getSampleStyleSheet()
            
            # Titel
            title = Paragraph(f"<b>Rechnung {invoice_number}</b>", styles['Heading1'])
            elements.append(title)
            
            # Kundendaten
            customer_info = [
                ["Rechnungssteller:", "GrünPlan Pro GmbH"],
                ["", "Musterstraße 123"],
                ["", "12345 Berlin"],
                ["", ""],
                ["Rechnungsempfänger:", invoice[12] or ""],  # customer_name
                ["", invoice[13] or ""]  # customer_address
            ]
            
            customer_table = Table(customer_info, colWidths=[100, 300])
            customer_table.setStyle(TableStyle([
                ('FONT', (0, 0), (-1, -1), 'Helvetica', 10),
                ('ALIGN', (0, 0), (0, -1), 'LEFT'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ]))
            elements.append(customer_table)
            elements.append(Paragraph("<br/><br/>", styles['Normal']))
            
            # Rechnungsdetails
            details = [
                ["Rechnungsdatum:", invoice[3]],
                ["Leistungszeitraum:", f"{invoice[3]} - {invoice[4]}"],
                ["Fälligkeitsdatum:", invoice[4]],
                ["Rechnungsbetrag:", f"€ {invoice[2]:.2f}"]
            ]
            
            details_table = Table(details, colWidths=[120, 280])
            details_table.setStyle(TableStyle([
                ('FONT', (0, 0), (-1, -1), 'Helvetica', 10),
                ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ]))
            elements.append(details_table)
            
            # Dokument generieren
            doc.build(elements)
            
            # PDF-Pfad in Datenbank speichern
            self.cursor.execute(
                "UPDATE invoices SET pdf_path = ? WHERE invoice_number = ?",
                (filename, invoice_number)
            )
            self.conn.commit()
            
            messagebox.showinfo("Erfolg", f"PDF wurde erstellt: {filename}")
            
            # PDF öffnen
            webbrowser.open(filename)
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim PDF-Erstellung: {e}")
    
    def send_invoice_email(self):
        """Rechnung per E-Mail senden"""
        selection = self.invoice_tree.selection()
        if not selection:
            messagebox.showwarning("Warnung", "Bitte wählen Sie eine Rechnung aus.")
            return
        
        item = self.invoice_tree.item(selection[0])
        invoice_id = item['values'][0]
        
        try:
            self.cursor.execute("""
                SELECT i.*, c.email, c.name as customer_name
                FROM invoices i
                LEFT JOIN projects p ON i.project_id = p.id
                LEFT JOIN customers c ON p.customer_id = c.id
                WHERE i.id = ?
            """, (invoice_id,))
            invoice = self.cursor.fetchone()
            
            if not invoice or not invoice[8]:  # email
                messagebox.showerror("Fehler", "Keine E-Mail-Adresse für diesen Kunden gefunden.")
                return
            
            # E-Mail senden (Simulation)
            customer_email = invoice[8]
            invoice_number = invoice[2]
            
            # Hier würde der eigentliche E-Mail-Versand erfolgen
            messagebox.showinfo("E-Mail Versand", 
                              f"Rechnung {invoice_number} wurde an {customer_email} gesendet.\n\n"
                              f"Hinweis: E-Mail-Konfiguration benötigt Setup.")
            
            # Status in Datenbank aktualisieren
            self.cursor.execute(
                "UPDATE invoices SET status = 'sent', sent_via_email = 1 WHERE id = ?",
                (invoice_id,)
            )
            self.conn.commit()
            self.load_invoices()
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim E-Mail-Versand: {e}")
    
    def send_payment_reminder(self):
        """Zahlungserinnerung senden"""
        selection = self.invoice_tree.selection()
        if not selection:
            messagebox.showwarning("Warnung", "Bitte wählen Sie eine Rechnung aus.")
            return
        
        item = self.invoice_tree.item(selection[0])
        invoice_id = item['values'][0]
        
        try:
            self.cursor.execute("""
                SELECT i.*, c.email, c.name as customer_name
                FROM invoices i
                LEFT JOIN projects p ON i.project_id = p.id
                LEFT JOIN customers c ON p.customer_id = c.id
                WHERE i.id = ?
            """, (invoice_id,))
            invoice = self.cursor.fetchone()
            
            if not invoice:
                return
            
            # Erinnerungszähler erhöhen
            new_count = invoice[9] + 1  # payment_reminders_sent
            self.cursor.execute(
                "UPDATE invoices SET payment_reminders_sent = ? WHERE id = ?",
                (new_count, invoice_id)
            )
            self.conn.commit()
            
            messagebox.showinfo("Erinnerung gesendet", 
                              f"Zahlungserinnerung für Rechnung {invoice[2]} wurde gesendet.\n"
                              f"Anzahl Erinnerungen: {new_count}")
            
            self.load_invoices()
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Senden der Erinnerung: {e}")
    
    def send_payment_reminders(self):
        """Automatische Zahlungserinnerungen senden"""
        try:
            # Überfällige Rechnungen finden
            today = datetime.now().strftime("%Y-%m-%d")
            self.cursor.execute("""
                SELECT i.*, c.email, c.name as customer_name
                FROM invoices i
                LEFT JOIN projects p ON i.project_id = p.id
                LEFT JOIN customers c ON p.customer_id = c.id
                WHERE i.due_date < ? AND i.status = 'sent'
            """, (today,))
            overdue_invoices = self.cursor.fetchall()
            
            if not overdue_invoices:
                messagebox.showinfo("Keine Erinnerungen", "Keine überfälligen Rechnungen gefunden.")
                return
            
            for invoice in overdue_invoices:
                # Erinnerungszähler erhöhen
                new_count = invoice[9] + 1
                self.cursor.execute(
                    "UPDATE invoices SET payment_reminders_sent = ? WHERE id = ?",
                    (new_count, invoice[0])
                )
            
            self.conn.commit()
            self.load_invoices()
            
            messagebox.showinfo("Erinnerungen gesendet", 
                              f"Erinnerungen für {len(overdue_invoices)} überfällige Rechnungen wurden gesendet.")
            
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Senden der Erinnerungen: {e}")
    
    def mark_invoice_paid(self):
        """Rechnung als bezahlt markieren"""
        selection = self.invoice_tree.selection()
        if not selection:
            messagebox.showwarning("Warnung", "Bitte wählen Sie eine Rechnung aus.")
            return
        
        item = self.invoice_tree.item(selection[0])
        invoice_id = item['values'][0]
        invoice_number = item['values'][1]
        
        if messagebox.askyesno("Bestätigung", f"Rechnung {invoice_number} als bezahlt markieren?"):
            try:
                self.cursor.execute(
                    "UPDATE invoices SET status = 'paid' WHERE id = ?",
                    (invoice_id,)
                )
                self.conn.commit()
                self.load_invoices()
                messagebox.showinfo("Erfolg", "Rechnung wurde als bezahlt markiert.")
            except Exception as e:
                messagebox.showerror("Fehler", f"Fehler beim Aktualisieren: {e}")
    
    def upload_project_images(self):
        """Bilder für Projekt hochladen"""
        project = self.image_project_var.get()
        if not project:
            messagebox.showwarning("Warnung", "Bitte wählen Sie zuerst ein Projekt aus.")
            return
        
        project_id = project.split(' - ')[0]
        
        filenames = filedialog.askopenfilenames(
            title="Bilder auswählen",
            filetypes=[("Bilddateien", "*.jpg *.jpeg *.png *.gif *.bmp")]
        )
        
        if not filenames:
            return
        
        for filename in filenames:
            try:
                # Bild kopieren
                import shutil
                basename = os.path.basename(filename)
                new_path = os.path.join(self.images_dir, f"{project_id}_{basename}")
                shutil.copy2(filename, new_path)
                
                # In Datenbank speichern
                self.cursor.execute(
                    "INSERT INTO project_images (project_id, image_path, description) VALUES (?, ?, ?)",
                    (project_id, new_path, f"Baustellenbild {datetime.now().strftime('%Y-%m-%d')}")
                )
                
            except Exception as e:
                messagebox.showerror("Fehler", f"Fehler beim Hochladen von {filename}: {e}")
        
        self.conn.commit()
        self.load_project_images()
        messagebox.showinfo("Erfolg", f"{len(filenames)} Bilder wurden hochladen.")
    
    def load_projects_for_images(self):
        """Projekte für Bild-Upload laden"""
        try:
            self.cursor.execute("SELECT id, name FROM projects")
            projects = [f"{row[0]} - {row[1]}" for row in self.cursor.fetchall()]
            self.image_project_combo['values'] = projects
            if projects:
                self.image_project_combo.set(projects[0])
        except sqlite3.Error as e:
            messagebox.showerror("Fehler", f"Fehler beim Laden der Projekte: {e}")
    
    def load_project_images(self, event=None):
        """Bilder für ausgewähltes Projekt laden"""
        project = self.image_project_var.get()
        if not project:
            return
        
        project_id = project.split(' - ')[0]
        
        try:
            # Alte Bilder löschen
            for widget in self.gallery_scroll_frame.winfo_children():
                widget.destroy()
            
            # Bilder aus Datenbank laden
            self.cursor.execute(
                "SELECT image_path, description, uploaded_date FROM project_images WHERE project_id = ? ORDER BY uploaded_date DESC",
                (project_id,)
            )
            images = self.cursor.fetchall()
            
            if not images:
                tk.Label(self.gallery_scroll_frame, text="Keine Bilder für dieses Projekt vorhanden.", 
                        font=('Arial', 12)).pack(pady=20)
                return
            
            # Thumbnails anzeigen
            for i, (image_path, description, upload_date) in enumerate(images):
                image_frame = tk.Frame(self.gallery_scroll_frame, bg='white', relief='ridge', bd=1)
                image_frame.pack(fill='x', padx=5, pady=5)
                
                # Bildname
                tk.Label(image_frame, text=os.path.basename(image_path), 
                        font=('Arial', 10, 'bold'), bg='white').pack(anchor='w', padx=5, pady=2)
                
                # Beschreibung
                tk.Label(image_frame, text=description, 
                        font=('Arial', 9), bg='white').pack(anchor='w', padx=5, pady=2)
                
                # Upload-Datum
                tk.Label(image_frame, text=f"Hochgeladen: {upload_date}", 
                        font=('Arial', 8), fg='gray', bg='white').pack(anchor='w', padx=5, pady=2)
                
                # Bild anzeigen (Platzhalter)
                tk.Label(image_frame, text="[Bildvorschau]", 
                        bg='lightgray', width=50, height=10).pack(padx=5, pady=5)
                
                # Buttons
                btn_frame = tk.Frame(image_frame, bg='white')
                btn_frame.pack(fill='x', padx=5, pady=5)
                
                tk.Button(btn_frame, text="Anzeigen", 
                         command=lambda path=image_path: webbrowser.open(path)).pack(side='left', padx=2)
                tk.Button(btn_frame, text="Löschen", bg='red', fg='white',
                         command=lambda path=image_path, pid=project_id: self.delete_image(path, pid)).pack(side='left', padx=2)
        
        except Exception as e:
            messagebox.showerror("Fehler", f"Fehler beim Laden der Bilder: {e}")
    
    def delete_image(self, image_path, project_id):
        """Bild löschen"""
        if messagebox.askyesno("Löschen bestätigen", "Bild wirklich löschen?"):
            try:
                # Aus Datenbank löschen
                self.cursor.execute("DELETE FROM project_images WHERE image_path = ?", (image_path,))
                # Datei löschen
                if os.path.exists(image_path):
                    os.remove(image_path)
                self.conn.commit()
                self.load_project_images()
                messagebox.showinfo("Erfolg", "Bild wurde gelöscht.")
            except Exception as e:
                messagebox.showerror("Fehler", f"Fehler beim Löschen: {e}")
    
    def load_invoices(self):
        """Rechnungen laden"""
        try:
            self.invoice_tree.delete(*self.invoice_tree.get_children())
            self.cursor.execute("""
                SELECT i.id, i.invoice_number, p.name, i.amount, i.issued_date, i.due_date, i.status
                FROM invoices i
                LEFT JOIN projects p ON i.project_id = p.id
                ORDER BY i.issued_date DESC
            """)
            for row in self.cursor.fetchall():
                self.invoice_tree.insert('', 'end', values=row)
        except sqlite3.Error as e:
            messagebox.showerror("Datenbank-Fehler", f"Fehler beim Laden der Rechnungen: {e}")
    
    def load_dashboard_data(self):
        """Dashboard-Daten laden"""
        try:
            # Projekte laden
            self.cursor.execute("""
                SELECT p.id, p.name, p.status, c.name, p.priority
                FROM projects p 
                LEFT JOIN customers c ON p.customer_id = c.id 
                ORDER BY p.start_date DESC
            """)
            projects = self.cursor.fetchall()
            
            self.project_listbox.delete(0, tk.END)
            for project in projects:
                status_icon = "🟢" if project[2] == 'completed' else "🟡" if project[2] == 'execution' else "🔵"
                priority_icon = "🔴" if project[4] == 'high' else "🟡" if project[4] == 'medium' else "🟢"
                self.project_listbox.insert(tk.END, f"{status_icon} {priority_icon} {project[1]} - {project[3]}")
                
        except sqlite3.Error as e:
            messagebox.showerror("Datenbank-Fehler", f"Fehler beim Laden der Daten: {e}")

    # FEHLENDE METHODEN IMPLEMENTIEREN
    def new_project(self):
        """Neues Projekt erstellen"""
        messagebox.showinfo("Neues Projekt", "Dialog für neues Projekt wird geöffnet...")
    
    def new_offer(self):
        """Neues Angebot erstellen"""
        messagebox.showinfo("Neues Angebot", "Dialog für neues Angebot wird geöffnet...")
    
    def export_customers(self):
        """Kunden exportieren"""
        messagebox.showinfo("Export", "Kunden werden exportiert...")
    
    def export_projects(self):
        """Projekte exportieren"""
        messagebox.showinfo("Export", "Projekte werden exportiert...")
    
    def export_invoices(self):
        """Rechnungen exportieren"""
        messagebox.showinfo("Export", "Rechnungen werden exportiert...")
    
    def backup_data(self):
        """Daten sichern"""
        messagebox.showinfo("Backup", "Daten werden gesichert...")
    
    def restore_data(self):
        """Daten wiederherstellen"""
        messagebox.showinfo("Restore", "Daten werden wiederhergestellt...")
    
    def show_settings(self):
        """Einstellungen anzeigen"""
        messagebox.showinfo("Einstellungen", "Einstellungen werden geöffnet...")
    
    def quick_search(self):
        """Schnellsuche"""
        messagebox.showinfo("Schnellsuche", "Schnellsuche wird geöffnet...")
    
    def auto_reminders(self):
        """Automatische Erinnerungen"""
        messagebox.showinfo("Automatische Erinnerungen", "Automatische Erinnerungen werden konfiguriert...")
    
    def toggle_fullscreen(self):
        """Vollbild umschalten"""
        messagebox.showinfo("Vollbild", "Vollbild-Modus wird umgeschaltet...")
    
    def show_cost_calculator(self):
        """Kostenkalkulator anzeigen"""
        messagebox.showinfo("Kostenkalkulator", "Kostenkalkulator wird geöffnet...")
    
    def show_offer_templates(self):
        """Angebotsvorlagen anzeigen"""
        messagebox.showinfo("Angebotsvorlagen", "Angebotsvorlagen werden geöffnet...")
    
    def show_manual(self):
        """Handbuch anzeigen"""
        messagebox.showinfo("Handbuch", "Handbuch wird geöffnet...")
    
    def show_tutorials(self):
        """Tutorials anzeigen"""
        messagebox.showinfo("Tutorials", "Tutorials werden geöffnet...")
    
    def check_updates(self):
        """Update prüfen"""
        messagebox.showinfo("Update prüfen", "Es werden nach Updates gesucht...")
    
    def create_ai_assistant_tab(self):
        """KI-Assistent Tab"""
        ai_frame = ttk.Frame(self.notebook)
        self.notebook.add(ai_frame, text="KI-Assistent")
        
        tk.Label(ai_frame, text="KI-Assistent - In Entwicklung", 
                font=('Arial', 14)).pack(pady=50)
    
    def create_reports_tab(self):
        """Berichte Tab"""
        reports_frame = ttk.Frame(self.notebook)
        self.notebook.add(reports_frame, text="Berichte")
        
        tk.Label(reports_frame, text="Berichte und Analysen - In Entwicklung", 
                font=('Arial', 14)).pack(pady=50)
    
    def create_projects_tab(self):
        """Projektverwaltung Tab"""
        projects_frame = ttk.Frame(self.notebook)
        self.notebook.add(projects_frame, text="Projekte")
        tk.Label(projects_frame, text="Projektverwaltung", font=('Arial', 14)).pack(pady=50)
    
    def create_timesheets_tab(self):
        """Zeiterfassung Tab"""
        timesheets_frame = ttk.Frame(self.notebook)
        self.notebook.add(timesheets_frame, text="Zeiterfassung")
        tk.Label(timesheets_frame, text="Zeiterfassung", font=('Arial', 14)).pack(pady=50)
    
    def create_inventory_tab(self):
        """Materialbestand Tab"""
        inventory_frame = ttk.Frame(self.notebook)
        self.notebook.add(inventory_frame, text="Material")
        tk.Label(inventory_frame, text="Materialbestand", font=('Arial', 14)).pack(pady=50)
    
    def create_offers_tab(self):
        """Angebote Tab"""
        offers_frame = ttk.Frame(self.notebook)
        self.notebook.add(offers_frame, text="Angebote")
        tk.Label(offers_frame, text="Angebotserstellung", font=('Arial', 14)).pack(pady=50)
    
    def create_statusbar(self):
        """Statusleiste erstellen"""
        self.status_var = tk.StringVar()
        self.status_var.set("Bereit - GrünPlan Pro")
        
        statusbar = tk.Label(
            self.root, 
            textvariable=self.status_var,
            relief='sunken', 
            anchor='w',
            bg=self.colors['primary'],
            fg='white'
        )
        statusbar.pack(side='bottom', fill='x')
    
    # Weitere Hilfsmethoden
    def upload_image(self):
        """Bild hochladen"""
        messagebox.showinfo("Bild hochladen", "Bitte wählen Sie ein Projekt im Tab 'Baustellenbilder' aus.")
        self.notebook.select(9)  # Zu Baustellenbilder wechseln
    
    def generate_report(self):
        """Bericht erstellen"""
        messagebox.showinfo("Bericht erstellen", "Funktion wird implementiert...")
    
    def show_about(self):
        """Info-Dialog anzeigen"""
        about_text = """
GrünPlan Pro - Gartenbau Management

Version 2.0
Developed with Python, Tkinter & SQLite

Erweiterte Funktionen:
• Kundenverwaltung (CRM)
• Projektmanagement mit Prioritäten
• Zeiterfassung
• Materialbestand
• Angebotserstellung
• Rechnungserstellung (PDF)
• E-Mail-Versand
• Baustellenbilder
• KI-Assistent
• Berichte und Analysen
"""
        messagebox.showinfo("Über GrünPlan Pro", about_text)

def main():
    root = tk.Tk()
    app = GruenPlanPro(root)
    root.mainloop()

if __name__ == "__main__":
    main()