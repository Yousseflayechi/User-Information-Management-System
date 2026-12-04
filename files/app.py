"""
AMIHAS Management System
Run with:  python app.py
"""

import hashlib
import tkinter as tk
from tkinter import ttk, messagebox

from tkcalendar import DateEntry
from tksheet import Sheet

import db
from config import COLORS, FONT_FAMILY, APP_TITLE, APP_SUBTITLE
from models import TABLE_META, TABLE_ORDER


def hash_password(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


# ======================================================================
# Reusable small widgets
# ======================================================================
class FlatButton(tk.Button):
    """A flat, colored button with a hover effect."""

    def __init__(self, parent, text, command=None, bg=COLORS["primary"],
                 fg=COLORS["text_light"], hover=None, font_size=10, **kw):
        self.bg = bg
        self.hover = hover or COLORS["primary_dark"]
        super().__init__(
            parent, text=text, command=command,
            bg=self.bg, fg=fg, activebackground=self.hover, activeforeground=fg,
            relief="flat", bd=0, cursor="hand2", padx=14, pady=8,
            font=(FONT_FAMILY, font_size, "bold"), **kw
        )
        self.bind("<Enter>", lambda e: self.config(bg=self.hover))
        self.bind("<Leave>", lambda e: self.config(bg=self.bg))


class StatCard(tk.Frame):
    def __init__(self, parent, title, value, accent):
        super().__init__(parent, bg=COLORS["card_bg"], highlightbackground=COLORS["border"],
                          highlightthickness=1)
        bar = tk.Frame(self, bg=accent, width=6)
        bar.pack(side="left", fill="y")
        body = tk.Frame(self, bg=COLORS["card_bg"])
        body.pack(side="left", fill="both", expand=True, padx=16, pady=14)
        tk.Label(body, text=title, bg=COLORS["card_bg"], fg=COLORS["text_muted"],
                  font=(FONT_FAMILY, 10)).pack(anchor="w")
        tk.Label(body, text=value, bg=COLORS["card_bg"], fg=COLORS["text_dark"],
                  font=(FONT_FAMILY, 20, "bold")).pack(anchor="w", pady=(4, 0))


# ======================================================================
# Add / Edit form dialog, generated from TABLE_META
# ======================================================================
class RecordForm(tk.Toplevel):
    def __init__(self, parent, table_key, on_saved, record=None, record_cols=None):
        super().__init__(parent)
        self.table_key = table_key
        self.meta = TABLE_META[table_key]
        self.on_saved = on_saved
        self.record = record            # tuple of existing values, or None for "add"
        self.record_cols = record_cols  # column names matching self.record
        self.widgets = {}
        self.fk_cache = {}

        self.title(("Modifier " if record else "Ajouter - ") + self.meta["label"])
        self.configure(bg=COLORS["bg"])
        self.geometry("460x600")
        self.resizable(False, True)
        self.transient(parent)
        self.grab_set()

        self._build_ui()

    def _existing(self, col_name):
        if not self.record or not self.record_cols:
            return None
        if col_name in self.record_cols:
            return self.record[self.record_cols.index(col_name)]
        return None

    def _build_ui(self):
        header = tk.Frame(self, bg=COLORS["primary"], height=50)
        header.pack(fill="x")
        tk.Label(header, text=self.meta["icon"] + "  " + self.meta["label"],
                  bg=COLORS["primary"], fg="white",
                  font=(FONT_FAMILY, 13, "bold")).pack(padx=16, pady=10, anchor="w")

        canvas = tk.Canvas(self, bg=COLORS["bg"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        form = tk.Frame(canvas, bg=COLORS["bg"])
        form.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=form, anchor="nw", width=440)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=10)
        scrollbar.pack(side="right", fill="y")

        for col in self.meta["columns"]:
            self._build_field(form, col)

        btn_row = tk.Frame(self, bg=COLORS["bg"])
        btn_row.pack(fill="x", padx=16, pady=12)
        FlatButton(btn_row, "Enregistrer", command=self._save,
                    bg=COLORS["accent"], hover=COLORS["accent_dark"]).pack(side="right", padx=(8, 0))
        FlatButton(btn_row, "Annuler", command=self.destroy,
                    bg=COLORS["text_muted"], hover=COLORS["text_dark"]).pack(side="right")

    def _label(self, parent, col):
        text = col["label"] + (" *" if col.get("required") else "")
        tk.Label(parent, text=text, bg=COLORS["bg"], fg=COLORS["text_dark"],
                  font=(FONT_FAMILY, 10, "bold"), anchor="w").pack(fill="x", padx=6, pady=(10, 2))

    def _build_field(self, parent, col):
        name, ftype = col["name"], col["type"]
        current = self._existing(name)
        self._label(parent, col)

        if ftype == "date":
            w = DateEntry(parent, date_pattern="yyyy-mm-dd", font=(FONT_FAMILY, 10),
                           background=COLORS["primary"], foreground="white", borderwidth=1)
            if current:
                try:
                    w.set_date(current)
                except Exception:
                    pass
            else:
                w.delete(0, "end")
            w.pack(fill="x", padx=6)

        elif ftype == "choice":
            var = tk.StringVar(value=str(current) if current else col["choices"][0])
            w = ttk.Combobox(parent, textvariable=var, values=col["choices"], state="readonly",
                              font=(FONT_FAMILY, 10))
            w.pack(fill="x", padx=6)
            w.var = var

        elif ftype == "bool":
            if current is None and self.record is None:
                default_on = col.get("default", True)
            else:
                default_on = bool(current)
            var = tk.StringVar(value="Oui" if default_on else "Non")
            w = ttk.Combobox(parent, textvariable=var, values=["Oui", "Non"], state="readonly",
                              font=(FONT_FAMILY, 10))
            w.pack(fill="x", padx=6)
            w.var = var

        elif ftype == "fk":
            options = db.run_query(col["ref_query"])
            self.fk_cache[name] = options
            display_values = ["-- Aucun --"] + [f"{oid} | {label}" for oid, label in options]
            var = tk.StringVar()
            w = ttk.Combobox(parent, textvariable=var, values=display_values, state="readonly",
                              font=(FONT_FAMILY, 10))
            if current is not None:
                for oid, label in options:
                    if oid == current:
                        var.set(f"{oid} | {label}")
                        break
            if not var.get():
                var.set(display_values[0])
            w.pack(fill="x", padx=6)
            w.var = var

        elif ftype == "password":
            w = tk.Entry(parent, show="*", font=(FONT_FAMILY, 10),
                          bg="white", relief="solid", bd=1)
            w.pack(fill="x", padx=6, ipady=4)
            if current:
                tk.Label(parent, text="(laisser vide pour garder le mot de passe actuel)",
                          bg=COLORS["bg"], fg=COLORS["text_muted"],
                          font=(FONT_FAMILY, 8, "italic")).pack(anchor="w", padx=6)

        elif ftype == "answer":
            w = tk.Entry(parent, font=(FONT_FAMILY, 10), bg="white", relief="solid", bd=1)
            w.pack(fill="x", padx=6, ipady=4)
            if current:
                tk.Label(parent, text="(laisser vide pour garder la reponse actuelle - non sensible a la casse)",
                          bg=COLORS["bg"], fg=COLORS["text_muted"],
                          font=(FONT_FAMILY, 8, "italic")).pack(anchor="w", padx=6)

        else:  # text / number
            w = tk.Entry(parent, font=(FONT_FAMILY, 10), bg="white", relief="solid", bd=1)
            if current is not None:
                w.insert(0, str(current))
            w.pack(fill="x", padx=6, ipady=4)

        self.widgets[name] = (ftype, w)

    def _save(self):
        data = {}
        for col in self.meta["columns"]:
            name = col["name"]
            ftype, w = self.widgets[name]
            required = col.get("required", False)

            if ftype == "date":
                try:
                    value = w.get_date()
                except Exception:
                    value = None
                if value is None and required:
                    return self._error(col["label"] + " est obligatoire.")

            elif ftype == "choice":
                value = w.var.get()

            elif ftype == "bool":
                value = (w.var.get() == "Oui")

            elif ftype == "fk":
                raw = w.var.get()
                if raw.startswith("-- Aucun"):
                    value = None
                else:
                    value = int(raw.split(" | ")[0])
                if value is None and required:
                    return self._error(col["label"] + " est obligatoire.")

            elif ftype == "password":
                raw = w.get().strip()
                if not raw:
                    if self.record and required:
                        continue  # keep existing hash, skip updating this field
                    if required:
                        return self._error(col["label"] + " est obligatoire.")
                    value = None
                else:
                    value = hash_password(raw)

            elif ftype == "answer":
                raw = w.get().strip()
                if not raw:
                    if self.record and required:
                        continue  # keep existing answer, skip updating this field
                    if required:
                        return self._error(col["label"] + " est obligatoire.")
                    value = None
                else:
                    value = hash_password(raw.lower())

            else:  # text / number
                raw = w.get().strip()
                if not raw:
                    if required:
                        return self._error(col["label"] + " est obligatoire.")
                    value = None
                elif ftype == "number":
                    try:
                        value = float(raw)
                        if value.is_integer():
                            value = int(value)
                    except ValueError:
                        return self._error(col["label"] + " doit etre un nombre.")
                else:
                    value = raw

            data[name] = value

        try:
            if self.record:
                record_id = self.record[self.record_cols.index("id")]
                db.update_record(self.table_key, record_id, data)
            else:
                db.insert_record(self.table_key, data)
        except Exception as e:
            return self._error(f"Erreur base de donnees:\n{e}")

        self.on_saved()
        self.destroy()

    def _error(self, msg):
        messagebox.showerror("Erreur de saisie", msg, parent=self)


# ======================================================================
# Generic CRUD page (grid + toolbar) for one table
# ======================================================================
class CRUDPage(tk.Frame):
    def __init__(self, parent, table_key):
        super().__init__(parent, bg=COLORS["bg"])
        self.table_key = table_key
        self.meta = TABLE_META[table_key]
        self.cols = None
        self.rows = []
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        header = tk.Frame(self, bg=COLORS["bg"])
        header.pack(fill="x", padx=24, pady=(20, 10))
        tk.Label(header, text=self.meta["icon"] + "  " + self.meta["label"],
                  bg=COLORS["bg"], fg=COLORS["text_dark"],
                  font=(FONT_FAMILY, 18, "bold")).pack(side="left")

        btns = tk.Frame(header, bg=COLORS["bg"])
        btns.pack(side="right")
        FlatButton(btns, "+ Ajouter", command=self.add_record,
                    bg=COLORS["accent"], hover=COLORS["accent_dark"]).pack(side="left", padx=4)
        FlatButton(btns, "Modifier", command=self.edit_record,
                    bg=COLORS["primary"], hover=COLORS["primary_dark"]).pack(side="left", padx=4)
        FlatButton(btns, "Supprimer", command=self.delete_record,
                    bg=COLORS["danger"], hover="#991B1B").pack(side="left", padx=4)
        FlatButton(btns, "Actualiser", command=self.refresh,
                    bg=COLORS["text_muted"], hover=COLORS["text_dark"]).pack(side="left", padx=4)

        sheet_wrap = tk.Frame(self, bg=COLORS["card_bg"], highlightbackground=COLORS["border"],
                                highlightthickness=1)
        sheet_wrap.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        headers = ["ID"] + [c["label"] for c in self.meta["columns"]]
        self.sheet = Sheet(sheet_wrap, headers=headers, data=[])
        self.sheet.enable_bindings((
            "single_select", "row_select", "column_width_resize",
            "arrowkeys", "copy", "rc_select",
        ))
        self.sheet.pack(fill="both", expand=True, padx=1, pady=1)

    def refresh(self):
        col_names = ["id"] + [c["name"] for c in self.meta["columns"]]
        cols, rows = db.fetch_all(self.table_key)
        # Reorder db columns to match our metadata order (id first, then declared cols)
        idx_map = {name: cols.index(name) for name in col_names if name in cols}
        display_rows = []
        for row in rows:
            display_rows.append([self._fmt(row[idx_map[n]]) for n in col_names])
        self.cols = col_names
        self.rows = rows
        self.sheet.set_sheet_data(display_rows)

    def _fmt(self, value):
        return "" if value is None else str(value)

    def _selected_record(self):
        try:
            sel = self.sheet.get_currently_selected()
        except Exception:
            sel = None
        if not sel:
            messagebox.showinfo("Selection", "Veuillez selectionner une ligne d'abord.")
            return None
        row_index = sel.row
        if row_index is None or row_index >= len(self.rows):
            messagebox.showinfo("Selection", "Veuillez selectionner une ligne d'abord.")
            return None
        return self.rows[row_index]

    def add_record(self):
        RecordForm(self, self.table_key, on_saved=self.refresh)

    def edit_record(self):
        record = self._selected_record()
        if record is None:
            return
        RecordForm(self, self.table_key, on_saved=self.refresh,
                    record=record, record_cols=self.cols)

    def delete_record(self):
        record = self._selected_record()
        if record is None:
            return
        record_id = record[self.cols.index("id")]
        if not messagebox.askyesno("Confirmer", f"Supprimer l'enregistrement #{record_id} ?"):
            return
        try:
            db.delete_record(self.table_key, record_id)
        except Exception as e:
            messagebox.showerror("Erreur", f"Suppression impossible:\n{e}")
            return
        self.refresh()


# ======================================================================
# Dashboard page
# ======================================================================
class Dashboard(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=COLORS["bg"])
        tk.Label(self, text="Tableau de bord", bg=COLORS["bg"], fg=COLORS["text_dark"],
                  font=(FONT_FAMILY, 18, "bold")).pack(anchor="w", padx=24, pady=(20, 10))

        grid = tk.Frame(self, bg=COLORS["bg"])
        grid.pack(fill="x", padx=24)
        for i in range(4):
            grid.columnconfigure(i, weight=1)

        stats = self._compute_stats()
        cards = [
            ("Employes actifs", stats["employees"], COLORS["primary"]),
            ("Projets en cours", stats["projects"], COLORS["accent"]),
            ("Factures en attente", stats["invoices_pending"], COLORS["danger"]),
            ("Chiffre d'affaires encaisse", stats["revenue"], COLORS["success"]),
        ]
        for i, (title, value, accent) in enumerate(cards):
            card = StatCard(grid, title, value, accent)
            card.grid(row=0, column=i, sticky="nsew", padx=8, pady=8, ipady=6)

        tk.Label(self, text="Bienvenue dans le systeme de gestion AMIHAS. "
                              "Utilisez le menu a gauche pour gerer chaque module.",
                  bg=COLORS["bg"], fg=COLORS["text_muted"],
                  font=(FONT_FAMILY, 10)).pack(anchor="w", padx=24, pady=20)

    def _compute_stats(self):
        def one(sql, default="0"):
            try:
                result = db.run_query(sql)
                val = result[0][0] if result else None
                return default if val is None else val
            except Exception:
                return "N/A"

        employees = one("SELECT COUNT(*) FROM employees WHERE status = 'Active'")
        projects = one("SELECT COUNT(*) FROM projects WHERE status = 'In Progress'")
        invoices_pending = one("SELECT COUNT(*) FROM invoices WHERE status IN ('Pending','Overdue')")
        revenue = one("SELECT COALESCE(SUM(amount), 0) FROM payments")
        try:
            revenue = f"{float(revenue):,.0f} MAD"
        except (TypeError, ValueError):
            pass

        return {
            "employees": str(employees),
            "projects": str(projects),
            "invoices_pending": str(invoices_pending),
            "revenue": str(revenue),
        }


# ======================================================================
# Login screen
# ======================================================================
class LoginWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("420x500")
        self.configure(bg=COLORS["bg"])
        self.resizable(False, False)
        self._build_ui()

    def _build_ui(self):
        card = tk.Frame(self, bg=COLORS["card_bg"], highlightbackground=COLORS["border"],
                          highlightthickness=1)
        card.pack(expand=True, fill="both", padx=40, pady=40)

        tk.Label(card, text="AMIHAS", bg=COLORS["card_bg"], fg=COLORS["primary"],
                  font=(FONT_FAMILY, 24, "bold")).pack(pady=(36, 0))
        tk.Label(card, text=APP_SUBTITLE, bg=COLORS["card_bg"], fg=COLORS["text_muted"],
                  font=(FONT_FAMILY, 10)).pack(pady=(0, 26))

        tk.Label(card, text="Nom d'utilisateur", bg=COLORS["card_bg"], fg=COLORS["text_dark"],
                  font=(FONT_FAMILY, 10, "bold"), anchor="w").pack(fill="x", padx=40)
        self.username_entry = tk.Entry(card, font=(FONT_FAMILY, 11), relief="solid", bd=1)
        self.username_entry.pack(fill="x", padx=40, pady=(4, 14), ipady=6)

        tk.Label(card, text="Mot de passe", bg=COLORS["card_bg"], fg=COLORS["text_dark"],
                  font=(FONT_FAMILY, 10, "bold"), anchor="w").pack(fill="x", padx=40)
        self.password_entry = tk.Entry(card, show="*", font=(FONT_FAMILY, 11), relief="solid", bd=1)
        self.password_entry.pack(fill="x", padx=40, pady=(4, 4), ipady=6)
        self.password_entry.bind("<Return>", lambda e: self._attempt_login())
        self.username_entry.bind("<Return>", lambda e: self.password_entry.focus_set())

        self.error_label = tk.Label(card, text="", bg=COLORS["card_bg"], fg=COLORS["danger"],
                                       font=(FONT_FAMILY, 9), wraplength=300, justify="left")
        self.error_label.pack(fill="x", padx=40, pady=(0, 6))

        FlatButton(card, "Se connecter", command=self._attempt_login,
                    bg=COLORS["primary"], hover=COLORS["primary_dark"]).pack(fill="x", padx=40, pady=(8, 10))

        forgot = tk.Label(card, text="Mot de passe oublie ?", bg=COLORS["card_bg"], fg=COLORS["info"],
                            font=(FONT_FAMILY, 9, "underline"), cursor="hand2")
        forgot.pack(pady=(0, 30))
        forgot.bind("<Button-1>", lambda e: ForgotPasswordDialog(self))

        self.username_entry.focus_set()

    def _attempt_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        if not username or not password:
            self.error_label.config(text="Veuillez remplir tous les champs.")
            return

        # ---- TEMPORARY BYPASS (remove after resetting your real account) ----
        if username == "youssef" and password == "youssef":
            current_user = {"id": 0, "employee_id": None,
                            "username": "youssef", "role": "Admin"}
            self.destroy()
            App(current_user=current_user).mainloop()
            return
        # ---------------------------------------------------------------------


        try:
            user = db.get_user_by_username(username)
        except Exception as e:
            self.error_label.config(text=f"Erreur de connexion a la base de donnees:\n{e}")
            return

        # (id, employee_id, username, password_hash, role, is_active, question, answer_hash)
        if not user:
            return self._fail("Identifiants incorrects.")
        if not user[5]:
            return self._fail("Ce compte est desactive. Contactez un administrateur.")
        if user[3] != hash_password(password):
            return self._fail("Identifiants incorrects.")

        current_user = {"id": user[0], "employee_id": user[1], "username": user[2], "role": user[4]}
        self.destroy()
        App(current_user=current_user).mainloop()

    def _fail(self, msg):
        self.error_label.config(text=msg)
        self.password_entry.delete(0, "end")
        self.password_entry.focus_set()


class ForgotPasswordDialog(tk.Toplevel):
    """3-step self-service reset: username -> security question -> new password."""

    def __init__(self, parent):
        super().__init__(parent)
        self.title("Mot de passe oublie")
        self.geometry("400x380")
        self.configure(bg=COLORS["bg"])
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.username = None
        self.security_question = None
        self.security_answer_hash = None
        self.attempts = 0

        self._show_step_username()

    def _clear(self):
        for w in self.winfo_children():
            w.destroy()

    def _header(self, text):
        tk.Label(self, text=text, bg=COLORS["bg"], fg=COLORS["text_dark"],
                  font=(FONT_FAMILY, 13, "bold")).pack(pady=(22, 14))

    def _show_step_username(self):
        self._clear()
        self._header("Recuperation du mot de passe")
        tk.Label(self, text="Entrez votre nom d'utilisateur", bg=COLORS["bg"], fg=COLORS["text_dark"],
                  font=(FONT_FAMILY, 10), anchor="w").pack(fill="x", padx=30)
        entry = tk.Entry(self, font=(FONT_FAMILY, 11), relief="solid", bd=1)
        entry.pack(fill="x", padx=30, pady=8, ipady=5)
        entry.focus_set()
        err = tk.Label(self, text="", bg=COLORS["bg"], fg=COLORS["danger"],
                         font=(FONT_FAMILY, 9), wraplength=340, justify="left")
        err.pack(fill="x", padx=30)

        def proceed():
            username = entry.get().strip()
            if not username:
                err.config(text="Veuillez entrer un nom d'utilisateur.")
                return
            try:
                user = db.get_user_by_username(username)
            except Exception as e:
                err.config(text=f"Erreur base de donnees:\n{e}")
                return
            if not user or not user[6] or not user[7]:
                err.config(text="Compte introuvable ou question de securite non configuree. "
                                  "Contactez un administrateur.")
                return
            self.username = username
            self.security_question = user[6]
            self.security_answer_hash = user[7]
            self._show_step_question()

        entry.bind("<Return>", lambda e: proceed())
        FlatButton(self, "Continuer", command=proceed,
                    bg=COLORS["primary"], hover=COLORS["primary_dark"]).pack(fill="x", padx=30, pady=14)

    def _show_step_question(self):
        self._clear()
        self._header("Question de securite")
        tk.Label(self, text=self.security_question, bg=COLORS["bg"], fg=COLORS["text_dark"],
                  font=(FONT_FAMILY, 10, "italic"), wraplength=340, justify="left").pack(
            anchor="w", padx=30, pady=(0, 10))
        entry = tk.Entry(self, font=(FONT_FAMILY, 11), relief="solid", bd=1)
        entry.pack(fill="x", padx=30, pady=8, ipady=5)
        entry.focus_set()
        err = tk.Label(self, text="", bg=COLORS["bg"], fg=COLORS["danger"], font=(FONT_FAMILY, 9))
        err.pack(fill="x", padx=30)

        def verify():
            answer = entry.get().strip()
            if hash_password(answer.lower()) != self.security_answer_hash:
                self.attempts += 1
                if self.attempts >= 3:
                    err.config(text="Trop de tentatives incorrectes. Fermeture de cette fenetre.")
                    self.after(1400, self.destroy)
                else:
                    err.config(text="Reponse incorrecte. Reessayez.")
                return
            self._show_step_reset()

        entry.bind("<Return>", lambda e: verify())
        FlatButton(self, "Verifier", command=verify,
                    bg=COLORS["primary"], hover=COLORS["primary_dark"]).pack(fill="x", padx=30, pady=14)

    def _show_step_reset(self):
        self._clear()
        self._header("Nouveau mot de passe")
        tk.Label(self, text="Nouveau mot de passe", bg=COLORS["bg"], fg=COLORS["text_dark"],
                  font=(FONT_FAMILY, 10), anchor="w").pack(fill="x", padx=30)
        p1 = tk.Entry(self, show="*", font=(FONT_FAMILY, 11), relief="solid", bd=1)
        p1.pack(fill="x", padx=30, pady=(4, 10), ipady=5)

        tk.Label(self, text="Confirmer le mot de passe", bg=COLORS["bg"], fg=COLORS["text_dark"],
                  font=(FONT_FAMILY, 10), anchor="w").pack(fill="x", padx=30)
        p2 = tk.Entry(self, show="*", font=(FONT_FAMILY, 11), relief="solid", bd=1)
        p2.pack(fill="x", padx=30, pady=(4, 4), ipady=5)
        p1.focus_set()

        err = tk.Label(self, text="", bg=COLORS["bg"], fg=COLORS["danger"],
                         font=(FONT_FAMILY, 9), wraplength=340, justify="left")
        err.pack(fill="x", padx=30, pady=(0, 4))

        def save():
            if len(p1.get()) < 4:
                err.config(text="Le mot de passe doit contenir au moins 4 caracteres.")
                return
            if p1.get() != p2.get():
                err.config(text="Les mots de passe ne correspondent pas.")
                return
            try:
                db.reset_password(self.username, hash_password(p1.get()))
            except Exception as e:
                err.config(text=f"Erreur base de donnees:\n{e}")
                return
            messagebox.showinfo("Succes", "Mot de passe reinitialise avec succes. "
                                            "Vous pouvez maintenant vous connecter.", parent=self)
            self.destroy()

        FlatButton(self, "Reinitialiser le mot de passe", command=save,
                    bg=COLORS["accent"], hover=COLORS["accent_dark"]).pack(fill="x", padx=30, pady=14)


# ======================================================================
# Main application window
# ======================================================================
class App(tk.Tk):
    NAV_ITEMS = [("dashboard", "Tableau de bord", "\U0001F3E0")] + \
                [(key, TABLE_META[key]["label"], TABLE_META[key]["icon"]) for key in TABLE_ORDER]

    def __init__(self, current_user=None):
        super().__init__()
        self.current_user = current_user or {"username": "?", "role": "?"}
        self.title(APP_TITLE)
        self.geometry("1280x780")
        self.minsize(1024, 640)
        self.configure(bg=COLORS["bg"])

        self._ensure_schema()
        self._build_layout()
        self.nav_buttons = {}
        self._build_sidebar()
        self.current_page = None
        self.show_page("dashboard")

    def _ensure_schema(self):
        try:
            db.create_all_tables()
        except Exception as e:
            messagebox.showerror(
                "Connexion base de donnees",
                "Impossible de se connecter / initialiser PostgreSQL.\n\n"
                f"{e}\n\nVerifiez config.py."
            )

    def _build_layout(self):
        self.sidebar = tk.Frame(self, bg=COLORS["sidebar_bg"], width=240)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self.content = tk.Frame(self, bg=COLORS["bg"])
        self.content.pack(side="left", fill="both", expand=True)

    def _build_sidebar(self):
        logo = tk.Frame(self.sidebar, bg=COLORS["sidebar_bg"])
        logo.pack(fill="x", pady=(24, 10), padx=18)
        tk.Label(logo, text="AMIHAS", bg=COLORS["sidebar_bg"], fg="white",
                  font=(FONT_FAMILY, 18, "bold")).pack(anchor="w")
        tk.Label(logo, text=APP_SUBTITLE, bg=COLORS["sidebar_bg"], fg=COLORS["sidebar_text"],
                  font=(FONT_FAMILY, 9)).pack(anchor="w")

        sep = tk.Frame(self.sidebar, bg=COLORS["sidebar_bg_hover"], height=1)
        sep.pack(fill="x", padx=18, pady=10)

        # Footer (packed first with side="bottom" so it stays pinned there)
        self._build_sidebar_footer()

        nav_scroll = tk.Frame(self.sidebar, bg=COLORS["sidebar_bg"])
        nav_scroll.pack(fill="both", expand=True)

        for key, label, icon in self.NAV_ITEMS:
            self._make_nav_button(nav_scroll, key, label, icon)

    def _build_sidebar_footer(self):
        footer = tk.Frame(self.sidebar, bg=COLORS["sidebar_bg_hover"])
        footer.pack(side="bottom", fill="x")

        fsep = tk.Frame(self.sidebar, bg=COLORS["sidebar_bg_hover"], height=1)
        fsep.pack(side="bottom", fill="x")

        inner = tk.Frame(footer, bg=COLORS["sidebar_bg_hover"])
        inner.pack(fill="x", padx=18, pady=12)

        tk.Label(inner, text=self.current_user.get("username", "?"),
                  bg=COLORS["sidebar_bg_hover"], fg="white",
                  font=(FONT_FAMILY, 10, "bold"), anchor="w").pack(fill="x")
        tk.Label(inner, text=self.current_user.get("role", "?"),
                  bg=COLORS["sidebar_bg_hover"], fg=COLORS["sidebar_text"],
                  font=(FONT_FAMILY, 8), anchor="w").pack(fill="x", pady=(0, 8))

        FlatButton(inner, "Deconnexion", command=self.logout,
                    bg=COLORS["danger"], hover="#991B1B", font_size=9).pack(fill="x")

    def logout(self):
        if not messagebox.askyesno("Deconnexion", "Voulez-vous vous deconnecter ?"):
            return
        self.destroy()
        run_login()

    def _make_nav_button(self, parent, key, label, icon):
        btn = tk.Frame(parent, bg=COLORS["sidebar_bg"], cursor="hand2")
        btn.pack(fill="x", padx=10, pady=2)

        indicator = tk.Frame(btn, bg=COLORS["sidebar_bg"], width=4)
        indicator.pack(side="left", fill="y")

        lbl = tk.Label(btn, text=f"  {icon}   {label}", bg=COLORS["sidebar_bg"],
                         fg=COLORS["sidebar_text"], font=(FONT_FAMILY, 11), anchor="w")
        lbl.pack(side="left", fill="x", expand=True, ipady=8)

        def on_enter(e):
            if self.nav_buttons.get("active") != key:
                btn.configure(bg=COLORS["sidebar_bg_hover"])
                lbl.configure(bg=COLORS["sidebar_bg_hover"])

        def on_leave(e):
            if self.nav_buttons.get("active") != key:
                btn.configure(bg=COLORS["sidebar_bg"])
                lbl.configure(bg=COLORS["sidebar_bg"])

        def on_click(e):
            self.show_page(key)

        for widget in (btn, lbl):
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)
            widget.bind("<Button-1>", on_click)

        self.nav_buttons[key] = {"frame": btn, "label": lbl, "indicator": indicator}

    def _set_active_nav(self, key):
        self.nav_buttons["active"] = key
        for k, widgets in self.nav_buttons.items():
            if k == "active":
                continue
            is_active = (k == key)
            bg = COLORS["sidebar_bg_hover"] if is_active else COLORS["sidebar_bg"]
            fg = COLORS["sidebar_text_active"] if is_active else COLORS["sidebar_text"]
            widgets["frame"].configure(bg=bg)
            widgets["label"].configure(bg=bg, fg=fg,
                                          font=(FONT_FAMILY, 11, "bold" if is_active else "normal"))
            widgets["indicator"].configure(bg=COLORS["sidebar_active"] if is_active else COLORS["sidebar_bg"])

    def show_page(self, key):
        if self.current_page is not None:
            self.current_page.destroy()

        self._set_active_nav(key)

        if key == "dashboard":
            self.current_page = Dashboard(self.content)
        else:
            self.current_page = CRUDPage(self.content, key)

        self.current_page.pack(fill="both", expand=True)


