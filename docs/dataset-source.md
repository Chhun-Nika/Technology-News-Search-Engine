# Dataset Source, Provenance, and License

This record documents the dataset selected for the Technology News Search Engine and the conditions the team should observe when using it.

## Dataset and source

- **Dataset:** TechCrunch Articles (`abhilash88/techcrunch-articles`)
- **Dataset creator/uploader:** Abhilash Sahoo (`abhilash88`)
- **Dataset page:** [Hugging Face dataset repository](https://huggingface.co/datasets/abhilash88/techcrunch-articles)
- **Original publisher:** [TechCrunch](https://techcrunch.com)
- **Access method:** Download/load the existing dataset from Hugging Face with the `datasets` Python library. The project will use this copy; it will not perform the original scraping.
- **Format and size shown on the dataset page:** Parquet; one train split with approximately 10.3k rows (10,265 records).
- **Fields shown:** `title`, `content`, `publish_date`, `url`, `word_count`, `quality_score`, `content_hash`, and `bias_analysis`.
- **Language and date range stated for the dataset:** English; April 10, 2023 to July 9, 2025.

Example access code:

```python
from datasets import load_dataset

dataset = load_dataset("abhilash88/techcrunch-articles")
```

The dataset page describes the articles as collected from TechCrunch by automated scraping and says the collection process included rate limiting, cleaning, quality assessment, and duplicate removal. These are statements from the dataset creator; the project has not independently audited the collection process.

## License and usage terms

The Hugging Face repository currently displays the **MIT** license label. This records the license declared for the dataset repository; it should not be treated as proof that the uploader owns or can relicense the copyright in TechCrunch's article text.

TechCrunch's [Terms of Service](https://techcrunch.com/terms-of-service/) state that its materials are protected by intellectual property laws, limit use to personal, noncommercial purposes unless authorized, and restrict copying, reproducing, republishing, distributing, and automated extraction of material from its services without authorization. The terms may change; consult the current terms before use. The project is obtaining an existing dataset from Hugging Face and is not itself scraping TechCrunch.

Accordingly, the MIT label does not by itself establish permission to redistribute the full article text or to use it in a public or commercial service. This document is a project usage record, not a legal determination. Ask the course instructor or rights holder if a planned use is unclear.

## Attribution and redistribution practices

The project will credit Abhilash Sahoo as the dataset creator and TechCrunch as the original publisher, and retain article URLs for source attribution.

- Do not commit the complete dataset, full-text processed corpus, or other copies containing article text to the public GitHub repository.
- Keep local dataset files out of version control; publish download instructions and preparation code instead.
- Do not redistribute full article text without permission or another confirmed legal basis.
- In public-facing search and RAG output, use article metadata, links, and brief necessary excerpts; avoid returning substantial portions of article text.
- Do not run a new automated scrape of TechCrunch as part of this project without first reviewing the current terms and obtaining any required authorization.

## References and review

1. Sahoo, A. *TechCrunch Articles Dataset*. Hugging Face. [Dataset page](https://huggingface.co/datasets/abhilash88/techcrunch-articles).
2. TechCrunch. [Terms of Service](https://techcrunch.com/terms-of-service/).

**Reviewed:** December 16, 2026. Dataset metadata and website terms can change; recheck them before distribution or deployment.
