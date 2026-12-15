
-- Documents table
-- Stores parsed documents and their metadata.

IF OBJECT_ID(N'dbo.Documents', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Documents (
        doc_id INT PRIMARY KEY,
        url NVARCHAR(2048),
        title NVARCHAR(500),
        content NVARCHAR(MAX),
        language NVARCHAR(50),
        source NVARCHAR(100),
        html_file NVARCHAR(500)
    );
END;