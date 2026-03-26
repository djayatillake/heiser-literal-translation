#!/usr/bin/env python3
"""Generate Heiser Literal Translation (HLT) for Tier 1 passages.

Reads existing tagged Hebrew text from the verses table, applies translation
rules from translation_rules.json, incorporates textual variants and Heiser
scholarship, and produces HLT translations with annotations and study notes.
"""

from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from study_bible_mcp.database import StudyBibleDB

# --- Tier 1 passage definitions ---
TIER_1_PASSAGES = [
    ("Deu", 32, None),      # Deuteronomy 32 — foundational chapter
    ("Psa", 82, None),      # Psalm 82 — divine council judgment
    ("Gen", 1, 11),         # Genesis 1-11 — creation through Babel
    ("Job", 1, 2),          # Job 1-2 — divine council scenes
    ("Dan", 7, None),       # Daniel 7 — son of man
    ("Zec", 3, None),       # Zechariah 3 — two-Yahweh vision
]

# --- Strong's-based translation rules ---
# Map Strong's number patterns to replacement glosses and annotations.
# Each entry: (strongs_match, context_check, replacement_gloss, annotation)

STRONGS_RULES: list[dict] = []
THEME_RULES: list[dict] = []


def load_translation_rules(rules_path: Path) -> None:
    """Load translation rules from JSON and populate STRONGS_RULES / THEME_RULES."""
    global STRONGS_RULES, THEME_RULES
    data = json.loads(rules_path.read_text())

    for rule in data.get("rules", []):
        applies = rule.get("applies_to", "")
        if applies.startswith("strongs:"):
            strongs_keys = applies.replace("strongs:", "").split("+")
            STRONGS_RULES.append({
                "rule_key": rule["rule_key"],
                "strongs": strongs_keys,
                "description": rule["description"],
                "examples": rule.get("examples", []),
            })
        elif applies.startswith("theme:"):
            THEME_RULES.append({
                "rule_key": rule["rule_key"],
                "themes": applies.replace("theme:", "").split(","),
                "description": rule["description"],
                "examples": rule.get("examples", []),
            })


# ---- Core translation logic ----

def build_base_gloss(word_data: list[dict]) -> str:
    """Build a raw English gloss from word_data by joining glosses."""
    parts = []
    for w in word_data:
        gloss = w.get("gloss", "")
        if gloss:
            parts.append(gloss)
    raw = " ".join(parts)
    # Clean up spacing around punctuation and brackets
    raw = re.sub(r'\s+', ' ', raw).strip()
    return raw


