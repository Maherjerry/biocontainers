#!/usr/bin/env python3
"""Compare a probe of the CI-built CRC image with the probe of the Round 3B image.

Test harness only. Every section must match, except:
  - "licence files": must list exactly CRC-LICENSE and MEME-COPYING (the #57 fix);
  - "dpkg packages": reported, not asserted (apt packages are not version-pinned).
Usage: compare_probe.py ROUND3B_PROBE CI_PROBE
"""
import sys


def sections(path):
    found, cur = {}, None
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("## "):
            cur = line[3:]
            found[cur] = []
        elif cur is not None:
            found[cur].append(line)
    return found


ref, new = sections(sys.argv[1]), sections(sys.argv[2])
fail = False
if set(ref) != set(new):
    print("FAIL  probe sections differ:", sorted(set(ref) ^ set(new)))
    fail = True
for name in ref:
    a, b = ref[name], new.get(name, [])
    if name == "licence files":
        ok = b == ["CRC-LICENSE", "MEME-COPYING"]
        print("%s  licence files in the image: %s (Round 3B image: %s)"
              % ("PASS" if ok else "FAIL", ", ".join(b) or "none", ", ".join(a)))
    elif name == "dpkg packages":
        old = dict(x.split("=", 1) for x in a if "=" in x)
        cur = dict(x.split("=", 1) for x in b if "=" in x)
        changed = sorted(k for k in set(old) | set(cur) if old.get(k) != cur.get(k))
        print("INFO  dpkg packages: %d in this image, %d in the Round 3B image, %d differ"
              % (len(cur), len(old), len(changed)))
        for k in changed:
            print("INFO    %s: %s -> %s" % (k, old.get(k, "absent"), cur.get(k, "absent")))
        ok = True
    else:
        ok = a == b
        print("%s  %s: %s" % ("PASS" if ok else "FAIL", name,
                             "same as the Round 3B image" if ok else "DIFFERS"))
        if not ok:
            print("      Round 3B:", a)
            print("      this CI :", b)
    fail = fail or not ok
sys.exit(1 if fail else 0)
