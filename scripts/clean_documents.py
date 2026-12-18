"""Clean the text of an existing parsed_documents.jsonl, as the HTML parser now does for new pages.

The parser removes Wikipedia's edit links and closing sections (see parser/text_cleaning.py).
Documents parsed before that change are cleaned here, without the HTML files. The original file
is kept next to it as parsed_documents.uncleaned.jsonl. Running the script again changes nothing.
Rebuild the index afterwards: python build_index.py

    python scripts/clean_documents.py [path/to/parsed_documents.jsonl]
"""

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from parser.text_cleaning import clean_article_text  # noqa: E402

DEFAULT = ROOT / "data" / "processed" / "parsed_documents.jsonl"


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    backup = path.with_name(path.stem + ".uncleaned" + path.suffix)
    if not backup.exists():
        shutil.copyfile(path, backup)

    before = after = changed = 0
    lines = []
    with open(backup, "r", encoding="utf-8") as file:
        for line in file:
            if not line.strip():
                continue
            record = json.loads(line)
            content = record.get("content") or ""
            cleaned = clean_article_text(content)
            before += len(content)
            after += len(cleaned)
            changed += cleaned != content
            record["content"] = cleaned
            lines.append(json.dumps(record, ensure_ascii=False))

    temporary = path.with_suffix(".tmp")
    temporary.write_text("\n".join(lines) + "\n", encoding="utf-8")
    temporary.replace(path)
    print(f"{changed} of {len(lines)} documents cleaned; text {before:,} -> {after:,} characters "
          f"({100 * (before - after) / max(before, 1):.0f}% removed). Original: {backup}")


if __name__ == "__main__":
    main()
