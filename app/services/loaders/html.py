from bs4 import BeautifulSoup

from app.models.document import LoadedDocument, Page

_NOISE_TAGS = ("script", "style", "nav", "header", "footer", "noscript")

class HtmlLoader:
    def load(self, data: bytes) -> LoadedDocument:
        soup = BeautifulSoup(data, "html.parser")
        for tag in soup(_NOISE_TAGS):
            tag.decompose()

        title = soup.title.get_text(strip=True) if soup.title else None
        text = soup.get_text(separator="\n", strip=True)
        return LoadedDocument(title=title or None, pages=[Page(1, text)])