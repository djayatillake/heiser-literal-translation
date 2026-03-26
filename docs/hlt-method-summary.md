# Heiser Literal Translation (HLT) — Method Summary

## What is the HLT?

The Heiser Literal Translation is a word-for-word English translation of the Bible that incorporates the theological and text-critical insights of the late Dr. Michael S. Heiser. It differs from standard translations by:

- Using **"Yahweh"** instead of "the LORD" for the divine name (YHWH)
- Identifying **divine council** language where standard translations obscure it
- Rendering the **nachash** (Genesis 3 serpent) as "the Shining One, a divine being" rather than simply "serpent"
- Annotating **sons of God** (bene elohim) as "divine beings" rather than leaving the phrase ambiguous
- Preferring **Dead Sea Scrolls** readings where Heiser argued the Masoretic Text had been theologically altered (e.g., Deuteronomy 32:8, 32:43)
- Making **two-Yahweh** passages explicit — identifying the Angel of Yahweh as the visible Yahweh (pre-incarnate Christ) in passages like Genesis 18-19 and Zechariah 3

## Data Sources

### Base Text
- **STEPBIBLE morphologically tagged Hebrew (OT) and Greek (NT)** — provides word-level data with Strong's numbers, morphology codes, and English glosses for every word in the Bible
- **Berean Standard Bible (BSB)** — used as a reference translation for meaning verification (never copied)

### Heiser Scholarship (13 sources)
- *The Unseen Realm* (2015), *Supernatural* (2015), *Angels* (2018), *Demons* (2020)
- Academic papers: Deuteronomy 32:8 analysis (Bibliotheca Sacra, 2001), Divine Council dissertation (UW-Madison, 2004), Two Powers in Heaven analysis
- *Naked Bible Podcast* (430+ episodes), FaithLife/drmsh.com articles
- Complementary: Doug Van Dorn's *Giants: Sons of the Gods* (2013)

### Textual Variants
20 major textual variants across 10 books with full manuscript evidence:
- Dead Sea Scrolls (4QDeutj, 4QDeutq, 4QSam-a, etc.)
- Septuagint (LXX) readings
- Each variant includes: MT reading, variant reading, manuscript witnesses with dates, Heiser's theological analysis, and scholarly consensus

## Translation Pipeline

