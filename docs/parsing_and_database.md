# HTML parsing and database (Person 2)

Implemented the HTML parsing, language detection, and database storage module.

**Implemented Features:**
- Extract document titles from HTML files using BeautifulSoup.
- Extract readable article content.
- Remove unnecessary HTML elements such as scripts, styles, tables, and navigation elements.
- Remove Wikipedia's "[ edit ]" links and the closing sections (See also, Notes, References, External links ...), which are lists rather than article text (`parser/text_cleaning.py`).
- Detect document language using `langdetect`.
- Store parsed documents and metadata in SQL Server.
- Export stored documents into JSON Lines (JSONL) format.

**Main Files:**
- `parser/html_parser.py` – HTML parsing and content extraction.
- `parser/text_cleaning.py` – Removal of edit links and closing sections.
- `parser/language_detector.py` – Language detection and English validation.
- `database/database.py` – SQL Server connection.
- `database/document_repository.py` – Document insertion operations.
- `database/schema.sql` – Database table definition.
- `main.py` – Main document processing and database insertion.
- `export_jsonl.py` – Export documents from SQL Server to JSONL.

**Input:**
- HTML documents stored in `data/raw/`.
- Document metadata stored in `data/raw/metadata.jsonl`.

**Output:**
- Extracted document titles and readable text content.
- Parsed documents stored in the `Documents` table in SQL Server.
- Exported JSONL file: `data/processed/parsed_documents.jsonl`.

**Testing Results:**
- Total HTML documents processed: 3000.
- Successful HTML parsing: 3000.
- Empty content: 0.
- Missing titles: 0.
- Language detection mismatches: 0.
- Documents stored in SQL Server: 3000.
- Documents exported to JSONL: 3000.
- Duplicate document IDs: 0.

All 3000 documents were successfully parsed, validated, stored, and exported.

**Integration with Other Modules:**

- The parsed document content is provided through the `content` field.
- Person 3 uses the document content as input for tokenization and text preprocessing.
- Person 4 uses the preprocessed terms to build the Inverted Index.
- The `doc_id` field is used to identify each document across the system.
- The `url` field can be used to display the original document source in search results.

## Setting up SQL Server

Only needed to rebuild the parsed documents from the raw HTML. Searching and the web interface read the exported JSONL file and need no database.

### Prerequisites

- Microsoft SQL Server, and SQL Server Management Studio (SSMS) to manage it.
- Microsoft ODBC Driver 18 for SQL Server. The `pyodbc` package is installed by `requirements.txt`, but the driver must be installed separately.

The project uses Microsoft SQL Server for document storage.

1. Open SQL Server Management Studio (SSMS).
2. Connect to your SQL Server instance using Windows Authentication.
3. Create a database named `IR_System`.
4. Open and execute `database/schema.sql` after selecting the `IR_System` database.
5. Configure the SQL Server instance name using the `IR_SQL_SERVER` environment variable.

For Windows PowerShell:

```powershell
$env:IR_SQL_SERVER = "YOUR_SERVER_NAME"
```

Replace `YOUR_SERVER_NAME` with your local SQL Server instance name.

**Note:** The project uses Windows Authentication and ODBC Driver 18 for SQL Server.

## Running the module

To process the HTML dataset and store documents in SQL Server:

```bash
python main.py
```

To export the stored documents into JSONL format:

```bash
python export_jsonl.py
```

**Important:**
- Make sure the dataset path is correctly configured before running `main.py`.
- Make sure the `IR_System` database and `Documents` table exist.
- Do not run `main.py` again if the documents have already been inserted into the database, as duplicate insertion is prevented.

## The released dataset

The processed dataset is available as a GitHub Release:

**[Download Parsed Dataset v1.0](https://github.com/EntsarMagdey/Information-Retrieval-System/releases/tag/parsed-data-v1.0)**

### Dataset Details
- Total documents: 3000.
- Format: JSON Lines (JSONL).
- Language: English.
- File name: `parsed_documents.jsonl`.

### Dataset Fields
- `doc_id`
- `url`
- `title`
- `content`
- `language`
- `source`
- `html_file`

### How to Get the Processed Dataset

**Option 1: GitHub Releases**
1. Open the [Parsed Dataset v1.0 Release](https://github.com/EntsarMagdey/Information-Retrieval-System/releases/tag/parsed-data-v1.0).
2. Download `parsed_documents.jsonl` from the Assets section.
3. Place the downloaded file in the project's `data/processed/` directory.

**Option 2: Direct File Transfer**
1. Receive `parsed_documents.jsonl` directly from Person 2 using USB or another file-sharing method.
2. Place the file in the project's `data/processed/` directory.

**Dataset Usage:**

After downloading or receiving the dataset, place `parsed_documents.jsonl` in `data/processed/`.

Each JSONL record represents one parsed document and contains fields such as `doc_id`, `title`, `content`, and `url`.

Other modules can read this file to access the processed documents without repeating HTML parsing or database insertion.

### Important Notes
- The processed dataset is provided through GitHub Releases because of its large file size.
- The dataset is not stored directly in the GitHub repository.
- No need to repeat HTML parsing or database insertion if the processed dataset has already been received.

## Checking the parsed data

Four scripts check the raw pages and the parser against the whole dataset. Run them from the project folder,
with the crawled pages in `data/raw/`:

| Command | What it checks |
| --- | --- |
| `python -m scripts.checks.check_metadata` | Language of every page in `metadata.jsonl` |
| `python -m scripts.checks.check_language` | The detected language against the crawler's metadata |
| `python -m scripts.checks.check_parser` | Every page parses, with a title and text (about 20 minutes) |
| `python -m scripts.checks.check_parser_quality` | Prints ten random pages for reading by eye |
