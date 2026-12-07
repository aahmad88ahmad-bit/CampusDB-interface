# CampusDB

CampusDB is a Python desktop app for the university database in *CampusDB Final Report*. It uses Tkinter and ttk for the interface and MySQL Connector/Python to access the existing database.

## Web demo

The `docs/` folder contains a browser demo for phones and computers. It supports viewing, searching, inserting, and updating records in all nine tables using sample data. Changes stay in the current browser. The demo manages sample account roles and relationships without collecting passwords. The Windows application connects to your local MySQL database.

## Run on Windows 11

1. Install Python 3.11 or newer from [python.org](https://www.python.org/downloads/windows/) with **Tcl/Tk and IDLE** selected. Use the `py` launcher.
2. Start your local MySQL service. The CampusDB schema from section 4.1 of the report should already exist. Section forms list existing Semester and Classroom records in their dropdowns.
3. Extract the project folder, open it in File Explorer, and start PowerShell in that folder. Run:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   Copy-Item .env.example .env
   notepad .env
   ```

4. In `.env`, set `DB_USER` and `DB_PASSWORD` to your MySQL credentials. Adjust `DB_HOST`, `DB_PORT`, and `DB_NAME` if needed. Copy the database name exactly as your server reports it. Use a MySQL account with `SELECT`, `INSERT`, and `UPDATE` on the nine editable tables.
5. Save `.env` and launch:

   ```powershell
   .\.venv\Scripts\python.exe app.py
   ```

   If CampusDB cannot connect, check the local MySQL service and settings. Save any changes to `.env` and click **Refresh** to retry. Credentials are read from the local `.env` beside the script. Git ignores this file.

## Demonstrate the interface bonus

- **View and discover records.** Open any of the nine tables in the sidebar. Enter part of a name, email, date, status, code, or ID and click **Find** or press Enter. The app searches the displayed columns for that text. Use **Clear** to show all records and **Previous** or **Next** to page through large results.
- **Insert.** Open Departments, click **Add record**, and enter an unused department ID, a unique name, and an optional office location. Click **Save record**, then search for the name to show the saved row.
- **Update.** Select the new department and click **Edit selected**, or double-click the row. Change the office location, save, and refresh to confirm that the change is stored.

The report defines the primary keys as manually assigned integers. Enter an unused ID for an insert. The editor keeps the primary key fixed during updates. Use the dropdowns to select existing foreign-key records. Enter dates as `YYYY-MM-DD` and times in 24-hour `HH:MM` or `HH:MM:SS` format. A blank office location or final grade is saved as SQL `NULL`. A completed enrollment requires a grade from 0 to 100. Active and dropped enrollments require a blank grade.

The User Accounts table shows usernames, roles, and the linked student or instructor. Administrators have neither link. New desktop account passwords are stored as salted PBKDF2 hashes. Leave the password field empty when editing an account to preserve its existing hash. User Accounts is a records editor with no application sign-in screen.

## Project files

- `app.py` builds the table views and record editor.
- `schema.py` describes the report's fields and validates user input.
- `database.py` reads the configuration and runs parameterized queries against the existing tables. MySQL enforces its existing unique keys, foreign keys, checks, and triggers. The app issues no schema changes.
