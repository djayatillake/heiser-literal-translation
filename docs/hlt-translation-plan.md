# Heiser Literal Translation (HLT) — Implementation Plan

## Overview

A new Bible translation called the **Heiser Literal Translation** (HLT) built on the scholarship of Michael S. Heiser and Doug Van Dorn, using the existing studybible-mcp infrastructure as its foundation.

The translation will be:
- **Literal** at its base, built from the existing word-by-word tagged Hebrew/Greek text
- **Explicit** about theological concepts alien to modern readers (divine council, two-person Yahweh, christophanies, sons of God as divine beings, Nephilim as giants, watchers tradition)
- **Annotated** with inline bracket markers like `(Jesus)` and comprehensive study notes
- **Textually critical** — preferring older readings (DSS, LXX) over Masoretic where scholarship supports it

---

## Current Status (2026-03-20)

### Phase 1: Heiser Content Database — COMPLETE

| Metric | Count |
|--------|-------|
| Database tables added | 10 (`heiser_content`, `heiser_verse_index`, `heiser_themes`, `heiser_theme_index`, `textual_variants`, `manuscript_witnesses`, `hlt_verses`, `hlt_annotations`, `hlt_study_notes`, + 1 extra index table) |
| Theological themes | 17 (all with content coverage) |
| Content entries | 46 from 17 structured JSON files |
| Verse references indexed | 509 |
| Theme-to-content links | 567 |
| Source works cataloged | 13 in `source_manifest.json` |
| Translation rules | 12 in `translation_rules.json` |

**Key files:**
- Schema: `src/study_bible_mcp/database.py` (lines ~1266-1400)
- Parser: `src/study_bible_mcp/parsers/heiser.py`
- Import script: `scripts/import_heiser_content.py`
- Data: `data/heiser/themes.json`, `source_manifest.json`, `translation_rules.json`
- Content: `data/heiser/content/*.json` (17 structured files)

**Sources structured into JSON content entries:**

| File | Source | Entries |
|------|--------|---------|
| `deut32_sons_of_god_paper.json` | Bibliotheca Sacra 2001 (27pp) | 9 |
| `divine_council_lbd.json` | Lexham Bible Dictionary (23pp) | 4 |
| `divine_council_dictionary.json` | IVP DOTWPW (6pp) | 4 |
| `psalm82_ets2010.json` | ETS 2010 (15pp) | 3 |
| `deut32_ot_worldview.json` | Faithlife Study Bible | 3 |
| `ot_godhead_language.json` | Faithlife Study Bible | 3 |
| `what_is_an_elohim.json` | Unseen Realm draft chapter | 3 |
| `remaining_themes.json` | Nachash/Eden/Image synthesis | 3 |
| `psalm82_john10_sbl.json` | SBL 2012 (14pp) | 2 |
| `monotheism_divine_plurality_bbr.json` | BBR 2008 (31pp) | 2 |
| `monotheism_faithlife.json` | Faithlife Study Bible | 2 |
| `nb094_watchers_galatians.json` | Naked Bible Ep. 94 | 2 |
| `nb434_jude_angelic_sin.json` | Naked Bible Eps. 434-435,438 | 2 |
| `nb334_nephilim.json` | Naked Bible Ep. 334 | 1 |
| `elohim_faithlife.json` | Faithlife Study Bible | 1 |
| `jesus_wisdom_proverbs8.json` | thedivinecouncil.com | 1 |
| `two_powers_in_heaven.json` | drmsh.com | 1 |

**Theme coverage (all 17 themes):**

| Theme | Entries | Theme | Entries |
|-------|---------|-------|---------|
| Divine Council | 22 | Angel of YHWH | 6 |
| Elohim Plural | 16 | Watchers Tradition | 7 |
| Deut 32 Worldview | 14 | Babel Allotment | 5 |
| Christophany | 11 | Cosmic Geography | 4 |
| Sons of God | 9 | Nephilim/Giants | 4 |
| Two Powers | 9 | Reclaiming Nations | 4 |
| Psalm 82 Judgment | 8 | Eden Rebellion | 2 |
| Nachash/Serpent | 2 | Cherem Warfare | 1 |
| Image of God | 1 | | |

