# Project Scope and Overview

## Overview

The project is a technology news search and retrieval system for the Information Web Retrieval Analytics course. It will use an existing dataset of technology and innovation news articles as its corpus. Users will interact with the corpus through a frontend that supports search, and the system will also include a Retrieval-Augmented Generation (RAG) capability.

This document records the clarified project scope. The initial proposal remains available in [project-proposal.md](project-proposal.md) as background; where this document states a clearer or updated decision, use this document as the current scope reference.

## Confirmed scope

### Data and corpus

- Use an existing dataset rather than collecting the project corpus through a custom web crawler.
- The intended content remains technology and innovation news articles, consistent with the project proposal.
- Inspect and prepare the selected dataset for use by the retrieval system.

### Search and information retrieval

- Implement search over the selected corpus.
- Provide a frontend through which users can search and view results.
- Implement Boolean retrieval, TF-IDF, BM25, and dense retrieval for search experiments. Use BM25 as the sparse component paired with dense retrieval in the planned hybrid system; retain TF-IDF as a comparison baseline. Evaluate retrieval quality before making claims about which method performs better or fixing the sparse/dense fusion method and weights.

### Retrieval-Augmented Generation (RAG)

- Implement RAG as an additional capability using the project corpus.
- The intended experience is to use retrieved corpus content to support responses to user questions.
- The model, orchestration approach, answer presentation, and citation or source-display behavior have not yet been specified.

### Frontend

- Build a frontend for users to access the search experience.
- The frontend is part of the project scope alongside the retrieval system and RAG capability.
- The specific framework, visual design, and detailed interface behavior remain to be decided.

## Working project flow

1. Select and inspect an existing dataset.
2. Clean and normalize the articles and relevant metadata for retrieval.
3. Build the retrieval/indexing components needed for search and RAG.
4. Implement search and connect it to a user-facing frontend.
5. Implement the RAG capability using retrieved corpus content.
6. Evaluate retrieval and review the integrated application.

This flow is a working outline. Implementation details may be refined as the dataset and technical design are selected.

## Not yet decided

- The exact dataset, its source, license, size, schema, and suitability.
- Whether the dataset has complete article text and useful metadata such as title, publication date, publisher, and URL.
- Final preprocessing, indexing, and retrieval implementation details.
- The model and software components used for RAG.
- How the frontend presents search results and generated responses, including whether and how it displays source references.
- Evaluation queries, relevance judgments, and metrics.
- The final deployment and hosting approach.

## Project context

The proposal describes an expected corpus of approximately 1,000–2,000 English-language articles across topics such as AI and machine learning, software and computing, cybersecurity and privacy, technology startups, fintech, and emerging technologies. These are planning details from the initial proposal; the final dataset may differ. Confirm its characteristics before treating those expectations as requirements.
