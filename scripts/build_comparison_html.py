#!/usr/bin/env python3
"""Build a self-contained HTML file for interactive HLT vs BSB comparison.

Reads from the database:
- hlt_verses + bsb_verses (all verse text)
- verse_comparison_scores (LLM-scored differences)
- hlt_study_notes, hlt_annotations, textual_variants (detail data)

Outputs: docs/hlt-bsb-comparison.html
"""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "db" / "hlt.db"
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "docs" / "hlt-bsb-comparison.html"

# Canonical book order
BOOK_ORDER = [
    ("Gen", "Genesis", 50, "OT"), ("Exo", "Exodus", 40, "OT"), ("Lev", "Leviticus", 27, "OT"),
    ("Num", "Numbers", 36, "OT"), ("Deu", "Deuteronomy", 34, "OT"), ("Jos", "Joshua", 24, "OT"),
    ("Jdg", "Judges", 21, "OT"), ("Rut", "Ruth", 4, "OT"), ("1Sa", "1 Samuel", 31, "OT"),
    ("2Sa", "2 Samuel", 24, "OT"), ("1Ki", "1 Kings", 22, "OT"), ("2Ki", "2 Kings", 25, "OT"),
    ("1Ch", "1 Chronicles", 29, "OT"), ("2Ch", "2 Chronicles", 36, "OT"), ("Ezr", "Ezra", 10, "OT"),
    ("Neh", "Nehemiah", 13, "OT"), ("Est", "Esther", 10, "OT"), ("Job", "Job", 42, "OT"),
    ("Psa", "Psalms", 150, "OT"), ("Pro", "Proverbs", 31, "OT"), ("Ecc", "Ecclesiastes", 12, "OT"),
    ("Sng", "Song of Solomon", 8, "OT"), ("Isa", "Isaiah", 66, "OT"), ("Jer", "Jeremiah", 52, "OT"),
    ("Lam", "Lamentations", 5, "OT"), ("Ezk", "Ezekiel", 48, "OT"), ("Dan", "Daniel", 12, "OT"),
    ("Hos", "Hosea", 14, "OT"), ("Jol", "Joel", 3, "OT"), ("Amo", "Amos", 9, "OT"),
    ("Oba", "Obadiah", 1, "OT"), ("Jon", "Jonah", 4, "OT"), ("Mic", "Micah", 7, "OT"),
    ("Nam", "Nahum", 3, "OT"), ("Hab", "Habakkuk", 3, "OT"), ("Zep", "Zephaniah", 3, "OT"),
    ("Hag", "Haggai", 2, "OT"), ("Zec", "Zechariah", 14, "OT"), ("Mal", "Malachi", 4, "OT"),
    ("Mat", "Matthew", 28, "NT"), ("Mrk", "Mark", 16, "NT"), ("Luk", "Luke", 24, "NT"),
    ("Jhn", "John", 21, "NT"), ("Act", "Acts", 28, "NT"), ("Rom", "Romans", 16, "NT"),
    ("1Co", "1 Corinthians", 16, "NT"), ("2Co", "2 Corinthians", 13, "NT"), ("Gal", "Galatians", 6, "NT"),
    ("Eph", "Ephesians", 6, "NT"), ("Php", "Philippians", 4, "NT"), ("Col", "Colossians", 4, "NT"),
    ("1Th", "1 Thessalonians", 5, "NT"), ("2Th", "2 Thessalonians", 3, "NT"), ("1Ti", "1 Timothy", 6, "NT"),
    ("2Ti", "2 Timothy", 4, "NT"), ("Tit", "Titus", 3, "NT"), ("Phm", "Philemon", 1, "NT"),
    ("Heb", "Hebrews", 13, "NT"), ("Jas", "James", 5, "NT"), ("1Pe", "1 Peter", 5, "NT"),
    ("2Pe", "2 Peter", 3, "NT"), ("1Jn", "1 John", 5, "NT"), ("2Jn", "2 John", 1, "NT"),
    ("3Jn", "3 John", 1, "NT"), ("Jud", "Jude", 1, "NT"), ("Rev", "Revelation", 22, "NT"),
]

