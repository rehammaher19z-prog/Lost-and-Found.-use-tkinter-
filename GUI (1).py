import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
import importlib.util
import os

# =========================================================
# FINDIT | LOST & FOUND GUI
# GUI ONLY: all database operations are handled by database.py
# =========================================================

# Load the database Python module from the SAME folder as GUI.py.
# NOTE: .db files store data; they cannot replace this Python module.
BASE_DIR = Path(__file__).resolve().parent
_db_candidates = (
    BASE_DIR / "database.py",
    BASE_DIR / "lostfound.py",
    BASE_DIR / "lost found.py",
)
_db_path = next((path for path in _db_candidates if path.is_file()), None)

if _db_path is None:
    raise FileNotFoundError(
        "Database Python module not found. Keep GUI.py and your database's Python "
        "file (database.py / lostfound.py) in the same folder. The .db files "
        "are database storage files, not Python code."
    )

# The database module uses the relative filename lost_found.db.
os.chdir(BASE_DIR)

_spec = importlib.util.spec_from_file_location("findit_database", _db_path)
database = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(database)

# ------------------------- COLORS -------------------------
BG = "#F5F0FA"
WHITE = "#FFFFFF"
PURPLE = "#9471B8"
PURPLE_DARK = "#63438A"
PURPLE_LIGHT = "#F0E8F7"
TEXT = "#49375C"
MUTED = "#9988A8"
GREEN = "#6F9B80"
GREEN_LIGHT = "#EAF3ED"
PINK_LIGHT = "#F9EAF0"
BORDER = "#E7DDED"
RED = "#B85C6E"


