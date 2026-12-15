# Project Architecture

This diagram shows the planned end-to-end structure. It separates the offline data preparation and evaluation work from the runtime experience used by searchers. Dataset choice, retrieval implementation, and the LLM provider are still open.

## Overall architecture and pipeline

```mermaid
flowchart LR
    subgraph offline["Offline: prepare the corpus"]
        DS["Existing technology news dataset"] --> LOAD["Load and validate records"]
        LOAD --> PREP["Clean, normalize, and deduplicate"]
        PREP --> CORPUS["Processed article corpus"]
        CORPUS --> BUILD["Build search index or indexes"]
        BUILD --> INDEX["Persisted indexes"]
    end

    subgraph runtime["Runtime: user requests"]
        USER["User"] <--> WEB["Frontend<br/>Search articles or ask a question"]
        WEB <--> API["Backend API"]
        API --> ROUTE{"Request type"}
        ROUTE -->|"Search"| RETRIEVE["Retrieval component"]
        ROUTE -->|"Question"| RETRIEVE
        INDEX --> RETRIEVE
        RETRIEVE -->|"Ranked articles"| SEARCHRESULT["Search results"]
        SEARCHRESULT --> API
        RETRIEVE -->|"Relevant articles as context"| CONTEXT["Prepare grounded prompt"]
        CONTEXT --> LLM["Large language model"]
        LLM --> ANSWER["Answer with supporting article references"]
        ANSWER --> API
    end

    subgraph evaluation["Offline: evaluate retrieval"]
        QUERIES["Test queries and relevance judgments"] --> EVAL["Evaluation process"]
        INDEX --> EVAL
        EVAL --> METRICS["Retrieval metrics and findings"]
    end
```

## How to read the diagram

### Corpus preparation

The project starts with an existing dataset. It is loaded and prepared into a consistent corpus; the original data should remain unchanged. Indexes are built from the processed corpus and made available to the runtime retrieval component.

### Search request

The user submits a query in the frontend. The backend routes it to retrieval, which searches the indexes and returns ranked articles through the API to the frontend.

### RAG request

The user asks a question in the frontend. The backend uses the same retrieval layer to find relevant articles, passes their content as context to an LLM, and returns a generated answer with article references when the dataset provides enough source metadata.

### Evaluation

Test queries and relevance judgments are used with the retrieval system to calculate metrics and compare retrieval quality. This is a project evaluation workflow; it is separate from answering a user's live request.

## Decisions to make during planning

- Which existing dataset to use and which article fields it contains.
- Which retrieval methods and index structures to implement.
- How retrieved passages or article text are selected and sized for LLM context.
- Which LLM and access method to use.
- Which evaluation queries, relevance judgments, and metrics to use.
- Which article reference fields the API can return and the frontend can display.
