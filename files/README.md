# AMIHAS - Management System

A desktop management app (Tkinter + PostgreSQL) for AMIHAS, covering all 12 modules:
Employees, Clients, Projects, Suppliers, Materials, Project Materials, Equipment,
Invoices, Payments, Attendance, Project Teams, and Users.

## What changed vs. the original file

The original script had a few bugs that would have prevented it from ever running:
- `tk.Frame(...)` was used but only `from tkinter import *` was imported (no `tk` name existed)
- Inconsistent indentation in the `CREATE TABLE` block would raise an `IndentationError`
- The sidebar/combobox code sat outside any function, and `mainloop()` was never called,
  so the window would never actually appear
- Every table was defined but there was no way to view, add, edit, or delete data

This rebuild fixes all of that and adds a full sidebar UI with create/read/update/delete
for every table, generated automatically from a table-metadata dictionary (`models.py`) so
adding a 13th table later doesn't mean writing a new screen from scratch.

## Project structure

```
amihas_app/
├── config.py    # DB credentials + color palette (edit DB_CONFIG here)
├── db.py        # schema creation + generic CRUD (insert/update/delete/fetch)
├── models.py    # per-table field definitions (labels, types, dropdowns, foreign keys)
├── app.py        # UI: sidebar, dashboard, CRUD grid + forms  -> run this file
└── requirements.txt
```

## Setup

1. Install PostgreSQL and create a database (default expected name: `user_info`).
2. Edit `config.py` with your host/user/password if different from the defaults
   already in the original script (`postgres` / `123456`).
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   On Linux, tkinter itself is usually a separate OS package:
   ```bash
   sudo apt install python3-tk
   ```
4. Run the app:
   ```bash
   python app.py
   ```
   Tables are created automatically on first launch (`CREATE TABLE IF NOT EXISTS`).

## Login & first run

- The **first time** you launch the app (empty `users` table), you'll be asked to create
  the initial **Admin** account: username, password, role (locked to Admin), and a
  **security question + answer** (used for password recovery).
- After that, every launch shows a **login screen**. Inactive accounts (`is_active = No`)
  are blocked from logging in.
- **Forgot password?** on the login screen walks through: enter your username → answer
  your security question → set a new password. This is fully local (no email server is
  configured) — the security answer is hashed and compared the same way a password is.
  Answers are checked case-insensitively. After 3 wrong answers the dialog closes.
- Passwords and security answers are hashed with SHA-256 before being stored; for anything
  beyond local/demo use, swap this for `bcrypt`/`passlib` with per-user salts (see `hash_password()`
  in `app.py`).
- The sidebar footer shows the logged-in user and a **Deconnexion** (logout) button that
  returns to the login screen.
- Every user managed in the **Utilisateurs** module now also has a security question set —
  edit an existing user and leave the password/answer fields blank to keep them unchanged.

## Using the app

- The left sidebar switches between the Dashboard and each of the 12 modules.
- Inside a module: **+ Ajouter** opens a form to create a record, **Modifier** edits the
  currently selected row, **Supprimer** deletes it (with a confirmation prompt), and
  **Actualiser** reloads the grid from the database.
- Fields that reference another table (e.g. a project's Client, an invoice's Project)
  show a dropdown of existing records instead of a raw ID — pick the client/project by name.
- User passwords are hashed (SHA-256) before being stored; leave the password field blank
  when editing an existing user to keep their current password.

## Notes / next steps you may want

- The `password_hash` field currently uses SHA-256 for simplicity. For a production login
  system, consider `bcrypt` or `passlib` with per-user salts.
- There's no authentication screen yet (no login gate) — the `users` table exists and is
  manageable, but the app itself doesn't currently check credentials on startup. Say the
  word if you'd like a login screen added that uses it.
- `config.py` stores the DB password in plain text, matching the original script; for
  anything beyond local development, move it to an environment variable instead.
