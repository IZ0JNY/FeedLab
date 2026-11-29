"""Screenshots of the app for the user manuals: docs/manual/img/<lang>/s*.jpg

    python docs/manual/tools/make_screens.py [it en]

Starts FeedLab (Streamlit) with FEEDLAB_LANG=<lang> and a fresh settings folder, then drives it with Playwright
(screens.js): Dual-Flare, IZ0JNY at 24.048 GHz on the Channel Master Type 243 (the example of the manual), every tab.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from feedlab import i18n  # noqa: E402

HERE = Path(__file__).resolve().parent

IT = {
    "band": "Banda", "material": "Materiale del feed", "mat_opt": "Ottone argentato", "maker": "Costruttore",
    "model": "Modello", "find": "🔎 Trova il feed migliore", "pick": "Feed da progettare", "use": "➡️ Usa questo feed",
    "matinfo": "ℹ️ Informazioni sui materiali", "sens": "Calcola sensibilità (≈ 7 punti per quota)",
    "tol": "🎲 Analizza tolleranze (≈ 20 simulazioni rapide)", "tolhead": "🎯 Tolleranze di lavorazione e resa",
    "crit": "Quote critiche", "cnc": "🛠️ Lavorazione CNC dell'esterno (facoltativa, l'interno non cambia)",
    "adv": "⚙️ Avanzate: fori, filetti, lamature, viti, piastrina", "pdf": "📄 Genera PDF", "gen": "⚙️ Genera",
    "platepdf": "📄 Disegno PDF piastrina", "plate_scheme": "Piastrina avvitata alla base del feed con viti in lamatura (guida avvitata alla piastrina)",
    "scripts": "🧪 Script per simulatori full-wave (openEMS, CST)", "illum": "☀️ Illuminazione della parabola",
    "opt": "🤖 Ottimizzazione automatica", "advice": "💡 Consigli", "gt": "G/T (prime focus, modello W1GHZ 2014)",
    "new": "② Nuova analisi", "res": "④ Risultati", "sm": "⑤ Space mapping", "m2": "② Diagramma di radiazione",
    "m3": "③ Sole e cielo freddo", "credits_btn": "ℹ️ Credits", "dlall": "⬇️ Scarica tutto (ZIP)",
    "tabs": ["🧭 Procedura guidata", "📐 Progetto feed", "🎛️ Laboratorio", "📈 Simulazione & S11", "🌐 Lobo 3D",
             "🧊 Modello 3D", "🔩 Montaggio feed + piastrina", "🔲 Piastrina WR", "📄 Disegno & STEP",
             "🖥️ Full-wave openEMS", "📦 Output di progetto", "🧪 Misure vs simulazione", "ℹ️ Credits"],
}


def labels(lang):
    t = lambda s: i18n.tr(s, lang)  # noqa: E731
    return {k: ([t(x) for x in v] if isinstance(v, list) else t(v)) for k, v in IT.items()}


def run(lang, port=8700):
    out = ROOT / "docs" / "manual" / "img" / lang
    out.mkdir(parents=True, exist_ok=True)
    cfg = tempfile.mkdtemp(prefix="feedlab_cfg_")
    env = {**os.environ, "FEEDLAB_LANG": lang, "FEEDLAB_CONFIG": cfg}
    srv = subprocess.Popen([sys.executable, "-m", "streamlit", "run", str(ROOT / "feedlab" / "app.py"),
                            "--server.port", str(port), "--server.headless", "true"], env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    tmp = Path(tempfile.mkdtemp(prefix="feedlab_shots_"))
    try:
        for _ in range(90):
            try:
                urllib.request.urlopen(f"http://localhost:{port}/_stcore/health", timeout=2)
                break
            except Exception:
                time.sleep(1)
        lf = Path(cfg) / "labels.json"
        lf.write_text(json.dumps(labels(lang), ensure_ascii=False), encoding="utf-8")
        npm_root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
        subprocess.run(["node", str(HERE / "screens.js"), f"http://localhost:{port}", str(tmp), str(lf)], check=True,
                       env={**os.environ, "NODE_PATH": npm_root})
    finally:
        srv.terminate()
    from PIL import Image                                 # PNG → JPEG (smaller PDF)
    for png in sorted(tmp.glob("*.png")):
        Image.open(png).convert("RGB").save(out / (png.stem + ".jpg"), quality=84, optimize=True)
    return out


if __name__ == "__main__":
    for i, lang in enumerate(sys.argv[1:] or list(i18n.LANGS)):
        print(lang, run(lang, 8700 + i))
