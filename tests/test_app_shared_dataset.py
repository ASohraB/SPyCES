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
    def test_numeric_type_change_updates_untouched_generated_code(self):
        initial = pd.DataFrame({"score": [3]})

        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "shared.sqlite3"
            save_shared_dataset(initial, database_path)

            with patch.dict(os.environ, {"SPYSS_SQLITE_PATH": str(database_path)}):
                app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
                next(w for w in app.button if w.label == "+").click().run()
                numeric_variables = next(
                    widget for widget in app.multiselect
                    if widget.label == "Numeric variables"
                )
                numeric_variables.set_value(["score", "New column"]).run()

                column_type = next(
                    widget for widget in app.selectbox
                    if widget.label == "Column 1 type"
                )
                column_type.select("Text").run()
                text_code = app.session_state["analysis_code"]

                column_type = next(
                    widget for widget in app.selectbox
                    if widget.label == "Column 1 type"
                )
                column_type.select("Numeric").run()
                numeric_code = app.session_state["analysis_code"]

        self.assertEqual([], [exception.message for exception in app.exception])
        self.assertIn("x = df[['score']]", text_code)
        self.assertIn("x = df[['score', 'New column']]", numeric_code)

    def test_entered_value_in_added_column_persists_across_rerun(self):
        initial = pd.DataFrame({"student": ["A"], "score": [3]})

        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "shared.sqlite3"
            save_shared_dataset(initial, database_path)

            with patch.dict(os.environ, {"SPYSS_SQLITE_PATH": str(database_path)}):
                app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
                add_column_button = next(
                    widget for widget in app.button if widget.label == "+"
                )
                add_column_button.click().run()

                editor = app.data_editor[0]
                dataframe_state_key = f"{editor.key.rsplit('_', 1)[0]}_value"
                app.session_state[editor.key] = {
                    "edited_rows": {0: {"New column": 12.5}},
                    "added_rows": [],
                    "deleted_rows": [],
                }
                app.run()
                value_after_edit = app.session_state[dataframe_state_key].loc[
                    0, "New column"
                ]
                app.run()
                value_after_rerun = app.session_state[dataframe_state_key].loc[
                    0, "New column"
                ]
                column_type = next(
                    widget for widget in app.selectbox
                    if widget.label == "Column 1 type"
                )
                column_type.select("Text").run()
                editor = app.data_editor[0]
                app.session_state[editor.key] = {
                    "edited_rows": {0: {"New column": "hello"}},
                    "added_rows": [],
                    "deleted_rows": [],
                }
                app.run()
                text_value_after_edit = app.session_state[
                    dataframe_state_key
                ].loc[0, "New column"]
                app.run()
                text_value_after_rerun = app.session_state[
                    dataframe_state_key
                ].loc[0, "New column"]

        self.assertEqual([], [exception.message for exception in app.exception])
        self.assertEqual(12.5, value_after_edit)
        self.assertEqual(12.5, value_after_rerun)
        self.assertEqual("hello", text_value_after_edit)
        self.assertEqual("hello", text_value_after_rerun)

    def test_column_type_updates_numeric_variables_and_custom_code(self):
        initial = pd.DataFrame({"score": [3]})
        custom_line = "# keep my custom analysis"

        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "shared.sqlite3"
            save_shared_dataset(initial, database_path)

            with patch.dict(os.environ, {"SPYSS_SQLITE_PATH": str(database_path)}):
                app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
                add_column_button = next(
                    widget for widget in app.button if widget.label == "+"
                )
                add_column_button.click().run()
                numeric_variables = next(
                    widget for widget in app.multiselect
                    if widget.label == "Numeric variables"
                )
                numeric_variables.set_value(["score", "New column"]).run()

                app.session_state["analysis_code"] += f"\n{custom_line}"
                app.session_state["code_editor_initial_value"] += f"\n{custom_line}"
                initial_editor_revision = app.session_state["code_editor_revision"]
                column_type = next(
                    widget for widget in app.selectbox
                    if widget.label == "Column 1 type"
                )
                column_type.select("Text").run()
                text_selection = next(
                    widget for widget in app.multiselect
                    if widget.label == "Numeric variables"
                ).value
                text_code = app.session_state["analysis_code"]

                column_type = next(
                    widget for widget in app.selectbox
                    if widget.label == "Column 1 type"
                )
                column_type.select("Numeric").run()
                numeric_selection = next(
                    widget for widget in app.multiselect
                    if widget.label == "Numeric variables"
                ).value
                numeric_code = app.session_state["analysis_code"]

        self.assertEqual([], [exception.message for exception in app.exception])
        self.assertEqual(["score"], text_selection)
        self.assertIn("x = df[['score']]", text_code)
        self.assertNotIn("'New column'", text_code)
        self.assertIn(custom_line, text_code)
        self.assertEqual(["score", "New column"], numeric_selection)
        self.assertIn("x = df[['score', 'New column']]", numeric_code)
        self.assertIn(custom_line, numeric_code)
        self.assertGreater(
            app.session_state["code_editor_revision"],
            initial_editor_revision,
        )

    def test_renaming_selected_column_updates_variables_and_custom_code(self):
        initial = pd.DataFrame({"score": [3]})
        custom_line = "# keep my custom analysis"

        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "shared.sqlite3"
            save_shared_dataset(initial, database_path)

            with patch.dict(os.environ, {"SPYSS_SQLITE_PATH": str(database_path)}):
                app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
                add_column_button = next(
                    widget for widget in app.button if widget.label == "+"
                )
                add_column_button.click().run()
                numeric_variables = next(
                    widget for widget in app.multiselect
                    if widget.label == "Numeric variables"
                )
                numeric_variables.set_value(["score", "New column"]).run()

                app.session_state["analysis_code"] += f"\n{custom_line}"
                app.session_state["code_editor_initial_value"] += f"\n{custom_line}"
                column_name_input = next(
                    widget for widget in app.text_input
                    if widget.label == "Column 1 name"
                )
                column_name_input.set_value("weight").run()

                numeric_variables = next(
                    widget for widget in app.multiselect
                    if widget.label == "Numeric variables"
                )
                table = app.data_editor[0].value

        self.assertEqual([], [exception.message for exception in app.exception])
        self.assertEqual(["score", "weight"], numeric_variables.value)
        self.assertIn("x = df[['score', 'weight']]", app.session_state["analysis_code"])
        self.assertNotIn("'New column'", app.session_state["analysis_code"])
        self.assertIn(custom_line, app.session_state["analysis_code"])
        self.assertIn("weight", table.columns)

    def test_numeric_variable_changes_preserve_custom_python_code(self):
        initial = pd.DataFrame({"score": [3], "age": [20]})
        source_code = "print('keep my analysis')"

        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "shared.sqlite3"
            save_shared_dataset(initial, database_path)

            with patch.dict(os.environ, {"SPYSS_SQLITE_PATH": str(database_path)}):
                app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
                custom_line = "# keep my custom analysis"
                source_code = (
                    app.session_state["analysis_code"] + f"\n{custom_line}"
                )
                app.session_state["analysis_code"] = source_code
                app.session_state["code_editor_initial_value"] = source_code
                numeric_variables = next(
                    widget for widget in app.multiselect
                    if widget.label == "Numeric variables"
                )

                numeric_variables.set_value(["score"]).run()
                self.assertIn("x = df[['score']]", app.session_state["analysis_code"])
                self.assertNotIn("'age'", app.session_state["analysis_code"])
                self.assertIn(custom_line, app.session_state["analysis_code"])

                numeric_variables = next(
                    widget for widget in app.multiselect
                    if widget.label == "Numeric variables"
                )
                numeric_variables.set_value(["score", "age"]).run()

        self.assertEqual([], [exception.message for exception in app.exception])
        self.assertIn("x = df[['score', 'age']]", app.session_state["analysis_code"])
        self.assertIn(custom_line, app.session_state["analysis_code"])
        self.assertEqual(
            app.session_state["analysis_code"],
            app.session_state["code_editor_initial_value"],
        )

    def test_table_changes_preserve_custom_python_code(self):
        initial = pd.DataFrame({"student": ["A"], "score": [3]})
        source_code = "print('keep my analysis')"

        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "shared.sqlite3"
            save_shared_dataset(initial, database_path)

            with patch.dict(os.environ, {"SPYSS_SQLITE_PATH": str(database_path)}):
                app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
                app.session_state["analysis_code"] = source_code
                app.session_state["code_editor_initial_value"] = source_code
                app.session_state["code_editor_generated_signature"] = "previous-code"

                add_column_button = next(
                    widget for widget in app.button if widget.label == "+"
                )
                add_column_button.click().run()

                self.assertEqual(source_code, app.session_state["analysis_code"])
                self.assertEqual(
                    source_code,
                    app.session_state["code_editor_initial_value"],
                )

        self.assertEqual([], [exception.message for exception in app.exception])
        self.assertEqual(source_code, app.session_state["analysis_code"])
        self.assertEqual(source_code, app.session_state["code_editor_initial_value"])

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
                self.assertEqual(
                    1,
                    sum(widget.label == "Visible" for widget in app.checkbox),
                )
                self.assertIn("weight", app.data_editor[0].value.columns)

                add_column_button = next(
                    widget for widget in app.button if widget.label == "+"
                )
                add_column_button.click().run()
                added_second_dataframe = app.data_editor[0].value
                self.assertFalse(
                    any(
                        widget.label == "Column 1 name"
                        for widget in app.text_input
                    )
                )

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
                source_code = "print('keep my analysis')"
                app.session_state["analysis_code"] = source_code
                app.session_state["code_editor_initial_value"] = source_code
                app.session_state["code_editor_generated_signature"] = "previous-code"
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
        self.assertEqual(source_code, app.session_state["analysis_code"])
        self.assertEqual(source_code, app.session_state["code_editor_initial_value"])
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
                shared_files_checkbox = next(
                    widget for widget in app.checkbox
                    if widget.label == "Use shared Python files"
                )
                shared_files_checkbox.check().run()
                filename_input = next(
                    widget for widget in app.text_input
                    if widget.label == "Shared filename"
                )
                filename_input.set_value("shared.py")
                save_button = next(
                    widget for widget in app.button
                    if widget.label == "Save current code to shared Python files"
                )
                save_button.click().run()
                saved_files = load_shared_python_files(database_path)

                reloaded_app = AppTest.from_file(
                    str(APP_PATH),
                    default_timeout=30,
                ).run()
                shared_files_checkbox = next(
                    widget for widget in reloaded_app.checkbox
                    if widget.label == "Use shared Python files"
                )
                self.assertFalse(shared_files_checkbox.value)
                shared_files_checkbox.check().run()
                file_picker = next(
                    widget for widget in reloaded_app.selectbox
                    if widget.label == "Saved Python files"
                )
                file_picker.select("shared.py").run()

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
                self.assertFalse(
                    any(
                        button.label in {
                            "Open selected folder",
                            "Load selected file",
                            "Up one folder",
                        }
                        for button in app.button
                    )
                )
                self.assertIn("Chapter-14-3/", file_picker.options)
                file_picker.select("Chapter-14-3/").run()

                nested_file_picker = next(
                    widget for widget in app.selectbox
                    if widget.label == "Saved Python files"
                )
                self.assertIn(nested_filename, nested_file_picker.options)
                nested_file_picker.select(nested_filename).run()
                nested_file_picker = next(
                    widget for widget in app.selectbox
                    if widget.label == "Saved Python files"
                )
                nested_file_picker.select("Select a saved file...").run()
                root_file_picker = next(
                    widget for widget in app.selectbox
                    if widget.label == "Saved Python files"
                )
                self.assertIn("Chapter-14-3/", root_file_picker.options)

        self.assertEqual([], [exception.message for exception in app.exception])
        self.assertEqual(expected_code, app.session_state["analysis_code"])

    def test_shared_python_checkbox_is_enabled_and_blank_names_are_numbered(self):
        source_code = "print('numbered script')"

        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "shared.sqlite3"
            with patch.dict(os.environ, {"SPYSS_SQLITE_PATH": str(database_path)}):
                app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
                checkbox = next(
                    widget for widget in app.checkbox
                    if widget.label == "Use shared Python files"
                )
                self.assertFalse(checkbox.value)
                self.assertFalse(checkbox.disabled)
                self.assertFalse(
                    any(
                        button.label == "Save current code to shared Python files"
                        for button in app.button
                    )
                )
                app.session_state["analysis_code"] = source_code
                app.session_state["code_editor_initial_value"] = source_code
                app.session_state["code_editor_revision"] += 1
                checkbox.check().run()
                filename_input = next(
                    widget for widget in app.text_input
                    if widget.label == "Shared filename"
                )
                filename_input.set_value("").run()
                save_button = next(
                    widget for widget in app.button
                    if widget.label == "Save current code to shared Python files"
                )
                save_button.click().run()
                save_button = next(
                    widget for widget in app.button
                    if widget.label == "Save current code to shared Python files"
                )
                save_button.click().run()
                saved_files = load_shared_python_files(database_path)

        self.assertEqual(
            {"analysis1.py": source_code, "analysis2.py": source_code},
            saved_files,
        )
        self.assertEqual([], [exception.message for exception in app.exception])

    def test_uploaded_python_file_loads_into_editor_immediately(self):
        uploaded_filename = "SPySS-test-immediate-upload.py"
        uploaded_path = APP_PATH.parent / "Uploads" / "Codes" / uploaded_filename
        source_code = "print('uploaded immediately')"

        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "shared.sqlite3"
            try:
                with patch.dict(os.environ, {"SPYSS_SQLITE_PATH": str(database_path)}):
                    app = AppTest.from_file(
                        str(APP_PATH),
                        default_timeout=30,
                    ).run()
                    uploader = next(
                        widget for widget in app.file_uploader
                        if widget.label == "Import Python file"
                    )
                    uploader.set_value(
                        (uploaded_filename, source_code.encode(), "text/x-python")
                    ).run()
                    self.assertEqual(
                        source_code,
                        app.session_state["analysis_code"],
                    )
                    self.assertFalse(
                        any(button.label == "Load into editor" for button in app.button)
                    )
                    self.assertTrue(uploaded_path.exists())
            finally:
                uploaded_path.unlink(missing_ok=True)

        self.assertEqual([], [exception.message for exception in app.exception])


if __name__ == "__main__":
    unittest.main()
