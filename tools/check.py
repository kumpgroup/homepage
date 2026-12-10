"""Check generated HTML links, fragments and assets, including project-site URLs."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

BASE = Path(__file__).resolve().parents[1] / "dist"


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id" and value:
                self.ids.add(value)
            elif key in {"src", "href"} and value:
                self.links.append(value)


def main():
    pages = {}
    for file in BASE.rglob("*.html"):
        page = Page()
        page.feed(file.read_text(encoding="utf-8"))
        pages[file.relative_to(BASE).as_posix()] = page

    # The 404 page can be served at any depth. Its home link records the deployed mount.
    home_link = next(link for link in pages["404.html"].links if link.endswith("assets/ui/kump.png"))
    mount = home_link.removesuffix("assets/ui/kump.png")
    errors = []
    for filename, page in pages.items():
        for ref in page.links:
            if urlsplit(ref).scheme or ref.startswith("//"):
                continue
            url = urlsplit(urljoin(mount + filename, ref))
            path = unquote(url.path)
            if not path.startswith(mount):
                errors.append(f"{filename}: {ref} leaves the Pages site")
                continue
            local = path[len(mount):]
            if not local or local.endswith("/"):
                local += "index.html"
            if not (BASE / local).is_file():
                errors.append(f"{filename}: missing {ref}")
            elif url.fragment and local in pages and unquote(url.fragment) not in pages[local].ids:
                errors.append(f"{filename}: missing anchor in {ref}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Checked local links, fragment targets and assets across {len(pages)} pages.")


if __name__ == "__main__":
    main()
