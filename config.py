"""Konfigurasi bersama. Ubah bagian PATH sesuai folder Anda."""
import os
from pathlib import Path

BASE = Path(__file__).resolve().parent

# ---- PATH (bisa di-override lewat environment variable) -------------------
# Struktur folder Anda:  PBL KLIMTROP/ (skrip .py di sini) + CH/ (file .nc) + folder shapefile GADM
DATA_DIR = Path(os.environ.get("CHIRPS_DIR", BASE / "CH"))   # berisi chirps_v3_rnl_jatim_YYYY.nc
OUT_DIR = Path(os.environ.get("OUT_DIR", BASE / "output"))
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _cari_shapefile():
    """Cari shapefile GADM level 2 otomatis di dalam folder proyek (rekursif)."""
    p = os.environ.get("SHP_PATH")
    if p:
        return Path(p)
    semua = sorted(BASE.rglob("*.shp"))
    pilih = [f for f in semua if "gadm" in f.name.lower() and f.stem.lower().endswith("_2")]
    pilih = pilih or [f for f in semua if "gadm" in f.name.lower()] or semua
    return pilih[0] if pilih else BASE / "shp" / "gadm41_IDN_2.shp"


SHP_PATH = _cari_shapefile()
PROV_COL = os.environ.get("PROV_COL", "NAME_1")        # kolom provinsi GADM
PROV_NAME = os.environ.get("PROV_NAME", "Jawa Timur")  # nilai yang dipilih
SHP_NAME_COL = os.environ.get("SHP_NAME_COL", "NAME_2")  # kolom nama kab/kota GADM level 2

# ---- PARAMETER ANALISIS ----------------------------------------------------
YEARS = list(range(1991, 2021))
VAR = "precip"                       # nama variabel di file .nc (mm/day)
DRY_MM = 1.0                         # hari kering: hujan < 1 mm (ETCCDI)
SEASONS = {"JJA": (6, 7, 8), "SON": (9, 10, 11)}
ZERO_MM = 0.1                        # total musiman <= nilai ini dianggap "nol" pada SPI (distribusi campuran)
MIN_YEARS_SPI = 20                   # minimal sampel per grid untuk fit gamma

# ---- HASIL KLASIFIKASI (salin dari sheet Ringkasan klasifikasi_elnino.xlsx) -
# Perbarui bila parameter di Excel diubah.
CLASSES = {
    "Modoki":       [1992, 1994, 2004, 2019],
    "Konvensional": [1997, 2002, 2006, 2009, 2014, 2015],
    "Campuran":     [1991, 2018],
    "La Nina":      [1995, 1998, 1999, 2000, 2007, 2010, 2011],
    "Netral":       [1993, 1996, 2001, 2003, 2005, 2008, 2012, 2013, 2016, 2017, 2020],
}

# ---- LANGKAH 5 (komposit & uji signifikansi) -------------------------------
# Tahun netral yang dikeluarkan dari pembanding: 2020 (Niño3.4 La Niña 2020/21 belum terhitung
# karena data berhenti Des 2020) dan 2008 (EMI negatif kuat). Kosongkan list ini untuk memakai semua tahun Netral.
NETRAL_EXCLUDE = [2008, 2020]
ALPHA_FDR = 0.10          # ambang FDR (Benjamini-Hochberg) untuk titik signifikansi di peta
MAX_EXACT = 20000         # bila jumlah kombinasi permutasi <= ini, dihitung EKSAK; selain itu diacak
N_RANDOM = 10000          # jumlah permutasi acak bila tidak eksak
SEED = 42

# ---- LANGKAH 5: komposit dan uji signifikansi -------------------------------
# Tahun netral yang dikeluarkan dari pembanding. 2020: La Nina 2020/21 belum terhitung di data Nino3.4;
# 2008: EMI negatif kuat (Modoki negatif). Kosongkan [] bila ingin memakai semua tahun Netral.
NETRAL_KELUARKAN = [2008, 2020]
ALPHA_LOCAL = 0.10                   # titik abu-abu: p lokal <= 0.10
ALPHA_FDR = 0.10                     # titik hitam: lolos koreksi uji berganda FDR (Wilk 2016: alpha_FDR = 2 x alpha global 0.05)

# ---- LANGKAH 6: tingkat bahaya kekeringan -------------------------------

THRESH_SPI = -1.0

BOBOT = {
    "keparahan": 0.5,
    "cdd": 0.3,
    "frekuensi": 0.2,
}

KELAS_PER_TIPE = False