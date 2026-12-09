ENSO DROUGHT OBSERVATORY — UPDATED STREAMLIT APP

Files:
- ENSO_Drought_Observatory_app.py : full Streamlit application script
- requirements_enso_observatory.txt : Python dependencies

Run locally:
1. Place the app script in the project root.
2. Place jatim_kabkota.shp and its companion files (.shx, .dbf, .prj) in the same folder,
   or update load_jatim_shapefile() to the actual path.
3. Place the analysis products required by the pages in the same folder (unless paths are
   changed in the app):
   - bahaya_kabkota.csv
   - komposit_selisih.nc
   - ringkasan_signifikansi.csv
   - korelasi_parsial.nc
   - fig_bahaya.png (optional Overview preview)
   - fig_komposit.png (optional Overview preview)
   - fig_korelasi_parsial.png (optional Overview preview)
4. Install dependencies: pip install -r requirements_enso_observatory.txt
5. Run: streamlit run ENSO_Drought_Observatory_app.py

Important:
- This is an update of the full app script supplied in the conversation. Existing analysis
  calculations and interactive page logic have been retained except the duplicate rendering
  of the partial-correlation map, which has been removed.
- Added map interpretation notes with author-year citations and a searchable, downloadable
  Daftar Pustaka page.
- The uploaded output archive contained only fig_bahaya.png and fig_komposit.png; the uploaded
  data archive did not include the district-level GADM shapefile or derived CSV/NetCDF products
  used by the deployed app. Therefore the app can be syntax-checked but cannot be fully
  runtime-tested from the uploaded files alone. Keep the corresponding files from the working
  GitHub/Streamlit deployment or regenerate them with the analysis scripts.
- Check bibliographic details against the final manuscript before submission. The bibliography
  includes sources from the draft report plus CHIRPS v3 and WMO SPI references. Some entries in
  the draft report have incomplete bibliographic metadata and are intentionally not guessed.
