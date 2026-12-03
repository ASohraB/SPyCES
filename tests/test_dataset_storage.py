import sqlite3
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from dataset_storage import (
    append_to_shared_dataset,
    load_shared_datasets,
    load_shared_python_files,
    save_shared_dataset,
    save_shared_python_file,
)


class SharedDatasetStorageTests(unittest.TestCase):
    def test_load_returns_no_datasets_before_first_save(self):
        with tempfile.TemporaryDirectory() as directory:
            datasets = load_shared_datasets(Path(directory) / "datasets.sqlite3")

        self.assertEqual({}, datasets)

    def test_save_and_load_appends_numbered_shared_datasets(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "datasets.sqlite3"
            initial = pd.DataFrame({"student": ["A", "B"], "score": [3, 5]})
            self.assertEqual("Shared dataset 1", save_shared_dataset(initial, database_path))

            added = pd.DataFrame({"group": ["control"], "value": [7.5]})
            self.assertEqual("Shared dataset 2", save_shared_dataset(added, database_path))
            datasets = load_shared_datasets(database_path)

        self.assertEqual(["Shared dataset 1", "Shared dataset 2"], list(datasets))
        pd.testing.assert_frame_equal(datasets["Shared dataset 1"][0], initial)
        pd.testing.assert_frame_equal(datasets["Shared dataset 2"][0], added)
        self.assertIsNotNone(datasets["Shared dataset 1"][1])

    def test_load_migrates_existing_single_shared_dataset(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "datasets.sqlite3"
            legacy = pd.DataFrame({"student": ["A"], "score": [3]})
            with sqlite3.connect(database_path) as connection:
                legacy.to_sql("shared_dataset", connection, index=False)
                connection.execute(
                    """
                    CREATE TABLE shared_dataset_metadata (
                        id INTEGER PRIMARY KEY,
                        saved_at TEXT NOT NULL
                    )
                    """
                )
                connection.execute(
                    "INSERT INTO shared_dataset_metadata VALUES (1, '2026-01-01')"
                )

            self.assertEqual(
                "Shared dataset 2",
                save_shared_dataset(
                    pd.DataFrame({"student": ["B"], "score": [5]}),
                    database_path,
                ),
            )
            datasets = load_shared_datasets(database_path)

        self.assertEqual(["Shared dataset 1", "Shared dataset 2"], list(datasets))
        pd.testing.assert_frame_equal(datasets["Shared dataset 1"][0], legacy)
        self.assertEqual("2026-01-01", datasets["Shared dataset 1"][1])

    def test_append_adds_rows_to_selected_shared_dataset_only(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "datasets.sqlite3"
            first = pd.DataFrame({"student": ["A"], "score": [3]})
            selected = pd.DataFrame({"student": ["B"], "score": [5]})
            appended = pd.DataFrame({"student": ["C"], "score": [7]})
            save_shared_dataset(first, database_path)
            save_shared_dataset(selected, database_path)

            self.assertEqual(
                "Shared dataset 2",
                append_to_shared_dataset(
                    appended,
                    "Shared dataset 2",
                    database_path,
                ),
            )
            datasets = load_shared_datasets(database_path)

        pd.testing.assert_frame_equal(datasets["Shared dataset 1"][0], first)
        pd.testing.assert_frame_equal(
            datasets["Shared dataset 2"][0],
            pd.concat([selected, appended], ignore_index=True),
        )

    def test_save_rejects_duplicate_column_names(self):
        dataframe = pd.DataFrame([[1, 2]], columns=["score", "score"])

        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "duplicate column names"):
                save_shared_dataset(
                    dataframe,
                    Path(directory) / "datasets.sqlite3",
                )

    def test_shared_python_files_can_be_saved_loaded_and_replaced(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "datasets.sqlite3"
            save_shared_python_file("analysis.py", "print('first')", database_path)
            save_shared_python_file("helper.py", "value = 1", database_path)
            save_shared_python_file("analysis.py", "print('updated')", database_path)

            shared_files = load_shared_python_files(database_path)

        self.assertEqual(
            {
                "analysis.py": "print('updated')",
                "helper.py": "value = 1",
            },
            shared_files,
        )

    def test_shared_python_file_requires_a_py_filename_without_a_path(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "datasets.sqlite3"
            for filename in ("", "folder/analysis.py", "folder\\analysis.py", "notes.txt"):
                with self.subTest(filename=filename):
                    with self.assertRaisesRegex(ValueError, "valid .py filename"):
                        save_shared_python_file(filename, "", database_path)


if __name__ == "__main__":
    unittest.main()