class LostFoundApp:
    def __init__(self, root):
        self.root = root
        self.root.title("FindIt | Lost & Found")
        self.root.geometry("1180x760")
        self.root.minsize(980, 650)
        self.root.configure(bg=BG)

        # Database initialization remains inside the database module.
        database.create_tables()
        if hasattr(database, "add_default_categories"):
            database.add_default_categories()

        self.page = None
        self.current_user = None
        self.setup_styles()
        self.show_login()

    # ------------------------- STYLES -------------------------
    def setup_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Treeview", background=WHITE, foreground=TEXT,
            rowheight=34, fieldbackground=WHITE,
            font=("Segoe UI", 9), borderwidth=0
        )
        style.configure(
            "Treeview.Heading", background=PURPLE_LIGHT,
            foreground=PURPLE_DARK, font=("Segoe UI", 9, "bold"),
            padding=8, relief="flat"
        )
        style.map("Treeview", background=[("selected", "#E4D6EF")])
        style.configure("TCombobox", padding=7, fieldbackground=WHITE)

    # ------------------------- COMMON UI -------------------------
    def clear_page(self):
        if self.page:
            self.page.destroy()
        self.page = tk.Frame(self.root, bg=BG)
        self.page.pack(fill="both", expand=True)

    def header(self, title, subtitle=""):
        top = tk.Frame(self.page, bg=BG)
        top.pack(fill="x", padx=32, pady=(22, 12))
        tk.Label(top, text=title, font=("Segoe UI", 23, "bold"),
                 bg=BG, fg=PURPLE_DARK).pack(anchor="w")
        if subtitle:
            tk.Label(top, text=subtitle, font=("Segoe UI", 10),
                     bg=BG, fg=MUTED).pack(anchor="w", pady=(4, 0))

    def button(self, parent, text, command, color=PURPLE,
               hover=PURPLE_DARK, **kwargs):
        return tk.Button(
            parent, text=text, command=command,
            font=("Segoe UI", 10, "bold"), bg=color, fg=WHITE,
            activebackground=hover, activeforeground=WHITE,
            bd=0, relief="flat", cursor="hand2",
            padx=15, pady=9, **kwargs
        )

    def input_field(self, parent, label, show=None):
        wrapper = tk.Frame(parent, bg=WHITE)
        wrapper.pack(fill="x", pady=6)
        tk.Label(wrapper, text=label, bg=WHITE, fg=TEXT,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))
        entry = tk.Entry(
            wrapper, font=("Segoe UI", 11), bg="#FCFAFE",
            fg=TEXT, relief="flat", highlightthickness=1,
            highlightbackground=BORDER, highlightcolor=PURPLE, show=show
        )
        entry.pack(fill="x", ipady=8)
        return entry

    def auth_card(self, title, subtitle):
        self.clear_page()
        outer = tk.Frame(self.page, bg=BG)
        outer.pack(expand=True, fill="both")
        card = tk.Frame(
            outer, bg=WHITE, padx=38, pady=30,
            highlightthickness=1, highlightbackground=BORDER
        )
        card.place(relx=0.5, rely=0.5, anchor="center", width=455)
        tk.Label(card, text="✿  FINDIT", bg=WHITE, fg=PURPLE,
                 font=("Segoe UI", 12, "bold")).pack(pady=(0, 8))
        tk.Label(card, text=title, bg=WHITE, fg=PURPLE_DARK,
                 font=("Segoe UI", 23, "bold")).pack()
        tk.Label(card, text=subtitle, bg=WHITE, fg=MUTED,
                 font=("Segoe UI", 9), wraplength=350).pack(pady=(6, 18))
        return card

    # ------------------------- AUTHENTICATION -------------------------
    def show_login(self):
        card = self.auth_card(
            "Welcome Back",
            "Login to manage your lost and found reports."
        )
        phone = self.input_field(card, "Phone Number")
        password = self.input_field(card, "Password", show="*")

        def login():
            if not phone.get().strip() or not password.get():
                messagebox.showwarning("Missing Data", "Enter phone number and password.")
                return
            try:
                user = database.login_user(phone.get().strip(), password.get())
            except Exception as exc:
                messagebox.showerror("Login Error", str(exc))
                return
            if not user:
                messagebox.showerror("Login Failed", "Incorrect phone number or password.")
                return

            # Expected database return: (user_id, name, phone)
            self.current_user = {
                "user_id": user[0],
                "name": user[1],
                "phone": user[2]
            }
            self.show_home()

        self.button(card, "Login", login).pack(fill="x", pady=(15, 8))
        tk.Button(
            card, text="Don't have an account? Register",
            command=self.show_register, bg=WHITE, fg=PURPLE_DARK,
            bd=0, cursor="hand2", font=("Segoe UI", 9, "underline")
        ).pack(pady=(5, 0))

    def show_register(self):
        card = self.auth_card(
            "Create Account",
            "Create an account before submitting reports."
        )
        name = self.input_field(card, "Full Name")
        phone = self.input_field(card, "Phone Number")
        password = self.input_field(card, "Password", show="*")
        confirm = self.input_field(card, "Confirm Password", show="*")

        def register():
            values = [name.get().strip(), phone.get().strip(),
                      password.get(), confirm.get()]
            if not all(values):
                messagebox.showwarning("Missing Data", "Please fill in all fields.")
                return
            if len(values[2]) < 6:
                messagebox.showwarning("Weak Password", "Password must be at least 6 characters.")
                return
            if values[2] != values[3]:
                messagebox.showerror("Password Error", "Passwords do not match.")
                return
            try:
                result = database.register_user(*values[:3])
            except Exception as exc:
                messagebox.showerror("Registration Error", str(exc))
                return
            if result:
                messagebox.showinfo("Success", "Account created successfully. You can now login.")
                self.show_login()
            else:
                messagebox.showerror("Registration Error",
                                     "This phone number may already be registered.")

        self.button(card, "Create Account", register).pack(fill="x", pady=(14, 8))
        tk.Button(
            card, text="Already have an account? Login",
            command=self.show_login, bg=WHITE, fg=PURPLE_DARK,
            bd=0, cursor="hand2", font=("Segoe UI", 9, "underline")
        ).pack(pady=(4, 0))

    def logout(self):
        self.current_user = None
        self.show_login()

    # ------------------------- NAVIGATION -------------------------
    def main_nav(self):
        nav = tk.Frame(self.page, bg=WHITE, padx=22, pady=10)
        nav.pack(fill="x")
        tk.Label(nav, text="✿  FINDIT", bg=WHITE, fg=PURPLE_DARK,
                 font=("Segoe UI", 13, "bold")).pack(side="left")
        tk.Label(
            nav, text=f"Hello, {self.current_user['name']}",
            bg=WHITE, fg=MUTED, font=("Segoe UI", 9)
        ).pack(side="right", padx=(12, 0))
        self.button(nav, "Logout", self.logout, color="#B97891",
                    hover="#A75C7A").pack(side="right")
        self.button(nav, "My Reports", self.show_my_reports,
                    color=GREEN, hover="#557F65").pack(side="right", padx=5)
        self.button(nav, "Browse", self.show_browse,
                    color="#B97891", hover="#A75C7A").pack(side="right", padx=5)
        self.button(nav, "Home", self.show_home).pack(side="right", padx=5)

    def start_page(self, title, subtitle=""):
        self.clear_page()
        self.main_nav()
        self.header(title, subtitle)

    # ------------------------- HOME / DASHBOARD -------------------------
    def show_home(self):
        self.start_page("Dashboard", "Your Lost & Found activity at a glance.")
        try:
            # Show dashboard statistics for the signed-in user only.
            total, lost, found, active, resolved = database.get_dashboard_counts(
                self.current_user["user_id"]
            )
        except Exception as exc:
            messagebox.showerror("Dashboard Error", str(exc))
            return

        stats = tk.Frame(self.page, bg=BG)
        stats.pack(fill="x", padx=32, pady=10)
        cards = [
            ("My Reports", total, PURPLE_LIGHT, PURPLE_DARK),
            ("Lost", lost, PINK_LIGHT, "#A75C7A"),
            ("Found", found, GREEN_LIGHT, "#477A60"),
            ("Active", active, "#FFF3DF", "#A9782F"),
            ("Resolved", resolved, "#E8F0F8", "#52779A")
        ]
        for label, value, color, fg in cards:
            box = tk.Frame(stats, bg=color, padx=12, pady=18)
            box.pack(side="left", fill="both", expand=True, padx=5)
            tk.Label(box, text=str(value), bg=color, fg=fg,
                     font=("Segoe UI", 22, "bold")).pack()
            tk.Label(box, text=label, bg=color, fg=TEXT,
                     font=("Segoe UI", 9, "bold")).pack(pady=(4, 0))

        panel = tk.Frame(
            self.page, bg=WHITE, padx=28, pady=25,
            highlightthickness=1, highlightbackground=BORDER
        )
        panel.pack(fill="x", padx=38, pady=24)
        tk.Label(panel, text="What would you like to do?",
                 bg=WHITE, fg=TEXT, font=("Segoe UI", 16, "bold")).pack(pady=(0, 18))
        actions = tk.Frame(panel, bg=WHITE)
        actions.pack(fill="x")
        self.action_card(actions, "REPORT LOST", "Report an item you lost.",
                         "Report Lost", lambda: self.show_form("LOST"),
                         PURPLE_LIGHT, PURPLE_DARK)
        self.action_card(actions, "REPORT FOUND", "Help someone find their item.",
                         "Report Found", lambda: self.show_form("FOUND"),
                         GREEN_LIGHT, "#477A60")
        self.action_card(actions, "BROWSE ITEMS", "Search reports from everyone.",
                         "Browse Items", self.show_browse,
                         PINK_LIGHT, "#A75C7A")
        tk.Label(
            self.page,
            text="Tip: When an item is returned, mark your report as Resolved in My Reports.",
            bg=BG, fg=MUTED, font=("Segoe UI", 9, "italic")
        ).pack(pady=4)

    def action_card(self, parent, title, desc, btn_text, command, bg, fg):
        card = tk.Frame(parent, bg=bg, padx=15, pady=18)
        card.pack(side="left", fill="both", expand=True, padx=6)
        tk.Label(card, text=title, bg=bg, fg=fg,
                 font=("Segoe UI", 11, "bold")).pack(pady=(0, 7))
        tk.Label(card, text=desc, bg=bg, fg=TEXT,
                 font=("Segoe UI", 9), wraplength=180).pack(pady=(0, 14))
        self.button(card, btn_text, command).pack(fill="x")

    # ------------------------- ADD / EDIT FORM -------------------------
    def get_categories(self):
        categories = database.get_all_categories()
        # New database function returns [(category_id, category_name), ...]
        return categories

    def show_form(self, item_type, edit_row=None):
        is_edit = edit_row is not None
        title = f"Edit {item_type.title()} Report" if is_edit else f"Report {item_type.title()} Item"
        self.start_page(title, "Enter the item details below. Fields marked * are required.")

        area = tk.Frame(self.page, bg=BG)
        area.pack(fill="both", expand=True, padx=42, pady=(0, 4))
        canvas = tk.Canvas(area, bg=BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(area, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        form = tk.Frame(canvas, bg=WHITE, padx=28, pady=18,
                        highlightthickness=1, highlightbackground=BORDER)
        window_id = canvas.create_window((0, 0), window=form, anchor="nw")

        def update_scroll_region(_event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def resize_form(event):
            canvas.itemconfigure(window_id, width=event.width)

        form.bind("<Configure>", update_scroll_region)
        canvas.bind("<Configure>", resize_form)

        fields = {}
        labels = [
            ("Item Name *", "item_name"),
            ("Category *", "category"),
            ("Description *", "description"),
            ("Location *", "location"),
            ("Date (YYYY-MM-DD) *", "date")
        ]

        existing = {}
        if edit_row:
            # get_user_items/get_all_items tuple order:
            # id, item_name, description, location, date, type, status,
            # user_name, user_phone, category_name
            existing = {
                "item_name": edit_row[1],
                "description": edit_row[2],
                "location": edit_row[3],
                "date": edit_row[4],
                "category": edit_row[9]
            }

        category_rows = self.get_categories()
        category_names = [row[1] for row in category_rows]
        category_id_by_name = {row[1]: row[0] for row in category_rows}

        for label, key in labels:
            wrapper = tk.Frame(form, bg=WHITE)
            wrapper.pack(fill="x", pady=5)
            tk.Label(wrapper, text=label, bg=WHITE, fg=TEXT,
                     font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))

            if key == "description":
                widget = tk.Text(
                    wrapper, height=3, font=("Segoe UI", 10),
                    bg="#FCFAFE", fg=TEXT, relief="flat",
                    highlightthickness=1, highlightbackground=BORDER,
                    highlightcolor=PURPLE, wrap="word"
                )
                widget.pack(fill="x")
                widget.insert("1.0", existing.get(key, ""))
            elif key == "category":
                default = existing.get(key) or (category_names[0] if category_names else "")
                variable = tk.StringVar(value=default)
                widget = ttk.Combobox(
                    wrapper, textvariable=variable, values=category_names,
                    state="readonly", font=("Segoe UI", 10)
                )
                widget.pack(fill="x", ipady=5)
                fields[key] = widget
                continue
            else:
                widget = tk.Entry(
                    wrapper, font=("Segoe UI", 10), bg="#FCFAFE",
                    fg=TEXT, relief="flat", highlightthickness=1,
                    highlightbackground=BORDER, highlightcolor=PURPLE
                )
                widget.pack(fill="x", ipady=7)
                widget.insert(0, existing.get(key, ""))
            fields[key] = widget

        # Contact details are taken from the signed-in account.
        contact_panel = tk.Frame(form, bg=PURPLE_LIGHT, padx=14, pady=12)
        contact_panel.pack(fill="x", pady=(14, 5))
        tk.Label(contact_panel, text="Contact details attached to this report",
                 bg=PURPLE_LIGHT, fg=PURPLE_DARK,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")
        tk.Label(
            contact_panel,
            text=f"{self.current_user['name']}  •  {self.current_user['phone']}",
            bg=PURPLE_LIGHT, fg=TEXT, font=("Segoe UI", 10)
        ).pack(anchor="w", pady=(4, 0))

        def submit():
            values = {}
            for key, widget in fields.items():
                values[key] = (
                    widget.get("1.0", "end").strip()
                    if key == "description" else widget.get().strip()
                )
            if not all(values.get(k) for k in ("item_name", "category",
                                               "description", "location", "date")):
                messagebox.showwarning("Missing Data", "Please fill in all required fields.")
                return
            category_id = category_id_by_name.get(values["category"])
            if category_id is None:
                messagebox.showerror("Category Error", "Please select a valid category.")
                return

            try:
                if is_edit:
                    # New database update_item signature:
                    # (item_id, user_id, name, description, location,
                    #  date, type, category_id)
                    ok = database.update_item(
                        edit_row[0], self.current_user["user_id"],
                        values["item_name"], values["description"],
                        values["location"], values["date"],
                        item_type, category_id
                    )
                else:
                    ok = database.insert_items(
                        values["item_name"], values["description"],
                        values["location"], values["date"], item_type,
                        self.current_user["user_id"], category_id
                    )
                if ok is False:
                    messagebox.showerror("Save Error", "The report could not be saved.")
                    return
            except Exception as exc:
                messagebox.showerror("Save Error", str(exc))
                return

            messagebox.showinfo("Success", "Your report has been saved.")
            self.show_my_reports()

        footer = tk.Frame(self.page, bg=BG, padx=42, pady=10)
        footer.pack(fill="x", side="bottom")
        self.button(footer, "Submit Report" if not is_edit else "Save Changes",
                    submit).pack(side="left")
        self.button(footer, "Cancel", self.show_home,
                    color="#EADFF2", hover="#DDCDE9").pack(side="left", padx=9)

    # ------------------------- TABLES / BROWSE -------------------------
    def build_table(self, parent, rows):
        holder = tk.Frame(parent, bg=WHITE)
        holder.pack(fill="both", expand=True)
        columns = ("id", "name", "description", "category", "location",
                   "date", "type", "status", "user", "phone")
        headings = {
            "id": "ID", "name": "Item Name", "description": "Description",
            "category": "Category", "location": "Location", "date": "Date",
            "type": "Type", "status": "Status", "user": "User Name",
            "phone": "Contact Number"
        }
        widths = {
            "id": 45, "name": 125, "description": 190, "category": 105,
            "location": 120, "date": 95, "type": 75, "status": 85,
            "user": 115, "phone": 115
        }
        tree = ttk.Treeview(holder, columns=columns, show="headings", height=14)
        for col in columns:
            tree.heading(col, text=headings[col])
            tree.column(col, width=widths[col], minwidth=65, anchor="center")
        ybar = ttk.Scrollbar(holder, orient="vertical", command=tree.yview)
        xbar = ttk.Scrollbar(holder, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
        tree.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")
        holder.grid_rowconfigure(0, weight=1)
        holder.grid_columnconfigure(0, weight=1)

        for row in rows:
            # Database tuple order:
            # id,name,description,location,date,type,status,user,phone,category
            tree.insert(
                "", "end", iid=str(row[0]),
                values=(row[0], row[1], row[2], row[9], row[3],
                        row[4], row[5], row[6], row[7], row[8]),
                tags=(row[6],)
            )
        tree.tag_configure("ACTIVE", foreground="#A9782F")
        tree.tag_configure("RESOLVED", foreground=GREEN)
        return tree

    def show_browse(self):
        self.start_page("Browse All Reports",
                        "Search reports submitted by all registered users.")
        self.make_search_area(self.page, owner_id=None)

    def show_my_reports(self):
        self.start_page("My Reports", "Manage the reports you have submitted.")
        self.make_search_area(self.page, owner_id=self.current_user["user_id"])

    def make_search_area(self, parent, owner_id):
        controls = tk.Frame(parent, bg=BG)
        controls.pack(fill="x", padx=32, pady=(0, 12))
        search_var = tk.StringVar()
        type_var = tk.StringVar(value="ALL")
        status_var = tk.StringVar(value="ALL")

        tk.Label(controls, text="Search:", bg=BG, fg=TEXT,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        search_entry = tk.Entry(
            controls, textvariable=search_var, width=25,
            font=("Segoe UI", 10), relief="flat",
            highlightthickness=1, highlightbackground=BORDER
        )
        search_entry.pack(side="left", padx=7, ipady=7)

        tk.Label(controls, text="Type:", bg=BG, fg=TEXT).pack(side="left", padx=(10, 3))
        ttk.Combobox(
            controls, textvariable=type_var,
            values=["ALL", "LOST", "FOUND"], width=10, state="readonly"
        ).pack(side="left")

        tk.Label(controls, text="Status:", bg=BG, fg=TEXT).pack(side="left", padx=(10, 3))
        ttk.Combobox(
            controls, textvariable=status_var,
            values=["ALL", "ACTIVE", "RESOLVED"], width=12, state="readonly"
        ).pack(side="left")

        table_frame = tk.Frame(parent, bg=WHITE, padx=12, pady=12)
        table_frame.pack(fill="both", expand=True, padx=32, pady=(0, 12))
        tree_holder = tk.Frame(table_frame, bg=WHITE)
        tree_holder.pack(fill="both", expand=True)

        def refresh(*_):
            for child in tree_holder.winfo_children():
                child.destroy()
            # Remove the previous action bar before rebuilding the results.
            for child in table_frame.pack_slaves():
                if getattr(child, "_report_action_bar", False):
                    child.destroy()
            try:
                if owner_id is None:
                    rows = database.get_all_items()
                else:
                    rows = database.get_user_items(owner_id)

                query = search_var.get().strip().lower()
                if query:
                    rows = [
                        row for row in rows
                        if any(query in str(row[index]).lower()
                               for index in (1, 2, 3, 7, 8, 9))
                    ]
                if type_var.get() != "ALL":
                    rows = [row for row in rows if row[5] == type_var.get()]
                if status_var.get() != "ALL":
                    rows = [row for row in rows if row[6] == status_var.get()]
            except Exception as exc:
                messagebox.showerror("Reports Error", str(exc))
                return

            if not rows:
                tk.Label(tree_holder, text="No Reports Found",
                         bg=WHITE, fg=MUTED,
                         font=("Segoe UI", 14, "bold")).pack(expand=True, pady=65)
                return

            tree = self.build_table(tree_holder, rows)
            if owner_id is not None:
                self.add_report_actions(table_frame, tree, rows)

        search_var.trace_add("write", refresh)
        type_var.trace_add("write", refresh)
        status_var.trace_add("write", refresh)
        refresh()

        if owner_id is None:
            tk.Label(
                parent,
                text="Browse mode is view-only. Open My Reports to manage your own reports.",
                bg=BG, fg=MUTED, font=("Segoe UI", 9, "italic")
            ).pack(pady=(0, 12))
        else:
            self.button(parent, "+ Add Lost Report",
                        lambda: self.show_form("LOST")).pack(side="left", padx=32, pady=(0, 18))
            self.button(parent, "+ Add Found Report",
                        lambda: self.show_form("FOUND"),
                        color=GREEN, hover="#557F65").pack(side="left", pady=(0, 18))

    def add_report_actions(self, parent, tree, rows):
        for child in parent.pack_slaves():
            if getattr(child, "_report_action_bar", False):
                child.destroy()

        bar = tk.Frame(parent, bg=WHITE)
        bar._report_action_bar = True
        # Keep actions visible above the table instead of below its expanding area.
        bar.pack(fill="x", pady=(0, 10), before=parent.winfo_children()[0])

        def selected_row():
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Select Report", "Please select a report first.")
                return None
            selected_id = int(selection[0])
            return next((row for row in rows if row[0] == selected_id), None)

        def change_status(status):
            row = selected_row()
            if not row:
                return
            try:
                ok = database.update_item_status(
                    row[0], self.current_user["user_id"], status
                )
                if ok:
                    self.show_my_reports()
                else:
                    messagebox.showerror("Error", "Could not update this report.")
            except Exception as exc:
                messagebox.showerror("Status Error", str(exc))

        def edit():
            row = selected_row()
            if row:
                self.show_form(row[5], edit_row=row)

        def delete():
            row = selected_row()
            if not row:
                return
            if messagebox.askyesno(
                "Delete Report", "Are you sure you want to delete this report?"
            ):
                try:
                    if database.delete_item(row[0], self.current_user["user_id"]):
                        self.show_my_reports()
                    else:
                        messagebox.showerror("Error", "Could not delete this report.")
                except Exception as exc:
                    messagebox.showerror("Delete Error", str(exc))

        self.button(bar, "Mark Resolved",
                    lambda: change_status("RESOLVED"),
                    color=GREEN, hover="#557F65").pack(side="left", padx=(0, 6))
        self.button(bar, "Reopen",
                    lambda: change_status("ACTIVE"),
                    color="#B97891", hover="#A75C7A").pack(side="left", padx=6)
        self.button(bar, "Edit", edit, color=PURPLE).pack(side="left", padx=6)
        self.button(bar, "Delete", delete, color=RED,
                    hover="#99485A").pack(side="left", padx=6)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    root = tk.Tk()
    app = LostFoundApp(root)
    app.run()