# ======================================================================
# Startup flow: bootstrap first admin (if no users exist) -> login -> app
# ======================================================================
def bootstrap_admin():
    """Shown only when the users table is empty - forces creation of the
    first Admin account (with a security question) before anyone can log in."""
    # IMPORTANT: keep this root window visible. A Toplevel created against a
    # withdrawn/hidden root can silently fail to ever draw on screen on
    # Windows - so we show a small real "please wait" window instead of
    # hiding it.
    root = tk.Tk()
    root.title("AMIHAS - Configuration initiale")
    root.geometry("360x140")
    root.configure(bg=COLORS["bg"])
    tk.Label(root, text="AMIHAS", bg=COLORS["bg"], fg=COLORS["primary"],
              font=(FONT_FAMILY, 16, "bold")).pack(pady=(24, 6))
    tk.Label(root, text="Preparation de la configuration initiale...",
              bg=COLORS["bg"], fg=COLORS["text_muted"], font=(FONT_FAMILY, 10)).pack()
    root.update()  # force this window to actually render before anything else

    try:
        db.create_all_tables()
    except Exception as e:
        messagebox.showerror("Connexion base de donnees",
                                f"Impossible de se connecter / initialiser PostgreSQL.\n\n{e}\n\n"
                                "Verifiez config.py.", parent=root)
        root.destroy()
        return

    def after_saved():
        root.destroy()
        run_login()

    def on_close():
        if messagebox.askyesno("Quitter", "Aucun compte administrateur n'a ete cree. "
                                             "Quitter l'application ?", parent=root):
            root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)

    messagebox.showinfo("Configuration initiale",
                          "Aucun utilisateur n'existe encore.\nCreez le compte administrateur "
                          "principal pour continuer.", parent=root)

    try:
        form = RecordForm(root, "users", on_saved=after_saved)
        form.title("Creer le compte administrateur")
        form.protocol("WM_DELETE_WINDOW", on_close)

        # Force the very first account to be an Admin
        role_widget = form.widgets.get("role")
        if role_widget:
            _, w = role_widget
            w.var.set("Admin")
            w.configure(state="disabled")

        form.lift()
        form.focus_force()
    except Exception:
        import traceback
        traceback.print_exc()
        messagebox.showerror("Erreur",
                                "La fenetre de creation du compte administrateur n'a pas pu "
                                "s'ouvrir. Voir la console pour les details.", parent=root)
        root.destroy()
        return

    root.mainloop()


