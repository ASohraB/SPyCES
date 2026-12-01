import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from dataset_storage import (
    load_shared_datasets,
    load_shared_python_files,
    save_shared_dataset,
)


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


class SharedDatasetAppTests(unittest.TestCase):
    def test_add_column_inserts_blank_column_after_first_column(self):
        initial = pd.DataFrame({"student": ["A"], "score": [3]})

        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "shared.sqlite3"
            save_shared_dataset(initial, database_path)

            with patch.dict(os.environ, {"SPYSS_SQLITE_PATH": str(database_path)}):
                app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
                self.assertFalse(
                    any(
                        widget.label == "Column 1 name"
                        for widget in app.text_input
                    )
                )
                add_column_button = next(
                    widget for widget in app.button if widget.label == "+"
                )
                add_column_button.click().run()
                added_dataframe = app.data_editor[0].value
                self.assertTrue(
                    any(
                        widget.label == "Column 1 name"
                        for widget in app.text_input
                    )
                )

                column_name_input = next(
                    widget for widget in app.text_input
                    if widget.label == "Column 1 name"
                )
                column_name_input.set_value("weight").run()
                renamed_dataframe = app.data_editor[0].value
                numeric_variables = next(
                    widget for widget in app.multiselect
                    if widget.label == "Numeric variables"
                )
                column_type = next(
                    widget for widget in app.selectbox
                    if widget.label == "Column 1 type"
                )
                column_type.select("Text").run()
                text_dataframe = app.data_editor[0].value
                numeric_variables = next(
                    widget for widget in app.multiselect
                    if widget.label == "Numeric variables"
                )

                visibility_checkbox = next(
                    widget for widget in app.checkbox
                    if widget.label == "Visible"
                )
                visibility_checkbox.uncheck().run()
                self.assertFalse(
                    any(
                        widget.label == "Column 1 name"
                        for widget in app.text_input
                    )
                )
                self.assertIn("weight", app.data_editor[0].value.columns)

                add_column_button = next(
                    widget for widget in app.button if widget.label == "+"
                )
                add_column_button.click().run()
                added_second_dataframe = app.data_editor[0].value

        self.assertEqual([], [exception.message for exception in app.exception])
        self.assertEqual(
            ["student", "New column", "score"],
            list(added_dataframe.columns),
        )
        self.assertTrue(added_dataframe["New column"].isna().all())
        self.assertIn("weight", renamed_dataframe.columns)
        self.assertEqual("string", str(text_dataframe["weight"].dtype))
        self.assertNotIn("weight", numeric_variables.options)
        self.assertIn("score", numeric_variables.options)
        self.assertEqual(
            ["student", "weight", "New column", "score"],
            list(added_second_dataframe.columns),
        )

    def test_checked_picker_contains_only_saved_shared_datasets(self):
        first_dataset = pd.DataFrame({"student": ["A"], "score": [3]})
        second_dataset = pd.DataFrame({"student": ["B"], "score": [5]})

        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "shared.sqlite3"
            save_shared_dataset(first_dataset, database_path)
            save_shared_dataset(second_dataset, database_path)

            with patch.dict(os.environ, {"SPYSS_SQLITE_PATH": str(database_path)}):
                app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
                dataset_picker = next(
                    widget for widget in app.sidebar.selectbox
                    if widget.label == "Shared datasets"
                )
                shared_options = list(dataset_picker.options)
                dataset_picker.select("Shared dataset 2").run()
                loaded_dataset = app.data_editor[0].value.copy()

                shared_checkbox = next(
                    widget for widget in app.sidebar.checkbox
                    if widget.label == "Use shared SQLite dataset"
                )
                shared_checkbox.uncheck().run()
                builtin_picker = next(
                    widget for widget in app.sidebar.selectbox
                    if widget.label == "Built-in teaching dataset"
                )
                builtin_options = list(builtin_picker.options)

        self.assertEqual([], [exception.message for exception in app.exception])
        self.assertEqual(["Shared dataset 1", "Shared dataset 2"], shared_options)
        pd.testing.assert_frame_equal(loaded_dataset, second_dataset)
        self.assertIn("General teaching data", builtin_options)
        self.assertNotIn("Shared dataset 1", builtin_options)

    def test_added_row_is_saved_and_restored_after_reload(self):
        initial = pd.DataFrame({"student": ["A"], "score": [3]})
        expected = pd.DataFrame({"student": ["A", "B"], "score": [3, 5]})

        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "shared.sqlite3"
            save_shared_dataset(initial, database_path)

            with patch.dict(os.environ, {"SPYSS_SQLITE_PATH": str(database_path)}):
                app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
                editor = app.data_editor[0]
                app.session_state[editor.key] = {
                    "edited_rows": {},
                    "added_rows": [{"student": "B", "score": 5}],
                    "deleted_rows": [],
                }
                add_button = next(
                    widget for widget in app.sidebar.button
                    if widget.label == "Add current data as shared SQLite dataset"
                )
                add_button.click().run()
                saved_datasets = load_shared_datasets(database_path)
                reloaded_app = AppTest.from_file(
                    str(APP_PATH),
                    default_timeout=30,
                ).run()

        self.assertEqual([], [exception.message for exception in app.exception])
        self.assertEqual(
            [],
            [exception.message for exception in reloaded_app.exception],
        )
        self.assertEqual(
            ["Shared dataset 1", "Shared dataset 2"],
            list(saved_datasets),
        )
        pd.testing.assert_frame_equal(
            saved_datasets["Shared dataset 1"][0],
            initial,
        )
        self.assertTrue(app.sidebar.checkbox[0].value)
        pd.testing.assert_frame_equal(
            saved_datasets["Shared dataset 2"][0],
            expected,
        )
        self.assertTrue(reloaded_app.sidebar.checkbox[0].value)
        pd.testing.assert_frame_equal(reloaded_app.data_editor[0].value, expected)

    def test_append_button_adds_current_dataframe_to_latest_shared_dataset(self):
        initial = pd.DataFrame({"student": ["Existing"], "score": [3]})

        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "shared.sqlite3"
            save_shared_dataset(initial, database_path)

            with patch.dict(os.environ, {"SPYSS_SQLITE_PATH": str(database_path)}):
                app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
                shared_checkbox = next(
                    widget for widget in app.sidebar.checkbox
                    if widget.label == "Use shared SQLite dataset"
                )
                shared_checkbox.uncheck().run()
                current_dataframe = app.data_editor[0].value.copy()

                append_button = next(
                    widget for widget in app.sidebar.button
                    if widget.label == "Append current data to shared dataset"
                )
                append_button.click().run()
                saved_datasets = load_shared_datasets(database_path)

        self.assertEqual([], [exception.message for exception in app.exception])
        self.assertEqual(["Shared dataset 1"], list(saved_datasets))
        expected = pd.concat(
            [initial, current_dataframe],
            ignore_index=True,
            sort=False,
        )
        pd.testing.assert_frame_equal(
            saved_datasets["Shared dataset 1"][0],
            expected,
        )

    def test_shared_python_file_is_saved_selected_and_loaded(self):
        source_code = "print('shared script')"

        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "shared.sqlite3"

            with patch.dict(os.environ, {"SPYSS_SQLITE_PATH": str(database_path)}):
                app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
                app.session_state["analysis_code"] = source_code
                app.session_state["code_editor_initial_value"] = source_code
                app.session_state["code_editor_revision"] += 1
                filename_input = next(
                    widget for widget in app.text_input
                    if widget.label == "Shared filename"
                )
                filename_input.set_value("shared.py")
                save_button = next(
                    widget for widget in app.button
                    if widget.label == "Save current code to shared SQL"
                )
                save_button.click().run()
                saved_files = load_shared_python_files(database_path)

                reloaded_app = AppTest.from_file(
                    str(APP_PATH),
                    default_timeout=30,
                ).run()
                file_picker = next(
                    widget for widget in reloaded_app.selectbox
                    if widget.label == "Saved Python files"
                )
                file_picker.select("shared.py").run()
                load_button = next(
                    widget for widget in reloaded_app.button
                    if widget.label == "Load selected file"
                )
                load_button.click().run()

        self.assertEqual([], [exception.message for exception in app.exception])
        self.assertEqual(
            [],
            [exception.message for exception in reloaded_app.exception],
        )
        self.assertEqual({"shared.py": source_code}, saved_files)
        shared_files_checkbox = next(
            widget for widget in reloaded_app.checkbox
            if widget.label == "Use shared Python files"
        )
        self.assertTrue(shared_files_checkbox.value)
        self.assertEqual(source_code, reloaded_app.session_state["analysis_code"])

    def test_local_python_file_picker_can_open_subfolders(self):
        nested_directory = APP_PATH.parent / "Uploads" / "Codes" / "Chapter-14-3"
        nested_filename = "Chapter-14-3-Power.py"
        expected_code = (nested_directory / nested_filename).read_bytes().decode("utf-8-sig")

        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "shared.sqlite3"
            with patch.dict(os.environ, {"SPYSS_SQLITE_PATH": str(database_path)}):
                app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
                file_picker = next(
                    widget for widget in app.selectbox
                    if widget.label == "Saved Python files"
                )
                self.assertIn("Chapter-14-3/", file_picker.options)
                file_picker.select("Chapter-14-3/").run()

                open_folder_button = next(
                    widget for widget in app.button
                    if widget.label == "Open selected folder"
                )
                open_folder_button.click().run()
                nested_file_picker = next(
                    widget for widget in app.selectbox
                    if widget.label == "Saved Python files"
                )
                self.assertIn(nested_filename, nested_file_picker.options)
                nested_file_picker.select(nested_filename).run()
                load_button = next(
                    widget for widget in app.button
                    if widget.label == "Load selected file"
                )
                load_button.click().run()
                up_button = next(
                    widget for widget in app.button
                    if widget.label == "Up one folder"
                )
                up_button.click().run()
                root_file_picker = next(
                    widget for widget in app.selectbox
                    if widget.label == "Saved Python files"
                )
                self.assertIn("Chapter-14-3/", root_file_picker.options)

        self.assertEqual([], [exception.message for exception in app.exception])
        self.assertEqual(expected_code, app.session_state["analysis_code"])


if __name__ == "__main__":
    unittest.main()