### Phase 2: Hebrew Text Comparison — COMPLETE (initial pass)

| Metric | Count |
|--------|-------|
| Textual variants | 20 across 10 books |
| Manuscript witnesses | 50 with dates and classifications |
| Priority passages covered | All 13 |

**Variants by category:**

| Category | Verses |
|----------|--------|
| DSS vs MT (actual textual variants) | Deu 32:8, Deu 32:43 |
| Two-Yahweh passages | Gen 18:1, Gen 19:24, Gen 48:16, Zec 3:1, Zec 3:2 |
| Christophany / Angel of YHWH | Exo 23:20, Jos 5:13 |
| Divine council | Gen 1:26, Psa 29:1, Psa 82:1, Psa 82:6, Psa 89:6, Job 38:7 |
| Sons of God / Nephilim | Gen 6:2, Gen 6:4 |
| Nachash / Eden | Gen 3:1 |
| Watchers / Daniel | Dan 4:17, Dan 7:13 |

**Variant data:** `data/heiser/variants/*.json` (8 files: genesis.json, genesis_extended.json, exodus.json, deuteronomy.json, joshua.json, job.json, psalms.json, psalms_extended.json, zechariah.json, daniel.json)

### Raw Sources Available (not yet fully structured)

**13 academic papers** extracted as `.txt` files in `data/heiser/content/`:
- `webfetch-*-awv8rc.txt` — Deut 32:8 paper (27pp, fully structured)
- `divine_council_biblical_theology.txt` — LBD entry (23pp, partially structured)
- `monotheism_divine_plurality.txt` — BBR paper (31pp, partially structured)
- `psalm82_gods_or_men.txt` — ETS 2010 (15pp, partially structured)
- `psalm82_john10.txt` — SBL 2012 (14pp, fully structured)
- `what_is_an_elohim.txt` — Unseen Realm chapter (5pp, fully structured)
- `divine_council_dotwpw.txt` — IVP dictionary (6pp, fully structured)
- `elohim_in_hebrew_bible.txt`, `monotheism_ot_writers.txt`, `divine_council_israel_godhead.txt`, `jesus_wisdom_proverbs8.txt` — shorter articles (all structured)

**14 Naked Bible Podcast transcripts** extracted as `.txt` files:
- `nb093_enoch_early_church.txt` — Book of Enoch in the Early Church (17pp)
- `nb094_sin_of_watchers.txt` — Sin of the Watchers and Galatians 3-4 (21pp, structured)
- `nb095_death_of_gods.txt` — Resurrection and the Death of the Gods (27pp)
- `nb176_transcript.txt` — Hebrews 1:5-14, Deut 32 worldview (23pp)
- `nb300_qa36.txt` — Q&A 36 (24pp)
- `nb331_qa39.txt` — Q&A 39 (15pp)
- `nb334_paradise_lost1_nephilim.txt` — Nephilim, spirits of the dead (30pp, structured)
- `nb377_revelation9_watchers.txt` — Revelation 9, imprisoned Watchers (23pp)
- `nb434_jude3_angelic_sin.txt` — Jude 6, angelic sin of Genesis 6 (19pp, structured)
- `nb435_jude4_genesis6.txt` — Jude, false teachers and Genesis 6 (12pp)
- `nb438_jude7_1enoch.txt` — Jude's citation of 1 Enoch (11pp)
- `nb008_1peter3_baptism.txt`, `nb138_what_day_jesus_born.txt`, `nb433_jude2.txt`

---

## Phase 3: Translation Engine — NOT STARTED

### Goal
Build the translation pipeline and MCP tools. Translate Tier 1 passages.

### 3a. Add Database Query Methods

Add to `src/study_bible_mcp/database.py`:

