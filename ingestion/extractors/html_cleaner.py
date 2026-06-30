import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup, Comment, NavigableString

class HTMLCleaner:
    def __init__(self, base_url: str = ""):
        self.base_url = base_url

    def clean_html(self, html_content: str) -> str:
        """
        Cleans raw HTML by stripping ads, scripts, navigation, and boilerplate,
        and returns structured markdown-like text.
        """
        if not html_content or not html_content.strip():
            return ""

        soup = BeautifulSoup(html_content, "html.parser")

        # 1. Remove comments
        for comment in soup.find_all(text=lambda text: isinstance(text, Comment)):
            comment.extract()

        # 2. Strip noise elements
        noise_selectors = [
            "script", "style", "noscript", "iframe", "svg", "form", "button", 
            "header", "footer", "nav", "aside", "select", "input", "textarea",
            ".header", ".footer", ".sidebar", ".menu", ".nav", ".navigation",
            ".ads", ".advertisement", ".ad-banner", "#header", "#footer", "#sidebar", "#menu",
            "[class*='ad-']", "[class*='advertisement']", "[id*='ad-']"
        ]
        for selector in noise_selectors:
            for element in soup.select(selector):
                element.extract()
            # Fallback for plain tags that might not be captured by CSS selectors
            for element in soup.find_all(selector):
                element.extract()

        # 3. Identify main content container if possible (to filter out more boilerplate)
        # Try common main article wrappers
        content_container = None
        for selector in ["article", '[role="main"]', ".post-content", ".article-content", ".story-content", "#main-content", ".entry-content"]:
            container = soup.select_one(selector)
            if container:
                content_container = container
                break
        
        if not content_container:
            content_container = soup.body if soup.body else soup

        # 4. Recursively convert the container elements to markdown
        markdown = self._element_to_markdown(content_container)
        
        # 5. Post-process whitespace & redundant empty lines
        cleaned_md = re.sub(r'\n{3,}', '\n\n', markdown)
        return cleaned_md.strip()

    def _element_to_markdown(self, element) -> str:
        """Recursively parses a BeautifulSoup element and turns it into clean markdown."""
        if element is None:
            return ""

        if isinstance(element, NavigableString):
            # Clean up spacing but keep words
            text = element.string
            if text:
                return re.sub(r'\s+', ' ', text)
            return ""

        tag_name = element.name

        # If it's an inline element or generic block
        content = ""
        for child in element.children:
            content += self._element_to_markdown(child)

        # Handle structural transformations
        if tag_name in ["h1", "h2", "h3", "h4", "h5", "h6"]:
            level = int(tag_name[1])
            header_prefix = "#" * level
            return f"\n\n{header_prefix} {content.strip()}\n\n"

        elif tag_name == "p":
            return f"\n\n{content.strip()}\n\n"

        elif tag_name in ["strong", "b"]:
            stripped = content.strip()
            return f" **{stripped}** " if stripped else ""

        elif tag_name in ["em", "i"]:
            stripped = content.strip()
            return f" *{stripped}* " if stripped else ""

        elif tag_name == "a":
            href = element.get("href", "")
            stripped = content.strip()
            if not href or not stripped:
                return stripped
            # Resolve relative URLs
            full_url = urljoin(self.base_url, href) if self.base_url else href
            # Ignore anchor links and javascript triggers
            if full_url.startswith("#") or "javascript:" in full_url:
                return stripped
            return f"[{stripped}]({full_url})"

        elif tag_name == "ul":
            # Add linebreaks before/after lists, but make sure sub-items are neat
            items = []
            for child in element.find_all("li", recursive=False):
                item_text = self._element_to_markdown(child).strip()
                if item_text:
                    items.append(f"- {item_text}")
            return "\n\n" + "\n".join(items) + "\n\n"

        elif tag_name == "ol":
            items = []
            for idx, child in enumerate(element.find_all("li", recursive=False), 1):
                item_text = self._element_to_markdown(child).strip()
                if item_text:
                    items.append(f"{idx}. {item_text}")
            return "\n\n" + "\n".join(items) + "\n\n"

        elif tag_name == "li":
            return content

        elif tag_name == "br":
            return "\n"

        elif tag_name == "table":
            # Format simple table to markdown
            rows = []
            for tr in element.find_all("tr"):
                # Handle headers vs cells
                cells = []
                for cell in tr.find_all(["td", "th"]):
                    cells.append(self._element_to_markdown(cell).strip().replace("\n", " "))
                if cells:
                    rows.append(" | ".join(cells))
            
            if not rows:
                return ""
                
            # Create the header separator
            header_count = len(rows[0].split("|"))
            separator = " | ".join(["---"] * header_count)
            
            table_md = [f"\n| {rows[0]} |"]
            table_md.append(f"| {separator} |")
            for r in rows[1:]:
                table_md.append(f"| {r} |")
                
            return "\n\n" + "\n".join(table_md) + "\n\n"

        elif tag_name in ["div", "section", "span", "article", "main", "body"]:
            return content

        return content
