#!/usr/bin/env python3
"""Download the Berean Standard Bible (BSB) and compare it verse-by-verse with the HLT.

Identifies major theological differences where the HLT departs from the BSB
due to Heiser's translation rules, textual variants, and annotations.
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

# BSB API base URL
API_BASE = "https://bible.helloao.org/api/BSB"

# Map BSB book IDs (uppercase) to our DB abbreviations
BSB_TO_DB = {
    "GEN": "Gen", "EXO": "Exo", "LEV": "Lev", "NUM": "Num", "DEU": "Deu",
    "JOS": "Jos", "JDG": "Jdg", "RUT": "Rut", "1SA": "1Sa", "2SA": "2Sa",
    "1KI": "1Ki", "2KI": "2Ki", "1CH": "1Ch", "2CH": "2Ch", "EZR": "Ezr",
    "NEH": "Neh", "EST": "Est", "JOB": "Job", "PSA": "Psa", "PRO": "Pro",
    "ECC": "Ecc", "SNG": "Sng", "ISA": "Isa", "JER": "Jer", "LAM": "Lam",
    "EZK": "Ezk", "DAN": "Dan", "HOS": "Hos", "JOL": "Jol", "AMO": "Amo",
    "OBA": "Oba", "JON": "Jon", "MIC": "Mic", "NAM": "Nam", "HAB": "Hab",
    "ZEP": "Zep", "HAG": "Hag", "ZEC": "Zec", "MAL": "Mal",
    "MAT": "Mat", "MRK": "Mrk", "LUK": "Luk", "JHN": "Jhn", "ACT": "Act",
    "ROM": "Rom", "1CO": "1Co", "2CO": "2Co", "GAL": "Gal", "EPH": "Eph",
    "PHP": "Php", "COL": "Col", "1TH": "1Th", "2TH": "2Th", "1TI": "1Ti",
    "2TI": "2Ti", "TIT": "Tit", "PHM": "Phm", "HEB": "Heb", "JAS": "Jas",
    "1PE": "1Pe", "2PE": "2Pe", "1JN": "1Jn", "2JN": "2Jn", "3JN": "3Jn",
    "JUD": "Jud", "REV": "Rev",
}

# Reverse map
DB_TO_BSB = {v: k for k, v in BSB_TO_DB.items()}


def fetch_books() -> list[dict]:
    """Fetch the BSB books list from the API."""
    url = f"{API_BASE}/books.json"
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = json.loads(resp.read())
    return data.get("books", data) if isinstance(data, dict) else data


def fetch_chapter(bsb_book_id: str, chapter: int) -> list[tuple[str, int, str]]:
    """Fetch a single chapter and return list of (db_book, verse_num, text)."""
    url = f"{API_BASE}/{bsb_book_id}/{chapter}.json"
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            data = json.loads(resp.read())
    except Exception as e:
        print(f"  ERROR fetching {bsb_book_id}/{chapter}: {e}")
        return []

    db_book = BSB_TO_DB.get(bsb_book_id, bsb_book_id)
    verses = []

    # Navigate the JSON to find verse content
    content = data.get("content", data.get("chapter", {}).get("content", []))
    if not content and isinstance(data, list):
        content = data

    for item in content:
        if isinstance(item, dict) and item.get("type") == "verse":
            verse_num = item.get("number", 0)
            # Extract text from content array (mix of strings and objects)
            text_parts = []
            for part in item.get("content", []):
                if isinstance(part, str):
                    text_parts.append(part)
                elif isinstance(part, dict) and part.get("text"):
                    text_parts.append(part["text"])
            text = " ".join(text_parts).strip()
            text = re.sub(r'\s+', ' ', text)
            if text and verse_num:
                verses.append((db_book, chapter, verse_num, text))

    return verses


def download_bsb(conn: sqlite3.Connection) -> int:
    """Download full BSB and store in database. Returns total verses."""
    # Create BSB table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS bsb_verses (
            reference TEXT UNIQUE NOT NULL,
            book TEXT NOT NULL,
            chapter INTEGER,
            verse INTEGER,
            text TEXT NOT NULL
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_bsb_ref ON bsb_verses(reference)")
    conn.commit()

    # Get book list
    print("Fetching BSB book list...")
    books = fetch_books()

    # Build list of all (book_id, chapter) pairs to fetch
    tasks = []
    for book in books:
        book_id = book["id"]
        n_chapters = book["numberOfChapters"]
        for ch in range(1, n_chapters + 1):
            tasks.append((book_id, ch))

    print(f"Downloading {len(tasks)} chapters across {len(books)} books...")

    total = 0
    batch = []
    completed = 0

    # Download with thread pool (limit concurrency to avoid hammering the API)
    with ThreadPoolExecutor(max_workers=20) as pool:
        futures = {pool.submit(fetch_chapter, bid, ch): (bid, ch) for bid, ch in tasks}

        for future in as_completed(futures):
            bid, ch = futures[future]
            try:
                verses = future.result()
                for db_book, chapter, verse_num, text in verses:
                    ref = f"{db_book}.{chapter}.{verse_num}"
                    batch.append((ref, db_book, chapter, verse_num, text))
                    total += 1
            except Exception as e:
                print(f"  ERROR: {bid}/{ch}: {e}")

            completed += 1
            if completed % 100 == 0:
                print(f"  {completed}/{len(tasks)} chapters downloaded ({total} verses)")
                # Flush batch
                if batch:
                    conn.executemany(
                        "INSERT OR REPLACE INTO bsb_verses (reference, book, chapter, verse, text) VALUES (?, ?, ?, ?, ?)",
                        batch,
                    )
                    conn.commit()
                    batch = []

    # Flush remaining
    if batch:
        conn.executemany(
            "INSERT OR REPLACE INTO bsb_verses (reference, book, chapter, verse, text) VALUES (?, ?, ?, ?, ?)",
            batch,
        )
        conn.commit()

    print(f"Download complete: {total} verses stored")
    return total


# ---- Comparison logic ----

# Patterns that indicate a major HLT theological difference
MAJOR_CHANGE_PATTERNS = [
    ("yahweh_rendering", re.compile(r'\bYahweh\b'), "Renders YHWH as 'Yahweh' instead of 'the LORD'"),
    ("divine_beings", re.compile(r'\(divine beings\)'), "Identifies bene elohim as divine beings"),
    ("nachash", re.compile(r'\bnachash\b', re.IGNORECASE), "Renders nachash as 'the Shining One'"),
    ("shining_one", re.compile(r'Shining One'), "Nachash = Shining One annotation"),
    ("pre_incarnate", re.compile(r'pre-incarnate'), "Christophany: Jesus pre-incarnate"),
    ("visible_yahweh", re.compile(r'visible Yahweh'), "Two-Yahweh theology"),
    ("divine_council", re.compile(r'divine council'), "Divine council language"),
    ("nephilim", re.compile(r'Nephilim.*(?:giants|offspring)'), "Nephilim annotation"),
    ("elohim_bracket", re.compile(r'\((?:E|e)lohim\)'), "Elohim/gods distinction"),
    ("shedim", re.compile(r'shedim'), "Shedim = spirits of dead Nephilim"),
    ("most_high_elyon", re.compile(r'\(Elyon\)'), "Most High = Elyon annotation"),
    ("watchers", re.compile(r'\b[Ww]atchers\b'), "Watchers tradition reference"),
]


def find_major_differences(conn: sqlite3.Connection) -> list[dict]:
    """Compare HLT annotated text with BSB verse-by-verse.

    Returns list of dicts with reference, category, hlt_text, bsb_text, explanation.
    """
    diffs = []

    # Get all HLT verses that have annotated text
    rows = conn.execute("""
        SELECT h.reference, h.hlt_text, h.hlt_text_annotated,
               h.base_text_source, h.translation_notes, h.variant_used,
               b.text AS bsb_text
        FROM hlt_verses h
        LEFT JOIN bsb_verses b ON h.reference = b.reference
        ORDER BY h.id
    """).fetchall()

    for row in rows:
        ref = row[0]
        hlt_clean = row[1] or ""
        hlt_ann = row[2] or ""
        base_source = row[3] or "MT"
        notes = row[4] or ""
        variant_used = row[5]
        bsb = row[6] or ""

        if not bsb:
            continue

        categories = []

        # Check annotated text for major change patterns
        for cat_key, pattern, explanation in MAJOR_CHANGE_PATTERNS:
            if pattern.search(hlt_ann):
                categories.append((cat_key, explanation))

        # Check for textual variant usage
        if variant_used and "DSS" in base_source:
            categories.append(("textual_variant_dss", f"Follows Dead Sea Scrolls reading ({base_source})"))
        elif variant_used and "LXX" in base_source:
            categories.append(("textual_variant_lxx", f"Follows Septuagint reading ({base_source})"))
        elif variant_used and "translation_choice" in base_source:
            categories.append(("translation_choice", f"Deliberate translation choice ({base_source})"))

        if categories:
            diffs.append({
                "reference": ref,
                "categories": categories,
                "hlt_annotated": hlt_ann,
                "hlt_clean": hlt_clean,
                "bsb_text": bsb,
                "base_source": base_source,
                "notes": notes,
            })

    return diffs


def generate_report(diffs: list[dict]) -> str:
    """Generate a markdown report of major HLT vs BSB differences."""
    lines = []
    lines.append("# HLT vs Berean Standard Bible — Major Theological Differences")
    lines.append("")
    lines.append(f"**Total verses with significant HLT departures: {len(diffs)}**")
    lines.append("")

    # Count by category
    cat_counts: dict[str, int] = {}
    for d in diffs:
        for cat_key, _ in d["categories"]:
            cat_counts[cat_key] = cat_counts.get(cat_key, 0) + 1

    lines.append("## Summary by Category")
    lines.append("")
    lines.append("| Category | Count | Description |")
    lines.append("|----------|-------|-------------|")
    cat_descriptions = {p[0]: p[2] for p in MAJOR_CHANGE_PATTERNS}
    cat_descriptions["textual_variant_dss"] = "Follows Dead Sea Scrolls over Masoretic Text"
    cat_descriptions["textual_variant_lxx"] = "Follows Septuagint over Masoretic Text"
    cat_descriptions["translation_choice"] = "Deliberate Heiser-informed translation choice"

    for cat, count in sorted(cat_counts.items(), key=lambda x: -x[1]):
        desc = cat_descriptions.get(cat, cat)
        lines.append(f"| {cat} | {count} | {desc} |")
    lines.append("")

    # Group diffs by primary category for detailed display
    # Show the most theologically significant ones first
    priority_cats = [
        "textual_variant_dss", "textual_variant_lxx", "translation_choice",
        "visible_yahweh", "pre_incarnate", "divine_beings", "nachash",
        "divine_council", "nephilim", "elohim_bracket", "shedim",
        "most_high_elyon", "watchers", "yahweh_rendering",
    ]

    shown = set()
    for cat in priority_cats:
        cat_diffs = [d for d in diffs if any(c[0] == cat for c in d["categories"]) and d["reference"] not in shown]
        if not cat_diffs:
            continue

        desc = cat_descriptions.get(cat, cat)
        lines.append(f"## {desc}")
        lines.append("")

        # Show up to 15 examples per category, all for rare categories
        limit = 15 if len(cat_diffs) > 20 else len(cat_diffs)
        for d in cat_diffs[:limit]:
            shown.add(d["reference"])
            lines.append(f"### {d['reference']}")
            lines.append(f"**BSB**: {d['bsb_text']}")
            lines.append(f"**HLT**: {d['hlt_annotated']}")
            if d.get("base_source") and d["base_source"] != "MT":
                lines.append(f"**Text base**: {d['base_source']}")
            lines.append("")

        if len(cat_diffs) > limit:
            remaining = len(cat_diffs) - limit
            refs = ", ".join(d["reference"] for d in cat_diffs[limit:limit+10])
            lines.append(f"*...and {remaining} more verses including: {refs}*")
            lines.append("")

    # Show any remaining diffs not yet shown (Yahweh-only changes)
    yahweh_only = [d for d in diffs if d["reference"] not in shown]
    if yahweh_only:
        lines.append(f"## Yahweh Rendering Only ({len(yahweh_only)} verses)")
        lines.append("")
        lines.append("These verses differ only in rendering YHWH as 'Yahweh' instead of 'the LORD'.")
        lines.append("Sample verses:")
        lines.append("")
        for d in yahweh_only[:10]:
            lines.append(f"- **{d['reference']}**: BSB: \"{d['bsb_text'][:80]}...\" → HLT: \"{d['hlt_annotated'][:80]}...\"")
        if len(yahweh_only) > 10:
            lines.append(f"\n*...and {len(yahweh_only) - 10} more verses with Yahweh rendering.*")
        lines.append("")

    return "\n".join(lines)


def main():
    db_path = Path(__file__).resolve().parent.parent / "db" / "hlt.db"
    if not db_path.exists():
        print(f"ERROR: Database not found at {db_path}")
        sys.exit(1)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # Check if BSB already downloaded
    try:
        count = conn.execute("SELECT count(*) FROM bsb_verses").fetchone()[0]
        print(f"BSB already in database: {count} verses")
    except Exception:
        count = 0

    if count < 30000:
        total = download_bsb(conn)
        print(f"BSB download complete: {total} verses")
    else:
        print("Using existing BSB data")

    # Compare
    print("\nComparing HLT vs BSB...")
    diffs = find_major_differences(conn)
    print(f"Found {len(diffs)} verses with major theological differences")

    # Generate report
    report = generate_report(diffs)

    # Write report
    report_path = Path(__file__).resolve().parent.parent / "docs" / "hlt-bsb-comparison.md"
    report_path.parent.mkdir(exist_ok=True)
    report_path.write_text(report)
    print(f"\nReport written to {report_path}")

    # Also print summary to stdout
    print("\n" + report[:3000])

    conn.close()


if __name__ == "__main__":
    main()
