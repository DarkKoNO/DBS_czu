"""Extract the text and pictures of the course presentations, slide by slide, so they can be read when
writing content (many slides are only pictures: diagrams, tables, formulas).

    python tools/extract_slides.py                      # all *.pptx in podklady_dokumenty/Přednášky všechny
    python tools/extract_slides.py "Lecture 9"          # only presentations whose name contains the text

Output (not in git, data/ is ignored):
    data/slides/<presentation>/slides.md        text of all slides, with the pictures of each slide listed
    data/slides/<presentation>/sNN-<name>.png   pictures, prefixed by the slide number

Only the standard library is used (a .pptx is a ZIP of XML files).
"""
from __future__ import annotations

import re
import sys
import zipfile
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "podklady_dokumenty" / "Přednášky všechny"
TARGET = ROOT / "data" / "slides"

NS_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
NS_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
IMAGE_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"


def _slide_number(name: str) -> int:
    return int(re.search(r"(\d+)\.xml$", name).group(1))


def _paragraphs(xml: bytes) -> list[str]:
    root = ET.fromstring(xml)
    out = []
    for p in root.iter(NS_A + "p"):
        text = "".join(r.text or "" for r in p.iter(NS_A + "t")).strip()
        if text:
            out.append(text)
    return out


def _images(z: zipfile.ZipFile, slide: str) -> list[str]:
    rels = f"ppt/slides/_rels/{PurePosixPath(slide).name}.rels"
    if rels not in z.namelist():
        return []
    root = ET.fromstring(z.read(rels))
    out = []
    for rel in root.iter(NS_REL + "Relationship"):
        if rel.get("Type") == IMAGE_TYPE and rel.get("TargetMode") != "External":
            out.append(str(PurePosixPath("ppt/slides") / rel.get("Target")).replace("ppt/slides/../", "ppt/"))
    return out


def extract(pptx: Path) -> Path:
    out_dir = TARGET / pptx.stem.strip()
    out_dir.mkdir(parents=True, exist_ok=True)
    lines = [f"# {pptx.name}", ""]
    with zipfile.ZipFile(pptx) as z:
        slides = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                        key=_slide_number)
        for slide in slides:
            num = _slide_number(slide)
            lines.append(f"## Slide {num}")
            lines.extend(_paragraphs(z.read(slide)))
            notes = f"ppt/notesSlides/notesSlide{num}.xml"
            if notes in z.namelist():
                note_text = [t for t in _paragraphs(z.read(notes)) if not t.isdigit()]
                if note_text:
                    lines.append("*Notes:* " + " / ".join(note_text))
            for media in _images(z, slide):
                if media not in z.namelist():
                    continue
                file = out_dir / f"s{num:02d}-{PurePosixPath(media).name}"
                file.write_bytes(z.read(media))
                lines.append(f"![picture]({file.name})")
            lines.append("")
    (out_dir / "slides.md").write_text("\n".join(lines), encoding="utf-8")
    return out_dir


def main() -> None:
    pattern = sys.argv[1].lower() if len(sys.argv) > 1 else ""
    for pptx in sorted(SOURCE.glob("*.pptx")):
        if pattern in pptx.name.lower():
            out = extract(pptx)
            print(f"{pptx.name}: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