def apply_strongs_rules(
    word_data: list[dict],
    base_text: str,
    variant: dict | None,
) -> tuple[str, str, list[dict], list[str]]:
    """Apply Strong's-based translation rules to the base gloss.

    Returns (hlt_text, hlt_text_annotated, annotations, notes).
    """
    hlt = base_text
    hlt_annotated = base_text
    annotations: list[dict] = []
    notes: list[str] = []

    strongs_in_verse = {w.get("strongs", "") for w in word_data}
    glosses_combined = " ".join(w.get("gloss", "") for w in word_data).lower()

    for rule in STRONGS_RULES:
        rule_key = rule["rule_key"]

        if rule_key == "divine_name_yahweh":
            # Replace references to LORD / GOD with Yahweh
            if any(s.startswith("H3068") for s in strongs_in_verse):
                hlt = re.sub(r'\bthe LORD\b', 'Yahweh', hlt)
                hlt = re.sub(r'\bLORD\b', 'Yahweh', hlt)
                hlt = re.sub(r'\bGOD\b', 'God', hlt)
                hlt_annotated = re.sub(r'\bthe LORD\b', 'Yahweh', hlt_annotated)
                hlt_annotated = re.sub(r'\bLORD\b', 'Yahweh', hlt_annotated)

        elif rule_key == "bene_elohim_rendering":
            # Check strongs OR gloss-based detection for "sons of God"
            has_bene = any(s.startswith("H1121") for s in strongs_in_verse)
            has_elohim = any(s.startswith("H0430") or s.startswith("H0410") for s in strongs_in_verse)
            gloss_match = "sons of" in glosses_combined and "god" in glosses_combined
            if (has_bene and has_elohim) or (has_bene and gloss_match) or gloss_match:
                if re.search(r'sons of\s+(?:the\s+)?God', hlt, re.IGNORECASE):
                    hlt_annotated = re.sub(
                        r'(sons of\s+(?:the\s+)?God)',
                        r'\1 (divine beings)',
                        hlt_annotated, count=1, flags=re.IGNORECASE
                    )
                    annotations.append({
                        "type": "divine_beings",
                        "text": "(divine beings)",
                        "explanation": "bene elohim — members of the heavenly host, not human 'sons of Seth'",
                    })

        elif rule_key == "elohim_plural":
            # Handle plural elohim referring to gods (not Yahweh)
            has_elohim = any(s.startswith("H0430") for s in strongs_in_verse)
            if has_elohim or "gods" in glosses_combined:
                if re.search(r'\bgods\b', hlt, re.IGNORECASE):
                    hlt_annotated = re.sub(
                        r'\b(gods)\b',
                        r'\1 (elohim)',
                        hlt_annotated, count=1, flags=re.IGNORECASE
                    )

        elif rule_key == "nephilim_explicit":
            if any(s.startswith("H5303") for s in strongs_in_verse):
                hlt_annotated = re.sub(
                    r'\b(Nephilim)\b',
                    r'\1 (giants, offspring of the divine-human union)',
                    hlt_annotated, count=1, flags=re.IGNORECASE
                )
                annotations.append({
                    "type": "nephilim",
                    "text": "(giants, offspring of the divine-human union)",
                    "explanation": "Nephilim — hybrid offspring of the sons of God and human women (Gen 6:1-4)",
                })

        elif rule_key == "nachash_rendering":
            if any(s.startswith("H5175") for s in strongs_in_verse):
                hlt = re.sub(r'\bsnake\b', 'nachash', hlt, flags=re.IGNORECASE)
                hlt = re.sub(r'\bserpent\b', 'nachash', hlt, flags=re.IGNORECASE)
                hlt_annotated = re.sub(
                    r'\b(?:snake|serpent)\b',
                    'nachash (the Shining One, a divine being)',
                    hlt_annotated, count=1, flags=re.IGNORECASE
                )
                annotations.append({
                    "type": "nachash",
                    "text": "(the Shining One, a divine being)",
                    "explanation": "nachash — the Hebrew root means 'shining one'; a divine being, not merely a reptile (cf. Ezek 28:14, Isa 14:12)",
                })

        elif rule_key == "divine_council_explicit":
            if any(s.startswith("H5475") for s in strongs_in_verse):
                hlt = re.sub(r'\bcounsel\b', 'divine council', hlt, flags=re.IGNORECASE)
                hlt = re.sub(r'\bcouncil\b', 'divine council', hlt, flags=re.IGNORECASE)
                hlt_annotated = re.sub(
                    r'\bcounsel\b',
                    'divine council',
                    hlt_annotated, flags=re.IGNORECASE
                )

        elif rule_key == "shedim_rendering":
            if any(s.startswith("H7700") for s in strongs_in_verse):
                hlt_annotated = re.sub(
                    r'\b(demons)\b',
                    r'\1 (shedim — spirits of the dead Nephilim)',
                    hlt_annotated, count=1, flags=re.IGNORECASE
                )
                annotations.append({
                    "type": "shedim",
                    "text": "(shedim — spirits of the dead Nephilim)",
                    "explanation": "In Second Temple Judaism, shedim are the disembodied spirits of the dead Nephilim, distinct from the rebellious divine council members",
                })

    return hlt, hlt_annotated, annotations, notes


def apply_variant(
    hlt: str, hlt_annotated: str, variant: dict
) -> tuple[str, str, str]:
    """Apply a preferred textual variant reading.

    Returns (hlt, hlt_annotated, variant_note).
    """
    preferred = variant.get("preferred_for_hlt")
    if not preferred:
        return hlt, hlt_annotated, ""

    # Use the preferred reading as the full HLT text for this verse
    # The preferred_for_hlt already has the annotations baked in
    note = f"**Textual variant ({variant['variant_source']})**: "
    note += f"HLT follows {variant['variant_source']}: \"{variant['variant_reading']}\". "
    note += f"MT reads: \"{variant['mt_reading']}\". "
    if variant.get("heiser_analysis"):
        note += f"{variant['heiser_analysis'][:300]}"

    return hlt, hlt_annotated, note


