import json
from pathlib import Path

import pytesseract

from pointbreak.families.pipenet.validate import _illegible_labels

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark" / "v1"
OUT = ROOT / "reports" / "ocr_check.json"


def main() -> None:
    version = str(pytesseract.get_tesseract_version())
    paths = sorted(BENCH.glob("**/task.json"))
    flagged = {}
    for path in paths:
        record = json.loads(path.read_text())
        labels = _illegible_labels(record["scene"], record["seed"])
        if labels:
            flagged[record["task_id"]] = labels
    result = {
        "benchmark": "v1",
        "tesseract": version,
        "checked": len(paths),
        "flagged": len(flagged),
        "labels": flagged,
    }
    OUT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(f"{len(flagged)} of {len(paths)} tasks flagged")


if __name__ == "__main__":
    main()
