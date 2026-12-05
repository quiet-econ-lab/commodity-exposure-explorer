# Commodity exposure explorer (Streamlit)

Interactive scatter plot + world map + data table built from
`commodity_dataset_2000_2026.xlsx` (summary sheet; 2024 values, CPI weights = latest in use).

## Files
- `app.py` – the dashboard
- `data.csv` – one row per economy (197, euro area = `EA21`)
- `euro_area_members.csv` – the 21 members, used to colour/highlight the euro area on the map
- `requirements.txt`

## Run locally
```
pip install -r requirements.txt
streamlit run app.py
```

## Publish on Streamlit Community Cloud (free)
1. Put these four files in a GitHub repository (top level).
2. Sign in at https://share.streamlit.io with GitHub, click **Create app**,
   pick the repository, branch `main`, main file `app.py`, and **Deploy**.
3. Share the `https://<name>.streamlit.app` link with the team.

## Updating the data
Re-export `data.csv` from the workbook (same column names) and push to GitHub; the app redeploys automatically.
