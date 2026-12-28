"""Make a local reviewer without including BANKING77 messages. Python 3.10+."""
import base64
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
import zipfile


HERE = Path(__file__).resolve().parent
DECISIONS = "ef0678f86e6e764149e213f32696298109ac7407fcb6eaa8d9c3ca7dc8f0e67a"
WORDMARK = "26d2753cf63a331c0df9eca83a6696479cc8e6ece1577545443a8c9771c365ba"
FIELDS = ["queue", "reference", "held", "arrivals", "matched", "inbound", "outbound"]


def read(data):
    if sha256(data).hexdigest() != DECISIONS:
        raise ValueError("Expected the published routing decisions")
    methods = {"linear": {}, "closest": {}}
    for row in csv.DictReader(StringIO(data.decode("utf8"), newline="")):
        methods[row["method"]][int(row["test_row"])] = row
    names = sorted({row["reference"] for row in methods["linear"].values()})
    if len(names) != 77 or any(set(x) != set(range(1, 3081)) for x in methods.values()):
        raise ValueError("Missing a queue or request")
    def action(row):
        return -1 if row["action"] == "review" else names.index(row["proposed"])
    pairs = []
    for n in range(1, 3081):
        linear, closest = methods["linear"][n], methods["closest"][n]
        if linear["reference"] != closest["reference"]:
            raise ValueError("Different labels on a shared ID")
        pairs.append([names.index(linear["reference"]), action(linear), action(closest)])
    return names, pairs


def totals(names, pairs):
    out = StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(FIELDS)
    for k, name in enumerate(names):
        reference = sum(a == k for a, _, _ in pairs)
        held = sum(a == k and b < 0 for a, b, _ in pairs)
        arrivals = sum(b == k for _, b, _ in pairs)
        matched = sum(a == b == k for a, b, _ in pairs)
        writer.writerow([name, reference, held, arrivals, matched,
                         arrivals - matched, reference - held - matched])
    return out.getvalue().encode("utf8")


def build(mark):
    if sha256(mark).hexdigest() != WORDMARK:
        raise ValueError("Use the original Emble Labs Breaker wordmark")
    names, pairs = read((HERE / "../../results/decisions.csv").read_bytes())
    template = (HERE / "reader.html").read_text(encoding="utf8")
    for key, val in {"MARK": base64.b64encode(mark).decode(),
                     "LABELS": json.dumps(names).replace("<", r"\u003c"),
                     "ROWS": json.dumps(pairs, separators=(",", ":"))}.items():
        placeholder = "{{" + key + "}}"
        if template.count(placeholder) != 1:
            raise ValueError("Missing or repeated placeholder")
        template = template.replace(placeholder, val)
    files = {"queue-review.html": template.encode("utf8"), "desks.csv": totals(names, pairs)}
    with zipfile.ZipFile(HERE / "queue-review.zip", "w") as archive:
        for name, blob in files.items():
            if name == "desks.csv":
                (HERE / name).write_bytes(blob)
            info = zipfile.ZipInfo(name, (2026, 12, 28, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            archive.writestr(info, blob)


if __name__ == "__main__":
    build(Path(sys.argv[1]).read_bytes())
