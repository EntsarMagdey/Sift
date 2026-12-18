
from bs4 import BeautifulSoup

from parser.text_cleaning import clean_article_text

def parse_html(file_path):
    """
    Extract title and main article text from a Wikipedia HTML file.
    """

    with open(file_path, "r", encoding="utf-8") as file:
        html_content = file.read()

    soup = BeautifulSoup(html_content, "html.parser")

    # Extract page title
    title = soup.title.get_text(strip=True) if soup.title else ""

    # Find the main article content
    article = soup.select(".mw-parser-output")
    article = article[-1] if article else None
    if article:
        # Remove unnecessary elements
        for element in article([
            "script", "style", "noscript", "table",
            "sup", "figure", "nav"
        ]):
            element.decompose()

        # Extract readable text
        # Without edit links and closing sections such as References: see text_cleaning.py.
        content = clean_article_text(article.get_text(separator=" ", strip=True))
    else:
        content = ""

    return {
        "title": title,
        "content": content
    }
