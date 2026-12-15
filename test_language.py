
import json
from pathlib import Path
from collections import Counter

from parser.html_parser import parse_html
from parser.language_detector import detect_language

metadata_path = Path("data/raw/metadata.jsonl")

language_stats = Counter()
mismatches = []

with open(metadata_path, "r", encoding="utf-8") as file:
    for i, line in enumerate(file, start=1):
        data = json.loads(line)

        html_path = Path("data/raw") / data["html_file"]
        result = parse_html(html_path)

        detected = detect_language(result["content"])
        expected = data.get("language", "unknown")

        language_stats[detected] += 1

        if detected != expected:
            mismatches.append(
                (data["doc_id"], expected, detected)
            )

        if i % 100 == 0:
            print(f"Checked {i} / 3000")

print("\n--- Language Test Report ---")
print("Total documents:", sum(language_stats.values()))
print("Detected languages:", dict(language_stats))
print("Mismatches:", len(mismatches))
print("First mismatches:", mismatches[:10])