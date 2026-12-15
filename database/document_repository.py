"""Create, read, and manage stored documents."""

def insert_document(cursor, document):
    """
    Insert one document into the Documents table.
    """

    query = """
        INSERT INTO Documents
        (doc_id, url, title, content, language, source, html_file)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """

    cursor.execute(
        query,
        (
            document["doc_id"],
            document["url"],
            document["title"],
            document["content"],
            document["language"],
            document["source"],
            document["html_file"]
        )
    )