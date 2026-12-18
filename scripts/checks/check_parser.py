
from parser.html_parser import parse_html
from pathlib import Path

files = list(Path("data/raw/html").glob("*.html"))

success = 0
empty = 0
errors = 0
no_title = 0

print("Starting parsing test...")

for i, file_path in enumerate(files, start=1):
    try:
        result = parse_html(file_path)

        if result["content"].strip():
            success += 1
        else:
            empty += 1

        if not result["title"].strip():
            no_title += 1

    except Exception as e:
        errors += 1
        print("Error in:", file_path.name, "|", e)

    if i % 100 == 0:
        print(f"Processed {i} / {len(files)} files")

print("\n--- Parsing Report ---")
print("Total files:", len(files))
print("Successful:", success)
print("Empty content:", empty)
print("Missing title:", no_title)
print("Errors:", errors)