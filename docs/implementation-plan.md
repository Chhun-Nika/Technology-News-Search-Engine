# Implementation Plan

## Objective

Build a technology news information retrieval system using an existing dataset of technology and innovation articles. The system will let users search for relevant articles and ask questions answered with support from retrieved articles.

## Expected project output

- A prepared corpus based on the selected dataset.
- A backend that indexes articles and supports retrieval.
- A frontend for article search and question answering.
- A RAG workflow that retrieves relevant article content and uses it to ground generated answers.
- An evaluation of retrieval quality, with findings documented for the project report and presentation.

## High-level implementation phases

### 1. Select and inspect the dataset

- Identify candidate datasets and confirm their source and license.
- Inspect their size, schema, language, completeness, and relevance to technology news.
- Check which article text and metadata fields are available, such as title, publication date, publisher, and URL.
- Select the dataset that best fits the project and document its limitations.

**Starting point:** Begin here before choosing detailed retrieval or RAG designs. Dataset fields and quality determine what the system can search, use as RAG context, and display as source information.

### 2. Prepare the corpus

- Keep the original dataset unchanged.
- Load and validate records, handle missing values, standardize fields, clean text, and check for duplicates.
- Produce a repeatable prepared dataset for indexing and application use.
- Define and document a shared article format for the backend and frontend.

### 3. Build and evaluate retrieval

- Create the index or indexes needed to search the prepared corpus.
- Implement the retrieval methods required by the course and project scope.
- Return ranked article results with available metadata.
- Prepare test queries and relevance judgments, then measure retrieval quality with suitable metrics.
- Record comparisons and experimental findings.

### 4. Build the backend API

- Expose an article search endpoint for the frontend.
- Expose a question-answering endpoint for the RAG workflow.
- Connect the endpoints to shared corpus, indexing, and retrieval components.
- Define stable request and response formats before wiring the frontend to the API.

### 5. Implement RAG

- Retrieve relevant articles for a user question.
- Provide the retrieved content to a generation component as context.
- Return an answer grounded in that content.
- Decide how supporting sources are represented and returned based on available dataset metadata.
- Document the chosen model, generation approach, and limitations once selected.

### 6. Build the frontend

- Provide a search experience for entering queries and viewing ranked article results.
- Provide a question-answering experience for asking questions and viewing generated answers.
- Present supporting article information when available.
- Connect the interface to the backend after API request and response formats are defined.

The current frontend is an initial shell and is not yet connected to backend endpoints.

### 7. Integrate, evaluate, and document

- Integrate the frontend, backend, corpus, retrieval, and RAG components.
- Evaluate retrieval and review the end-to-end experience.
- Record system design, dataset properties, evaluation results, and limitations.
- Prepare the project report and final presentation.

## Planning notes

This is an overview for later review, not a detailed task schedule or a final technical design. The exact dataset, retrieval implementation, evaluation metrics, RAG model and components, source display behavior, and deployment approach remain to be decided during planning.
