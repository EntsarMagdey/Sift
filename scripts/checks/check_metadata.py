
import json
from collections import Counter

metadata_file = "data/raw/metadata.jsonl"

languages = Counter()
total = 0

with open(metadata_file, "r", encoding="utf-8") as file:
    for line in file:
        data = json.loads(line)

        language = data.get("language", "unknown")

        languages[language] += 1
        total += 1

print("Total documents:", total)
print("\nLanguage distribution:")

for language, count in languages.items():
    print(language, ":", count)