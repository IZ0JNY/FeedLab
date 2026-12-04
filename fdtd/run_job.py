"""Run a FeedLab openEMS job folder (as written by the app's Full-wave openEMS tab) on GitHub Actions.
Usage (fdtd/RUN.txt): run_job.py runs/<job>   -> results.json in the job folder, copy in fdtd/results/<job>.json"""
import json, os, shutil, subprocess, sys, time
here = os.path.dirname(os.path.abspath(__file__))
jd = os.path.join(here, sys.argv[1])
job = json.load(open(os.path.join(jd, "job.json")))
t0 = time.time()
with open(os.path.join(jd, "sim.log"), "w") as log:
    rc = subprocess.call([sys.executable, "-u", job["script"]], cwd=jd, stdout=log, stderr=subprocess.STDOUT)
ok = rc == 0 and os.path.exists(os.path.join(jd, "results.json"))
json.dump({"state": "done" if ok else "error", "rc": rc, "start": t0, "end": time.time()}, open(os.path.join(jd, "runner.json"), "w"))
shutil.copy(os.path.join(jd, "sim.log"), os.path.join(jd, "run.log"))
if ok:
    os.makedirs(os.path.join(here, "results"), exist_ok=True)
    shutil.copy(os.path.join(jd, "results.json"), os.path.join(here, "results", os.path.basename(jd.rstrip("/")) + ".json"))
print(open(os.path.join(jd, "sim.log")).read()[-3000:])
sys.exit(0 if ok else 1)
