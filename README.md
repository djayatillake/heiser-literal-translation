# Heiser Literal Translation (HLT)

A word-for-word English translation of the Bible incorporating the theological and text-critical insights of Dr. Michael S. Heiser.

## What is this?

The HLT differs from standard translations by:

- Using **"Yahweh"** instead of "the LORD" for the divine name
- Identifying **divine council** language where standard translations obscure it
- Rendering the **nachash** (Genesis 3) as "the Shining One, a divine being"
- Annotating **sons of God** (bene elohim) as "divine beings"
- Preferring **Dead Sea Scrolls** readings where Heiser argued the MT was altered
- Making **two-Yahweh** passages explicit (pre-incarnate Christ identifications)

See [docs/hlt-method-summary.md](docs/hlt-method-summary.md) for the full methodology.

## Database

`db/hlt.db` contains:

- **31,272 HLT verses** with plain and annotated text
- **29,110 verse comparison scores** (HLT vs BSB with reasoning)
- **31,086 BSB verses** for reference
- Heiser scholarship content, themes, textual variants

## HTML Comparison Tool

`docs/hlt-bsb-comparison.html` is a self-contained tool showing every verse side-by-side with the Berean Standard Bible, with filtering by theological significance.

## Scripts

- `scripts/generate_hlt_translation.py` — main translation engine
- `scripts/fix_hlt_grammar.py` — grammar correction batch processing
- `scripts/score_verse_differences.py` — theological scoring
- `scripts/build_comparison_html.py` — HTML comparison builder
