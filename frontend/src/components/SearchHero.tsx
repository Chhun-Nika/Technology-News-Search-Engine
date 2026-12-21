import type { SubmitEvent } from 'react'
import type { RetrievalMethod, SearchMode } from '../types'
import { questionExamples, searchExamples } from '../services/mockData'
import { RobotIllustration } from './RobotIllustration'

interface SearchHeroProps {
  mode: SearchMode
  retrievalMethod: RetrievalMethod
  query: string
  showExamples: boolean
  onModeChange: (mode: SearchMode) => void
  onRetrievalMethodChange: (method: RetrievalMethod) => void
  onQueryChange: (query: string) => void
  onSubmit: (query: string) => void
}

function Icon({ type }: { type: 'search' | 'ask' }) {
  return type === 'search' ? (
    <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8" /><path d="m16 16 4.2 4.2" /></svg>
  ) : (
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 2 1.7 6.3L20 10l-6.3 1.7L12 18l-1.7-6.3L4 10l6.3-1.7L12 2Z" /><path d="m19 15 .8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8L19 15Z" /></svg>
  )
}

export function SearchHero({ mode, retrievalMethod, query, showExamples, onModeChange, onRetrievalMethodChange, onQueryChange, onSubmit }: SearchHeroProps) {
  const examples = mode === 'search' ? searchExamples : questionExamples

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    onSubmit(query.trim())
  }

  return (
    <section className="hero">
      <RobotIllustration />
      <h1>Find the tech news you need.</h1>
      <p className="subtitle">Search crawled articles, or ask a question and get a short answer with sources.</p>
      <div className="tabs" role="tablist" aria-label="Choose search mode">
        <button type="button" className={`tab ${mode === 'search' ? 'active' : ''}`} role="tab" aria-selected={mode === 'search'} onClick={() => onModeChange('search')}>
          <Icon type="search" /> Search articles
        </button>
        <button type="button" className={`tab ${mode === 'ask' ? 'active' : ''}`} role="tab" aria-selected={mode === 'ask'} onClick={() => onModeChange('ask')}>
          <Icon type="ask" /> Ask AI
        </button>
      </div>
      <form className="searchbox" onSubmit={handleSubmit}>
        <label className="hidden" htmlFor="techwire-query">{mode === 'search' ? 'Search technology news' : 'Ask a question about tech news'}</label>
        <Icon type={mode === 'search' ? 'search' : 'ask'} />
        <input id="techwire-query" value={query} onChange={(event) => onQueryChange(event.target.value)} placeholder={mode === 'search' ? 'Search technology news' : 'Ask a question about tech news'} autoComplete="off" />
        <button className="primary" type="submit" disabled={!query.trim()}>{mode === 'search' ? 'Search' : 'Ask'}</button>
      </form>
      {mode === 'search' && <div className="retrieval-picker">
        <label htmlFor="retrieval-method">Retrieval method</label>
        <select id="retrieval-method" value={retrievalMethod} onChange={(event) => onRetrievalMethodChange(event.target.value as RetrievalMethod)}>
          <option value="hybrid">Hybrid (BM25 + dense)</option>
          <option value="bm25">BM25</option>
          <option value="dense">Dense</option>
          <option value="tfidf">TF-IDF</option>
        </select>
      </div>}
      {showExamples && <div className="examples">
        <span className="examples-label">{mode === 'search' ? 'Try searching' : 'Try asking'}</span>
        {examples.map((example) => <button type="button" className="chip" key={example} onClick={() => onSubmit(example)}>{example}</button>)}
      </div>}
    </section>
  )
}
