"""Coverage of the content: every menu item with its state, lecture reference and number of examples /
exercises, as a Markdown table (docs/STATUS.md uses it).

    python tools/content_report.py            # print the table
    python tools/content_report.py --summary  # only the totals
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.content.loader import load_content  # noqa: E402
from app.content.model import tr  # noqa: E402

STATE = {"ready": "hotovo", "coming": "připravuje se", "page": "stránka aplikace", "error": "CHYBA"}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")   # Θ, ∪ … also when redirected to a file on Windows
    content = load_content()
    summary_only = "--summary" in sys.argv
    rows = []
    totals = {"ready": 0, "coming": 0, "page": 0, "error": 0, "examples": 0, "exercises": 0}
    for section in content.sections:
        for group in section.groups:
            for it in group.items:
                t = it.topic
                ex = len(t.examples) if t else 0
                exc = len(t.exercises) if t else 0
                totals[it.status] += 1
                totals["examples"] += ex
                totals["exercises"] += exc
                rows.append(f"| {tr(section.title, 'cs')} | {tr(group.title, 'cs')} | `{it.id}` | "
                            f"{tr(it.title, 'cs')} | {STATE[it.status]} | {(t.lecture if t and t.lecture else '')} | "
                            f"{ex} | {exc} |")
    if not summary_only:
        print("| Sekce | Skupina | id | Stránka | Stav | Přednáška | Příklady | Cvičení |")
        print("|---|---|---|---|---|---|---|---|")
        print("\n".join(rows))
        print()
    print(f"Hotových stránek: {totals['ready']}, připravuje se: {totals['coming']}, stránky aplikace: "
          f"{totals['page']}, s chybou: {totals['error']}; příkladů {totals['examples']}, "
          f"cvičení {totals['exercises']}.")
    if content.errors:
        print("\nChyby v obsahu:")
        for e in content.errors:
            print(" -", e)


if __name__ == "__main__":
    main()
