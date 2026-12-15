
from parser.html_parser import parse_html
from parser.language_detector import detect_language, is_english
from pathlib import Path
import random

files = list(Path("data/raw/html").glob("*.html"))

random.seed(42)
sample = random.sample(files, 10)

for file_path in sample:
    result = parse_html(file_path)
    content = result["content"]

    language = detect_language(content)

    print("\n" + "=" * 60)
    print("FILE:", file_path.name)
    print("TITLE:", result["title"])
    print("LANGUAGE:", language)
    print("IS ENGLISH:", is_english(content))