BOOK_ABBR_TO_IDX = {b[0]: i for i, b in enumerate(BOOK_ORDER)}


def build():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    # Check scores exist
    try:
        score_count = conn.execute("SELECT COUNT(*) FROM verse_comparison_scores").fetchone()[0]
    except Exception:
        print("ERROR: verse_comparison_scores table not found. Run scoring first.")
        sys.exit(1)

    if score_count == 0:
        print("ERROR: No scores in verse_comparison_scores. Run scoring first.")
        sys.exit(1)

    print(f"Found {score_count} scored verses")

    # 1. Fetch all verse pairs with scores
    rows = conn.execute("""
        SELECT h.reference, h.book, h.chapter, h.verse,
               b.text AS bsb_text,
               h.hlt_text, h.hlt_text_annotated,
               COALESCE(s.score, 'none') AS score,
               COALESCE(s.reasoning, '') AS reasoning,
               COALESCE(s.categories, '[]') AS categories
        FROM hlt_verses h
        INNER JOIN bsb_verses b ON h.reference = b.reference
        LEFT JOIN verse_comparison_scores s ON h.reference = s.reference
        ORDER BY h.id
    """).fetchall()

    print(f"Total verse pairs: {len(rows)}")

    # 2. Fetch study notes
    study_notes = {}
    for row in conn.execute("SELECT reference, note_type, title, content FROM hlt_study_notes"):
        ref = row["reference"]
        if ref not in study_notes:
            study_notes[ref] = []
        study_notes[ref].append({
            "type": row["note_type"],
            "title": row["title"],
            "content": row["content"],
        })

    print(f"Study notes: {len(study_notes)} verses")

    # 3. Fetch annotations
    annotations = {}
    for row in conn.execute("SELECT reference, annotation_type, annotation_text, explanation FROM hlt_annotations"):
        ref = row["reference"]
        if ref not in annotations:
            annotations[ref] = []
        annotations[ref].append({
            "type": row["annotation_type"],
            "text": row["annotation_text"],
            "explanation": row["explanation"],
        })

    print(f"Annotations: {len(annotations)} verses")

    # 4. Fetch textual variants
    variants = {}
    for row in conn.execute("""
        SELECT reference, mt_reading, variant_source, variant_reading,
               variant_significance, heiser_analysis, preferred_for_hlt, hlt_rationale
        FROM textual_variants
    """):
        ref = row["reference"]
        if ref not in variants:
            variants[ref] = []
        variants[ref].append({
            "mt": row["mt_reading"],
            "source": row["variant_source"],
            "reading": row["variant_reading"],
            "significance": row["variant_significance"] or "",
            "analysis": row["heiser_analysis"] or "",
            "preferred": row["preferred_for_hlt"] or "",
            "rationale": row["hlt_rationale"] or "",
        })

    print(f"Textual variants: {len(variants)} verses")

    # 5. Build data structure grouped by chapter
    chapters = {}
    stats = {"total": 0, "high": 0, "medium": 0, "low": 0, "none": 0, "withNotes": 0, "withVariants": 0}
    # Track which books/chapters actually have data
    book_chapters = {}

    for row in rows:
        ref = row["reference"]
        book = row["book"]
        ch = row["chapter"]
        score = row["score"]
        chapter_key = f"{book}.{ch}"

        if chapter_key not in chapters:
            chapters[chapter_key] = []
        if book not in book_chapters:
            book_chapters[book] = set()
        book_chapters[book].add(ch)

        # Parse categories
        try:
            cats = json.loads(row["categories"]) if row["categories"] else []
        except (json.JSONDecodeError, TypeError):
            cats = []

        has_notes = ref in study_notes
        has_variants = ref in variants
        has_annotations = ref in annotations

        verse_data = {
            "v": row["verse"],
            "r": ref,
            "b": row["bsb_text"],
            "h": row["hlt_text"],
            "a": row["hlt_text_annotated"],
            "s": score,
            "re": row["reasoning"],
            "c": cats,
        }

        # Add flags for detail data
        if has_notes:
            verse_data["sn"] = 1
        if has_variants:
            verse_data["tv"] = 1
        if has_annotations:
            verse_data["an"] = 1

        chapters[chapter_key].append(verse_data)

        stats["total"] += 1
        stats[score] += 1
        if has_notes:
            stats["withNotes"] += 1
        if has_variants:
            stats["withVariants"] += 1

    # 6. Build details dict (only for verses with extra data)
    details = {}
    all_detail_refs = set(study_notes.keys()) | set(annotations.keys()) | set(variants.keys())
    for ref in all_detail_refs:
        d = {}
        if ref in study_notes:
            d["studyNotes"] = study_notes[ref]
        if ref in annotations:
            d["annotations"] = annotations[ref]
        if ref in variants:
            d["variants"] = variants[ref]
        details[ref] = d

    # 7. Build books list (only books that have data)
    books = []
    for abbr, name, max_ch, testament in BOOK_ORDER:
        if abbr in book_chapters:
            ch_list = sorted(book_chapters[abbr])
            books.append({
                "abbr": abbr,
                "name": name,
                "chapters": ch_list,
                "testament": testament,
            })

    conn.close()

    print(f"\nScore distribution:")
    print(f"  High:   {stats['high']}")
    print(f"  Medium: {stats['medium']}")
    print(f"  Low:    {stats['low']}")
    print(f"  None:   {stats['none']}")
    print(f"  Total:  {stats['total']}")

    # 8. Build HTML
    data_json = json.dumps({
        "books": books,
        "stats": stats,
        "chapters": chapters,
        "details": details,
    }, separators=(',', ':'))

    print(f"\nJSON data size: {len(data_json) / 1024 / 1024:.1f} MB")

    html = build_html(data_json)

    OUTPUT_PATH.parent.mkdir(exist_ok=True)
    OUTPUT_PATH.write_text(html)
    print(f"Written to {OUTPUT_PATH} ({len(html) / 1024 / 1024:.1f} MB)")


