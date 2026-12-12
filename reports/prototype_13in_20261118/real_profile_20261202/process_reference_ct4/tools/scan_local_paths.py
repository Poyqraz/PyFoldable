"""Scan files, and every member of zip (3mf) files, for local paths or user names.
Run: python -I tools/scan_local_paths.py <name1,name2> <file> ...   -> JSON on stdout; exit code 1 if anything is found.
User names are passed on the command line so that this file does not itself contain one.
"""
import json
import re
import sys
import zipfile
from pathlib import Path

# the literals are split so that this file does not match its own patterns
GENERIC = rb"wsl\.localhost|wsl\$|[A-Za-z]:\\\\?Users|[A-Za-z]:/Users|/home/[A-Za-z0-9_]+|/mnt/[a-z]/|\\\\\\\\[A-Za-z0-9_.-]+\\\\|App" rb"Data"
GENERIC_TEXT = ("wsl" ".localhost, wsl" "$, <drive>:" "\\Users, <drive>:" "/Users, /home/<name>, /mnt/<drive>/, "
                "UNC host prefix, App" "Data")


def scan_files(files, names=()):
    pat = re.compile(GENERIC + b"".join(b"|" + re.escape(n.encode()) for n in names if n), re.I)

    def hits(member, data):
        return [{"member": member, "offset": m.start(), "context": data[max(0, m.start() - 40):m.end() + 40].decode("latin-1")}
                for m in pat.finditer(data)]
    out = {}
    for p in map(Path, files):
        if zipfile.is_zipfile(p):
            with zipfile.ZipFile(p) as z:
                h = hits("(zip comment)", z.comment)
                for i in z.infolist():
                    h += hits(i.filename, z.read(i)) + hits(i.filename + " (member name, comment, extra field)", i.filename.encode() + i.comment + i.extra)
                out[str(p)] = {"zip_members_scanned": len(z.infolist()), "hit_count": len(h), "hits": h[:20]}
        else:
            h = hits(p.name, p.read_bytes())
            out[str(p)] = {"hit_count": len(h), "hits": h[:20]}
    return out


if __name__ == "__main__":
    res = scan_files(sys.argv[2:], sys.argv[1].split(","))
    print(json.dumps(res, indent=1))
    sys.exit(1 if any(v["hit_count"] for v in res.values()) else 0)
