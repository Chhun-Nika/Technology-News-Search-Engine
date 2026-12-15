import { useState, type FormEvent } from 'react'

type SearchMode = 'search' | 'ask'

export function SearchPage() {
  const [mode, setMode] = useState<SearchMode>('search')
  const [query, setQuery] = useState('')
  const [submittedQuery, setSubmittedQuery] = useState('')

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmedQuery = query.trim()
    if (trimmedQuery) setSubmittedQuery(trimmedQuery)
  }

  return (
    <main className="page-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="Technology News Search home">
          <span className="brand-mark" aria-hidden="true">T</span>
          <span>Signal<span className="brand-dot">.</span></span>
        </a>
        <span className="topbar-caption">Technology news, within reach</span>
      </header>

      <section className="hero" aria-labelledby="page-title">
        <p className="eyebrow">Information retrieval, made useful</p>
        <h1 id="page-title">Find the signal<br />in technology news.</h1>
        <p className="hero-copy">
          Search a focused collection of technology articles, or ask a question
          and explore an answer grounded in the collection.
        </p>

        <div className="search-panel">
          <div className="mode-switch" role="tablist" aria-label="Choose an interaction mode">
            <button className={mode === 'search' ? 'mode-tab active' : 'mode-tab'} type="button" role="tab" aria-selected={mode === 'search'} onClick={() => setMode('search')}>
              Search articles
            </button>
            <button className={mode === 'ask' ? 'mode-tab active' : 'mode-tab'} type="button" role="tab" aria-selected={mode === 'ask'} onClick={() => setMode('ask')}>
              Ask a question <span className="mode-badge">RAG</span>
            </button>
          </div>

          <form className="query-form" onSubmit={handleSubmit}>
            <label className="sr-only" htmlFor="query">
              {mode === 'search' ? 'Search technology news' : 'Ask about technology news'}
            </label>
            <span className="query-icon" aria-hidden="true">⌕</span>
            <input
              id="query"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder={mode === 'search' ? 'Try “AI in healthcare”' : 'What would you like to know?'}
            />
            <button className="submit-button" type="submit">
              {mode === 'search' ? 'Search' : 'Ask'} <span aria-hidden="true">→</span>
            </button>
          </form>
          <p className="panel-hint">
            {mode === 'search' ? 'Search results will be ranked by relevance.' : 'Answers will use relevant articles from the project corpus.'}
          </p>
        </div>

        <div className="content-area" aria-live="polite">
          {submittedQuery ? (
            <p className="status-note">“{submittedQuery}” is ready to connect when the backend search API is set up.</p>
          ) : (
            <div className="topic-row" aria-label="Example topics">
              <span className="topic-label">Explore topics</span>
              <span className="topic-chip">Artificial intelligence</span>
              <span className="topic-chip">Cybersecurity</span>
              <span className="topic-chip">Startups</span>
              <span className="topic-chip">Emerging tech</span>
            </div>
          )}
        </div>
      </section>

      <footer className="page-footer">
        <span>Technology News Search Engine</span>
        <span>Course project · Information Web Retrieval Analytics</span>
      </footer>
    </main>
  )
}