def clean_gloss_text(text: str) -> str:
    """Clean up raw gloss text into readable English."""
    # Remove tag-like markers
    text = re.sub(r'<[^>]+>', '', text)
    # Remove <obj.> markers
    text = re.sub(r'<obj\.?>', '', text)
    # Clean double slashes and leading/trailing slashes in words
    text = re.sub(r'\s*/\s*', ' ', text)
    # Remove bracket markers like [the]
    text = re.sub(r'\[([^\]]+)\]', r'\1', text)
    # Clean multiple spaces
    text = re.sub(r'\s{2,}', ' ', text)
    # Capitalize first letter
    text = text.strip()
    if text:
        text = text[0].upper() + text[1:]
    return text


async def translate_verse(
    db: StudyBibleDB,
    reference: str,
    book: str,
    chapter: int,
    verse_num: int,
    verse_row: dict,
    variants: list[dict],
    heiser_entries: list[dict],
) -> dict:
    """Translate a single verse into HLT.

    Returns a dict with hlt_text, hlt_text_annotated, annotations, study_notes.
    """
    word_data = json.loads(verse_row["word_data"]) if verse_row.get("word_data") else []

    # Step 1: Build base gloss from word_data
    base_text = build_base_gloss(word_data)
    base_text = clean_gloss_text(base_text)

    # Step 2: Check if there's a preferred variant reading
    variant_used = None
    variant_notes = []
    for v in variants:
        preferred = v.get("preferred_for_hlt")
        if preferred:
            variant_used = v
            # Use the preferred reading directly as annotated text
            break

    # Step 3: Apply Strong's-based rules
    hlt_text, hlt_annotated, annotations, rule_notes = apply_strongs_rules(
        word_data, base_text, variant_used
    )

    # Step 4: If we have a preferred variant, use it
    if variant_used and variant_used.get("preferred_for_hlt"):
        # The preferred_for_hlt contains the clean annotated version
        preferred = variant_used["preferred_for_hlt"]
        # Extract clean text (strip parenthetical annotations)
        hlt_text_from_variant = re.sub(r'\s*\([^)]+\)', '', preferred).strip()
        hlt_annotated_from_variant = preferred.strip()

        # Use variant text, but keep it if it's substantively different from gloss
        hlt_text = hlt_text_from_variant
        hlt_annotated = hlt_annotated_from_variant

        _, _, variant_note = apply_variant(hlt_text, hlt_annotated, variant_used)
        if variant_note:
            variant_notes.append(variant_note)

    # Step 5: Build study notes
    study_notes = []

    # Variant notes
    for v in variants:
        _, _, v_note = apply_variant("", "", v)
        if v_note:
            study_notes.append({
                "note_type": "textual_variant",
                "title": f"Textual Variant: {v['variant_source']}",
                "content": v_note,
                "priority": 1,
            })

    # Heiser scholarship notes
    for entry in heiser_entries:
        study_notes.append({
            "note_type": "heiser_argument",
            "title": entry.get("title") or entry.get("chapter_or_episode", "Heiser Note"),
            "content": (entry.get("content_summary", "") + "\n\n" + (entry.get("content_detail") or "")).strip(),
            "heiser_content_id": entry.get("id"),
            "priority": 3,
        })

    # Determine base text source
    base_source = "MT"
    if variant_used:
        src = variant_used.get("variant_source", "")
        if "DSS" in src or "4Q" in src:
            base_source = f"DSS ({src})"
        elif "LXX" in src:
            base_source = "LXX"
        elif "translation_choice" in src:
            base_source = "MT (translation choice)"
        else:
            base_source = src

    # Build translation notes string
    all_notes = rule_notes + variant_notes
    translation_notes = " | ".join(all_notes) if all_notes else None

    return {
        "reference": reference,
        "book": book,
        "chapter": chapter,
        "verse": verse_num,
        "hlt_text": hlt_text,
        "hlt_text_annotated": hlt_annotated,
        "base_text_source": base_source,
        "variant_used": variant_used["id"] if variant_used else None,
        "translation_notes": translation_notes,
        "confidence": "high" if variant_used or heiser_entries else "standard",
        "status": "draft",
        "annotations": annotations,
        "study_notes": study_notes,
    }