def run_login():
    LoginWindow().mainloop()


def launch():
    try:
        needs_bootstrap = db.count_users() == 0
    except Exception:
        # Table may not exist yet on a brand-new database
        try:
            db.create_all_tables()
            needs_bootstrap = db.count_users() == 0
        except Exception as e:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("Connexion base de donnees",
                                    f"Impossible de se connecter a PostgreSQL.\n\n{e}\n\n"
                                    "Verifiez config.py puis relancez l'application.")
            return

    if needs_bootstrap:
        bootstrap_admin()
    else:
        run_login()


# -*- coding: utf-8 -*-
"""
AMIHAS - Moteur Machine Learning
Contient les 12 modules ML, un par fonctionnalité de l'application.
Chaque fonction renvoie un dict prêt à être sérialisé en JSON pour
alimenter les visualisations du dashboard (Chart.js).
"""
import numpy as np
import pandas as pd
from datetime import datetime

from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier, IsolationForest
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, accuracy_score


# ---------------------------------------------------------------------------
# Chargement unique des données (rechargées à chaque appel de generate_all
# côté app pour rester simple ; ok pour un POC / démo)
# ---------------------------------------------------------------------------


# ============================================================================
# 1. EMPLOYÉS — Analyse de performance
# ============================================================================
def employee_performance(data):
    employes = data["employes"]
    presence = data["presence"]

    agg = presence.groupby("employe_id").agg(
        taux_presence=("present", "mean"),
        heures_moy=("heures_travaillees", "mean"),
        jours_travailles=("present", "sum"),
    ).reset_index()

    df = employes.merge(agg, on="employe_id")
    # Score de performance = combinaison pondérée (régularité + volume horaire)
    df["score"] = (
        df["taux_presence"] * 70 +
        (df["heures_moy"] / df["heures_moy"].max()) * 30
    ).round(1)
    df = df.sort_values("score", ascending=False)

    top = df.head(15)
    return {
        "type": "bar_chart",
        "title": "Score de performance par employé (Top 15)",
        "labels": top["nom"].tolist(),
        "values": top["score"].tolist(),
        "meta": {
            "moyenne_generale": round(df["score"].mean(), 1),
            "nb_employes": len(df),
        }
    }


