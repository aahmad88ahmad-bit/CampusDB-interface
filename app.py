"""CampusDB desktop interface. Run this file to open the application."""

import tkinter as tk
from tkinter import font as tkfont, messagebox, ttk

from mysql.connector import Error as MySQLError

import database
from schema import REFERENCES, TABLES, display_value, parse_value, validate_record

BACKGROUND = "#f3f6fb"
PANEL = "#ffffff"
TEXT = "#14253e"
MUTED = "#50647f"
BORDER = "#cbd6e3"
NAV = "#182942"
NAV_SELECTED = "#314769"
ACCENT = "#1d54c9"


def style_app(root):
    root.configure(background=BACKGROUND)
    default_font = tkfont.nametofont("TkDefaultFont", root=root)
    family = default_font.actual("family")
    if root.tk.call("tk", "windowingsystem") == "win32":
        family = "Segoe UI"
    font = (family, 10)
    row_height = max(32, default_font.metrics("linespace") + 12)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=font, background=BACKGROUND, foreground=TEXT)
    style.configure("TButton", padding=(12, 7), background=PANEL, bordercolor=BORDER)
    style.map("TButton", background=[("active", "#e6eefb")], foreground=[("disabled", "#6b7d96")])
    style.configure("Accent.TButton", background=ACCENT, foreground=PANEL, bordercolor=ACCENT)
    style.map("Accent.TButton", background=[("active", "#1945a4")])
    style.configure("Nav.TButton", anchor="w", background=NAV, foreground=PANEL, borderwidth=0, padding=(14, 10))
    style.configure("Selected.Nav.TButton", background=NAV_SELECTED)
    style.map("Nav.TButton", background=[("active", NAV_SELECTED)])
    style.configure("Title.TLabel", font=(family, 25, "bold"))
    style.configure("DialogTitle.TLabel", font=(family, 17, "bold"))
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("Error.TLabel", foreground="#a2242c")
    style.configure("TEntry", padding=(7, 6), fieldbackground=PANEL, bordercolor=BORDER)
    style.configure("TCombobox", padding=(6, 5), bordercolor=BORDER)
    style.map("TCombobox", fieldbackground=[("readonly", PANEL)], foreground=[("readonly", TEXT)])
    style.configure("Treeview", rowheight=row_height, fieldbackground=PANEL, background=PANEL, bordercolor=BORDER)
    style.configure("Treeview.Heading", background="#e7edf7", font=(family, 10, "bold"), padding=(7, 8))
    style.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", PANEL)])
    return family