```python
# Heiser content queries
async def get_heiser_content_for_verse(self, reference: str) -> list[dict]
async def get_heiser_content_for_theme(self, theme_key: str) -> list[dict]
async def search_heiser_content(self, query: str, limit: int = 10) -> list[dict]

# Textual variant queries
async def get_textual_variants(self, reference: str) -> list[dict]

# HLT queries
async def get_hlt_verse(self, reference: str) -> dict | None
async def get_hlt_annotations(self, reference: str) -> list[dict]
async def get_hlt_study_notes(self, reference: str, note_type: str = None) -> list[dict]

# HLT write methods (for translation pipeline)
async def upsert_hlt_verse(self, data: dict) -> int
async def upsert_hlt_annotation(self, data: dict) -> int
async def upsert_hlt_study_note(self, data: dict) -> int
```

### 3b. Add MCP Tools

Add to `src/study_bible_mcp/tools.py` TOOLS list:

1. **`get_hlt_verse`** — Look up a verse in the HLT translation
   - Parameters: `reference` (string)
   - Returns: HLT text (plain and annotated), base text source, variant info, translation notes, status

2. **`get_heiser_context`** — Query Heiser content database
   - Parameters: `reference` (string, optional), `theme` (string, optional), `query` (string, optional)
   - Returns: Matching content entries with summaries, source citations, verse references

3. **`get_hlt_study_notes`** — Get study notes for a verse
   - Parameters: `reference` (string), `note_type` (string, optional filter)
   - Returns: Study notes with type, title, content, related verses, Heiser source citations

Add corresponding handlers in `src/study_bible_mcp/server.py` and format functions in `tools.py`.

### 3c. Translation Pipeline

Create `scripts/generate_hlt_translation.py`:

For each verse in priority order:
1. Read existing verse data from `verses` table (text_english, text_original, word_data)
2. Check `textual_variants` for preferred non-MT readings
3. Check `heiser_verse_index` for relevant Heiser scholarship
4. Apply `translation_rules.json` rules
5. Generate HLT translation using:
   - Word-by-word gloss as base (from tagged Hebrew text)
   - Strong's numbers and morphology for accuracy
   - Variant readings where applicable
   - Bracket annotations where Heiser's theology applies
6. Store in `hlt_verses` and `hlt_annotations`
7. Mark status as 'draft'

**Translation priority:**
1. **Tier 1** (do first): Deut 32, Psalm 82, Genesis 1-11, Job 1-2, Daniel 7, Zechariah 3
2. **Tier 2**: All passages with textual variants (20 verses)
3. **Tier 3**: All passages in heiser_verse_index (509 verse references)
4. **Tier 4**: Remaining OT books in canonical order

### 3d. Translation Rules Reference

From `data/heiser/translation_rules.json`:

| Rule | Rendering |
|------|-----------|
| `divine_name_yahweh` | YHWH → "Yahweh" (not "the LORD") |
| `bene_elohim_rendering` | Always "sons of God (divine beings)", never Sethite |
| `elohim_plural` | "gods" / "divine beings" when not referring to Yahweh |
| `nephilim_explicit` | "Nephilim (giants)" + divine-human origin annotation |
| `christophany_bracket` | "(Jesus, pre-incarnate)" for Angel of YHWH |
| `two_yahweh` | Make both Yahweh figures explicit |
| `nachash_rendering` | "(the Shining One)" in Eden |
| `divine_council_explicit` | "divine council" for sod/assembly language |
| `variant_preferred` | DSS/LXX where older; note MT in study notes |
| `watchers_explicit` | 1 Enoch connections in study notes |
| `shedim_rendering` | "demons (shedim — spirits of dead Nephilim)" |

---

## Phase 4: Study Notes — NOT STARTED

### Goal
Generate comprehensive study notes tied to each HLT verse.

### 4a. Study Note Types

| Type | Description |
|------|-------------|
| `translation_choice` | Why the HLT rendering differs from standard translations |
| `textual_variant` | Manuscript evidence when non-MT reading is used |
| `theological` | Divine council, two-powers, or other theological framework |
| `heiser_argument` | Specific argument from Heiser's scholarship with citation |
| `divine_council` | Divine council context for the passage |
| `christophany` | Pre-incarnate Christ identification with evidence |
| `cross_reference` | Connected passages via thematic/verbal links |
| `historical_context` | ANE background illuminating the passage |

### 4b. Study Notes Pipeline

