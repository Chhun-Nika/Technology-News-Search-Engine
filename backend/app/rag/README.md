# RAG pipeline

`pipeline.py` retrieves the top five articles with the existing hybrid retriever, builds a bounded evidence context, and returns a generated answer with trusted article metadata. When available, it sends the best matching dense content passage for an article; otherwise it uses a bounded prefix of the article body. The article's title, URL, publisher, and date are kept in the source response so the frontend can render links independently of model output.

`generator.py` calls Gemini through Google's `google-genai` SDK. The prompt directs the model to use only supplied evidence, ignore instructions embedded in article text, state when evidence is insufficient, and cite supplied labels such as `[S1]`. The RAG service does not use Gemini for embeddings; BGE and Chroma continue to provide dense retrieval.

## Configuration

Copy `.env.example` to `.env` and set `GEMINI_API_KEY`. The backend reads:

- `GEMINI_API_KEY`: required for answer generation.
- `GEMINI_MODEL`: defaults to `gemini-3.8-flash`.
- `RAG_TOP_K`: number of hybrid results passed as sources; defaults to `5`.
- `RAG_MAX_EVIDENCE_CHARS`: maximum evidence characters per source; defaults to `4000`.

Install the SDK with `python -m pip install -r requirements.txt`. The API key is read only by backend code and must not be placed in frontend configuration.

## Calling the service from Python

```python
from backend.app.rag.pipeline import create_default_pipeline

pipeline = create_default_pipeline()
try:
    response = pipeline.answer("What are recent developments in AI hardware?")
    print(response.answer)
    for source in response.sources:
        print(source.citation_id, source.title, source.url)
finally:
    pipeline.retriever.close()
```

The pipeline requires the processed JSONL corpus and the SQLite and Chroma indexes to exist. The hosted model call transmits the question and selected evidence passages to Google's API.
