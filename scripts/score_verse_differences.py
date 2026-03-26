#!/usr/bin/env python3
"""Score HLT vs BSB verse differences for the interactive comparison tool.

Usage:
    python scripts/score_verse_differences.py --prepare   # Extract pairs, write batch files
    python scripts/score_verse_differences.py --collect    # Read scored results, insert into DB
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "db" / "hlt.db"
BATCH_DIR = Path(__file__).resolve().parent.parent / "tmp" / "scoring_batches"
RESULT_DIR = Path(__file__).resolve().parent.parent / "tmp" / "scoring_results"

# Reuse patterns from compare_hlt_bsb.py
MAJOR_CHANGE_PATTERNS = [
    ("yahweh_rendering", re.compile(r'\bYahweh\b'), "Renders YHWH as 'Yahweh'"),
    ("divine_beings", re.compile(r'\(divine beings\)'), "Identifies bene elohim as divine beings"),
    ("nachash", re.compile(r'\bnachash\b', re.IGNORECASE), "Renders nachash"),
    ("shining_one", re.compile(r'Shining One'), "Nachash = Shining One"),
    ("pre_incarnate", re.compile(r'pre-incarnate'), "Christophany: pre-incarnate"),
    ("visible_yahweh", re.compile(r'visible Yahweh'), "Two-Yahweh theology"),
    ("divine_council", re.compile(r'divine council'), "Divine council language"),
    ("nephilim", re.compile(r'Nephilim.*(?:giants|offspring)'), "Nephilim annotation"),
    ("elohim_bracket", re.compile(r'\((?:E|e)lohim\)'), "Elohim/gods distinction"),
    ("shedim", re.compile(r'shedim'), "Shedim = spirits of dead Nephilim"),
    ("most_high_elyon", re.compile(r'\(Elyon\)'), "Most High = Elyon"),
    ("watchers", re.compile(r'\b[Ww]atchers\b'), "Watchers tradition"),
]


def detect_categories(hlt_annotated: str, base_source: str, variant_used: bool) -> list[str]:
    """Detect pattern-based categories for a verse."""
    cats = []
    for cat_key, pattern, _ in MAJOR_CHANGE_PATTERNS:
        if pattern.search(hlt_annotated):
            cats.append(cat_key)
    if variant_used and "DSS" in base_source:
        cats.append("textual_variant_dss")
    elif variant_used and "LXX" in base_source:
        cats.append("textual_variant_lxx")
    elif variant_used and "translation_choice" in base_source:
        cats.append("translation_choice")
    return cats


def prepare():
    """Extract all verse pairs and write batch JSON files."""
    conn = sqlite3.connect(DB_PATH)

    rows = conn.execute("""
        SELECT h.reference, h.book, h.chapter, h.verse,
               h.hlt_text, h.hlt_text_annotated,
               h.base_text_source, h.variant_used,
               b.text AS bsb_text
        FROM hlt_verses h
        INNER JOIN bsb_verses b ON h.reference = b.reference
        ORDER BY h.id
    """).fetchall()
    conn.close()

    print(f"Total joinable verse pairs: {len(rows)}")

    pairs = []
    for row in rows:
        ref, book, chapter, verse, hlt_clean, hlt_ann, base_source, variant_used, bsb_text = row
        cats = detect_categories(hlt_ann or "", base_source or "MT", bool(variant_used))
        pairs.append({
            "reference": ref,
            "book": book,
            "chapter": chapter,
            "verse": verse,
            "bsb_text": bsb_text,
            "hlt_text": hlt_clean,
            "hlt_annotated": hlt_ann or hlt_clean,
            "categories": cats,
        })

    # Split into ~20 batches of ~1500
    batch_size = 1500
    batches = [pairs[i:i + batch_size] for i in range(0, len(pairs), batch_size)]

    BATCH_DIR.mkdir(parents=True, exist_ok=True)
    for i, batch in enumerate(batches):
        path = BATCH_DIR / f"batch_{i:02d}.json"
        path.write_text(json.dumps(batch, indent=None))
        print(f"  Wrote {path.name}: {len(batch)} verses")

    print(f"\n{len(batches)} batch files written to {BATCH_DIR}")
    print(f"Result files should be written to {RESULT_DIR}")


def collect():
    """Read scored result files and insert into database."""
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    result_files = sorted(RESULT_DIR.glob("result_*.json"))

    if not result_files:
        print(f"No result files found in {RESULT_DIR}")
        sys.exit(1)

    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS verse_comparison_scores (
            reference TEXT UNIQUE NOT NULL,
            book TEXT NOT NULL,
            chapter INTEGER,
            verse INTEGER,
            score TEXT NOT NULL CHECK(score IN ('high','medium','low','none')),
            reasoning TEXT,
            categories TEXT,
            scoring_method TEXT NOT NULL DEFAULT 'llm'
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_vcs_ref ON verse_comparison_scores(reference)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_vcs_score ON verse_comparison_scores(score)")
    conn.commit()

    total = 0
    errors = 0
    for rf in result_files:
        try:
            results = json.loads(rf.read_text())
        except json.JSONDecodeError as e:
            print(f"  ERROR parsing {rf.name}: {e}")
            errors += 1
            continue

        # Handle both list format and dict-with-scores-key format
        if isinstance(results, dict) and "scores" in results:
            results = results["scores"]
        elif not isinstance(results, list):
            print(f"  SKIP {rf.name}: unexpected format {type(results).__name__}")
            continue

        batch = []
        for r in results:
            score = r.get("score", "").lower()
            if score not in ("high", "medium", "low", "none"):
                score = "none"
            batch.append((
                r["reference"],
                r.get("book", r["reference"].split(".")[0]),
                r.get("chapter"),
                r.get("verse"),
                score,
                r.get("reasoning", ""),
                json.dumps(r.get("categories", [])),
                "llm",
            ))

        conn.executemany("""
            INSERT OR REPLACE INTO verse_comparison_scores
            (reference, book, chapter, verse, score, reasoning, categories, scoring_method)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, batch)
        conn.commit()
        total += len(batch)
        print(f"  {rf.name}: {len(batch)} scores inserted")

    conn.close()
    print(f"\nTotal: {total} scores inserted, {errors} file errors")

    # Print distribution
    conn2 = sqlite3.connect(DB_PATH)
    for row in conn2.execute("""
        SELECT score, COUNT(*) FROM verse_comparison_scores GROUP BY score ORDER BY
        CASE score WHEN 'high' THEN 1 WHEN 'medium' THEN 2 WHEN 'low' THEN 3 ELSE 4 END
    """):
        print(f"  {row[0]}: {row[1]}")
    conn2.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/score_verse_differences.py --prepare|--collect")
        sys.exit(1)

    if sys.argv[1] == "--prepare":
        prepare()
    elif sys.argv[1] == "--collect":
        collect()
    else:
        print(f"Unknown command: {sys.argv[1]}")
        sys.exit(1)
