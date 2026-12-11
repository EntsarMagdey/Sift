
import json
from pathlib import Path

from database.database import get_connection


OUTPUT_PATH = (
    Path(__file__).parent
    / "data"
    / "processed"
    / "parsed_documents.jsonl"
)


def export_documents():
    connection = get_connection()
    cursor = connection.cursor()

    try:
        query = """
            SELECT doc_id, url, title, content,
                   language, source, html_file
            FROM Documents
            ORDER BY doc_id
        """

        cursor.execute(query)

        OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

        count = 0

        with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
            for row in cursor:
                document = {
                    "doc_id": row[0],
                    "url": row[1],
                    "title": row[2],
                    "content": row[3],
                    "language": row[4],
                    "source": row[5],
                    "html_file": row[6]
                }

                file.write(
                    json.dumps(document, ensure_ascii=False) + "\n"
                )

                count += 1

        print("Export completed!")
        print("Exported documents:", count)
        print("Output file:", OUTPUT_PATH)

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    export_documents()
