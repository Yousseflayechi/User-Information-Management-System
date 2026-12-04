"""
AMIHAS Management System - Table metadata

Each entry drives the grid columns AND the auto-generated add/edit form.
Field "type" is one of: text, number, date, choice, fk, bool
For "fk" fields:
    ref_query   -> SQL returning (id, display_label) used to fill the combobox
    ref_table   -> underlying table name (for reference only / cascading UI)
"""

SECURITY_QUESTIONS = [
    "Quel est le nom de votre premier animal de compagnie ?",
    "Quelle est votre ville de naissance ?",
    "Quel est le nom de jeune fille de votre mere ?",
    "Quel est le nom de votre ecole primaire ?",
    "Quel est le prenom de votre meilleur ami d'enfance ?",
]

TABLE_META = {
    "employees": {
        "label": "Employes",
        "icon": "\U0001F465",
        "columns": [
            {"name": "first_name", "label": "Prenom", "type": "text", "required": True},
            {"name": "last_name", "label": "Nom", "type": "text", "required": True},
            {"name": "phone_number", "label": "Telephone", "type": "text"},
            {"name": "email", "label": "Email", "type": "text"},
            {"name": "job_title", "label": "Poste", "type": "text", "required": True},
            {"name": "department", "label": "Departement", "type": "text"},
            {"name": "hire_date", "label": "Date d'embauche", "type": "date"},
            {"name": "salary", "label": "Salaire (MAD)", "type": "number"},
            {"name": "status", "label": "Statut", "type": "choice",
             "choices": ["Active", "Inactive", "Leave"]},
        ],
    },
    "clients": {
        "label": "Clients",
        "icon": "\U0001F91D",
        "columns": [
            {"name": "client_name", "label": "Nom du client", "type": "text", "required": True},
            {"name": "client_type", "label": "Type", "type": "choice",
             "choices": ["Public", "Private"], "required": True},
            {"name": "contact_name", "label": "Contact", "type": "text"},
            {"name": "phone_number", "label": "Telephone", "type": "text"},
            {"name": "email", "label": "Email", "type": "text"},
            {"name": "city", "label": "Ville", "type": "text"},
            {"name": "address", "label": "Adresse", "type": "text"},
        ],
    },
    "projects": {
        "label": "Projets",
        "icon": "\U0001F3D7",
        "columns": [
            {"name": "project_name", "label": "Nom du projet", "type": "text", "required": True},
            {"name": "client_id", "label": "Client", "type": "fk",
             "ref_table": "clients",
             "ref_query": "SELECT id, client_name FROM clients ORDER BY client_name"},
            {"name": "city", "label": "Ville", "type": "text"},
            {"name": "start_date", "label": "Date de debut", "type": "date"},
            {"name": "expected_end_date", "label": "Date de fin prevue", "type": "date"},
            {"name": "budget", "label": "Budget (MAD)", "type": "number"},
            {"name": "status", "label": "Statut", "type": "choice",
             "choices": ["Planned", "In Progress", "Paused", "Completed", "Cancelled"]},
            {"name": "progress", "label": "Avancement (%)", "type": "number"},
        ],
    },
    "suppliers": {
        "label": "Fournisseurs",
        "icon": "\U0001F69A",
        "columns": [
            {"name": "supplier_name", "label": "Nom du fournisseur", "type": "text", "required": True},
            {"name": "contact_name", "label": "Contact", "type": "text"},
            {"name": "phone_number", "label": "Telephone", "type": "text"},
            {"name": "email", "label": "Email", "type": "text"},
            {"name": "city", "label": "Ville", "type": "text"},
            {"name": "category", "label": "Categorie", "type": "text"},
            {"name": "status", "label": "Statut", "type": "choice",
             "choices": ["Active", "Inactive"]},
        ],
    },
    "materials": {
        "label": "Materiaux",
        "icon": "\U0001F9F1",
        "columns": [
            {"name": "material_name", "label": "Materiau", "type": "text", "required": True},
            {"name": "category", "label": "Categorie", "type": "text"},
            {"name": "unit", "label": "Unite", "type": "text", "required": True},
            {"name": "unit_price", "label": "Prix unitaire", "type": "number"},
            {"name": "stock_quantity", "label": "Stock", "type": "number"},
            {"name": "minimum_stock", "label": "Stock minimum", "type": "number"},
            {"name": "supplier_id", "label": "Fournisseur", "type": "fk",
             "ref_table": "suppliers",
             "ref_query": "SELECT id, supplier_name FROM suppliers ORDER BY supplier_name"},
        ],
    },
    "project_materials": {
        "label": "Materiaux utilises",
        "icon": "\U0001F4E6",
        "columns": [
            {"name": "project_id", "label": "Projet", "type": "fk", "required": True,
             "ref_table": "projects",
             "ref_query": "SELECT id, project_name FROM projects ORDER BY project_name"},
            {"name": "material_id", "label": "Materiau", "type": "fk", "required": True,
             "ref_table": "materials",
             "ref_query": "SELECT id, material_name FROM materials ORDER BY material_name"},
            {"name": "quantity", "label": "Quantite", "type": "number", "required": True},
            {"name": "used_date", "label": "Date d'utilisation", "type": "date"},
        ],
    },
    "equipment": {
        "label": "Equipements",
        "icon": "\U0001F6E0",
        "columns": [
            {"name": "equipment_name", "label": "Equipement", "type": "text", "required": True},
            {"name": "equipment_type", "label": "Type", "type": "text"},
            {"name": "brand", "label": "Marque", "type": "text"},
            {"name": "registration_number", "label": "N° immatriculation", "type": "text"},
            {"name": "purchase_date", "label": "Date d'achat", "type": "date"},
            {"name": "status", "label": "Statut", "type": "choice",
             "choices": ["Available", "In Use", "Maintenance", "Out of Service"]},
            {"name": "project_id", "label": "Projet assigne", "type": "fk",
             "ref_table": "projects",
             "ref_query": "SELECT id, project_name FROM projects ORDER BY project_name"},
        ],
    },
    "invoices": {
        "label": "Factures",
        "icon": "\U0001F9FE",
        "columns": [
            {"name": "invoice_number", "label": "N° facture", "type": "text", "required": True},
            {"name": "client_id", "label": "Client", "type": "fk",
             "ref_table": "clients",
             "ref_query": "SELECT id, client_name FROM clients ORDER BY client_name"},
            {"name": "project_id", "label": "Projet", "type": "fk",
             "ref_table": "projects",
             "ref_query": "SELECT id, project_name FROM projects ORDER BY project_name"},
            {"name": "invoice_date", "label": "Date de facture", "type": "date"},
            {"name": "due_date", "label": "Date d'echeance", "type": "date"},
            {"name": "total_amount", "label": "Montant total", "type": "number", "required": True},
            {"name": "status", "label": "Statut", "type": "choice",
             "choices": ["Pending", "Partially Paid", "Paid", "Overdue", "Cancelled"]},
        ],
    },
    "payments": {
        "label": "Paiements",
        "icon": "\U0001F4B3",
        "columns": [
            {"name": "invoice_id", "label": "Facture", "type": "fk", "required": True,
             "ref_table": "invoices",
             "ref_query": "SELECT id, invoice_number FROM invoices ORDER BY invoice_number"},
            {"name": "payment_date", "label": "Date de paiement", "type": "date"},
            {"name": "amount", "label": "Montant", "type": "number", "required": True},
            {"name": "payment_method", "label": "Methode", "type": "choice",
             "choices": ["Cash", "Bank Transfer", "Cheque", "Card"]},
            {"name": "reference_number", "label": "Reference", "type": "text"},
        ],
    },
    "attendance": {
        "label": "Presence",
        "icon": "\U0001F550",
        "columns": [
            {"name": "employee_id", "label": "Employe", "type": "fk", "required": True,
             "ref_table": "employees",
             "ref_query": "SELECT id, first_name || ' ' || last_name FROM employees ORDER BY first_name"},
            {"name": "project_id", "label": "Projet", "type": "fk",
             "ref_table": "projects",
             "ref_query": "SELECT id, project_name FROM projects ORDER BY project_name"},
            {"name": "attendance_date", "label": "Date", "type": "date"},
            {"name": "check_in", "label": "Heure d'arrivee (HH:MM)", "type": "text"},
            {"name": "check_out", "label": "Heure de depart (HH:MM)", "type": "text"},
            {"name": "status", "label": "Statut", "type": "choice",
             "choices": ["Present", "Absent", "Late", "Leave"]},
        ],
    },
    "project_employees": {
        "label": "Equipes projet",
        "icon": "\U0001F477",
        "columns": [
            {"name": "project_id", "label": "Projet", "type": "fk", "required": True,
             "ref_table": "projects",
             "ref_query": "SELECT id, project_name FROM projects ORDER BY project_name"},
            {"name": "employee_id", "label": "Employe", "type": "fk", "required": True,
             "ref_table": "employees",
             "ref_query": "SELECT id, first_name || ' ' || last_name FROM employees ORDER BY first_name"},
            {"name": "role_on_project", "label": "Role", "type": "text"},
            {"name": "assigned_date", "label": "Date d'affectation", "type": "date"},
        ],
    },
    "users": {
        "label": "Utilisateurs",
        "icon": "\U0001F510",
        "columns": [
            {"name": "employee_id", "label": "Employe lie", "type": "fk",
             "ref_table": "employees",
             "ref_query": "SELECT id, first_name || ' ' || last_name FROM employees ORDER BY first_name"},
            {"name": "username", "label": "Nom d'utilisateur", "type": "text", "required": True},
            {"name": "password_hash", "label": "Mot de passe", "type": "password", "required": True},
            {"name": "role", "label": "Role", "type": "choice",
             "choices": ["Admin", "Manager", "Accountant", "HR", "Project Manager", "User"]},
            {"name": "is_active", "label": "Actif", "type": "bool", "default": True},
            {"name": "security_question", "label": "Question de securite", "type": "choice",
             "required": True, "choices": SECURITY_QUESTIONS},
            {"name": "security_answer_hash", "label": "Reponse a la question de securite",
             "type": "answer", "required": True},
        ],
    },
}

TABLE_ORDER = [
    "employees", "clients", "projects", "suppliers", "materials",
    "project_materials", "equipment", "invoices", "payments",
    "attendance", "project_employees", "users",
]
