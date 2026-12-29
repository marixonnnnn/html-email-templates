"""Build dist/*.html and dist/*.txt from src/ and a JSON data file. Standard library only."""
import argparse
import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path

from images import write_images

ROOT = Path(__file__).parent
SRC = ROOT / "src"

INCLUDE = re.compile(r'\{\{>\s*(\w+)((?:\s+\w+="[^"]*")*)\s*\}\}')
PARAM = re.compile(r'(\w+)="([^"]*)"')
TOKEN = re.compile(
    r"\{\{#each (\w+)\}\}(.*?)\{\{/each\}\}|\{\{\s*(\w+)\s*(?:\|([^{}]*))?\}\}", re.S
)


class MissingField(KeyError):
    """A merge field has no value and no fallback."""


def fill_params(text, params):
    """Replace [[name]] slots. These are template values, not customer data."""
    return re.sub(r"\[\[(\w+)\]\]", lambda m: params[m[1]], text)


def include(text):
    """Expand {{> partial key="value"}} tags, including nested ones."""
    def expand(match):
        partial = (SRC / "partials" / f"{match[1]}.html").read_text(encoding="utf-8")
        return include(fill_params(partial.rstrip("\n"), dict(PARAM.findall(match[2]))))
    return INCLUDE.sub(expand, text)


def merge(text, data, escape=True):
    """Fill merge fields in one pass, so a value is never treated as a template."""
    def replace(match):
        loop, body, name, fallback = match.groups()
        if loop:
            if loop not in data:
                raise MissingField(loop)
            return "".join(merge(body, {**data, **item}, escape) for item in data[loop])
        value = data.get(name)
        if value is None or value == "":
            if fallback is None:
                raise MissingField(name)
            value = fallback
        return html.escape(str(value)) if escape else str(value)
    return TOKEN.sub(replace, text)


def read_template(path):
    head, body = path.read_text(encoding="utf-8").split("\n---\n", 1)
    meta = dict(line.split(": ", 1) for line in head.splitlines())
    return meta, body


def render(path, data):
    meta, body = read_template(path)
    # Front matter is plain text: escape its literal characters; merge fields survive.
    slots = {key: html.escape(value, quote=False) for key, value in meta.items()}
    slots["body"] = include(body.rstrip("\n"))
    footer = (SRC / "partials" / "footer.html").read_text(encoding="utf-8")
    slots["footer"] = include(fill_params(footer.rstrip("\n"), slots))
    layout = (SRC / "partials" / "layout.html").read_text(encoding="utf-8")
    return merge(include(fill_params(layout, slots)), data)


class TextVersion(HTMLParser):
    """Turn a rendered email into readable plain text."""
    BLOCKS = {"p", "h1", "h2", "tr", "div", "table"}

    def __init__(self):
        super().__init__()
        self.parts, self.skip, self.href = [], [], None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("head", "style") or (tag == "div" and "display:none" in attrs.get("style", "")):
            self.skip.append(tag)
        elif tag == "a":
            self.href = attrs.get("href")
        elif tag == "br" or tag in self.BLOCKS:
            self.parts.append("\n")
        elif tag == "td":
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if self.skip and tag == self.skip[-1]:
            self.skip.pop()
        elif tag == "a" and self.href:
            if not self.skip:
                if not self.href.startswith("mailto:"):
                    self.parts.append(f" ({self.href})")
            self.href = None
        elif tag in self.BLOCKS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(re.sub(r"\s+", " ", data))


def to_text(markup):
    parser = TextVersion()
    parser.feed(markup)
    lines = (" ".join(line.split()) for line in "".join(parser.parts).splitlines())
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n"


def build(data_file=ROOT / "data" / "sample.json", out=ROOT / "dist"):
    data = json.loads(Path(data_file).read_text(encoding="utf-8"))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    write_images(out / "images")
    built = []
    for path in sorted((SRC / "templates").glob("*.html")):
        markup = render(path, data)
        target = out / path.name
        target.write_text(markup, encoding="utf-8", newline="\n")
        subject = merge(read_template(path)[0]["subject"], data, escape=False)
        target.with_suffix(".txt").write_text(
            f"Subject: {subject}\n\n{to_text(markup)}", encoding="utf-8", newline="\n")
        built.append(target)
    return built


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--data", default=ROOT / "data" / "sample.json")
    args.add_argument("--out", default=ROOT / "dist")
    options = args.parse_args()
    for file in build(options.data, options.out):
        print(f"built {file.name} ({file.stat().st_size / 1024:.1f} KB)")
