# Student Statistics Lab — Teaching Dataset Edition

Run:

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Built-in datasets

- `general_data.csv` — descriptives, normality, correlations, t-tests, ANOVA, ANCOVA, regression
- `repeated_measures_data.csv` — repeated-measures ANOVA and Friedman
- `reliability_data.csv` — Cronbach's alpha with eight questionnaire items
- `categorical_data.csv` — chi-square tests
- `nonparametric_data.csv` — Mann–Whitney, Kruskal–Wallis, and Wilcoxon

Students may also upload CSV, Excel, or SPSS `.sav` files.

Uploads are copied into `Uploads/Datasets` or `Uploads/Codes` in the app directory. The DataFrame CSV and analysis Python downloads are also saved there when their download buttons are clicked. The browser's own download location remains controlled by browser settings.

## Shared SQLite dataset

The sidebar can load shared datasets from SQLite. Each save adds a numbered copy (for example, `Shared dataset 1`, `Shared dataset 2`) without replacing earlier copies. The adjacent append action adds the current dataframe's rows to the selected shared dataset, or to the newest shared dataset when using a built-in dataset. When shared datasets exist, the newest one is selected automatically on app load. Checking `Use shared SQLite dataset` shows only the saved shared datasets; unchecking it shows the built-in teaching datasets. The default database path is `Uploads/Datasets/shared_dataset.sqlite3`, and `SPYSS_SQLITE_PATH` can be set to choose another path. Existing databases containing the previous single shared dataset are migrated and kept as `Shared dataset 1`.

The database file must be on persistent, writable storage to retain data across restarts or deployments. Do not assume the app's deployed content directory provides this. Shared datasets are visible to all app users, and the database does not provide per-user access control.

The code editor also supports a shared list of named `.py` files in this database. Use the shared Python files checkbox to browse that list, and save the current editor contents under a filename; saving the same name replaces that shared file. With shared files turned off, the Saved Python files list shows local `.py` files and subfolders under `Uploads/Codes`; select a folder and choose **Open selected folder** to browse its contents, and use **Up one folder** to return. Shared scripts are visible to all app users, and running one executes its code in the app process, so only share trusted scripts.