Create `scripts/generate_hlt_study_notes.py`:

For each HLT verse:
1. Check `hlt_annotations` — generate a note explaining each bracket annotation
2. Check `textual_variants` — generate variant notes with manuscript evidence
3. Check `heiser_verse_index` — generate Heiser argument notes with citations
4. Check `heiser_theme_index` — generate theological framework notes
5. Check existing `cross_references` and `thematic_references` — generate cross-reference notes
6. Check `ane_entries` — generate historical context notes
7. Store in `hlt_study_notes`

### 4c. Embeddings

Generate vector embeddings for:
- HLT verse text (for semantic search of the translation)
- Study note content (for finding related notes)
- Heiser content summaries (for finding relevant scholarship)

---

## File Structure (actual)

```
data/heiser/
    source_manifest.json              # 13 source works cataloged
    translation_rules.json            # 12 translation rules
    themes.json                       # 17 theological themes
    content/                          # Structured JSON + raw text
        deut32_sons_of_god_paper.json # 9 entries
        deut32_ot_worldview.json      # 3 entries
        divine_council_dictionary.json # 4 entries
        divine_council_lbd.json       # 4 entries (NEW)
        psalm82_ets2010.json          # 3 entries
        psalm82_john10_sbl.json       # 2 entries (NEW)
        monotheism_divine_plurality_bbr.json # 2 entries (NEW)
        monotheism_faithlife.json     # 2 entries
        ot_godhead_language.json      # 3 entries
        what_is_an_elohim.json        # 3 entries
        elohim_faithlife.json         # 1 entry
        jesus_wisdom_proverbs8.json   # 1 entry
        two_powers_in_heaven.json     # 1 entry
        nb094_watchers_galatians.json # 2 entries (NEW)
        nb334_nephilim.json           # 1 entry (NEW)
        nb434_jude_angelic_sin.json   # 2 entries (NEW)
        remaining_themes.json         # 3 entries (NEW)
        *.txt                         # 13 paper extracts + 14 podcast transcripts
    variants/
        genesis.json                  # Gen 6:2, 19:24
        genesis_extended.json         # Gen 3:1, 1:26, 6:4, 18:1, 48:16
        exodus.json                   # Exo 23:20
        deuteronomy.json              # Deu 32:8, 32:43
        joshua.json                   # Jos 5:13
        job.json                      # Job 38:7
        psalms.json                   # Psa 82:1
        psalms_extended.json          # Psa 29:1, 89:6, 82:6
        zechariah.json                # Zec 3:1, 3:2
        daniel.json                   # Dan 7:13, 4:17

scripts/
    import_heiser_content.py          # DONE — imports content, themes, variants
    generate_hlt_translation.py       # Phase 3 — TODO
    generate_hlt_study_notes.py       # Phase 4 — TODO

src/study_bible_mcp/
    parsers/
        heiser.py                     # DONE — parses content JSON + themes
    database.py                       # DONE — schema with 10 new tables; TODO: query methods
    tools.py                          # TODO — 3 new tool definitions
    server.py                         # TODO — 3 new handler functions
```

---

## Execution Sequence

1. ~~Create theme taxonomy + source manifest + translation rules~~ **DONE**
2. ~~Author content summaries for each Heiser work~~ **DONE** (46 entries from public works)
3. ~~Build import script, load into DB~~ **DONE**
4. ~~Research & document textual variants for priority passages~~ **DONE** (20 variants, 50 witnesses)
5. ~~Add HLT tables to DB schema~~ **DONE** (10 tables in database.py)
6. Add database query methods for Heiser content, variants, and HLT tables
7. Add 3 new MCP tools (`get_hlt_verse`, `get_heiser_context`, `get_hlt_study_notes`)
8. Build translation pipeline script
9. Translate Tier 1 passages (Deut 32, Psalm 82, Genesis 1-11, Job 1-2, Daniel 7, Zechariah 3)
10. Build study notes generation pipeline
11. Generate study notes for Tier 1 passages
12. Generate embeddings for semantic search
13. Expand content: structure remaining podcast transcripts, add Van Dorn material
14. Continue translation through Tiers 2-4
