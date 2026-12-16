# Corpus Contract

## Dataset decision

The project selects the **TechCrunch Articles** dataset published by Abhilash Sahoo on [Hugging Face](https://huggingface.co/datasets/abhilash88/techcrunch-articles). The selection is based on the Issue #10 profile: the inspected dataset contains 10,265 article records and provides article text, titles, publication dates, URLs, and supporting metadata needed by the search and RAG project. It is an English-language, single-publisher corpus according to the dataset documentation.

This is the project's selected dataset, subject to the use constraints documented in [dataset-source.md](dataset-source.md). Do not redistribute the raw article text.

## Source fields

The observed source fields and intended uses are:

| Source field | Expected meaning/type | Contract treatment | Search/display use |
|---|---|---|---|
| `title` | Article title (text) | Preserve; check for missing or blank values during preparation | Display as result title; may be indexed with article text |
| `content` | Article body (text) | Preserve source text; do not silently replace missing values | Main searchable text and candidate RAG evidence; use only locally under approved project use |
| `publish_date` | Publication timestamp/date | Preserve original value; parse a separate normalized value when preparing the corpus | Display date and support temporal analysis |
| `url` | Original TechCrunch article URL (text) | Preserve; validate format and retain for attribution | Link to the original article and identify citations |
| `word_count` | Publisher/dataset-provided count (integer) | Preserve as source metadata; compare with a calculated count during profiling | Optional metadata; do not treat as ground truth without checking |
| `quality_score` | Dataset-provided score (numeric) | Preserve as auxiliary source metadata; meaning and scale require dataset-card documentation | Not shown as a relevance score |
| `content_hash` | Content fingerprint (text) | Preserve; assess duplicate-detection usefulness during profiling | Internal duplicate-analysis aid, not user-facing metadata |
| `bias_analysis` | JSON-like analysis serialized as text | Preserve as auxiliary source metadata | Not used as a verified topic label or ranking signal |

The local Parquet profile confirmed eight fields and these types: text for `title`, `content`, `url`, `content_hash`, and `bias_analysis`; timestamp for `publish_date`; integer for `word_count`; and floating point for `quality_score`. `bias_analysis` is stored as a string containing JSON-like data, not as a native nested object.

### Profile findings used for selection

- The dataset has 10,265 records and all eight expected fields.
- The profile found no null or blank values in the eight fields.
- It found zero exact duplicate rows, two duplicate titles, one repeated article content value, and no duplicate URLs or content hashes. Title matches are potential duplicates, not proof of identical records.
- Article content length ranges from 122 to 49,038 characters, with a median of 3,649 characters; no content field was empty.
- The dataset-provided `word_count` agreed with a simple regex-based count for only 25 records. Document the counting convention and investigate this mismatch before relying on the supplied count.
- The local date range is April 10, 2023 to July 9, 2025, with no invalid or missing dates.
- Seeded `langdetect` classified all 10,265 records as English. This is a heuristic result, not a guarantee of language purity.
- Exploratory keyword matches: AI/machine learning 8,118; software/computing 3,656; cybersecurity/privacy 1,335; startups/innovation 5,738; digital economy/fintech 1,720; emerging technologies 1,820. Topic groups overlap and are not verified labels.

## Application article record

The processing workflow should map source records into a consistent application record with these fields:

| Application field | Required? | Source/mapping |
|---|---|---|
| `doc_id` | Yes | Deterministic internal identifier generated during corpus preparation; must be stable across rebuilds |
| `title` | Yes for display; missing values must be reported | Source `title` |
| `content` | Yes for indexing and RAG; missing values must be reported | Source `content` |
| `published_at` | Optional | Parsed from source `publish_date`; retain an unparseable original value in diagnostics |
| `url` | Optional, strongly preferred | Source `url`; preserve the original URL for attribution |
| `source` | Yes | Constant value `TechCrunch` |
| `word_count` | Optional | Source value, with calculated count available for comparison |
| `quality_score` | Optional | Source value, preserved without interpreting it as retrieval relevance |
| `content_hash` | Optional | Source value, used only as a duplicate signal |
| `bias_analysis` | Optional | Source JSON-like string, preserved as auxiliary analysis data; not treated as a verified category |

The exact `doc_id` algorithm and required-field handling should be finalized in the corpus-preparation issue after duplicate and missing-value findings are reviewed. This document deliberately does not establish filtering rules.

## Metadata for search and source references

- Search result cards can use `title`, `source`, `published_at`, and `url`. A short display snippet may be derived from `content`, subject to the usage restrictions in the dataset-source record.
- RAG source references should be constructed from retrieved corpus records and use `doc_id`, `title`, `source`, `published_at`, and `url` where available. Do not rely on model-generated citations as the source of truth.
- `word_count`, `quality_score`, `content_hash`, and `bias_analysis` are auxiliary fields; they are not user-facing relevance or topic labels.

## Known limitations and open profile findings

- The dataset represents one publisher and the publication period stated by its dataset card is April 10, 2023 to July 9, 2025.
- The language detector classified all records as English, but short or mixed-language text can still be misclassified.
- The source repository declares an MIT license, but that declaration does not independently establish permission to redistribute the underlying TechCrunch article text. Follow [dataset-source.md](dataset-source.md) and the confirmed course-use constraints.
- The dataset does not provide relevance judgments for IR evaluation. Queries and relevance labels must be created separately.
- Keyword-based topic counts are exploratory estimates unless verified category labels are present.

## Decision record

**Selected corpus:** `abhilash88/techcrunch-articles`, training split.  
**Local raw artifact:** `data/raw/techcrunch_articles.parquet` (excluded from Git).  
**Selection rationale:** the measured corpus has complete title, content, date, and URL values in the inspected file, provides article text for retrieval experiments, and includes original URLs for source display.  
**Review status:** selected based on the current Issue #10 profile; reconsider if the word-count discrepancy or data-use constraints affect project requirements.
