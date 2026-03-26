#!/usr/bin/env python3
"""Fix HLT verse grammar: reorder to natural English while preserving literal meaning.

Usage:
    python scripts/fix_hlt_grammar.py --prepare   # Extract all verses, write batch files
    python scripts/fix_hlt_grammar.py --collect    # Read results, update database
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "db" / "hlt.db"
BATCH_DIR = Path(__file__).resolve().parent.parent / "tmp" / "grammar_batches"
RESULT_DIR = Path(__file__).resolve().parent.parent / "tmp" / "grammar_results"


def prepare():
    """Extract all verse pairs and write batch JSON files."""
    conn = sqlite3.connect(DB_PATH)

    rows = conn.execute("""
        SELECT h.reference, h.book, h.chapter, h.verse,
               h.hlt_text, h.hlt_text_annotated,
               b.text AS bsb_text
        FROM hlt_verses h
        INNER JOIN bsb_verses b ON h.reference = b.reference
        ORDER BY h.id
    """).fetchall()
    conn.close()

    print(f"Total joinable verse pairs: {len(rows)}")

    pairs = []
    for row in rows:
        ref, book, chapter, verse, hlt_text, hlt_ann, bsb_text = row
        pairs.append({
            "reference": ref,
            "book": book,
            "chapter": chapter,
            "verse": verse,
            "hlt_text": hlt_text,
            "hlt_text_annotated": hlt_ann or hlt_text,
            "bsb_text": bsb_text,
        })

    # Split into ~21 batches of ~1500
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
    """Read grammar-fixed result files and update database."""
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    result_files = sorted(RESULT_DIR.glob("result_*.json"))

    if not result_files:
        print(f"No result files found in {RESULT_DIR}")
        sys.exit(1)

    conn = sqlite3.connect(DB_PATH)
    total = 0
    changed = 0
    errors = 0

    for rf in result_files:
        try:
            results = json.loads(rf.read_text())
        except json.JSONDecodeError as e:
            print(f"  ERROR parsing {rf.name}: {e}")
            errors += 1
            continue

        batch_changed = 0
        for r in results:
            # Handle variant key names from different agents
            hlt = (r.get("hlt_text")
                   or r.get("hlt_text_edited")
                   or r.get("edited")
                   or r.get("text"))
            ann = (r.get("hlt_text_annotated")
                   or r.get("hlt_text_annotated_edited")
                   or r.get("edited_annotated")
                   or r.get("annotated")
                   or hlt)
            if not hlt:
                continue
            # Always update — compare against DB to detect actual changes
            cur = conn.execute(
                "SELECT hlt_text, hlt_text_annotated FROM hlt_verses WHERE reference = ?",
                (r["reference"],)
            ).fetchone()
            if cur and (hlt != cur[0] or ann != cur[1]):
                conn.execute("""
                    UPDATE hlt_verses
                    SET hlt_text = ?, hlt_text_annotated = ?, last_updated = datetime('now')
                    WHERE reference = ?
                """, (hlt, ann, r["reference"]))
                batch_changed += 1

        conn.commit()
        total += len(results)
        changed += batch_changed
        print(f"  {rf.name}: {len(results)} verses ({batch_changed} changed)")

    conn.close()
    print(f"\nTotal: {total} verses processed, {changed} changed, {errors} file errors")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/fix_hlt_grammar.py --prepare|--collect")
        sys.exit(1)

    if sys.argv[1] == "--prepare":
        prepare()
    elif sys.argv[1] == "--collect":
        collect()
    else:
        print(f"Unknown command: {sys.argv[1]}")
        sys.exit(1)
