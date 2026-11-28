import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd


_LEGACY_DATA_TABLE = "shared_dataset"
_LEGACY_METADATA_TABLE = "shared_dataset_metadata"
_DATASETS_TABLE = "shared_datasets"
_PYTHON_FILES_TABLE = "shared_python_files"


def _table_exists(connection, table_name):
    return connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table_name,),
    ).fetchone() is not None


def _ensure_shared_datasets(connection):
    connection.execute(
        f"""
        CREATE TABLE IF NOT EXISTS "{_DATASETS_TABLE}" (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            saved_at TEXT NOT NULL
        )
        """
    )

    if not _table_exists(connection, _LEGACY_DATA_TABLE):
        return

    legacy_exists = connection.execute(
        f'SELECT 1 FROM "{_DATASETS_TABLE}" WHERE name = ?',
        ("Shared dataset 1",),
    ).fetchone()
    if legacy_exists is not None:
        return

    saved_at = None
    if _table_exists(connection, _LEGACY_METADATA_TABLE):
        row = connection.execute(
            f'SELECT saved_at FROM "{_LEGACY_METADATA_TABLE}" WHERE id = 1'
        ).fetchone()
        if row is not None:
            saved_at = row[0]
    saved_at = saved_at or "Unknown"
    connection.execute(
        f'INSERT INTO "{_DATASETS_TABLE}" (id, name, saved_at) VALUES (1, ?, ?)',
        ("Shared dataset 1", saved_at),
    )
    connection.execute(
        f'CREATE TABLE "shared_dataset_1" AS '
        f'SELECT * FROM "{_LEGACY_DATA_TABLE}"'
    )


def load_shared_datasets(database_path: Path):
    if not database_path.exists():
        return {}

    with closing(sqlite3.connect(database_path)) as connection:
        with connection:
            _ensure_shared_datasets(connection)
        entries = connection.execute(
            f'SELECT id, name, saved_at FROM "{_DATASETS_TABLE}" ORDER BY id'
        ).fetchall()
        return {
            name: (
                pd.read_sql_query(f'SELECT * FROM "shared_dataset_{dataset_id}"', connection),
                saved_at,
            )
            for dataset_id, name, saved_at in entries
        }


def save_shared_dataset(dataframe: pd.DataFrame, database_path: Path):
    if len(dataframe.columns) == 0:
        raise ValueError("The shared dataset must have at least one column.")
    if dataframe.columns.has_duplicates:
        raise ValueError("The shared dataset cannot have duplicate column names.")

    database_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database_path)) as connection:
        with connection:
            _ensure_shared_datasets(connection)
            row = connection.execute(
                f"""
                SELECT COALESCE(MAX(CAST(substr(name, 16) AS INTEGER)), 0) + 1
                FROM "{_DATASETS_TABLE}"
                WHERE name GLOB 'Shared dataset [0-9]*'
                """
            ).fetchone()
            next_number = row[0]
            cursor = connection.execute(
                f"""
                INSERT INTO "{_DATASETS_TABLE}" (name, saved_at)
                VALUES (?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                """,
                (f"Shared dataset {next_number}",),
            )
            dataset_id = cursor.lastrowid
            dataframe.to_sql(
                f"shared_dataset_{dataset_id}",
                connection,
                if_exists="fail",
                index=False,
            )

    return f"Shared dataset {next_number}"


def append_to_shared_dataset(
    dataframe: pd.DataFrame,
    dataset_name: str,
    database_path: Path,
):
    if len(dataframe.columns) == 0:
        raise ValueError("The shared dataset must have at least one column.")
    if dataframe.columns.has_duplicates:
        raise ValueError("The shared dataset cannot have duplicate column names.")
    if not database_path.exists():
        raise ValueError("There are no shared datasets to append to.")

    with closing(sqlite3.connect(database_path)) as connection:
        with connection:
            _ensure_shared_datasets(connection)
            row = connection.execute(
                f'SELECT id FROM "{_DATASETS_TABLE}" WHERE name = ?',
                (dataset_name,),
            ).fetchone()
            if row is None:
                raise ValueError(f"{dataset_name} is not an available shared dataset.")

            dataset_id = row[0]
            table_name = f"shared_dataset_{dataset_id}"
            existing_dataframe = pd.read_sql_query(
                f'SELECT * FROM "{table_name}"',
                connection,
            )
            combined_dataframe = pd.concat(
                [existing_dataframe, dataframe],
                ignore_index=True,
                sort=False,
            )
            combined_dataframe.to_sql(
                table_name,
                connection,
                if_exists="replace",
                index=False,
            )
            connection.execute(
                f"""
                UPDATE "{_DATASETS_TABLE}"
                SET saved_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE id = ?
                """,
                (dataset_id,),
            )

    return dataset_name


def load_shared_python_files(database_path: Path):
    if not database_path.exists():
        return {}

    with closing(sqlite3.connect(database_path)) as connection:
        table_exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (_PYTHON_FILES_TABLE,),
        ).fetchone()
        if table_exists is None:
            return {}

        rows = connection.execute(
            f'SELECT filename, code FROM "{_PYTHON_FILES_TABLE}" '
            "ORDER BY filename COLLATE NOCASE"
        ).fetchall()

    return dict(rows)


def save_shared_python_file(filename: str, code: str, database_path: Path):
    filename = filename.strip()
    if (
        not filename
        or Path(filename).name != filename
        or "/" in filename
        or "\\" in filename
        or Path(filename).suffix.casefold() != ".py"
    ):
        raise ValueError("Enter a valid .py filename without a directory path.")

    database_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database_path)) as connection:
        with connection:
            connection.execute(
                f"""
                CREATE TABLE IF NOT EXISTS "{_PYTHON_FILES_TABLE}" (
                    filename TEXT PRIMARY KEY,
                    code TEXT NOT NULL,
                    saved_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                f"""
                INSERT INTO "{_PYTHON_FILES_TABLE}" (filename, code, saved_at)
                VALUES (?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                ON CONFLICT(filename) DO UPDATE SET
                    code = excluded.code,
                    saved_at = excluded.saved_at
                """,
                (filename, code),
            )

    return filename
