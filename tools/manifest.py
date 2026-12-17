"""Lists every file the streaming PC needs, with its fingerprint, so the TPN Control Center can keep the show up to date. Run by npm run build."""
import hashlib, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); out = {}
for top in ("parlour", "studio", "episodes"):
    for d, sub, files in os.walk(os.path.join(ROOT, top)):
        sub[:] = sorted(x for x in sub if x not in ("src", "__pycache__", "mine"))
        for f in sorted(files):
            p = os.path.join(d, f)
            if not f.endswith(".pyc"): out[os.path.relpath(p, ROOT).replace(os.sep, "/")] = hashlib.sha1(open(p, "rb").read()).hexdigest()
out["settings.json"] = hashlib.sha1(open(os.path.join(ROOT, "settings.json"), "rb").read()).hexdigest()
with open(os.path.join(ROOT, "files.json"), "w", newline="\n") as f: json.dump(out, f, indent=0)
print(len(out), "files")
