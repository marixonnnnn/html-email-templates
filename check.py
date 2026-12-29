"""Static checks on built emails. Run after build.py. No network requests are made."""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

SIZE_LIMIT = 102 * 1024  # Gmail clips messages above about 102 KB
MAX_WIDTH = 600


def valid_link(url):
    if url.startswith("mailto:"):
        return bool(re.fullmatch(r"mailto:[^@\s]+@[^@\s]+\.[^@\s]+", url))
    parts = urlsplit(url)
    return parts.scheme == "https" and "." in parts.netloc and not re.search(r"\s", url)


class Scan(HTMLParser):
    def __init__(self, folder):
        super().__init__()
        self.folder, self.problems = folder, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "script":
            self.problems.append("script tag")
        if any(name.startswith("on") for name in a):
            self.problems.append(f"event handler on <{tag}>")
        if tag == "link":
            self.problems.append("external stylesheet or resource")
        if tag == "a" and not valid_link(a.get("href") or ""):
            self.problems.append(f"bad link: {a.get('href')!r}")
        if tag == "img":
            src = a.get("src") or ""
            if not (a.get("alt") or "").strip():
                self.problems.append(f"missing alt text: {src}")
            if not src.startswith("https://") and not (src and (self.folder / src).is_file()):
                self.problems.append(f"missing image: {src!r}")
        if tag == "table" and a.get("role") != "presentation":
            self.problems.append('table without role="presentation"')
        width = a.get("width") or ""
        if width.isdigit() and int(width) > MAX_WIDTH:
            self.problems.append(f"width {width} on <{tag}>")
        for value in re.findall(r"(?<![-\w])(?:max-|min-)?width\s*:\s*(\d+)px", a.get("style") or ""):
            if int(value) > MAX_WIDTH:
                self.problems.append(f"style width {value}px on <{tag}>")


def check(markup, folder):
    """Return a list of problems; an empty list means the email passed."""
    scan = Scan(Path(folder))
    scan.feed(markup)
    problems = scan.problems
    if "{{" in markup or "}}" in markup or "[[" in markup:
        problems.append("unfilled merge field")
    size = len(markup.encode("utf-8"))
    if size >= SIZE_LIMIT:
        problems.append(f"too large: {size} bytes")
    if "mso-hide:all" not in markup:
        problems.append("no preheader")
    # Outlook's VML buttons sit inside comments, so the parser does not see them.
    for url in re.findall(r'<v:\w+[^>]*?href="([^"]*)"', markup):
        if not valid_link(url.replace("&amp;", "&")):
            problems.append(f"bad Outlook button link: {url!r}")
    return problems


def main(folder=Path(__file__).parent / "dist"):
    files = sorted(Path(folder).glob("*.html"))
    failed = not files
    if not files:
        print("nothing to check: run build.py first")
    for file in files:
        problems = check(file.read_text(encoding="utf-8"), file.parent)
        if not file.with_suffix(".txt").is_file():
            problems.append("no plain text version")
        failed = failed or bool(problems)
        print(f"{'FAIL' if problems else 'ok  '} {file.name}" + "".join(f"\n     {p}" for p in problems))
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
