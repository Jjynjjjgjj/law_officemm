# -*- coding: utf-8 -*-
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
import subprocess
import platform
from datetime import datetime
import csv
import shutil

DB_PATH = "law_office.db"

# ----------------------------
# Helpers: اتصال بقاعدة البيانات
# ----------------------------
def get_conn():
    conn = sqlite3.connect(DB_PATH, timeout=10, detect_types=sqlite3.PARSE_DECLTYPES|sqlite3.PARSE_COLNAMES)
    return conn

def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT,
        address TEXT,
        created_date TEXT
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS cases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id INTEGER,
        case_number TEXT,
        type TEXT,
        description TEXT,
        status TEXT,
        created_date TEXT,
        FOREIGN KEY (client_id) REFERENCES clients(id)
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id INTEGER,
        case_id INTEGER,
        file_path TEXT,
        upload_date TEXT,
        FOREIGN KEY (client_id) REFERENCES clients(id),
        FOREIGN KEY (case_id) REFERENCES cases(id)
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        case_id INTEGER,
        session_date TEXT,
        notes TEXT,
        created_date TEXT,
        FOREIGN KEY (case_id) REFERENCES cases(id)
    )
    """)

    # إنشاء فهارس لتحسين الأداء
    c.execute("CREATE INDEX IF NOT EXISTS idx_clients_name ON clients(name)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_cases_number ON cases(case_number)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_sessions_date ON sessions(session_date)")
    
    conn.commit()
    conn.close()

init_db()

# ----------------------------
# Utility functions
# ----------------------------
def today_str():
    return datetime.now().strftime("%Y-%m-%d")

def validate_date_yyyy_mm_dd(s):
    try:
        datetime.strptime(s, "%Y-%m-%d")
        return True
    except Exception:
        return False

def open_file(path):
    try:
        if platform.system() == "Windows":
            os.startfile(path)
        elif platform.system() == "Darwin":
            subprocess.call(("open", path))
        else:
            subprocess.call(("xdg-open", path))
    except Exception as e:
        messagebox.showerror("خطأ", f"تعذر فتح الملف: {e}")

# ----------------------------
# Main Application
# ----------------------------
class LawOfficeApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("نظام إدارة مكتب المحاماة")
        self.geometry("1200x800")
        self.minsize(1000, 600)
        self.state('zoomed')  # Start maximized

        # Center the window
        self.center_window()
        
        # Create menu
        self.create_menu()
        
        # Create notebook (tabs)
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(expand=True, fill="both", padx=10, pady=10)
        
        # Create frames for each section
        self.dashboard_frame = DashboardFrame(self.notebook)
        self.clients_frame = ClientsFrame(self.notebook)
        self.cases_frame = CasesFrame(self.notebook)
        self.sessions_frame = SessionsFrame(self.notebook)
        self.documents_frame = DocumentsFrame(self.notebook)
        self.search_frame = SearchFrame(self.notebook)
        
        # Add frames to notebook
        self.notebook.add(self.dashboard_frame, text="📊 لوحة التحكم")
        self.notebook.add(self.clients_frame, text="👤 الموكلين")
        self.notebook.add(self.cases_frame, text="📂 القضايا")
        self.notebook.add(self.sessions_frame, text="⚖️ الجلسات")
        self.notebook.add(self.documents_frame, text="📑 المستندات")
        self.notebook.add(self.search_frame, text="🔍 البحث")
        
        # Bind notebook change event
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)
        
        # Show dashboard by default
        self.notebook.select(0)
        
    def center_window(self):
        """Center the window on the screen"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
        
    def create_menu(self):
        menubar = tk.Menu(self)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="نسخ احتياطي", command=self.backup_database)
        file_menu.add_separator()
        file_menu.add_command(label="خروج", command=self.on_closing)
        menubar.add_cascade(label="الملف", menu=file_menu)
        
        # Data menu
        data_menu = tk.Menu(menubar, tearoff=0)
        data_menu.add_command(label="تحديث البيانات", command=self.refresh_all)
        menubar.add_cascade(label="البيانات", menu=data_menu)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="حول النظام", command=self.show_about)
        menubar.add_cascade(label="مساعدة", menu=help_menu)
        
        self.config(menu=menubar)
        
    def on_tab_changed(self, event):
        current_tab = self.notebook.index(self.notebook.select())
        if current_tab == 0:  # Dashboard tab
            self.dashboard_frame.refresh()
        elif current_tab == 1:  # Clients tab
            self.clients_frame.load_clients()
        elif current_tab == 2:  # Cases tab
            self.cases_frame.load_cases()
        elif current_tab == 3:  # Sessions tab
            self.sessions_frame.load_sessions()
        elif current_tab == 4:  # Documents tab
            self.documents_frame.load_documents()
            
    def refresh_all(self):
        self.dashboard_frame.refresh()
        self.clients_frame.load_clients()
        self.cases_frame.load_cases()
        self.sessions_frame.load_sessions()
        self.documents_frame.load_documents()
        messagebox.showinfo("تم", "تم تحديث جميع البيانات")
        
    def backup_database(self):
        if not os.path.exists(DB_PATH):
            messagebox.showerror("خطأ", "ملف قاعدة البيانات غير موجود")
            return
        dest = filedialog.asksaveasfilename(
            defaultextension=".db",
            filetypes=[("SQLite DB", "*.db")],
            initialfile=f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        )
        if not dest:
            return
        try:
            shutil.copy2(DB_PATH, dest)
            messagebox.showinfo("تم", f"تم إنشاء نسخة احتياطية: {dest}")
        except Exception as e:
            messagebox.showerror("خطأ", f"فشل النسخ الاحتياطي: {e}")
            
    def show_about(self):
        about_text = """
        نظام إدارة مكتب المحاماة
        
        إصدار: 2.0
        تاريخ الإصدار: 2023
        
        نظام متكامل لإدارة:
        - بيانات الموكلين
        - معلومات القضايا
        - جلسات المحكمة
        - المستندات والملفات
        
        تم تطويره بلغة Python باستخدام واجهة Tkinter
        """
        messagebox.showinfo("حول النظام", about_text)
        
    def on_closing(self):
        if messagebox.askokcancel("خروج", "هل أنت متأكد من أنك تريد الخروج؟"):
            self.destroy()