### Step 1: Word-Level Gloss Assembly
For each verse, the translation engine reads the STEPBIBLE word-level data (Hebrew/Greek word → English gloss + Strong's number + morphology). These individual word glosses are joined to produce a raw literal translation that preserves the original language's word order.

Example: Genesis 1:1 raw gloss → *"In beginning he created God the heavens and the earth"*

### Step 2: Theological Rule Application
11 translation rules are applied based on Strong's numbers and theological themes:

| Rule | Trigger | Effect |
|------|---------|--------|
| Divine Name | H3068 (YHWH) | "the LORD" → "Yahweh" |
| Bene Elohim | H1121+H0430 | Adds "(divine beings)" annotation |
| Elohim Plural | H0430 in plural context | Adds "(elohim)" annotation |
| Nephilim | H5303 | Adds "(giants, offspring of divine-human union)" |
| Nachash | H5175 in Gen 3 context | "serpent" → "nachash (the Shining One, a divine being)" |
| Divine Council | H5475 (sod) | "council" → "divine council" |
| Christophany | Theme-based passages | Adds "(Jesus, the visible Yahweh)" |
| Two Yahweh | Gen 19:24, Zec 3:1-2 etc. | Makes both Yahweh figures explicit |
| Shedim | H7700 | "demons" → "shedim (spirits of dead Nephilim)" |
| Variant Preferred | Textual variant passages | Uses DSS/LXX reading over MT where Heiser argued |
| Watchers | Theme-based | Connects to 1 Enoch tradition in study notes |

### Step 3: Textual Variant Integration
For the 20 identified variant passages, the translation uses Heiser's preferred reading rather than defaulting to the Masoretic Text. Each substitution is documented with manuscript evidence.

Key example: **Deuteronomy 32:8** — MT reads "sons of Israel" but DSS (4QDeutj, ~150-100 BCE) reads "sons of God" (bene elohim). Heiser argued the MT was theologically altered to remove the divine council reference. The HLT follows the DSS reading.

### Step 4: Grammar Correction (AI-Assisted)
The raw word-order translation preserves Hebrew/Greek syntax, which is ungrammatical in English:
- Hebrew is Verb-Subject-Object; English is Subject-Verb-Object
- Hebrew puts possessives after nouns ("hand his" instead of "his hand")
- Hebrew puts demonstratives after nouns ("the day this" instead of "this day")

**31,272 verses** were processed by AI agents (Claude Sonnet) in batches of 200, each verse individually rewritten to correct English grammar while preserving:
- Literal word choices (no paraphrasing toward dynamic equivalence)
- All theological annotations and brackets
- "And" at verse starts (reflecting Hebrew waw-consecutive)
- Distinctive Heiser terminology (Yahweh, nachash, divine council, etc.)

Example transformation:
- Before: *"And he said God let it be light and there was light"*
- After: *"And God said, 'Let there be light,' and there was light."*

### Step 5: Study Notes & Annotations
Each theologically significant verse receives:
- **Bracket annotations** in the text: "(divine beings)", "(Elohim)", "(the Shining One, a divine being)", "(to his divine council)", "(Jesus, the visible Yahweh)"
- **Study notes** explaining Heiser's argument from his published works
- **Textual variant notes** when a non-MT reading is used, citing manuscript evidence

## Theological Framework

The translation is organized around **17 interconnected themes** from Heiser's scholarship:

1. **Divine Council** — God presides over an assembly of divine beings (Psalm 82, 1 Kings 22, Job 1-2)
2. **Two Powers in Heaven** — Two Yahweh figures in the OT, one visible (pre-incarnate Christ) and one invisible
3. **Sons of God / Bene Elohim** — Divine beings, not human lineages
4. **Deuteronomy 32 Worldview** — Nations allotted to divine beings at Babel, Israel kept by Yahweh
5. **Nephilim** — Offspring of divine-human unions (Genesis 6:1-4)
6. **Nachash / Shining Serpent** — The Eden rebel as a divine being, not a talking animal
7. **Angel of YHWH** — The second Yahweh, identified as pre-incarnate Christ
8. **Cosmic Geography** — Spiritual significance of physical locations
9. **Watchers Tradition** — Second Temple context for understanding divine rebellion
10. **Shedim** — Demons as spirits of dead Nephilim (1 Enoch tradition)
11. And others...

## Comparison Scoring

Every verse is scored against the BSB for theological significance of differences:
- **High** (351 verses): Divine council language, nachash, Nephilim, Christophanies, textual variants — genuinely different theological content
- **Medium** (4,279 verses): Notable word choices affecting meaning (e.g., "covenant loyalty" vs "loving devotion" for hesed)
- **Low** (23,559 verses): Minor stylistic differences including Yahweh/LORD rendering
- **None** (921 verses): Essentially identical

## Technical Implementation

- **Database**: SQLite with 15+ tables for verses, annotations, study notes, Heiser content, themes, and textual variants
- **Translation engine**: Python scripts applying rule-based transformations to STEPBIBLE word data
- **Grammar correction**: AI-assisted (Claude Sonnet) processing 200 verses per batch, 157 batches total
- **Comparison tool**: Self-contained HTML file with inline verse display, expandable study notes, cross-Bible filtering, and search

## Limitations & Caveats

- This is an **experimental translation** applying one scholar's theological framework systematically
- The grammar correction was AI-assisted — while quality-checked, individual verses may have imperfections
- Not all of Heiser's nuances can be captured in translation rules; the study notes provide fuller context
- The NT portions required less grammar correction (Greek word order is closer to English) but less Heiser-specific theological annotation
- Textual variant choices follow Heiser's arguments, which represent one position in ongoing text-critical debates
