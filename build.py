#!/usr/bin/env python3
"""
build.py — Reads providers.csv and collections.csv, then updates the
PROVIDERS_FALLBACK and COLLECTIONS_FALLBACK arrays inside index.html.
Those are what the page shows when it cannot read the CSV files, for example
when it is opened straight from disk.

Usage:
    python build.py

Expects providers.csv, collections.csv, and index.html in the same directory.
"""

import csv
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
PROVIDERS_CSV = SCRIPT_DIR / "providers.csv"
COLLECTIONS_CSV = SCRIPT_DIR / "collections.csv"
INDEX_HTML = SCRIPT_DIR / "index.html"


def read_providers(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append({
                "id": row["id"].strip(),
                "name": row["name"].strip(),
                "type": row["type"].strip(),
                "description": row["description"].strip(),
            })
    return rows


def read_collections(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            hours_raw = row["hours"].strip()
            items_raw = row["items"].strip()
            hours = round(float(hours_raw), 2) if hours_raw else None
            if hours is not None and hours.is_integer():
                hours = int(hours)
            rows.append({
                "id": row["id"].strip(),
                "name": row["name"].strip(),
                "nameEnglish": (row.get("name_english") or "").strip(),
                "provider": row["provider"].strip(),
                "language": row["language"].strip().lower(),
                "type": row["type"].strip().lower(),
                "format": row["format"].strip(),
                "hours": hours,
                "items": int(items_raw) if items_raw else None,
                "description": row["description"].strip(),
                "yearStart": int(row["year_start"].strip()),
                "yearEnd": int(row["year_end"].strip()),
                "themes": [t.strip() for t in re.split(r"[|,;]", row["themes"]) if t.strip()],
                "processingStatus": row.get("processing_status", "").strip(),
            })
    return rows


def to_js_array(name, data, indent=0):
    """Convert a Python list of dicts to a JS const declaration."""
    prefix = " " * indent
    json_str = json.dumps(data, indent=2, ensure_ascii=False)
    # Convert null to JS null (json.dumps already does this)
    return f"const {name} = {json_str};"


def inject_into_html(html, providers_js, collections_js):
    """Replace the *_FALLBACK arrays in the HTML. Stop if one is missing."""
    for name, js in (("PROVIDERS_FALLBACK", providers_js),
                     ("COLLECTIONS_FALLBACK", collections_js)):
        js = js.replace("</", "<\\/")  # text in the data must not end the script
        html, count = re.subn(
            rf"const {name} = \[.*?\n[ \t]*\];",
            lambda _: js,
            html,
            count=1,
            flags=re.DOTALL,
        )
        if count != 1:
            sys.exit(f"Error: {name} array not found in index.html.")
    return html


def main():
    for path in (PROVIDERS_CSV, COLLECTIONS_CSV, INDEX_HTML):
        if not path.exists():
            print(f"Error: {path} not found.", file=sys.stderr)
            sys.exit(1)

    providers = read_providers(PROVIDERS_CSV)
    collections = read_collections(COLLECTIONS_CSV)

    print(f"Read {len(providers)} providers, {len(collections)} collections.")

    providers_js = to_js_array("PROVIDERS_FALLBACK", providers)
    collections_js = to_js_array("COLLECTIONS_FALLBACK", collections)

    html = INDEX_HTML.read_text(encoding="utf-8")
    updated = inject_into_html(html, providers_js, collections_js)

    INDEX_HTML.write_text(updated, encoding="utf-8")
    print(f"Updated {INDEX_HTML}")

    # Update hero stats
    languages = set(c["language"] for c in collections)
    types = set(c["type"] for c in collections)

    stats = {
        "providers": len(providers),
        "collections": len(collections),
        "media_types": len(types),
        "languages": len(languages),
    }

    for label, count in stats.items():
        html_label = {
            "providers": "Data Providers",
            "collections": "Collections",
            "media_types": "Media Types",
            "languages": "Languages",
        }[label]
        updated = re.sub(
            rf'(<div class="num">)\d+(</div>\s*<div class="label">{html_label})',
            rf"\g<1>{count}\2",
            updated,
        )

    INDEX_HTML.write_text(updated, encoding="utf-8")
    print(f"Hero stats updated: {stats}")


if __name__ == "__main__":
    main()