# ----------------------------
# Dashboard Frame
# ----------------------------
class DashboardFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.configure(bg="white")
        
        # Title
        title_label = tk.Label(self, text="لوحة التحكم", font=("Arial", 18, "bold"), bg="white")
        title_label.pack(pady=20)
        
        # Statistics frame
        stats_frame = tk.LabelFrame(self, text="إحصائيات", font=("Arial", 12, "bold"), bg="white")
        stats_frame.pack(fill="x", padx=20, pady=10)
        
        # Get statistics
        total_clients = self.get_statistic("SELECT COUNT(*) FROM clients")
        total_cases = self.get_statistic("SELECT COUNT(*) FROM cases")
        active_cases = self.get_statistic("SELECT COUNT(*) FROM cases WHERE status != 'منتهية' AND status != 'ملغاة'")
        upcoming_sessions = self.get_statistic("SELECT COUNT(*) FROM sessions WHERE date(session_date) >= date('now') AND date(session_date) <= date('now', '+30 days')")
        
        # Display statistics
        stats_text = f"""
        إجمالي الموكلين: {total_clients}
        إجمالي القضايا: {total_cases}
        القضايا النشطة: {active_cases}
        الجلسات القادمة: {upcoming_sessions}
        """
        stats_label = tk.Label(stats_frame, text=stats_text, font=("Arial", 12), justify="right", bg="white")
        stats_label.pack(pady=10)
        
        # Upcoming sessions frame
        sessions_frame = tk.LabelFrame(self, text="الجلسات القادمة خلال 30 يوم", font=("Arial", 12, "bold"), bg="white")
        sessions_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Treeview for upcoming sessions
        columns = ("case_number", "client", "session_date", "notes")
        self.tree = ttk.Treeview(sessions_frame, columns=columns, show="headings", height=8)
        
        for col, text in zip(columns, ("رقم القضية", "الموكل", "تاريخ الجلسة", "ملاحظات")):
            self.tree.heading(col, text=text)
            self.tree.column(col, width=150)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(sessions_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        scrollbar.pack(side="right", fill="y")
        
        # Load data
        self.refresh()
        
    def get_statistic(self, query):
        try:
            conn = get_conn()
            c = conn.cursor()
            c.execute(query)
            result = c.fetchone()
            conn.close()
            return result[0] if result else 0
        except sqlite3.Error:
            return 0
            
    def refresh(self):
        # Clear existing data
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Load upcoming sessions (next 30 days)
        conn = get_conn()
        c = conn.cursor()
        c.execute("""
            SELECT cases.case_number, clients.name, sessions.session_date, sessions.notes
            FROM sessions
            JOIN cases ON sessions.case_id = cases.id
            LEFT JOIN clients ON cases.client_id = clients.id
            WHERE date(sessions.session_date) >= date('now') 
            AND date(sessions.session_date) <= date('now', '+30 days')
            ORDER BY sessions.session_date
        """)
        
        sessions = c.fetchall()
        for session in sessions:
            self.tree.insert("", "end", values=session)
        conn.close()

# ----------------------------
# Clients Management
# ----------------------------
class ClientsFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.configure(bg="white")
        
        header = tk.Frame(self, bg="white")
        header.pack(fill="x", pady=10, padx=10)
        
        tk.Label(header, text="إدارة الموكلين", font=("Arial", 16, "bold"), bg="white").pack(side="left")
        
        # Buttons frame
        buttons_frame = tk.Frame(header, bg="white")
        buttons_frame.pack(side="right")
        
        tk.Button(buttons_frame, text="➕ إضافة", command=self.add_client, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="✏️ تعديل", command=self.edit_client, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="🗑️ حذف", command=self.delete_client, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="⬇️ تصدير", command=self.export_csv, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="🔄 تحديث", command=self.load_clients, width=10).pack(side="left", padx=5)
        
        # Search frame
        search_frame = tk.Frame(self, bg="white")
        search_frame.pack(fill="x", padx=10, pady=5)
        
        tk.Label(search_frame, text="بحث:", bg="white").pack(side="right", padx=5)
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side="right", padx=5)
        search_entry.bind("<KeyRelease>", self.search_clients)
        
        # Treeview
        tree_frame = tk.Frame(self)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        columns = ("id", "name", "phone", "address", "created_date")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=20)
        
        # Set column headings and widths
        col_widths = [50, 200, 120, 250, 100]
        headings = ["ID", "الاسم", "الهاتف", "العنوان", "تاريخ الإضافة"]
        
        for i, (col, heading) in enumerate(zip(columns, headings)):
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=col_widths[i], anchor="center" if i == 0 else "w")
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Bind double click to edit
        self.tree.bind("<Double-1>", self.on_double_click)
        
        # Load data
        self.load_clients()
        
    def load_clients(self):
        # Clear current data
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Get data from database
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT id, name, phone, address, created_date FROM clients ORDER BY id DESC")
        clients = c.fetchall()
        
        # Add to treeview
        for client in clients:
            self.tree.insert("", "end", values=client)
        conn.close()
        
    def search_clients(self, event):
        query = self.search_var.get()
        if not query:
            self.load_clients()
            return
            
        # Clear current data
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Search in database
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT id, name, phone, address, created_date FROM clients WHERE name LIKE ? OR phone LIKE ? OR address LIKE ? ORDER BY id DESC", 
                 (f'%{query}%', f'%{query}%', f'%{query}%'))
        clients = c.fetchall()
        
        # Add to treeview
        for client in clients:
            self.tree.insert("", "end", values=client)
        conn.close()
        
    def on_double_click(self, event):
        self.edit_client()
        
    def add_client(self):
        ClientForm(self, mode="add", refresh_callback=self.load_clients)
        
    def edit_client(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("تحذير", "يرجى اختيار موكل للتعديل")
            return
            
        client_id = self.tree.item(selected[0])['values'][0]
        ClientForm(self, mode="edit", client_id=client_id, refresh_callback=self.load_clients)
        
    def delete_client(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("تحذير", "يرجى اختيار موكل للحذف")
            return
            
        client_id = self.tree.item(selected[0])['values'][0]
        client_name = self.tree.item(selected[0])['values'][1]
        
        # Check if client has cases
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM cases WHERE client_id=?", (client_id,))
        case_count = c.fetchone()[0]
        conn.close()
        
        if case_count > 0:
            messagebox.showerror("خطأ", f"لا يمكن حذف الموكل '{client_name}' لأنه مرتبط بـ {case_count} قضية")
            return
            
        if messagebox.askyesno("تأكيد الحذف", f"هل أنت متأكد من حذف الموكل '{client_name}'؟"):
            try:
                conn = get_conn()
                c = conn.cursor()
                c.execute("DELETE FROM clients WHERE id=?", (client_id,))
                conn.commit()
                conn.close()
                self.load_clients()
                messagebox.showinfo("نجاح", "تم حذف الموكل بنجاح")
            except sqlite3.Error as e:
                messagebox.showerror("خطأ في قاعدة البيانات", f"حدث خطأ أثناء حذف البيانات: {str(e)}")
                
    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
            
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT id, name, phone, address, created_date FROM clients")
        clients = c.fetchall()
        conn.close()
        
        try:
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(['ID', 'الاسم', 'الهاتف', 'العنوان', 'تاريخ الإضافة'])
                writer.writerows(clients)
            messagebox.showinfo("نجاح", "تم تصدير البيانات بنجاح")
        except Exception as e:
            messagebox.showerror("خطأ", f"فشل التصدير: {str(e)}")

# ----------------------------
# Client Form
# ----------------------------
class ClientForm(tk.Toplevel):
    def __init__(self, parent, mode="add", client_id=None, refresh_callback=None):
        super().__init__(parent)
        self.mode = mode
        self.client_id = client_id
        self.refresh_callback = refresh_callback
        
        self.title("إضافة موكل جديد" if mode == "add" else "تعديل بيانات الموكل")
        self.geometry("500x400")
        self.transient(parent)
        self.grab_set()
        
        # Center the window
        self.center_window()
        
        # Form fields
        tk.Label(self, text="الاسم:*", font=("Arial", 10)).grid(row=0, column=0, padx=10, pady=10, sticky="e")
        self.name_var = tk.StringVar()
        name_entry = tk.Entry(self, textvariable=self.name_var, width=40, font=("Arial", 10))
        name_entry.grid(row=0, column=1, padx=10, pady=10, sticky="w")
        
        tk.Label(self, text="الهاتف:", font=("Arial", 10)).grid(row=1, column=0, padx=10, pady=10, sticky="e")
        self.phone_var = tk.StringVar()
        phone_entry = tk.Entry(self, textvariable=self.phone_var, width=40, font=("Arial", 10))
        phone_entry.grid(row=1, column=1, padx=10, pady=10, sticky="w")
        
        tk.Label(self, text="العنوان:", font=("Arial", 10)).grid(row=2, column=0, padx=10, pady=10, sticky="e")
        self.address_var = tk.StringVar()
        address_entry = tk.Entry(self, textvariable=self.address_var, width=40, font=("Arial", 10))
        address_entry.grid(row=2, column=1, padx=10, pady=10, sticky="w")
        
        # Buttons
        button_frame = tk.Frame(self)
        button_frame.grid(row=3, column=0, columnspan=2, pady=20)
        
        tk.Button(button_frame, text="حفظ", command=self.save, width=10).pack(side="left", padx=10)
        tk.Button(button_frame, text="إلغاء", command=self.destroy, width=10).pack(side="left", padx=10)
        
        # Load data if in edit mode
        if mode == "edit" and client_id:
            self.load_data()
            
    def center_window(self):
        """Center the window on the screen"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
            
    def load_data(self):
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT name, phone, address FROM clients WHERE id=?", (self.client_id,))
        client = c.fetchone()
        conn.close()
        
        if client:
            self.name_var.set(client[0])
            self.phone_var.set(client[1] or "")
            self.address_var.set(client[2] or "")
            
    def save(self):
        name = self.name_var.get().strip()
        phone = self.phone_var.get().strip()
        address = self.address_var.get().strip()
        
        if not name:
            messagebox.showerror("خطأ", "يرجى إدخال اسم الموكل")
            return
            
        try:
            conn = get_conn()
            c = conn.cursor()
            
            if self.mode == "add":
                c.execute("INSERT INTO clients (name, phone, address, created_date) VALUES (?, ?, ?, ?)",
                         (name, phone, address, today_str()))
            else:
                c.execute("UPDATE clients SET name=?, phone=?, address=? WHERE id=?",
                         (name, phone, address, self.client_id))
                
            conn.commit()
            conn.close()
            
            if self.refresh_callback:
                self.refresh_callback()
                
            self.destroy()
            messagebox.showinfo("نجاح", "تم حفظ البيانات بنجاح")
            
        except sqlite3.Error as e:
            messagebox.showerror("خطأ في قاعدة البيانات", f"حدث خطأ أثناء حفظ البيانات: {str(e)}")

# ----------------------------
# Cases Management
# ----------------------------
class CasesFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.configure(bg="white")
        
        header = tk.Frame(self, bg="white")
        header.pack(fill="x", pady=10, padx=10)
        
        tk.Label(header, text="إدارة القضايا", font=("Arial", 16, "bold"), bg="white").pack(side="left")
        
        # Buttons frame
        buttons_frame = tk.Frame(header, bg="white")
        buttons_frame.pack(side="right")
        
        tk.Button(buttons_frame, text="➕ إضافة", command=self.add_case, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="✏️ تعديل", command=self.edit_case, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="🗑️ حذف", command=self.delete_case, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="⬇️ تصدير", command=self.export_csv, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="🔄 تحديث", command=self.load_cases, width=10).pack(side="left", padx=5)
        
        # Search frame
        search_frame = tk.Frame(self, bg="white")
        search_frame.pack(fill="x", padx=10, pady=5)
        
        tk.Label(search_frame, text="بحث:", bg="white").pack(side="right", padx=5)
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side="right", padx=5)
        search_entry.bind("<KeyRelease>", self.search_cases)
        
        # Treeview
        tree_frame = tk.Frame(self)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        columns = ("id", "client", "case_number", "type", "description", "status", "created_date")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=20)
        
        # Set column headings and widths
        col_widths = [50, 150, 120, 120, 200, 100, 100]
        headings = ["ID", "الموكل", "رقم القضية", "النوع", "الوصف", "الحالة", "تاريخ الإنشاء"]
        
        for i, (col, heading) in enumerate(zip(columns, headings)):
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=col_widths[i], anchor="center" if i == 0 else "w")
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Bind double click to edit
        self.tree.bind("<Double-1>", self.on_double_click)
        
        # Load data
        self.load_cases()
        
    def load_cases(self):
        # Clear current data
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Get data from database
        conn = get_conn()
        c = conn.cursor()
        c.execute("""
            SELECT cases.id, clients.name, cases.case_number, cases.type, 
                   cases.description, cases.status, cases.created_date
            FROM cases
            LEFT JOIN clients ON cases.client_id = clients.id
            ORDER BY cases.id DESC
        """)
        cases = c.fetchall()
        
        # Add to treeview
        for case in cases:
            self.tree.insert("", "end", values=case)
        conn.close()
        
    def search_cases(self, event):
        query = self.search_var.get()
        if not query:
            self.load_cases()
            return
            
        # Clear current data
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Search in database
        conn = get_conn()
        c = conn.cursor()
        c.execute("""
            SELECT cases.id, clients.name, cases.case_number, cases.type, 
                   cases.description, cases.status, cases.created_date
            FROM cases
            LEFT JOIN clients ON cases.client_id = clients.id
            WHERE cases.case_number LIKE ? OR clients.name LIKE ? OR cases.type LIKE ? 
            OR cases.description LIKE ? OR cases.status LIKE ?
            ORDER BY cases.id DESC
        """, (f'%{query}%', f'%{query}%', f'%{query}%', f'%{query}%', f'%{query}%'))
        
        cases = c.fetchall()
        
        # Add to treeview
        for case in cases:
            self.tree.insert("", "end", values=case)
        conn.close()
        
    def on_double_click(self, event):
        self.edit_case()
        
    def add_case(self):
        CaseForm(self, mode="add", refresh_callback=self.load_cases)
        
    def edit_case(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("تحذير", "يرجى اختيار قضية للتعديل")
            return
            
        case_id = self.tree.item(selected[0])['values'][0]
        CaseForm(self, mode="edit", case_id=case_id, refresh_callback=self.load_cases)
        
    def delete_case(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("تحذير", "يرجى اختيار قضية للحذف")
            return
            
        case_id = self.tree.item(selected[0])['values'][0]
        case_number = self.tree.item(selected[0])['values'][2]
        
        # Check if case has sessions or documents
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM sessions WHERE case_id=?", (case_id,))
        session_count = c.fetchone()[0]
        
        c.execute("SELECT COUNT(*) FROM documents WHERE case_id=?", (case_id,))
        document_count = c.fetchone()[0]
        conn.close()
        
        if session_count > 0 or document_count > 0:
            messagebox.showerror("خطأ", f"لا يمكن حذف القضية '{case_number}' لأنها مرتبطة بجلسات أو مستندات")
            return
            
        if messagebox.askyesno("تأكيد الحذف", f"هل أنت متأكد من حذف القضية '{case_number}'؟"):
            try:
                conn = get_conn()
                c = conn.cursor()
                c.execute("DELETE FROM cases WHERE id=?", (case_id,))
                conn.commit()
                conn.close()
                self.load_cases()
                messagebox.showinfo("نجاح", "تم حذف القضية بنجاح")
            except sqlite3.Error as e:
                messagebox.showerror("خطأ في قاعدة البيانات", f"حدث خطأ أثناء حذف البيانات: {str(e)}")
                
    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
            
        conn = get_conn()
        c = conn.cursor()
        c.execute("""
            SELECT cases.id, clients.name, cases.case_number, cases.type, 
                   cases.description, cases.status, cases.created_date
            FROM cases
            LEFT JOIN clients ON cases.client_id = clients.id
        """)
        cases = c.fetchall()
        conn.close()
        
        try:
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(['ID', 'الموكل', 'رقم القضية', 'النوع', 'الوصف', 'الحالة', 'تاريخ الإنشاء'])
                writer.writerows(cases)
            messagebox.showinfo("نجاح", "تم تصدير البيانات بنجاح")
        except Exception as e:
            messagebox.showerror("خطأ", f"فشل التصدير: {str(e)}")

# ----------------------------
# Case Form
# ----------------------------
class CaseForm(tk.Toplevel):
    def __init__(self, parent, mode="add", case_id=None, refresh_callback=None):
        super().__init__(parent)
        self.mode = mode
        self.case_id = case_id
        self.refresh_callback = refresh_callback
        
        self.title("إضافة قضية جديدة" if mode == "add" else "تعديل بيانات القضية")
        self.geometry("600x500")
        self.transient(parent)
        self.grab_set()
        
        # Center the window
        self.center_window()
        
        # Get clients for dropdown
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT id, name FROM clients ORDER BY name")
        clients = c.fetchall()
        conn.close()
        
        self.client_options = {f"{client[0]} - {client[1]}": client[0] for client in clients}
        
        # Form fields
        tk.Label(self, text="الموكل:*", font=("Arial", 10)).grid(row=0, column=0, padx=10, pady=10, sticky="e")
        self.client_var = tk.StringVar()
        client_dropdown = ttk.Combobox(self, textvariable=self.client_var, values=list(self.client_options.keys()), state="readonly", width=37)
        client_dropdown.grid(row=0, column=1, padx=10, pady=10, sticky="w")
        
        tk.Label(self, text="رقم القضية:*", font=("Arial", 10)).grid(row=1, column=0, padx=10, pady=10, sticky="e")
        self.case_number_var = tk.StringVar()
        case_number_entry = tk.Entry(self, textvariable=self.case_number_var, width=40, font=("Arial", 10))
        case_number_entry.grid(row=1, column=1, padx=10, pady=10, sticky="w")
        
        tk.Label(self, text="نوع القضية:", font=("Arial", 10)).grid(row=2, column=0, padx=10, pady=10, sticky="e")
        self.type_var = tk.StringVar()
        type_entry = tk.Entry(self, textvariable=self.type_var, width=40, font=("Arial", 10))
        type_entry.grid(row=2, column=1, padx=10, pady=10, sticky="w")
        
        tk.Label(self, text="الوصف:", font=("Arial", 10)).grid(row=3, column=0, padx=10, pady=10, sticky="e")
        self.description_var = tk.StringVar()
        description_entry = tk.Entry(self, textvariable=self.description_var, width=40, font=("Arial", 10))
        description_entry.grid(row=3, column=1, padx=10, pady=10, sticky="w")
        
        tk.Label(self, text="الحالة:*", font=("Arial", 10)).grid(row=4, column=0, padx=10, pady=10, sticky="e")
        self.status_var = tk.StringVar()
        status_dropdown = ttk.Combobox(self, textvariable=self.status_var, values=["جديدة", "جارية", "منتهية", "ملغاة"], state="readonly", width=37)
        status_dropdown.grid(row=4, column=1, padx=10, pady=10, sticky="w")
        status_dropdown.set("جديدة")
        
        # Buttons
        button_frame = tk.Frame(self)
        button_frame.grid(row=5, column=0, columnspan=2, pady=20)
        
        tk.Button(button_frame, text="حفظ", command=self.save, width=10).pack(side="left", padx=10)
        tk.Button(button_frame, text="إلغاء", command=self.destroy, width=10).pack(side="left", padx=10)
        
        # Load data if in edit mode
        if mode == "edit" and case_id:
            self.load_data()
            
    def center_window(self):
        """Center the window on the screen"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
            
    def load_data(self):
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT client_id, case_number, type, description, status FROM cases WHERE id=?", (self.case_id,))
        case = c.fetchone()
        conn.close()
        
        if case:
            client_id, case_number, case_type, description, status = case
            
            # Find client display text
            for display_text, cid in self.client_options.items():
                if cid == client_id:
                    self.client_var.set(display_text)
                    break
                    
            self.case_number_var.set(case_number or "")
            self.type_var.set(case_type or "")
            self.description_var.set(description or "")
            self.status_var.set(status or "")
            
    def save(self):
        client_display = self.client_var.get().strip()
        case_number = self.case_number_var.get().strip()
        case_type = self.type_var.get().strip()
        description = self.description_var.get().strip()
        status = self.status_var.get().strip()
        
        if not client_display or not case_number or not status:
            messagebox.showerror("خطأ", "يرجى إدخال جميع الحقول المطلوبة (الموكل، رقم القضية، الحالة)")
            return
            
        client_id = self.client_options.get(client_display)
        if not client_id:
            messagebox.showerror("خطأ", "يرجى اختيار موكل صحيح من القائمة")
            return
            
        try:
            conn = get_conn()
            c = conn.cursor()
            
            if self.mode == "add":
                c.execute("INSERT INTO cases (client_id, case_number, type, description, status, created_date) VALUES (?, ?, ?, ?, ?, ?)",
                         (client_id, case_number, case_type, description, status, today_str()))
            else:
                c.execute("UPDATE cases SET client_id=?, case_number=?, type=?, description=?, status=? WHERE id=?",
                         (client_id, case_number, case_type, description, status, self.case_id))
                
            conn.commit()
            conn.close()
            
            if self.refresh_callback:
                self.refresh_callback()
                
            self.destroy()
            messagebox.showinfo("نجاح", "تم حفظ البيانات بنجاح")
            
        except sqlite3.Error as e:
            messagebox.showerror("خطأ في قاعدة البيانات", f"حدث خطأ أثناء حفظ البيانات: {str(e)}")

# ----------------------------
# Sessions Management
# ----------------------------
class SessionsFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.configure(bg="white")
        
        header = tk.Frame(self, bg="white")
        header.pack(fill="x", pady=10, padx=10)
        
        tk.Label(header, text="إدارة الجلسات", font=("Arial", 16, "bold"), bg="white").pack(side="left")
        
        # Buttons frame
        buttons_frame = tk.Frame(header, bg="white")
        buttons_frame.pack(side="right")
        
        tk.Button(buttons_frame, text="➕ إضافة", command=self.add_session, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="✏️ تعديل", command=self.edit_session, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="🗑️ حذف", command=self.delete_session, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="⬇️ تصدير", command=self.export_csv, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="🔄 تحديث", command=self.load_sessions, width=10).pack(side="left", padx=5)
        
        # Search frame
        search_frame = tk.Frame(self, bg="white")
        search_frame.pack(fill="x", padx=10, pady=5)
        
        tk.Label(search_frame, text="بحث:", bg="white").pack(side="right", padx=5)
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side="right", padx=5)
        search_entry.bind("<KeyRelease>", self.search_sessions)
        
        # Treeview
        tree_frame = tk.Frame(self)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        columns = ("id", "case_number", "client", "session_date", "notes", "created_date")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=20)
        
        # Set column headings and widths
        col_widths = [50, 120, 150, 120, 200, 100]
        headings = ["ID", "رقم القضية", "الموكل", "تاريخ الجلسة", "ملاحظات", "تاريخ الإدخال"]
        
        for i, (col, heading) in enumerate(zip(columns, headings)):
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=col_widths[i], anchor="center" if i == 0 else "w")
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Bind double click to edit
        self.tree.bind("<Double-1>", self.on_double_click)
        
        # Load data
        self.load_sessions()
        
    def load_sessions(self):
        # Clear current data
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Get data from database
        conn = get_conn()
        c = conn.cursor()
        c.execute("""
            SELECT sessions.id, cases.case_number, clients.name, 
                   sessions.session_date, sessions.notes, sessions.created_date
            FROM sessions
            LEFT JOIN cases ON sessions.case_id = cases.id
            LEFT JOIN clients ON cases.client_id = clients.id
            ORDER BY sessions.session_date DESC
        """)
        sessions = c.fetchall()
        
        # Add to treeview
        for session in sessions:
            self.tree.insert("", "end", values=session)
        conn.close()
        
    def search_sessions(self, event):
        query = self.search_var.get()
        if not query:
            self.load_sessions()
            return
            
        # Clear current data
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Search in database
        conn = get_conn()
        c = conn.cursor()
        c.execute("""
            SELECT sessions.id, cases.case_number, clients.name, 
                   sessions.session_date, sessions.notes, sessions.created_date
            FROM sessions
            LEFT JOIN cases ON sessions.case_id = cases.id
            LEFT JOIN clients ON cases.client_id = clients.id
            WHERE cases.case_number LIKE ? OR clients.name LIKE ? 
            OR sessions.session_date LIKE ? OR sessions.notes LIKE ?
            ORDER BY sessions.session_date DESC
        """, (f'%{query}%', f'%{query}%', f'%{query}%', f'%{query}%'))
        
        sessions = c.fetchall()
        
        # Add to treeview
        for session in sessions:
            self.tree.insert("", "end", values=session)
        conn.close()
        
    def on_double_click(self, event):
        self.edit_session()
        
    def add_session(self):
        SessionForm(self, mode="add", refresh_callback=self.load_sessions)
        
    def edit_session(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("تحذير", "يرجى اختيار جلسة للتعديل")
            return
            
        session_id = self.tree.item(selected[0])['values'][0]
        SessionForm(self, mode="edit", session_id=session_id, refresh_callback=self.load_sessions)
        
    def delete_session(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("تحذير", "يرجى اختيار جلسة للحذف")
            return
            
        session_id = self.tree.item(selected[0])['values'][0]
        session_date = self.tree.item(selected[0])['values'][3]
        case_number = self.tree.item(selected[0])['values'][1]
        
        if messagebox.askyesno("تأكيد الحذف", f"هل أنت متأكد من حذف جلسة المحكمة لـ '{case_number}' بتاريخ '{session_date}'؟"):
            try:
                conn = get_conn()
                c = conn.cursor()
                c.execute("DELETE FROM sessions WHERE id=?", (session_id,))
                conn.commit()
                conn.close()
                self.load_sessions()
                messagebox.showinfo("نجاح", "تم حذف الجلسة بنجاح")
            except sqlite3.Error as e:
                messagebox.showerror("خطأ في قاعدة البيانات", f"حدث خطأ أثناء حذف البيانات: {str(e)}")
                
    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
            
        conn = get_conn()
        c = conn.cursor()
        c.execute("""
            SELECT sessions.id, cases.case_number, clients.name, 
                   sessions.session_date, sessions.notes, sessions.created_date
            FROM sessions
            LEFT JOIN cases ON sessions.case_id = cases.id
            LEFT JOIN clients ON cases.client_id = clients.id
        """)
        sessions = c.fetchall()
        conn.close()
        
        try:
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(['ID', 'رقم القضية', 'الموكل', 'تاريخ الجلسة', 'ملاحظات', 'تاريخ الإدخال'])
                writer.writerows(sessions)
            messagebox.showinfo("نجاح", "تم تصدير البيانات بنجاح")
        except Exception as e:
            messagebox.showerror("خطأ", f"فشل التصدير: {str(e)}")

# ----------------------------
# Session Form
# ----------------------------
class SessionForm(tk.Toplevel):
    def __init__(self, parent, mode="add", session_id=None, refresh_callback=None):
        super().__init__(parent)
        self.mode = mode
        self.session_id = session_id
        self.refresh_callback = refresh_callback
        
        self.title("إضافة جلسة جديدة" if mode == "add" else "تعديل بيانات الجلسة")
        self.geometry("600x400")
        self.transient(parent)
        self.grab_set()
        
        # Center the window
        self.center_window()
        
        # Get cases for dropdown
        conn = get_conn()
        c = conn.cursor()
        c.execute("""
            SELECT cases.id, cases.case_number, clients.name 
            FROM cases
            LEFT JOIN clients ON cases.client_id = clients.id
            ORDER BY cases.case_number
        """)
        cases = c.fetchall()
        conn.close()
        
        self.case_options = {f"{case[1]} - {case[2]}": case[0] for case in cases}
        
        # Form fields
        tk.Label(self, text="القضية:*", font=("Arial", 10)).grid(row=0, column=0, padx=10, pady=10, sticky="e")
        self.case_var = tk.StringVar()
        case_dropdown = ttk.Combobox(self, textvariable=self.case_var, values=list(self.case_options.keys()), state="readonly", width=37)
        case_dropdown.grid(row=0, column=1, padx=10, pady=10, sticky="w")
        
        tk.Label(self, text="تاريخ الجلسة (YYYY-MM-DD):*", font=("Arial", 10)).grid(row=1, column=0, padx=10, pady=10, sticky="e")
        self.date_var = tk.StringVar()
        date_frame = tk.Frame(self)
        date_frame.grid(row=1, column=1, padx=10, pady=10, sticky="w")
        date_entry = tk.Entry(date_frame, textvariable=self.date_var, width=30, font=("Arial", 10))
        date_entry.pack(side="left")
        tk.Button(date_frame, text="اليوم", command=lambda: self.date_var.set(today_str()), width=8).pack(side="left", padx=5)
        
        tk.Label(self, text="ملاحظات:", font=("Arial", 10)).grid(row=2, column=0, padx=10, pady=10, sticky="e")
        self.notes_var = tk.StringVar()
        notes_entry = tk.Entry(self, textvariable=self.notes_var, width=40, font=("Arial", 10))
        notes_entry.grid(row=2, column=1, padx=10, pady=10, sticky="w")
        
        # Buttons
        button_frame = tk.Frame(self)
        button_frame.grid(row=3, column=0, columnspan=2, pady=20)
        
        tk.Button(button_frame, text="حفظ", command=self.save, width=10).pack(side="left", padx=10)
        tk.Button(button_frame, text="إلغاء", command=self.destroy, width=10).pack(side="left", padx=10)
        
        # Load data if in edit mode
        if mode == "edit" and session_id:
            self.load_data()
            
    def center_window(self):
        """Center the window on the screen"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
            
    def load_data(self):
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT case_id, session_date, notes FROM sessions WHERE id=?", (self.session_id,))
        session = c.fetchone()
        conn.close()
        
        if session:
            case_id, session_date, notes = session
            
            # Find case display text
            for display_text, cid in self.case_options.items():
                if cid == case_id:
                    self.case_var.set(display_text)
                    break
                    
            self.date_var.set(session_date or "")
            self.notes_var.set(notes or "")
            
    def save(self):
        case_display = self.case_var.get().strip()
        session_date = self.date_var.get().strip()
        notes = self.notes_var.get().strip()
        
        if not case_display or not session_date:
            messagebox.showerror("خطأ", "يرجى إدخال جميع الحقول المطلوبة (القضية، تاريخ الجلسة)")
            return
            
        if not validate_date_yyyy_mm_dd(session_date):
            messagebox.showerror("خطأ", "صيغة التاريخ غير صحيحة. يرجى استخدام الصيغة YYYY-MM-DD")
            return
            
        case_id = self.case_options.get(case_display)
        if not case_id:
            messagebox.showerror("خطأ", "يرجى اختيار قضية صحيحة من القائمة")
            return
            
        try:
            conn = get_conn()
            c = conn.cursor()
            
            if self.mode == "add":
                c.execute("INSERT INTO sessions (case_id, session_date, notes, created_date) VALUES (?, ?, ?, ?)",
                         (case_id, session_date, notes, today_str()))
            else:
                c.execute("UPDATE sessions SET case_id=?, session_date=?, notes=? WHERE id=?",
                         (case_id, session_date, notes, self.session_id))
                
            conn.commit()
            conn.close()
            
            if self.refresh_callback:
                self.refresh_callback()
                
            self.destroy()
            messagebox.showinfo("نجاح", "تم حفظ البيانات بنجاح")
            
        except sqlite3.Error as e:
            messagebox.showerror("خطأ في قاعدة البيانات", f"حدث خطأ أثناء حفظ البيانات: {str(e)}")

# ----------------------------
# Documents Management
# ----------------------------
class DocumentsFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.configure(bg="white")
        
        header = tk.Frame(self, bg="white")
        header.pack(fill="x", pady=10, padx=10)
        
        tk.Label(header, text="إدارة المستندات", font=("Arial", 16, "bold"), bg="white").pack(side="left")
        
        # Buttons frame
        buttons_frame = tk.Frame(header, bg="white")
        buttons_frame.pack(side="right")
        
        tk.Button(buttons_frame, text="➕ إضافة", command=self.add_document, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="🗑️ حذف", command=self.delete_document, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="📂 فتح", command=self.open_document, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="⬇️ تصدير", command=self.export_csv, width=10).pack(side="left", padx=5)
        tk.Button(buttons_frame, text="🔄 تحديث", command=self.load_documents, width=10).pack(side="left", padx=5)
        
        # Treeview
        tree_frame = tk.Frame(self)
        tree_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        columns = ("id", "client", "case_number", "file_path", "upload_date")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=20)
        
        # Set column headings and widths
        col_widths = [50, 150, 120, 400, 120]
        headings = ["ID", "الموكل", "القضية", "مسار الملف", "تاريخ الرفع"]
        
        for i, (col, heading) in enumerate(zip(columns, headings)):
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=col_widths[i], anchor="center" if i == 0 else "w")
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Load data
        self.load_documents()
        
    def load_documents(self):
        # Clear current data
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # Get data from database
        conn = get_conn()
        c = conn.cursor()
        c.execute("""
            SELECT documents.id, clients.name, cases.case_number, 
                   documents.file_path, documents.upload_date
            FROM documents
            LEFT JOIN clients ON documents.client_id = clients.id
            LEFT JOIN cases ON documents.case_id = cases.id
            ORDER BY documents.id DESC
        """)
        documents = c.fetchall()
        
        # Add to treeview
        for document in documents:
            self.tree.insert("", "end", values=document)
        conn.close()
        
    def add_document(self):
        # Select file
        file_path = filedialog.askopenfilename(title="اختر ملف")
        if not file_path:
            return
            
        # Open form to associate with client/case
        DocumentForm(self, file_path=file_path, refresh_callback=self.load_documents)
        
    def delete_document(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("تحذير", "يرجى اختيار مستند للحذف")
            return
            
        document_id = self.tree.item(selected[0])['values'][0]
        file_path = self.tree.item(selected[0])['values'][3]
        
        if messagebox.askyesno("تأكيد الحذف", f"هل أنت متأكد من حذف المستند؟"):
            try:
                conn = get_conn()
                c = conn.cursor()
                c.execute("DELETE FROM documents WHERE id=?", (document_id,))
                conn.commit()
                conn.close()
                self.load_documents()
                messagebox.showinfo("نجاح", "تم حذف المستند بنجاح")
            except sqlite3.Error as e:
                messagebox.showerror("خطأ في قاعدة البيانات", f"حدث خطأ أثناء حذف البيانات: {str(e)}")
                
    def open_document(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("تحذير", "يرجى اختيار مستند لفتحه")
            return
            
        file_path = self.tree.item(selected[0])['values'][3]
        
        if not os.path.exists(file_path):
            messagebox.showerror("خطأ", "الملف غير موجود")
            return
            
        try:
            open_file(file_path)
        except Exception as e:
            messagebox.showerror("خطأ", f"تعذر فتح الملف: {e}")
            
    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
            
        conn = get_conn()
        c = conn.cursor()
        c.execute("""
            SELECT documents.id, clients.name, cases.case_number, 
                   documents.file_path, documents.upload_date
            FROM documents
            LEFT JOIN clients ON documents.client_id = clients.id
            LEFT JOIN cases ON documents.case_id = cases.id
        """)
        documents = c.fetchall()
        conn.close()
        
        try:
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(['ID', 'الموكل', 'القضية', 'مسار الملف', 'تاريخ الرفع'])
                writer.writerows(documents)
            messagebox.showinfo("نجاح", "تم تصدير البيانات بنجاح")
        except Exception as e:
            messagebox.showerror("خطأ", f"فشل التصدير: {str(e)}")

# ----------------------------
# Document Form
# ----------------------------
class DocumentForm(tk.Toplevel):
    def __init__(self, parent, file_path, refresh_callback=None):
        super().__init__(parent)
        self.file_path = file_path
        self.refresh_callback = refresh_callback
        
        self.title("ربط المستند")
        self.geometry("500x300")
        self.transient(parent)
        self.grab_set()
        
        # Center the window
        self.center_window()
        
        # Display selected file
        tk.Label(self, text="الملف المحدد:", font=("Arial", 10)).grid(row=0, column=0, padx=10, pady=10, sticky="e")
        file_name = os.path.basename(file_path)
        tk.Label(self, text=file_name, font=("Arial", 10), fg="blue").grid(row=0, column=1, padx=10, pady=10, sticky="w")
        
        # Get clients for dropdown
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT id, name FROM clients ORDER BY name")
        clients = c.fetchall()
        conn.close()
        
        self.client_options = {f"{client[0]} - {client[1]}": client[0] for client in clients}
        self.case_options = {}
        
        # Form fields
        tk.Label(self, text="الموكل:*", font=("Arial", 10)).grid(row=1, column=0, padx=10, pady=10, sticky="e")
        self.client_var = tk.StringVar()
        client_dropdown = ttk.Combobox(self, textvariable=self.client_var, values=list(self.client_options.keys()), state="readonly", width=37)
        client_dropdown.grid(row=1, column=1, padx=10, pady=10, sticky="w")
        client_dropdown.bind("<<ComboboxSelected>>", self.on_client_selected)
        
        tk.Label(self, text="القضية (اختياري):", font=("Arial", 10)).grid(row=2, column=0, padx=10, pady=10, sticky="e")
        self.case_var = tk.StringVar()
        self.case_dropdown = ttk.Combobox(self, textvariable=self.case_var, state="readonly", width=37)
        self.case_dropdown.grid(row=2, column=1, padx=10, pady=10, sticky="w")
        
        # Buttons
        button_frame = tk.Frame(self)
        button_frame.grid(row=3, column=0, columnspan=2, pady=20)
        
        tk.Button(button_frame, text="حفظ", command=self.save, width=10).pack(side="left", padx=10)
        tk.Button(button_frame, text="إلغاء", command=self.destroy, width=10).pack(side="left", padx=10)
            
    def center_window(self):
        """Center the window on the screen"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f'{width}x{height}+{x}+{y}')
        
    def on_client_selected(self, event):
        client_display = self.client_var.get()
        client_id = self.client_options.get(client_display)
        
        if not client_id:
            return
            
        # Load cases for selected client
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT id, case_number FROM cases WHERE client_id=?", (client_id,))
        cases = c.fetchall()
        conn.close()
        
        self.case_options = {f"{case[1]}": case[0] for case in cases}
        self.case_dropdown['values'] = list(self.case_options.keys())
            
    def save(self):
        client_display = self.client_var.get().strip()
        case_display = self.case_var.get().strip()
        
        if not client_display:
            messagebox.showerror("خطأ", "يرجى اختيار موكل")
            return
            
        client_id = self.client_options.get(client_display)
        case_id = self.case_options.get(case_display) if case_display else None
        
        try:
            conn = get_conn()
            c = conn.cursor()
            
            c.execute("INSERT INTO documents (client_id, case_id, file_path, upload_date) VALUES (?, ?, ?, ?)",
                     (client_id, case_id, self.file_path, today_str()))
                
            conn.commit()
            conn.close()
            
            if self.refresh_callback:
                self.refresh_callback()
                
            self.destroy()
            messagebox.showinfo("نجاح", "تم حفظ البيانات بنجاح")
            
        except sqlite3.Error as e:
            messagebox.showerror("خطأ في قاعدة البيانات", f"حدث خطأ أثناء حفظ البيانات: {str(e)}")

# ----------------------------
# Search Frame
# ----------------------------
class SearchFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.configure(bg="white")
        
        header = tk.Frame(self, bg="white")
        header.pack(fill="x", pady=10, padx=10)
        
        tk.Label(header, text="البحث الشامل", font=("Arial", 16, "bold"), bg="white").pack(side="left")
        
        # Search frame
        search_frame = tk.Frame(self, bg="white")
        search_frame.pack(fill="x", padx=10, pady=10)
        
        tk.Label(search_frame, text="بحث:", bg="white").pack(side="right", padx=5)
        self.search_var = tk.StringVar()
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, width=40)
        search_entry.pack(side="right", padx=5)
        search_entry.bind("<Return>", self.run_search)
        
        tk.Button(search_frame, text="بحث", command=self.run_search).pack(side="right", padx=5)
        
        # Notebook for results
        self.results_notebook = ttk.Notebook(self)
        self.results_notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Clients tab
        self.clients_tab = tk.Frame(self.results_notebook)
        self.results_notebook.add(self.clients_tab, text="الموكلين")
        
        columns = ("id", "name", "phone", "address", "created_date")
        self.clients_tree = ttk.Treeview(self.clients_tab, columns=columns, show="headings", height=10)
        
        headings = ["ID", "الاسم", "الهاتف", "العنوان", "تاريخ الإضافة"]
        for col, heading in zip(columns, headings):
            self.clients_tree.heading(col, text=heading)
            self.clients_tree.column(col, width=120)
            
        scrollbar = ttk.Scrollbar(self.clients_tab, orient="vertical", command=self.clients_tree.yview)
        self.clients_tree.configure(yscrollcommand=scrollbar.set)
        
        self.clients_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Cases tab
        self.cases_tab = tk.Frame(self.results_notebook)
        self.results_notebook.add(self.cases_tab, text="القضايا")
        
        columns = ("id", "client", "case_number", "type", "status", "created_date")
        self.cases_tree = ttk.Treeview(self.cases_tab, columns=columns, show="headings", height=10)
        
        headings = ["ID", "الموكل", "رقم القضية", "النوع", "الحالة", "تاريخ الإنشاء"]
        for col, heading in zip(columns, headings):
            self.cases_tree.heading(col, text=heading)
            self.cases_tree.column(col, width=120)
            
        scrollbar = ttk.Scrollbar(self.cases_tab, orient="vertical", command=self.cases_tree.yview)
        self.cases_tree.configure(yscrollcommand=scrollbar.set)
        
        self.cases_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Sessions tab
        self.sessions_tab = tk.Frame(self.results_notebook)
        self.results_notebook.add(self.sessions_tab, text="الجلسات")
        
        columns = ("id", "case_number", "client", "session_date", "notes", "created_date")
        self.sessions_tree = ttk.Treeview(self.sessions_tab, columns=columns, show="headings", height=10)
        
        headings = ["ID", "رقم القضية", "الموكل", "تاريخ الجلسة", "ملاحظات", "تاريخ الإدخال"]
        for col, heading in zip(columns, headings):
            self.sessions_tree.heading(col, text=heading)
            self.sessions_tree.column(col, width=120)
            
        scrollbar = ttk.Scrollbar(self.sessions_tab, orient="vertical", command=self.sessions_tree.yview)
        self.sessions_tree.configure(yscrollcommand=scrollbar.set)
        
        self.sessions_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Documents tab
        self.documents_tab = tk.Frame(self.results_notebook)
        self.results_notebook.add(self.documents_tab, text="المستندات")
        
        columns = ("id", "client", "case_number", "file_path", "upload_date")
        self.documents_tree = ttk.Treeview(self.documents_tab, columns=columns, show="headings", height=10)
        
        headings = ["ID", "الموكل", "القضية", "مسار الملف", "تاريخ الرفع"]
        for col, heading in zip(columns, headings):
            self.documents_tree.heading(col, text=heading)
            self.documents_tree.column(col, width=120)
            
        scrollbar = ttk.Scrollbar(self.documents_tab, orient="vertical", command=self.documents_tree.yview)
        self.documents_tree.configure(yscrollcommand=scrollbar.set)
        
        self.documents_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
    def run_search(self, event=None):
        query = self.search_var.get().strip()
        if not query:
            messagebox.showwarning("تحذير", "يرجى إدخال نص للبحث")
            return
            
        # Clear previous results
        for tree in [self.clients_tree, self.cases_tree, self.sessions_tree, self.documents_tree]:
            for item in tree.get_children():
                tree.delete(item)
                
        # Search in database
        conn = get_conn()
        c = conn.cursor()
        
        # Search clients
        c.execute("SELECT id, name, phone, address, created_date FROM clients WHERE name LIKE ? OR phone LIKE ? OR address LIKE ?",
                 (f'%{query}%', f'%{query}%', f'%{query}%'))
        for row in c.fetchall():
            self.clients_tree.insert("", "end", values=row)
            
        # Search cases
        c.execute("""
            SELECT cases.id, clients.name, cases.case_number, cases.type, cases.status, cases.created_date
            FROM cases
            LEFT JOIN clients ON cases.client_id = clients.id
            WHERE cases.case_number LIKE ? OR cases.type LIKE ? OR cases.description LIKE ? 
            OR cases.status LIKE ? OR clients.name LIKE ?
        """, (f'%{query}%', f'%{query}%', f'%{query}%', f'%{query}%', f'%{query}%'))
        for row in c.fetchall():
            self.cases_tree.insert("", "end", values=row)
            
        # Search sessions
        c.execute("""
            SELECT sessions.id, cases.case_number, clients.name, sessions.session_date, sessions.notes, sessions.created_date
            FROM sessions
            LEFT JOIN cases ON sessions.case_id = cases.id
            LEFT JOIN clients ON cases.client_id = clients.id
            WHERE sessions.session_date LIKE ? OR sessions.notes LIKE ? OR cases.case_number LIKE ? OR clients.name LIKE ?
        """, (f'%{query}%', f'%{query}%', f'%{query}%', f'%{query}%'))
        for row in c.fetchall():
            self.sessions_tree.insert("", "end", values=row)
            
        # Search documents
        c.execute("""
            SELECT documents.id, clients.name, cases.case_number, documents.file_path, documents.upload_date
            FROM documents
            LEFT JOIN clients ON documents.client_id = clients.id
            LEFT JOIN cases ON documents.case_id = cases.id
            WHERE documents.file_path LIKE ? OR clients.name LIKE ? OR cases.case_number LIKE ?
        """, (f'%{query}%', f'%{query}%', f'%{query}%'))
        for row in c.fetchall():
            self.documents_tree.insert("", "end", values=row)
            
        conn.close()

# ----------------------------
# Run Application
# ----------------------------
if __name__ == "__main__":
    app = LawOfficeApp()
    app.mainloop()
