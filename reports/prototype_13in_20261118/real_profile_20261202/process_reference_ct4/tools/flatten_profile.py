"""Resolve the `inherits` chain of a Bambu Studio system profile into one flat JSON,
then apply overrides. Usage:
  flatten_profile.py <resources/profiles/BBL> <kind> <name> <out.json> [key=value ...]
Prints the overrides that differ from the resolved profile default (old -> new) as JSON.
"""
import json
import sys
from pathlib import Path


def load(root: Path, kind: str, name: str) -> dict:
    data = json.loads((root / kind / f"{name}.json").read_text(encoding="utf-8"))
    parent = data.get("inherits")
    merged = load(root, kind, parent) if parent else {}
    merged.update(data)
    for inc in data.get("include", []):  # machine G-code templates live in separate files
        extra = json.loads((root / kind / f"{inc}.json").read_text(encoding="utf-8"))
        merged.update({k: v for k, v in extra.items() if k not in ("name", "instantiation", "type")})
    merged.pop("include", None)
    return merged


def main() -> None:
    root, kind, name, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3], Path(sys.argv[4])
    cfg = load(root, kind, name)
    cfg["inherits"] = ""
    cfg["from"] = "system"  # keep the system name so compatibility checks pass
    changed = {}
    for item in sys.argv[5:]:
        key, value = item.split("=", 1)
        old = cfg.get(key)
        new = [value] * len(old) if isinstance(old, list) else value
        if old != new:
            changed[key] = {"profile_default": old, "used": new}
        cfg[key] = new
    out.write_text(json.dumps(cfg, indent=1), encoding="utf-8")
    print(json.dumps(changed))


if __name__ == "__main__":
    main()
