import json
import re
import urllib.request
from pathlib import Path


def main() -> None:
    path = Path("requirements.txt")
    lines = path.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    updated: list[tuple[str, str]] = []

    for line in lines:
        s = line.strip()
        if not s or s.startswith("#"):
            out.append(line)
            continue

        m = re.match(
            r"^([A-Za-z0-9_.\-]+)(\[[^\]]+\])?\s*(==|>=|<=|~=|>|<)?\s*([^;\s]+)?(.*)$",
            s,
        )
        if not m:
            out.append(line)
            continue

        name = m.group(1)
        extra = m.group(2) or ""
        tail = m.group(5) or ""

        try:
            with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/json", timeout=20) as r:
                data = json.load(r)
            latest = data["info"]["version"]
            out.append(f"{name}{extra}=={latest}{tail}")
            updated.append((f"{name}{extra}", latest))
        except Exception:
            out.append(line)

    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"UPDATED {len(updated)}")
    for pkg, ver in updated:
        print(f"{pkg} -> {ver}")


if __name__ == "__main__":
    main()