async def _translate_book(db: StudyBibleDB, book: str, stats: dict) -> None:
    """Translate all verses for a single book."""
    verses = await db._fetchall(
        "SELECT * FROM verses WHERE book = ? ORDER BY chapter, verse",
        (book,),
    )
    if not verses:
        print(f"  {book}: no verses found, skipping")
        return

    print(f"  {book}: {len(verses)} verses")

    for verse_row in verses:
        ref = verse_row["reference"]
        ch = verse_row["chapter"]
        vs = verse_row["verse"]

        # Get textual variants for this verse
        variants = await db.get_textual_variants(ref)

        # Get Heiser scholarship for this verse
        heiser_entries = []
        try:
            rows = await db._fetchall(
                """SELECT DISTINCT hc.*
                   FROM heiser_content hc
                   JOIN heiser_verse_index vi ON hc.id = vi.content_id
                   WHERE vi.reference = ?""",
                (ref,),
            )
            heiser_entries = rows
        except Exception:
            pass

        # Translate
        result = await translate_verse(
            db, ref, book, ch, vs, verse_row, variants, heiser_entries
        )

        # Write to database
        await db.upsert_hlt_verse(result)
        stats["verses"] += 1

        if result.get("variant_used"):
            stats["variants_applied"] += 1

        # Write annotations
        for i, ann in enumerate(result.get("annotations", [])):
            await db.upsert_hlt_annotation({
                "reference": ref,
                "annotation_type": ann["type"],
                "annotation_text": ann["text"],
                "word_position": i,
                "explanation": ann["explanation"],
            })
            stats["annotations"] += 1

        # Write study notes
        for note in result.get("study_notes", []):
            await db.upsert_hlt_study_note({
                "reference": ref,
                "book": book,
                "chapter": ch,
                "verse": vs,
                "note_type": note["note_type"],
                "title": note["title"],
                "content": note["content"],
                "heiser_content_ids": str(note.get("heiser_content_id", "")),
                "priority": note.get("priority", 5),
            })
            stats["study_notes"] += 1

    print(f"  {book}: done ({len(verses)} verses)")


async def generate_books(db: StudyBibleDB, books: list[str]) -> dict:
    """Generate HLT translations for the given list of book abbreviations."""
    stats = {"verses": 0, "annotations": 0, "study_notes": 0, "variants_applied": 0}

    print(f"\nTranslating {len(books)} books: {', '.join(books)}")

    for book in books:
        await _translate_book(db, book, stats)

    return stats


async def generate_tier1(db: StudyBibleDB) -> dict:
    """Generate HLT translations for all Tier 1 passages."""
    stats = {"verses": 0, "annotations": 0, "study_notes": 0, "variants_applied": 0}

    for book, chapter_start, chapter_end in TIER_1_PASSAGES:
        if chapter_end is None:
            chapter_end = chapter_start
            label = f"{book} {chapter_start}"
        else:
            label = f"{book} {chapter_start}-{chapter_end}"

        print(f"\n--- Translating {label} ---")

        verses = await db._fetchall(
            "SELECT * FROM verses WHERE book = ? AND chapter >= ? AND chapter <= ? ORDER BY chapter, verse",
            (book, chapter_start, chapter_end),
        )
        print(f"  Found {len(verses)} verses")

        for verse_row in verses:
            ref = verse_row["reference"]
            ch = verse_row["chapter"]
            vs = verse_row["verse"]

            variants = await db.get_textual_variants(ref)

            heiser_entries = []
            try:
                rows = await db._fetchall(
                    """SELECT DISTINCT hc.*
                       FROM heiser_content hc
                       JOIN heiser_verse_index vi ON hc.id = vi.content_id
                       WHERE vi.reference = ?""",
                    (ref,),
                )
                heiser_entries = rows
            except Exception:
                pass

            result = await translate_verse(
                db, ref, book, ch, vs, verse_row, variants, heiser_entries
            )

            await db.upsert_hlt_verse(result)
            stats["verses"] += 1

            if result.get("variant_used"):
                stats["variants_applied"] += 1

            for i, ann in enumerate(result.get("annotations", [])):
                await db.upsert_hlt_annotation({
                    "reference": ref,
                    "annotation_type": ann["type"],
                    "annotation_text": ann["text"],
                    "word_position": i,
                    "explanation": ann["explanation"],
                })
                stats["annotations"] += 1

            for note in result.get("study_notes", []):
                await db.upsert_hlt_study_note({
                    "reference": ref,
                    "book": book,
                    "chapter": ch,
                    "verse": vs,
                    "note_type": note["note_type"],
                    "title": note["title"],
                    "content": note["content"],
                    "heiser_content_ids": str(note.get("heiser_content_id", "")),
                    "priority": note.get("priority", 5),
                })
                stats["study_notes"] += 1

        print(f"  Done: {len(verses)} verses translated")

    return stats


