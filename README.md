# Student Statistics Lab — Teaching Dataset Edition (Note/Caution: VSCode Copilot-Assisted Development!;)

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

The code editor also supports a shared list of named `.py` files in this database. The shared Python files checkbox is available even when the list is empty; check it to browse shared files and reveal the save controls. Selecting a file or uploading a `.py` file loads it directly into the editor. When a shared filename is left blank, saves use the next available `analysis1.py`, `analysis2.py`, and so on; a custom filename is also accepted, and saving an existing name replaces that shared file. With shared files turned off, the Saved Python files list shows local `.py` files and subfolders under `Uploads/Codes`; select a folder to browse its contents, and select **Select a saved file...** to return to its parent folder. Shared scripts are visible to all app users, and running one executes its code in the app process, so only share trusted scripts.

## One-time app wake check

`wake_app.py` opens the deployed Streamlit app, clicks the wake-up button if shown, and waits up to eight minutes for the app to load. The GitHub Actions workflow runs it every six hours and can also be started manually from the Actions tab. The script exits as soon as the app is running; it is not a background keep-alive service.

Install Playwright and its Chromium browser, then run:

```bash
pip install playwright
playwright install chromium
python wake_app.py
```

The eight-minute wait is controlled by `MAX_WAIT_SECONDS = 480` in `wake_app.py`. If the app does not load before that timeout, the script exits with diagnostics in `wake_failure.png` and `wake_failure.txt`. The app host may also put an idle app to sleep independently; running this one-time script does not prevent that.
