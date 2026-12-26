"""Run the whole project: python run.py (add --dashboard to open the app after)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [
    "02_scripts/01_inspects.py",
    "02_scripts/02_clean.py",
    "02_scripts/03_load_db.py",
    "03_analysis/answers.py",
    "03_analysis/economics.py",
    "03_analysis/experiment.py",
    "05_bonus/bonus.py",
    "08_reports/make_report.py",
]

(ROOT / "07_output").mkdir(exist_ok=True)
for step in STEPS:
    print(f"\n--- {step}")
    subprocess.run([sys.executable, str(ROOT / step)], check=True)

if "--dashboard" in sys.argv:
    subprocess.run([sys.executable, "-m", "streamlit", "run", "04_dashboard/app.py"], cwd=ROOT)