async def spot_check(db: StudyBibleDB) -> None:
    """Print key verses for manual review."""
    key_refs = ["Deu.32.8", "Psa.82.1", "Gen.6.2", "Gen.19.24", "Dan.7.13",
                "Gen.3.1", "Zec.3.2", "Gen.1.26", "Job.1.6"]

    print("\n" + "=" * 70)
    print("SPOT CHECK — Key Verses")
    print("=" * 70)

    for ref in key_refs:
        hlt = await db.get_hlt_verse(ref)
        if not hlt:
            print(f"\n{ref}: NOT TRANSLATED")
            continue

        print(f"\n--- {ref} ---")
        print(f"  HLT:       {hlt['hlt_text']}")
        print(f"  Annotated: {hlt['hlt_text_annotated']}")
        print(f"  Source:     {hlt['base_text_source']}")
        if hlt.get("translation_notes"):
            print(f"  Notes:     {hlt['translation_notes'][:120]}")

        # Show study notes count
        notes = await db.get_hlt_study_notes(ref)
        if notes:
            print(f"  Study notes: {len(notes)}")
            for n in notes[:2]:
                print(f"    - [{n['note_type']}] {n['title']}")


async def main():
    import argparse
    parser = argparse.ArgumentParser(description="Generate HLT translations")
    parser.add_argument("--books", nargs="+", help="Book abbreviations to translate (e.g., Gen Exo Lev)")
    parser.add_argument("--spot-check", action="store_true", help="Run spot check after translation")
    args = parser.parse_args()

    rules_path = Path(__file__).resolve().parent.parent / "data" / "heiser" / "translation_rules.json"
    if not rules_path.exists():
        print(f"ERROR: Translation rules not found at {rules_path}")
        sys.exit(1)

    load_translation_rules(rules_path)
    print(f"Loaded {len(STRONGS_RULES)} Strong's rules, {len(THEME_RULES)} theme rules")

    db_path = Path(__file__).resolve().parent.parent / "db" / "hlt.db"
    if not db_path.exists():
        print(f"ERROR: Database not found at {db_path}")
        sys.exit(1)

    db = StudyBibleDB(db_path)
    await db.connect()

    # Enable WAL mode for better concurrent write performance
    await db.conn.execute("PRAGMA journal_mode=WAL")
    await db.conn.execute("PRAGMA busy_timeout=30000")

    try:
        has_data = await db.has_heiser_data()
        print(f"Heiser data available: {has_data}")

        if args.books:
            stats = await generate_books(db, args.books)
        else:
            stats = await generate_tier1(db)

        print("\n" + "=" * 70)
        print("TRANSLATION COMPLETE")
        print("=" * 70)
        print(f"  Verses translated:  {stats['verses']}")
        print(f"  Annotations added:  {stats['annotations']}")
        print(f"  Study notes added:  {stats['study_notes']}")
        print(f"  Variants applied:   {stats['variants_applied']}")

        if args.spot_check:
            await spot_check(db)

    finally:
        await db.close()


if __name__ == "__main__":
    asyncio.run(main())
