"""Check every snapshot against the SHA-256 printed in its run's output file. Python 3, standard library only.
Run from the repo folder:  python verify_hashes.py"""
import hashlib, os, re
total = bad = 0
for run, out in (("run1", "output_dvp.txt"), ("run2", "output_dvp2.txt"), ("run3", "output_dvp3.txt")):
    text = open(os.path.join(run, out), encoding="utf-8").read()
    pairs = re.findall(r"([0-9a-f]{64})  (\S+)", text)
    ok = 0
    for h, p in pairs:
        path = os.path.join(run, p)
        if os.path.exists(path) and hashlib.sha256(open(path, "rb").read()).hexdigest() == h: ok += 1
        else: print("MISMATCH or missing:", path); bad += 1
    total += len(pairs); print(f"{run}: {ok}/{len(pairs)} snapshot hashes match")
print("ALL MATCH" if bad == 0 else f"{bad} problem(s)")