def build_html(data_json: str) -> str:
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>HLT vs BSB Comparison</title>
<style>
*, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f5f5f5; color: #1a1a1a; line-height: 1.6; }}
.container {{ max-width: 900px; margin: 0 auto; padding: 0 16px; }}
header {{ background: #1a1a2e; color: white; padding: 20px 0; position: sticky; top: 0; z-index: 100; box-shadow: 0 2px 8px rgba(0,0,0,.3); }}
header h1 {{ font-size: 1.3rem; font-weight: 600; }}
header .subtitle {{ font-size: 0.85rem; opacity: 0.7; margin-top: 2px; }}
.stats-bar {{ display: flex; gap: 12px; flex-wrap: wrap; margin-top: 10px; font-size: 0.8rem; }}
.stat {{ display: flex; align-items: center; gap: 4px; }}
.stat .dot {{ width: 10px; height: 10px; border-radius: 50%; display: inline-block; }}
.dot-high {{ background: #e53e3e; }}
.dot-medium {{ background: #d69e2e; }}
.dot-low {{ background: #3182ce; }}
.dot-none {{ background: #a0aec0; }}
.nav-bar {{ background: #16213e; padding: 10px 0; position: sticky; top: 76px; z-index: 99; }}
.nav-row {{ display: flex; gap: 8px; align-items: center; margin-bottom: 8px; }}
select {{ padding: 6px 10px; border-radius: 6px; border: 1px solid #4a5568; background: #2d3748; color: white; font-size: 0.85rem; cursor: pointer; }}
select:focus {{ outline: 2px solid #63b3ed; }}
.filters {{ display: flex; gap: 4px; flex-wrap: wrap; }}
.filter-btn {{ padding: 4px 10px; border-radius: 12px; border: 1px solid #4a5568; background: transparent; color: #cbd5e0; font-size: 0.75rem; cursor: pointer; transition: all .15s; }}
.filter-btn:hover {{ background: #2d3748; }}
.filter-btn.active {{ background: #3182ce; border-color: #3182ce; color: white; }}
.scope-label {{ font-size: 0.7rem; color: #a0aec0; margin-left: 4px; }}
.search-box {{ margin-top: 8px; display: flex; gap: 8px; }}
.search-box input {{ flex: 1; padding: 6px 10px; border-radius: 6px; border: 1px solid #4a5568; background: #2d3748; color: white; font-size: 0.85rem; }}
.search-box input::placeholder {{ color: #718096; }}
.search-box input:focus {{ outline: 2px solid #63b3ed; }}
.search-info {{ color: #a0aec0; font-size: 0.75rem; padding: 2px 8px; white-space: nowrap; align-self: center; }}
main {{ padding: 16px 0 60px; }}
.chapter-heading {{ font-size: 1.1rem; font-weight: 600; margin: 16px 0 8px; color: #2d3748; }}
.verse-card {{ background: white; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,.08); margin-bottom: 12px; overflow: hidden; transition: box-shadow .15s; padding: 12px 14px; }}
.verse-card:hover {{ box-shadow: 0 2px 8px rgba(0,0,0,.12); }}
.verse-top {{ display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }}
.verse-ref {{ font-weight: 700; font-size: 0.9rem; color: #2d3748; min-width: 80px; }}
.score-badge {{ padding: 2px 8px; border-radius: 10px; font-size: 0.7rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; }}
.score-high {{ background: #fed7d7; color: #c53030; }}
.score-medium {{ background: #fefcbf; color: #b7791f; }}
.score-low {{ background: #bee3f8; color: #2b6cb0; }}
.score-none {{ background: #e2e8f0; color: #718096; }}
.cat-pills {{ display: flex; gap: 4px; flex-wrap: wrap; flex: 1; }}
.cat-pill {{ padding: 1px 6px; border-radius: 8px; font-size: 0.65rem; background: #e9d8fd; color: #6b46c1; white-space: nowrap; }}
.text-pair {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
@media (max-width: 600px) {{ .text-pair {{ grid-template-columns: 1fr; }} }}
.text-col label {{ font-size: 0.7rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px; color: #718096; display: block; margin-bottom: 4px; }}
.text-col p {{ font-size: 0.88rem; line-height: 1.7; }}
.text-col .ann {{ color: #6b46c1; font-weight: 500; }}
.reasoning {{ margin-top: 8px; padding: 6px 10px; background: #f7fafc; border-radius: 6px; font-size: 0.8rem; color: #4a5568; border-left: 3px solid #cbd5e0; }}
.details-toggle {{ margin-top: 8px; display: inline-flex; align-items: center; gap: 4px; font-size: 0.78rem; color: #3182ce; cursor: pointer; user-select: none; padding: 4px 8px; border-radius: 4px; background: #ebf8ff; border: none; }}
.details-toggle:hover {{ background: #bee3f8; }}
.details-toggle .arrow {{ transition: transform .15s; display: inline-block; }}
.details-toggle.open .arrow {{ transform: rotate(90deg); }}
.details-body {{ display: none; margin-top: 8px; }}
.details-body.open {{ display: block; }}
.detail-section {{ margin-top: 8px; padding: 10px 12px; background: #fffaf0; border-radius: 6px; border-left: 3px solid #d69e2e; }}
.detail-section h4 {{ font-size: 0.78rem; font-weight: 600; color: #975a16; margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.5px; }}
.detail-section .note {{ margin-bottom: 8px; font-size: 0.82rem; line-height: 1.6; }}
.detail-section .note-title {{ font-weight: 600; color: #744210; }}
.variant-section {{ background: #ebf8ff; border-left-color: #3182ce; }}
.variant-section h4 {{ color: #2b6cb0; }}
.annotation-section {{ background: #faf5ff; border-left-color: #805ad5; }}
.annotation-section h4 {{ color: #6b46c1; }}
.no-results {{ text-align: center; padding: 40px; color: #718096; font-size: 0.95rem; }}
.loading {{ text-align: center; padding: 40px; color: #718096; }}
footer {{ text-align: center; padding: 20px; color: #a0aec0; font-size: 0.75rem; }}
.pagination {{ display: flex; justify-content: center; gap: 8px; margin-top: 16px; }}
.pagination button {{ padding: 6px 14px; border-radius: 6px; border: 1px solid #cbd5e0; background: white; cursor: pointer; font-size: 0.85rem; }}
.pagination button:hover {{ background: #edf2f7; }}
.pagination button:disabled {{ opacity: 0.4; cursor: default; }}
.pagination .page-info {{ align-self: center; font-size: 0.8rem; color: #718096; }}
</style>
</head>
<body>
<header>
<div class="container">
<h1>HLT vs BSB Comparison</h1>
<div class="subtitle">Heiser Literal Translation compared with the Berean Standard Bible</div>
<div class="stats-bar" id="statsBar"></div>
</div>
</header>
<div class="nav-bar">
<div class="container">
<div class="nav-row">
<select id="bookSelect" aria-label="Book"></select>
<select id="chapterSelect" aria-label="Chapter"></select>
</div>
<div class="filters">
<button class="filter-btn active" data-filter="all">All</button>
<button class="filter-btn" data-filter="high" data-scope="bible">High (all)</button>
<button class="filter-btn" data-filter="medium+" data-scope="bible">Medium+ (all)</button>
<button class="filter-btn" data-filter="low+">Low+</button>
<button class="filter-btn" data-filter="notes" data-scope="bible">With Notes (all)</button>
</div>
<div class="search-box">
<input type="text" id="searchInput" placeholder="Search verse text across entire Bible..." aria-label="Search">
<span class="search-info" id="searchInfo"></span>
</div>
</div>
</div>
<main>
<div class="container" id="content">
<div class="loading">Loading...</div>
</div>
</main>
<footer>
<div class="container">
Generated from the HLT project database. Study notes, annotations, and textual variants by Michael S. Heiser.
</div>
</footer>
<script>
const DATA = {data_json};
const PAGE_SIZE = 100;

// State
let currentBook = null;
let currentChapter = null;
let currentFilter = 'all';
let filterScope = 'chapter'; // 'chapter' or 'bible'
let searchQuery = '';
let crossBibleResults = null;
let crossBiblePage = 0;

// Elements
const bookSel = document.getElementById('bookSelect');
const chSel = document.getElementById('chapterSelect');
const content = document.getElementById('content');
const searchInput = document.getElementById('searchInput');
const searchInfo = document.getElementById('searchInfo');

// Init stats
(function initStats() {{
  const s = DATA.stats;
  const bar = document.getElementById('statsBar');
  bar.innerHTML = `
    <span class="stat"><span class="dot dot-high"></span>${{s.high}} high</span>
    <span class="stat"><span class="dot dot-medium"></span>${{s.medium}} medium</span>
    <span class="stat"><span class="dot dot-low"></span>${{s.low}} low</span>
    <span class="stat"><span class="dot dot-none"></span>${{s.none}} none</span>
    <span class="stat">${{s.total}} total</span>
    <span class="stat">${{s.withNotes}} with notes</span>
    <span class="stat">${{s.withVariants}} with variants</span>
  `;
}})();

// Populate book select
DATA.books.forEach(b => {{
  const opt = document.createElement('option');
  opt.value = b.abbr;
  opt.textContent = b.name;
  bookSel.appendChild(opt);
}});

function getBook(abbr) {{ return DATA.books.find(b => b.abbr === abbr); }}

function updateChapterSelect() {{
  const book = getBook(currentBook);
  if (!book) return;
  chSel.innerHTML = '';
  book.chapters.forEach(ch => {{
    const opt = document.createElement('option');
    opt.value = ch;
    opt.textContent = 'Chapter ' + ch;
    chSel.appendChild(opt);
  }});
}}

function scoreLevel(s) {{ return {{'high':3,'medium':2,'low':1,'none':0}}[s]||0; }}

function passesFilter(v) {{
  if (currentFilter === 'all') return true;
  if (currentFilter === 'high') return v.s === 'high';
  if (currentFilter === 'medium+') return scoreLevel(v.s) >= 2;
  if (currentFilter === 'low+') return scoreLevel(v.s) >= 1;
  if (currentFilter === 'notes') return v.sn || v.tv || v.an;
  return true;
}}

function highlightAnnotations(text) {{
  if (!text) return '';
  return text.replace(/\\(([^)]*(?:divine beings|elohim|Elyon|Shining One|shedim|nachash|pre-incarnate|visible Yahweh|divine council|Watchers)[^)]*)\\)/gi,
    '<span class="ann">($1)</span>');
}}

function escHtml(s) {{
  if (!s) return '';
  return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}}

function highlightSearch(text, query) {{
  if (!query) return escHtml(text);
  const escaped = query.replace(/[.*+?^${{}}()|[\\]\\\\]/g, '\\\\$&');
  const re = new RegExp('(' + escaped + ')', 'gi');
  return escHtml(text).replace(re, '<mark>$1</mark>');
}}

function toggleDetails(btn) {{
  btn.classList.toggle('open');
  const body = btn.nextElementSibling;
  body.classList.toggle('open');
}}

function renderVerseCard(v, showFullRef) {{
  const cats = (v.c || []).filter(c => c !== 'yahweh_rendering');
  const catHtml = cats.map(c => `<span class="cat-pill">${{c.replace(/_/g,' ')}}</span>`).join('');

  const refLabel = showFullRef ? v.r : v.r.split('.').pop();

  const bsbText = searchQuery ? highlightSearch(v.b, searchQuery) : escHtml(v.b);
  const hltText = searchQuery ? highlightSearch(v.a || v.h, searchQuery) : highlightAnnotations(escHtml(v.a || v.h));

  // Build expandable details section
  let detailHtml = '';
  const det = DATA.details[v.r];
  const hasDetails = det && (det.studyNotes || det.variants || det.annotations);

  if (hasDetails) {{
    let innerHtml = '';
    if (det.studyNotes) {{
      innerHtml += '<div class="detail-section">';
      innerHtml += '<h4>Study Notes</h4>';
      det.studyNotes.forEach(n => {{
        innerHtml += `<div class="note"><span class="note-title">${{escHtml(n.title)}}</span><br>${{escHtml(n.content)}}</div>`;
      }});
      innerHtml += '</div>';
    }}
    if (det.variants) {{
      innerHtml += '<div class="detail-section variant-section">';
      innerHtml += '<h4>Textual Variants</h4>';
      det.variants.forEach(tv => {{
        innerHtml += `<div class="note"><span class="note-title">${{escHtml(tv.source)}}</span>: MT &ldquo;${{escHtml(tv.mt)}}&rdquo; &rarr; &ldquo;${{escHtml(tv.reading)}}&rdquo;`;
        if (tv.rationale) innerHtml += `<br><em>${{escHtml(tv.rationale)}}</em>`;
        innerHtml += '</div>';
      }});
      innerHtml += '</div>';
    }}
    if (det.annotations) {{
      innerHtml += '<div class="detail-section annotation-section">';
      innerHtml += '<h4>Annotations</h4>';
      det.annotations.forEach(a => {{
        innerHtml += `<div class="note"><span class="note-title">${{escHtml(a.text)}}</span>: ${{escHtml(a.explanation)}}</div>`;
      }});
      innerHtml += '</div>';
    }}

    detailHtml = `<button class="details-toggle" onclick="toggleDetails(this)"><span class="arrow">&#9654;</span> Study Notes &amp; Details</button><div class="details-body">${{innerHtml}}</div>`;
  }}

  return `<div class="verse-card" data-ref="${{v.r}}" data-score="${{v.s}}">
    <div class="verse-top">
      <span class="verse-ref">${{refLabel}}</span>
      <span class="score-badge score-${{v.s}}">${{v.s}}</span>
      <span class="cat-pills">${{catHtml}}</span>
    </div>
    <div class="text-pair">
      <div class="text-col"><label>BSB</label><p>${{bsbText}}</p></div>
      <div class="text-col"><label>HLT (annotated)</label><p>${{hltText}}</p></div>
    </div>
    ${{v.re ? `<div class="reasoning">${{escHtml(v.re)}}</div>` : ''}}
    ${{detailHtml}}
  </div>`;
}}

function collectCrossBible() {{
  const results = [];
  for (const [chKey, verses] of Object.entries(DATA.chapters)) {{
    for (const v of verses) {{
      if (passesFilter(v)) results.push(v);
    }}
  }}
  return results;
}}

function renderCrossBible(page) {{
  if (!crossBibleResults) crossBibleResults = collectCrossBible();
  crossBiblePage = page || 0;
  const total = crossBibleResults.length;
  const slice = crossBibleResults.slice(crossBiblePage * PAGE_SIZE, (crossBiblePage + 1) * PAGE_SIZE);

  if (total === 0) {{
    content.innerHTML = '<div class="no-results">No verses match the current filter.</div>';
    return;
  }}

  const heading = `<div class="chapter-heading">Whole Bible &mdash; ${{currentFilter}} <span style="font-weight:400;color:#718096;font-size:0.85rem">(${{total}} verses)</span></div>`;
  const pageNav = renderPaginationHtml(total, crossBiblePage, 'crossBibleGo');
  content.innerHTML = heading + slice.map(v => renderVerseCard(v, true)).join('') + pageNav;
}}

function renderPaginationHtml(total, page, fnName) {{
  const totalPages = Math.ceil(total / PAGE_SIZE);
  if (totalPages <= 1) return '';
  const start = page * PAGE_SIZE + 1;
  const end = Math.min((page + 1) * PAGE_SIZE, total);
  return `<div class="pagination">
    <button onclick="${{fnName}}(${{page - 1}})" ${{page === 0 ? 'disabled' : ''}}>Prev</button>
    <span class="page-info">${{start}}&ndash;${{end}} of ${{total}}</span>
    <button onclick="${{fnName}}(${{page + 1}})" ${{page >= totalPages - 1 ? 'disabled' : ''}}>Next</button>
  </div>`;
}}

window.crossBibleGo = function(p) {{
  renderCrossBible(p);
  window.scrollTo(0, 0);
}};

window.searchGo = function(p) {{
  renderSearchResults(p);
  window.scrollTo(0, 0);
}};

function renderChapter() {{
  if (filterScope === 'bible' && currentFilter !== 'all') {{
    crossBibleResults = null;
    renderCrossBible(0);
    return;
  }}

  const key = `${{currentBook}}.${{currentChapter}}`;
  const verses = DATA.chapters[key];
  if (!verses) {{
    content.innerHTML = '<div class="no-results">No verses found for this chapter.</div>';
    return;
  }}

  const filtered = verses.filter(passesFilter);
  if (filtered.length === 0) {{
    content.innerHTML = '<div class="no-results">No verses match the current filter.</div>';
    return;
  }}

  const book = getBook(currentBook);
  const heading = `<div class="chapter-heading">${{book ? book.name : currentBook}} ${{currentChapter}} <span style="font-weight:400;color:#718096;font-size:0.85rem">(${{filtered.length}}${{filtered.length !== verses.length ? ' of ' + verses.length : ''}} verses)</span></div>`;

  content.innerHTML = heading + filtered.map(v => renderVerseCard(v, false)).join('');
}}

let searchResults = null;
let searchPage = 0;

function renderSearchResults(page) {{
  searchPage = page || 0;
  const total = searchResults.length;
  const slice = searchResults.slice(searchPage * PAGE_SIZE, (searchPage + 1) * PAGE_SIZE);

  const heading = `<div class="chapter-heading">Search Results <span style="font-weight:400;color:#718096;font-size:0.85rem">(${{total}} matches)</span></div>`;
  const pageNav = renderPaginationHtml(total, searchPage, 'searchGo');
  content.innerHTML = heading + slice.map(v => renderVerseCard(v, true)).join('') + pageNav;
}}

function doSearch() {{
  const q = searchInput.value.trim().toLowerCase();
  searchQuery = q;
  if (!q) {{
    searchInfo.textContent = '';
    searchResults = null;
    renderChapter();
    return;
  }}

  // Search across ALL chapters
  const results = [];
  for (const [chKey, verses] of Object.entries(DATA.chapters)) {{
    for (const v of verses) {{
      if (!passesFilter(v)) continue;
      const bsb = (v.b || '').toLowerCase();
      const hlt = (v.a || v.h || '').toLowerCase();
      if (bsb.includes(q) || hlt.includes(q)) {{
        results.push(v);
      }}
      if (results.length >= 500) break;
    }}
    if (results.length >= 500) break;
  }}

  searchInfo.textContent = results.length >= 500 ? '500+ results (showing first 500)' : results.length + ' results';
  searchResults = results;

  if (results.length === 0) {{
    content.innerHTML = '<div class="no-results">No verses match your search.</div>';
    return;
  }}

  renderSearchResults(0);
}}

// Events
bookSel.addEventListener('change', () => {{
  currentBook = bookSel.value;
  updateChapterSelect();
  currentChapter = parseInt(chSel.value);
  searchInput.value = '';
  searchQuery = '';
  searchInfo.textContent = '';
  searchResults = null;
  // Reset to chapter scope if navigating
  if (filterScope === 'bible') {{
    filterScope = 'chapter';
    currentFilter = 'all';
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    document.querySelector('.filter-btn[data-filter="all"]').classList.add('active');
  }}
  renderChapter();
  updateHash();
}});

chSel.addEventListener('change', () => {{
  currentChapter = parseInt(chSel.value);
  searchInput.value = '';
  searchQuery = '';
  searchInfo.textContent = '';
  searchResults = null;
  if (filterScope === 'bible') {{
    filterScope = 'chapter';
    currentFilter = 'all';
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    document.querySelector('.filter-btn[data-filter="all"]').classList.add('active');
  }}
  renderChapter();
  updateHash();
}});

document.querySelectorAll('.filter-btn').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    currentFilter = btn.dataset.filter;
    filterScope = btn.dataset.scope || 'chapter';
    crossBibleResults = null;
    searchInput.value = '';
    searchQuery = '';
    searchInfo.textContent = '';
    searchResults = null;
    renderChapter();
  }});
}});

let searchTimer;
searchInput.addEventListener('input', () => {{
  clearTimeout(searchTimer);
  searchTimer = setTimeout(doSearch, 300);
}});

function updateHash() {{
  location.hash = `${{currentBook}}.${{currentChapter}}`;
}}

function loadFromHash() {{
  const hash = location.hash.replace('#', '');
  if (hash) {{
    const parts = hash.split('.');
    if (parts.length >= 2) {{
      const book = parts[0];
      const ch = parseInt(parts[1]);
      if (getBook(book)) {{
        currentBook = book;
        bookSel.value = book;
        updateChapterSelect();
        if (DATA.chapters[`${{book}}.${{ch}}`]) {{
          currentChapter = ch;
          chSel.value = ch;
        }} else {{
          currentChapter = parseInt(chSel.value);
        }}
        renderChapter();
        return;
      }}
    }}
  }}
  // Default: first book, first chapter
  currentBook = DATA.books[0].abbr;
  bookSel.value = currentBook;
  updateChapterSelect();
  currentChapter = parseInt(chSel.value);
  renderChapter();
}}

window.addEventListener('hashchange', loadFromHash);
loadFromHash();
</script>
</body>
</html>'''


if __name__ == "__main__":
    build()