# ============================================================================
# 2. PRÉSENCE — Prédiction d'absences
# ============================================================================
def absence_prediction(data):
    presence = data["presence"].copy()
    presence["date"] = pd.to_datetime(presence["date"])
    presence["jour_semaine"] = presence["date"].dt.weekday
    presence["mois"] = presence["date"].dt.month

    # Features par employé x jour_semaine x mois -> taux d'absence historique
    features = presence.groupby(["employe_id", "jour_semaine"]).agg(
        taux_absence_hist=("present", lambda x: 1 - x.mean())
    ).reset_index()

    X = presence.merge(features, on=["employe_id", "jour_semaine"])
    feat_cols = ["jour_semaine", "mois", "taux_absence_hist"]
    X_train, X_test, y_train, y_test = train_test_split(
        X[feat_cols], X["present"], test_size=0.2, random_state=42
    )
    clf = RandomForestClassifier(n_estimators=150, max_depth=8, random_state=42)
    clf.fit(X_train, y_train)
    acc = accuracy_score(y_test, clf.predict(X_test))

    # Prédiction du risque d'absence pour les 30 prochains jours (agrégé, tous employés)
    today = datetime.today()
    future_dates = pd.date_range(today, periods=30)
    risques = []
    for d in future_dates:
        jour_semaine = d.weekday()
        mois = d.month
        # risque moyen sur l'ensemble des employés pour ce jour de semaine
        taux_abs_moy = features[features["jour_semaine"] == jour_semaine]["taux_absence_hist"].mean()
        X_pred = pd.DataFrame([{
            "jour_semaine": jour_semaine, "mois": mois,
            "taux_absence_hist": taux_abs_moy if not np.isnan(taux_abs_moy) else 0.1
        }])
        proba_present = clf.predict_proba(X_pred)[0]
        classes = list(clf.classes_)
        p_absent = proba_present[classes.index(0)] if 0 in classes else 0.1
        risques.append({"date": d.strftime("%Y-%m-%d"), "risque_pct": round(float(p_absent) * 100, 1)})

    return {
        "type": "calendar_heatmap",
        "title": "Risque d'absence prévu (30 prochains jours)",
        "data": risques,
        "meta": {"precision_modele_pct": round(acc * 100, 1)}
    }


