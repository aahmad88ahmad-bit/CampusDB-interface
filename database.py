"""CampusDB queries. SQL identifiers come from the report's schema in schema.py."""

from contextlib import contextmanager
from pathlib import Path

import mysql.connector
from dotenv import dotenv_values
from mysql.connector.constants import ClientFlag

from schema import REFERENCES

PAGE_SIZE = 100
ENV_PATH = Path(__file__).with_name(".env")


class ConfigError(ValueError):
    pass


def connection_settings():
    if not ENV_PATH.is_file():
        raise ConfigError("Copy .env.example to .env and enter your local MySQL settings.")
    try:
        config = dotenv_values(ENV_PATH, interpolate=False, encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise ConfigError("CampusDB could not read .env. Save it as UTF-8 and retry.") from exc
    user = config.get("DB_USER")
    if not user:
        raise ConfigError("Set DB_USER in .env to your MySQL username.")
    try:
        port = int(config.get("DB_PORT") or "3306")
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError as exc:
        raise ConfigError("DB_PORT in .env must be a whole number from 1 to 65535.") from exc
    return {
        "host": config.get("DB_HOST") or "127.0.0.1",
        "port": port,
        "user": user,
        "password": config.get("DB_PASSWORD") or "",
        "database": config.get("DB_NAME") or "CampusDB",
        "connection_timeout": 5,
        "read_timeout": 8,
        "write_timeout": 8,
        "charset": "utf8mb4",
        "client_flags": [ClientFlag.FOUND_ROWS],
    }


@contextmanager
def session(write=False):
    with mysql.connector.connect(**connection_settings()) as connection:
        with connection.cursor(dictionary=True) as cursor:
            yield cursor
        if write:
            connection.commit()
        # Closing the connection rolls back any uncommitted transaction.


def identifier(name):
    return f"`{name}`"


def records(table, search="", page=0):
    columns = [identifier(field.name) for field in table.visible_fields]
    sql = f"SELECT {', '.join(columns)} FROM {identifier(table.name)}"
    params = []
    if search:
        filters = (f"LOCATE(%s, CAST({column} AS CHAR)) > 0" for column in columns)
        sql += " WHERE " + " OR ".join(filters)
        params.extend([search] * len(columns))
    sql += f" ORDER BY {identifier(table.key)} LIMIT %s OFFSET %s"
    params.extend((PAGE_SIZE + 1, page * PAGE_SIZE))
    with session() as cursor:
        cursor.execute(sql, tuple(params))
        rows = cursor.fetchall()
    return rows[:PAGE_SIZE], len(rows) > PAGE_SIZE


def reference_choices(table):
    choices = {}
    references = [field.name for field in table.fields[1:] if field.name in REFERENCES]
    if references:
        with session() as cursor:
            for key in references:
                source, labels = REFERENCES[key]
                columns = ", ".join(identifier(name) for name in (key, *labels))
                cursor.execute(
                    f"SELECT {columns} FROM {identifier(source)} ORDER BY {identifier(key)}"
                )
                choices[key] = cursor.fetchall()
    return choices


def insert_record(table, record):
    names = [field.name for field in table.fields]
    columns = ", ".join(identifier(name) for name in names)
    placeholders = ", ".join(["%s"] * len(names))
    with session(write=True) as cursor:
        cursor.execute(
            f"INSERT INTO {identifier(table.name)} ({columns}) VALUES ({placeholders})",
            tuple(record[name] for name in names),
        )


def update_record(table, key, changes):
    names = [field.name for field in table.fields[1:] if field.name in changes]
    if not names:
        return
    assignments = ", ".join(f"{identifier(name)} = %s" for name in names)
    with session(write=True) as cursor:
        cursor.execute(
            f"UPDATE {identifier(table.name)} SET {assignments} WHERE {identifier(table.key)} = %s",
            (*[changes[name] for name in names], key),
        )
        if cursor.rowcount == 0:
            raise ValueError("This record no longer exists. Close the form and refresh the table.")


def error_message(error):
    if isinstance(error, ValueError):
        return str(error)
    match error.errno:
        case 1045:
            return "MySQL denied access. Check DB_USER and DB_PASSWORD in .env."
        case 1044 | 1142 | 1143:
            return "Your MySQL account needs permission for this operation. Check the grants."
        case 1049:
            return "MySQL could not find the database. Check its exact name in DB_NAME."
        case 2002 | 2003 | 2005 | 2006 | 2013 | 2055 | 3024:
            return "CampusDB could not reach MySQL. Check the service, host and port, then refresh."
        case 1054 | 1146:
            return f"The database differs from the schema in the report.\n\n{error.msg}"
        case 1062:
            return f"A record already uses that ID or another unique value.\n\n{error.msg}"
        case 1452:
            return "A referenced record is missing. Close the form, reopen it and choose an existing record."
        case 3819 | 4025:
            return f"A database validation rule blocked the save.\n\n{error.msg}"
        case 1644:
            return error.msg
        case _:
            return f"MySQL error {error.errno or 'unknown'}.\n\n{error.msg}"
