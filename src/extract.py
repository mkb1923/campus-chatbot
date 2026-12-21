"""Isolated parser process. Emit only bounded text and structural locators."""

import csv
import io
import json
import re
import sys
import zipfile
from html.parser import HTMLParser


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.lines = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script", "noscript", "head", "template"):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ("style", "script", "noscript", "head", "template"):
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.lines.append(data)


def read(ext, data):
    if ext == ".pdf":
        from pypdf import PdfReader

        pdf = PdfReader(io.BytesIO(data), strict=True)
        if pdf.is_encrypted or len(pdf.pages) > 60:
            raise ValueError
        for n, page in enumerate(pdf.pages, 1):
            yield f"p. {n}", page.extract_text()
    elif ext == ".docx":
        from defusedxml.ElementTree import fromstring

        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if len(z.infolist()) > 500 or sum(i.file_size for i in z.infolist()) > 8000000:
                raise ValueError
            root = fromstring(z.read("word/document.xml"))
            for n, p in enumerate(root.iterfind(".//{*}p"), 1):
                yield f"¶ {n}", "".join(t.text or "" for t in p.iterfind(".//{*}t"))
    else:
        text = data.decode("utf-8-sig")
        if "\0" in text:
            raise ValueError
        if ext == ".html":
            page = Page()
            page.feed(text)
            text = "\n".join(page.lines)
        if ext == ".json":
            rows = json.loads(text)
            for n, obj in enumerate(rows if isinstance(rows, list) else [rows], 1):
                yield f"Item {n}", json.dumps(obj, ensure_ascii=False) if not isinstance(obj, str) else obj
        elif ext == ".csv":
            for n, row in enumerate(csv.reader(io.StringIO(text)), 1):
                yield f"Row {n}", " · ".join(row)
        else:
            for n, line in enumerate(text.splitlines(), 1):
                yield f"L{n}", line


if __name__ == "__main__":
    if sys.platform.startswith("linux"):
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (384 << 20, 384 << 20))
        resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
    result = []
    for label, text in read(sys.argv[1], sys.stdin.buffer.read(1000001)):
        for section in re.split(r"\n\s*\n", text):
            clean = " ".join(section.split())
            if not clean:
                continue
            if len(clean) > 1200:
                raise ValueError
            result.append((label, clean))
            if len(result) > 500:
                raise ValueError
    if not result:
        raise ValueError
    print(json.dumps(result))
