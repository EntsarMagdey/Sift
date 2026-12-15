import json
from pathlib import Path
import os

from parser.html_parser import parse_html
from parser.language_detector import detect_language
from database.database import get_connection
from database.document_repository import insert_document


DATASET_PATH = Path(
    os.getenv(
        "IR_DATASET_PATH",
        str(Path(__file__).parent / "data" / "raw")
    )
)

METADATA_PATH = DATASET_PATH / "metadata.jsonl"

def load_metadata():
    documents = []

    with open(METADATA_PATH, "r", encoding="utf-8") as file:
        for line in file:
            documents.append(json.loads(line))

    return documents

def process_document(metadata):
    """
    Extract text and combine it with metadata.
    """

    html_path = DATASET_PATH / metadata["html_file"]

    parsed_data = parse_html(html_path)

    language = detect_language(parsed_data["content"])

    document = {
        "doc_id": metadata["doc_id"],
        "url": metadata["url"],
        "title": parsed_data["title"],
        "content": parsed_data["content"],
        "language": language,
        "source": metadata["source"],
        "html_file": metadata["html_file"]
    }

    return document


if __name__ == "__main__":
    documents = load_metadata()

    connection = get_connection()
    cursor = connection.cursor()

    successful = 0
    errors = 0

    try:
        # Check whether documents already exist
        cursor.execute("SELECT COUNT(*) FROM Documents")
        existing_count = cursor.fetchone()[0]

        if existing_count > 0:
            print(
                f"Database already contains {existing_count} documents."
            )
            print("Insertion cancelled to prevent duplicates.")
            raise SystemExit(0)

        for metadata in documents:
            try:
                document = process_document(metadata)
                insert_document(cursor, document)
                successful += 1

                if successful % 100 == 0:
                    print(f"Inserted {successful} documents...")

            except Exception as error:
                errors += 1
                print("Error in document:", metadata["doc_id"], error)

        if errors == 0:
            connection.commit()
            print("All documents saved successfully!")
        else:
            connection.rollback()
            print("Errors found. All changes were rolled back.")

    finally:
        cursor.close()
        connection.close()

    print("\nProcessing completed!")
    print("Total documents:", len(documents))
    print("Successful:", successful)
    print("Errors:", errors)