class CampusApp:
    def __init__(self, root):
        self.root = root
        self.table = TABLES[0]
        self.rows = {}
        self.query = ""
        self.page = 0
        self.search_text = tk.StringVar(root)
        self.status = tk.StringVar(root)
        self.title = tk.StringVar(root)
        self.page_info = tk.StringVar(root)
        self.tabs = {}
        self.build()
        self.select_table(self.table, load=False)
        root.after_idle(self.refresh)

    def build(self):
        root = self.root
        root.title("CampusDB")
        root.geometry("1160x700")
        root.minsize(830, 480)
        family = style_app(root)

        nav = tk.Frame(root, bg=NAV, padx=14, pady=24)
        nav.pack(side="left", fill="y")
        tk.Label(nav, text="CampusDB", bg=NAV, fg=PANEL, font=(family, 20, "bold")).pack(
            anchor="w", padx=12, pady=(4, 24)
        )
        for table in TABLES:
            button = ttk.Button(nav, text=table.title, style="Nav.TButton",
                                command=lambda item=table: self.select_table(item))
            button.pack(fill="x", pady=2)
            self.tabs[table.name] = button

        content = ttk.Frame(root, padding=(22, 20))
        content.pack(side="left", fill="both", expand=True)
        heading = ttk.Frame(content)
        heading.pack(fill="x", pady=(0, 18))
        ttk.Label(heading, textvariable=self.title, style="Title.TLabel").pack(side="left")
        ttk.Button(heading, text="Add record", style="Accent.TButton",
                   command=self.open_form).pack(side="right")
        self.edit_button = ttk.Button(heading, text="Edit selected",
                                      command=lambda: self.open_form(edit=True))
        self.edit_button.pack(side="right", padx=(0, 8))

        toolbar = ttk.Frame(content)
        toolbar.pack(fill="x", pady=(0, 12))
        ttk.Label(toolbar, text="Search").pack(side="left", padx=(0, 8))
        entry = ttk.Entry(toolbar, textvariable=self.search_text, width=16)
        entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        entry.bind("<Return>", lambda _event: self.search())
        ttk.Button(toolbar, text="Find", command=self.search).pack(side="left")
        ttk.Button(toolbar, text="Clear", command=self.clear_search).pack(side="left", padx=6)
        ttk.Button(toolbar, text="Refresh", command=self.refresh).pack(side="left")

        grid = ttk.Frame(content)
        grid.pack(fill="both", expand=True)
        grid.columnconfigure(0, weight=1)
        grid.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(grid, show="headings", selectmode="browse")
        self.tree.tag_configure("alternate", background="#f4f7fc")
        self.tree.bind("<<TreeviewSelect>>", self.sync_selection)
        self.tree.bind("<Double-1>", self.double_click)
        self.tree.bind("<Return>", lambda _event: self.open_form(edit=True))
        vertical = ttk.Scrollbar(grid, command=self.tree.yview)
        horizontal = ttk.Scrollbar(grid, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")

        bottom = ttk.Frame(content)
        bottom.pack(fill="x", pady=(12, 4))
        ttk.Label(bottom, textvariable=self.page_info, style="Muted.TLabel").pack(side="left")
        self.next_button = ttk.Button(bottom, text="Next", command=lambda: self.change_page(1))
        self.next_button.pack(side="right")
        self.previous_button = ttk.Button(bottom, text="Previous", command=lambda: self.change_page(-1))
        self.previous_button.pack(side="right", padx=(0, 6))
        ttk.Label(content, textvariable=self.status, style="Muted.TLabel").pack(anchor="w")

    def select_table(self, table, load=True):
        self.table = table
        self.title.set(table.title)
        self.search_text.set("")
        self.query = ""
        self.page = 0
        self.status.set("")
        self.page_info.set("")
        for name, button in self.tabs.items():
            button.configure(style="Selected.Nav.TButton" if name == table.name else "Nav.TButton")
        self.render_rows([], False)
        self.page_info.set("No records loaded")
        self.tree.configure(columns=[field.name for field in table.visible_fields])
        for field in table.visible_fields:
            self.tree.heading(field.name, text=field.label, anchor="w")
            self.tree.column(field.name, width=field.width, minwidth=field.width, anchor="w")
        if load:
            self.refresh()

    def render_rows(self, rows, has_more):
        self.tree.delete(*self.tree.get_children())
        self.rows.clear()
        for index, row in enumerate(rows):
            row_id = str(row[self.table.key])
            self.rows[row_id] = row
            values = [display_value(row[field.name]) for field in self.table.visible_fields]
            tags = ("alternate",) if index % 2 else ()
            self.tree.insert("", "end", iid=row_id, values=values, tags=tags)
        self.tree.yview_moveto(0)
        self.sync_selection()
        first = self.page * database.PAGE_SIZE + 1
        self.page_info.set(f"Rows {first}–{first + len(rows) - 1}" if rows else "No matching records")
        self.previous_button.state(["!disabled"] if self.page else ["disabled"])
        self.next_button.state(["!disabled"] if has_more else ["disabled"])

    def load_records(self, query, page, notice=""):
        try:
            rows, has_more = database.records(self.table, query, page)
            if page and not rows:
                page = 0
                rows, has_more = database.records(self.table, query, page)
        except (MySQLError, database.ConfigError) as error:
            self.status.set(f"{notice} Refresh failed." if notice else "Could not load records.")
            messagebox.showerror("CampusDB", database.error_message(error), parent=self.root)
            return
        self.query, self.page = query, page
        self.render_rows(rows, has_more)
        if not notice:
            if query:
                notice = "Search results"
            elif rows:
                notice = "Select a row to edit it."
        self.status.set(notice)

    def refresh(self, notice=""):
        self.load_records(self.query, self.page, notice)

    def search(self):
        self.load_records(self.search_text.get().strip(), 0)

    def clear_search(self):
        self.search_text.set("")
        self.search()

    def change_page(self, direction):
        self.load_records(self.query, self.page + direction)

    def sync_selection(self, _event=None):
        self.edit_button.state(["!disabled"] if self.tree.selection() else ["disabled"])

    def double_click(self, event):
        if self.tree.identify_row(event.y):
            self.open_form(edit=True)

    def open_form(self, edit=False):
        record = None
        if edit:
            selection = self.tree.selection()
            if not selection:
                return
            record = self.rows[selection[0]]
        try:
            choices = database.reference_choices(self.table)
        except (MySQLError, database.ConfigError) as error:
            messagebox.showerror("CampusDB", database.error_message(error), parent=self.root)
            return
        RecordForm(self.root, self.table, record, choices, self.refresh)


class RecordForm:
    def __init__(self, parent, table, record, references, on_saved):
        self.table = table
        self.record = record
        self.on_saved = on_saved
        self.inputs = {}
        self.options = {}
        self.initial = {}
        self.window = tk.Toplevel(parent)
        self.window.withdraw()
        self.window.configure(background=BACKGROUND)
        self.window.transient(parent)
        self.window.resizable(False, False)
        name = "user account" if table.name == "UserAccount" else table.name.lower()
        title = f"Add {name}" if record is None else f"Edit {name} #{record[table.key]}"
        self.window.title(title)

        panel = ttk.Frame(self.window, padding=(22, 18))
        panel.pack(fill="both", expand=True)
        panel.columnconfigure(1, minsize=355)
        ttk.Label(panel, text=title, style="DialogTitle.TLabel").grid(row=0, columnspan=2, sticky="w")
        hint = "Fields marked * are required. Enter a new ID." if record is None else "Fields marked * are required."
        ttk.Label(panel, text=hint, style="Muted.TLabel").grid(row=1, columnspan=2, sticky="w", pady=(3, 12))

        first_input = None
        for row_index, field in enumerate(table.fields, start=2):
            locked = record is not None and field.name == table.key
            optional = field.optional or locked or (field.kind == "password" and record is not None)
            label = field.label if optional else f"{field.label} *"
            if field.kind in {"date", "time"}:
                label += " (YYYY-MM-DD)" if field.kind == "date" else " (HH:MM)"
            ttk.Label(panel, text=label).grid(row=row_index, column=0, sticky="w", padx=(0, 14))
            value = record.get(field.name) if record is not None else None
            variable = tk.StringVar(self.window, value=display_value(value))
            if field.name in references:
                labels = REFERENCES[field.name][1]
                options = {
                    f"{item[field.name]}  |  " + " / ".join(str(item[label]) for label in labels): item[field.name]
                    for item in references[field.name]
                }
                if field.optional:
                    options = {"(None)": None, **options}
                variable.set(next((label for label, key in options.items() if key == value), ""))
                self.options[field.name] = options
                widget = ttk.Combobox(panel, textvariable=variable, values=list(options), state="readonly")
            elif field.choices:
                widget = ttk.Combobox(panel, textvariable=variable, values=field.choices, state="readonly")
            elif field.kind == "password":
                widget = ttk.Entry(panel, textvariable=variable, show="*")
            else:
                widget = ttk.Entry(panel, textvariable=variable, state="readonly" if locked else "normal")
            widget.grid(row=row_index, column=1, sticky="ew", pady=2)
            self.inputs[field.name] = variable
            self.initial[field.name] = variable.get()
            if first_input is None and not locked:
                first_input = widget

        footer_row = len(table.fields) + 2
        hint = ""
        if table.name == "Enrollment":
            hint = "Enter a final grade only when the status is Completed."
        elif table.name == "Section":
            hint = "Section choices use existing courses, instructors, semesters and classrooms."
        elif table.name == "UserAccount" and record is not None:
            hint = "Leave the password blank to keep the existing password hash."
        if hint:
            ttk.Label(panel, text=hint, style="Muted.TLabel", wraplength=510).grid(
                row=footer_row, columnspan=2, sticky="w", pady=(7, 0)
            )
        self.feedback = tk.StringVar(self.window)
        ttk.Label(panel, textvariable=self.feedback, style="Error.TLabel", wraplength=510).grid(
            row=footer_row + 1, columnspan=2, sticky="w", pady=(8, 2)
        )
        buttons = ttk.Frame(panel)
        buttons.grid(row=footer_row + 2, columnspan=2, sticky="e")
        ttk.Button(buttons, text="Cancel", command=self.window.destroy).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Save record", style="Accent.TButton", command=self.save).pack(side="left")
        self.window.bind("<Escape>", lambda _event: self.window.destroy())
        self.window.update_idletasks()
        width, height = self.window.winfo_reqwidth(), self.window.winfo_reqheight()
        x = max(0, parent.winfo_rootx() + (parent.winfo_width() - width) // 2)
        y = min(max(0, parent.winfo_rooty() + (parent.winfo_height() - height) // 2),
                max(0, self.window.winfo_screenheight() - height - 60))
        self.window.geometry(f"+{x}+{y}")
        self.window.deiconify()
        self.window.wait_visibility()
        self.window.grab_set()
        if first_input is not None:
            first_input.focus_set()

    def form_values(self):
        values = {} if self.record is None else self.record.copy()
        for field in self.table.fields:
            raw = self.inputs[field.name].get()
            if self.record is not None and raw == self.initial[field.name]:
                continue
            if field.name in self.options:
                options = self.options[field.name]
                if raw not in options:
                    action = "Choose an existing record" if options else "Add a referenced record first"
                    raise ValueError(f"{field.label}: {action.lower()}.")
                values[field.name] = options[raw]
            else:
                values[field.name] = parse_value(field, raw)
        return values

    def save(self):
        try:
            values = self.form_values()
            validate_record(self.table, values)
            if self.record is None:
                database.insert_record(self.table, values)
                notice = "Record added."
            else:
                changes = {name: value for name, value in values.items() if value != self.record.get(name)}
                if not changes:
                    self.feedback.set("No changes to save.")
                    return
                database.update_record(self.table, self.record[self.table.key], changes)
                notice = "Record updated."
        except ValueError as error:
            self.feedback.set(str(error))
            return
        except MySQLError as error:
            messagebox.showerror("Could not save", database.error_message(error), parent=self.window)
            return
        self.window.destroy()
        self.on_saved(notice)


if __name__ == "__main__":
    window = tk.Tk()
    CampusApp(window)
    window.mainloop()