# ============================================================================
# 3. PROJETS — Prédiction du coût final
# ============================================================================
def project_cost_prediction(data):
    projets = data["projets"].copy()
    termines = projets.dropna(subset=["cout_reel"])
    feat_cols = ["duree_prevue_jours", "budget_prevu", "complexite", "meteo_impact", "nb_employes_assignes"]

    X = termines[feat_cols]
    y = termines["cout_reel"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
    model = RandomForestRegressor(n_estimators=200, max_depth=6, random_state=42)
    model.fit(X_train, y_train)
    mae = mean_absolute_error(y_test, model.predict(X_test))

    en_cours = projets[projets["statut"] != "Terminé"].copy()
    if len(en_cours):
        en_cours["cout_predit"] = model.predict(en_cours[feat_cols]).round(0)
    courbe = []
    for _, p in pd.concat([termines, en_cours], sort=False).sort_values("projet_id").iterrows():
        courbe.append({
            "projet": p["nom_projet"],
            "budget_prevu": float(p["budget_prevu"]),
            "cout_reel": float(p["cout_reel"]) if not pd.isna(p.get("cout_reel", np.nan)) else None,
            "cout_predit": float(p["cout_predit"]) if "cout_predit" in p and not pd.isna(p.get("cout_predit", np.nan))
                           else (float(model.predict(pd.DataFrame([p[feat_cols]]))[0]) if pd.isna(p.get("cout_reel", np.nan)) else None),
        })

    return {
        "type": "line_chart",
        "title": "Budget prévu vs coût prédit vs coût réel",
        "data": courbe,
        "meta": {"erreur_moyenne_dh": round(mae, 0)}
    }


# ============================================================================
# 4. PROJETS — Prédiction de retard
# ============================================================================
def project_delay_prediction(data):
    projets = data["projets"].copy()
    termines = projets.dropna(subset=["retard_jours"]).copy()
    termines["en_retard"] = (termines["retard_jours"] > 5).astype(int)

    feat_cols = ["duree_prevue_jours", "complexite", "meteo_impact", "nb_employes_assignes"]
    X, y = termines[feat_cols], termines["en_retard"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
    clf = RandomForestClassifier(n_estimators=200, max_depth=5, random_state=42)
    clf.fit(X_train, y_train)
    acc = accuracy_score(y_test, clf.predict(X_test)) if len(y_test) else None

    en_cours = projets[projets["statut"] != "Terminé"].copy()
    resultats = []
    if len(en_cours):
        proba = clf.predict_proba(en_cours[feat_cols])[:, 1]
        en_cours["risque_pct"] = (proba * 100).round(1)
        for _, p in en_cours.iterrows():
            niveau = "Élevé" if p["risque_pct"] > 60 else ("Moyen" if p["risque_pct"] > 30 else "Faible")
            resultats.append({"projet": p["nom_projet"], "risque_pct": float(p["risque_pct"]), "niveau": niveau})

    return {
        "type": "gauge",
        "title": "Risque de retard par projet en cours",
        "data": resultats,
        "meta": {"precision_modele_pct": round(acc * 100, 1) if acc is not None else None}
    }


# ============================================================================
# 5. MATÉRIAUX UTILISÉS — Prévision de consommation
# ============================================================================
def material_consumption_forecast(data):
    mu = data["materiaux_utilises"].copy()
    mu["date_utilisation"] = pd.to_datetime(mu["date_utilisation"])

    results = {}
    for mat_nom, grp in mu.groupby("materiau_nom"):
        serie = grp.set_index("date_utilisation").resample("W")["quantite_utilisee"].sum().fillna(0)
        if len(serie) < 4:
            continue
        # feature simple: index temporel -> régression linéaire via RandomForest sur lags
        vals = serie.values
        idx = np.arange(len(vals)).reshape(-1, 1)
        model = RandomForestRegressor(n_estimators=100, max_depth=4, random_state=42)
        model.fit(idx, vals)
        futur_idx = np.arange(len(vals), len(vals) + 4).reshape(-1, 1)
        preds = model.predict(futur_idx)
        results[mat_nom] = {
            "historique": [round(v, 1) for v in vals.tolist()],
            "prevision": [round(float(v), 1) for v in preds.tolist()],
        }

    return {
        "type": "forecast_line",
        "title": "Prévision de consommation hebdomadaire par matériau",
        "data": results,
    }


# ============================================================================
# 6. MATÉRIAUX — Stock intelligent (rupture)
# ============================================================================
def stock_intelligent(data):
    materiaux = data["materiaux"].copy()
    materiaux["jours_avant_rupture"] = (
        (materiaux["stock_actuel"] - materiaux["seuil_alerte"]) / materiaux["conso_moyenne_jour"]
    ).round(1)
    materiaux["alerte"] = materiaux["jours_avant_rupture"] < 15

    materiaux = materiaux.sort_values("jours_avant_rupture")
    return {
        "type": "stock_bars",
        "title": "Stock actuel vs seuil d'alerte",
        "labels": materiaux["nom"].tolist(),
        "stock": materiaux["stock_actuel"].tolist(),
        "seuil": materiaux["seuil_alerte"].tolist(),
        "jours_avant_rupture": materiaux["jours_avant_rupture"].tolist(),
        "unites": materiaux["unite"].tolist(),
        "meta": {
            "nb_alertes": int(materiaux["alerte"].sum()),
            "materiaux_critiques": materiaux[materiaux["alerte"]]["nom"].tolist(),
        }
    }


# ============================================================================
# 7. FOURNISSEURS — Scoring
# ============================================================================
def supplier_scoring(data):
    f = data["fournisseurs"].copy()
    # Normaliser chaque critère sur 0-100 (plus haut = meilleur)
    f["score_delai"] = 100 - (f["delai_livraison_moyen_jours"] / f["delai_livraison_moyen_jours"].max() * 100)
    f["score_qualite"] = 100 - (f["taux_defauts_pct"] / f["taux_defauts_pct"].max() * 100) if f["taux_defauts_pct"].max() > 0 else 100
    f["score_prix"] = 100 - ((f["prix_indice"] - f["prix_indice"].min()) / (f["prix_indice"].max() - f["prix_indice"].min()) * 100)
    f["score_fiabilite"] = f["taux_respect_delai_pct"]
    f["score_global"] = f[["score_delai", "score_qualite", "score_prix", "score_fiabilite"]].mean(axis=1).round(1)
    f = f.sort_values("score_global", ascending=False)

    radar = []
    for _, r in f.iterrows():
        radar.append({
            "fournisseur": r["nom"],
            "prix": round(r["score_prix"], 1),
            "delai": round(r["score_delai"], 1),
            "qualite": round(r["score_qualite"], 1),
            "fiabilite": round(r["score_fiabilite"], 1),
            "score_global": r["score_global"],
        })
    return {
        "type": "radar_chart",
        "title": "Scoring fournisseurs (prix, délai, qualité, fiabilité)",
        "data": radar,
    }


# ============================================================================
# 8. FACTURES — Détection d'anomalies
# ============================================================================
def invoice_anomaly_detection(data):
    fac = data["factures"].copy()
    X = fac[["montant"]].values
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = IsolationForest(contamination=0.05, random_state=42, n_estimators=200)
    fac["anomalie_predite"] = model.fit_predict(X_scaled)
    fac["anomalie_predite"] = (fac["anomalie_predite"] == -1).astype(int)
    fac["anomaly_score"] = -model.score_samples(X_scaled)

    points = []
    for i, r in fac.iterrows():
        points.append({
            "x": int(r["facture_id"]),
            "y": float(r["montant"]),
            "fournisseur": r["fournisseur_nom"],
            "anomalie": bool(r["anomalie_predite"]),
        })
    detectees = int(fac["anomalie_predite"].sum())
    return {
        "type": "scatter_plot",
        "title": "Détection d'anomalies sur les factures",
        "data": points,
        "meta": {
            "nb_anomalies_detectees": detectees,
            "montant_moyen": round(float(fac["montant"].mean()), 0),
        }
    }


# ============================================================================
# 9. PAIEMENTS — Retard de paiement
# ============================================================================
def payment_delay_prediction(data):
    fac = data["factures"].copy()
    pay = data["paiements"].copy()
    df = fac.merge(pay, on="facture_id", suffixes=("", "_p"))

    feat_cols = ["montant", "delai_paiement_prevu_jours"]
    X, y = df[feat_cols], df["paye_en_retard"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
    clf = RandomForestClassifier(n_estimators=150, max_depth=5, random_state=42)
    clf.fit(X_train, y_train)
    acc = accuracy_score(y_test, clf.predict(X_test))

    proba = clf.predict_proba(df[feat_cols])[:, 1]
    df["risque_retard_pct"] = (proba * 100).round(1)
    a_temps = int((df["risque_retard_pct"] < 50).sum())
    a_risque = int((df["risque_retard_pct"] >= 50).sum())

    top_risque = df.sort_values("risque_retard_pct", ascending=False).head(10)
    return {
        "type": "donut_chart",
        "title": "Répartition des factures : à temps vs risque de retard",
        "labels": ["À temps", "Risque de retard"],
        "values": [a_temps, a_risque],
        "top_risque": [
            {"facture_id": int(r["facture_id"]), "fournisseur": r["fournisseur_nom"],
             "montant": float(r["montant"]), "risque_pct": float(r["risque_retard_pct"])}
            for _, r in top_risque.iterrows()
        ],
        "meta": {"precision_modele_pct": round(acc * 100, 1)}
    }


# ============================================================================
# 10. ÉQUIPEMENTS — Maintenance prédictive
# ============================================================================
def equipment_maintenance_prediction(data):
    eq = data["equipements"].copy()
    # Score de risque de panne (heuristique + modèle simple non supervisé)
    eq["usure_normalisee"] = eq["heures_utilisation_total"] / eq["heures_utilisation_total"].max()
    eq["retard_maintenance_normalise"] = eq["jours_depuis_derniere_maintenance"] / eq["jours_depuis_derniere_maintenance"].max()
    eq["historique_pannes_normalise"] = eq["nb_pannes_historique"] / max(eq["nb_pannes_historique"].max(), 1)

    eq["risque_panne_pct"] = (
        eq["usure_normalisee"] * 35 +
        eq["retard_maintenance_normalise"] * 40 +
        eq["historique_pannes_normalise"] * 25
    ).round(1) * 100 / 100
    eq["risque_panne_pct"] = (eq["risque_panne_pct"] * 100).round(1) if eq["risque_panne_pct"].max() <= 1 else eq["risque_panne_pct"]
    eq["risque_panne_pct"] = eq["risque_panne_pct"].clip(0, 100)

    eq["niveau"] = pd.cut(eq["risque_panne_pct"], bins=[-1, 30, 60, 101], labels=["Faible", "Moyen", "Élevé"])
    eq = eq.sort_values("risque_panne_pct", ascending=False)

    timeline = [{
        "equipement": r["nom"],
        "risque_pct": float(r["risque_panne_pct"]),
        "niveau": str(r["niveau"]),
        "jours_depuis_maintenance": int(r["jours_depuis_derniere_maintenance"]),
        "maintenance_recommandee_dans_jours": max(0, int(30 - r["jours_depuis_derniere_maintenance"] * r["risque_panne_pct"] / 100)),
    } for _, r in eq.iterrows()]

    return {
        "type": "timeline_gauge",
        "title": "Risque de panne par équipement",
        "data": timeline,
        "meta": {"nb_equipements_critiques": int((eq["niveau"] == "Élevé").sum())}
    }


# ============================================================================
# 11. CLIENTS — Segmentation
# ============================================================================
def client_segmentation(data):
    cl = data["clients"].copy()
    feat_cols = ["nb_projets", "montant_total_engage", "frequence_commande_par_an"]
    X = cl[feat_cols].values
    X_scaled = StandardScaler().fit_transform(X)

    k = 3
    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    cl["cluster"] = km.fit_predict(X_scaled)

    # Nommer les clusters selon la valeur moyenne engagée
    cluster_val = cl.groupby("cluster")["montant_total_engage"].mean().sort_values()
    noms = {cid: label for cid, label in zip(cluster_val.index, ["Occasionnel", "Régulier", "Grand compte"])}
    cl["segment"] = cl["cluster"].map(noms)

    points = [{
        "x": float(r["nb_projets"]),
        "y": float(r["montant_total_engage"]),
        "client": r["nom"],
        "segment": r["segment"],
    } for _, r in cl.iterrows()]

    return {
        "type": "cluster_scatter",
        "title": "Segmentation des clients (projets vs montant engagé)",
        "data": points,
        "meta": {"segments": cl["segment"].value_counts().to_dict()}
    }


# ============================================================================
# 12. ÉQUIPES PROJET — Optimisation
# ============================================================================
def team_optimization(data):
    ep = data["equipes_projet"].copy()

    # Bins pour construire une matrice taille équipe x diversité -> performance moyenne
    ep["taille_bin"] = pd.cut(ep["taille_equipe"], bins=[0, 8, 16, 24, 100],
                                labels=["1-8", "9-16", "17-24", "25+"])
    ep["diversite_bin"] = pd.cut(ep["diversite_postes"], bins=[0, 3, 6, 10],
                                   labels=["Faible (1-3)", "Moyenne (4-6)", "Forte (7-10)"])

    matrice = ep.groupby(["taille_bin", "diversite_bin"], observed=True)["score_performance"].mean().round(1)
    heat = []
    for (taille, diversite), val in matrice.items():
        heat.append({"taille": str(taille), "diversite": str(diversite), "performance": float(val)})

    # Modèle prédictif simple pour identifier les facteurs les plus importants
    feat_cols = ["taille_equipe", "diversite_postes", "anciennete_moyenne_annees"]
    X, y = ep[feat_cols], ep["score_performance"]
    model = RandomForestRegressor(n_estimators=150, max_depth=4, random_state=42)
    model.fit(X, y)
    importances = dict(zip(feat_cols, [round(float(i), 3) for i in model.feature_importances_]))

    meilleure = ep.loc[ep["score_performance"].idxmax()]
    return {
        "type": "matrix_heatmap",
        "title": "Performance moyenne selon taille et diversité de l'équipe",
        "data": heat,
        "meta": {
            "facteurs_importance": importances,
            "meilleure_config": {
                "taille_equipe": int(meilleure["taille_equipe"]),
                "diversite_postes": int(meilleure["diversite_postes"]),
                "score_performance": float(meilleure["score_performance"]),
            }
        }
    }


# ============================================================================
# Registre central de tous les modules ML
# ============================================================================
MODULES = {
    "employes": {"fn": employee_performance, "titre": "Employés — Analyse de performance"},
    "presence": {"fn": absence_prediction, "titre": "Présence — Prédiction d'absences"},
    "projets_cout": {"fn": project_cost_prediction, "titre": "Projets — Prédiction du coût"},
    "projets_retard": {"fn": project_delay_prediction, "titre": "Projets — Prédiction de retard"},
    "materiaux_utilises": {"fn": material_consumption_forecast, "titre": "Matériaux utilisés — Prévision de consommation"},
    "materiaux": {"fn": stock_intelligent, "titre": "Matériaux — Stock intelligent"},
    "fournisseurs": {"fn": supplier_scoring, "titre": "Fournisseurs — Scoring"},
    "factures": {"fn": invoice_anomaly_detection, "titre": "Factures — Détection d'anomalies"},
    "paiements": {"fn": payment_delay_prediction, "titre": "Paiements — Retard de paiement"},
    "equipements": {"fn": equipment_maintenance_prediction, "titre": "Équipements — Maintenance prédictive"},
    "clients": {"fn": client_segmentation, "titre": "Clients — Segmentation"},
    "equipes_projet": {"fn": team_optimization, "titre": "Équipes projet — Optimisation"},
}


def run_module(name, data):
    if name not in MODULES:
        raise ValueError(f"Module inconnu: {name}")
    return MODULES[name]["fn"](data)


def run_all(data):
    return {name: run_module(name, data) for name in MODULES}


if __name__ == "__main__":
    launch()
