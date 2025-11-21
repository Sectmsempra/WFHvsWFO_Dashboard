# WFH vs Back-to-Office Dashboard

This repository contains a Streamlit dashboard that explores work-from-home (WFH) trends and an employee productivity dataset.

Files in the repo
- `app.py` - Streamlit application.
- `productivity.csv`, `trend_clean.csv`, `wfh_desired.csv`, `industry_clean_imputed.csv`, `city_clean_imputed.csv`, `gender.csv` - data CSVs used by the app.

Quick start

1. Create a virtual environment (recommended):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
streamlit run app.py
```

Notes
- The app expects the CSV files to be in the same directory as `app.py`.
- If you get Streamlit deprecation messages about `use_container_width`, the app has been updated to use `width='stretch'` where applicable.

License
- Add a license file if you intend to open-source the project.
