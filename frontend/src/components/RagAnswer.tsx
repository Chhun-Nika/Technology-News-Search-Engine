import { useMemo, useState } from 'react'
import type { RagResponse, RagSource } from '../types'
import { formatDate, safeExternalUrl, shortText } from '../utils'

interface RetrievalProgressProps {
  stage: number
  resultCount: number
}

export function RetrievalProgress({ stage, resultCount }: RetrievalProgressProps) {
  const labels = ['Searching the archive', `Found ${resultCount} matching articles`, 'Reading the top 3', 'Writing the answer']
  return (
    <section className="thinking-card" role="status" aria-live="polite">
      <div className="thinking-heading">
        {stage < labels.length ? <span className="spinner" aria-hidden="true" /> : <span className="thinking-complete" aria-hidden="true">✓</span>}
        <div>
          <h2>{stage < labels.length ? 'Thinking…' : 'Answer ready'}</h2>
          <p>{stage < labels.length ? labels[Math.max(0, stage)] : 'Completed all answer steps'}</p>
        </div>
      </div>
      <ol className="thinking-stages" aria-label="Answer generation stages">
        {labels.map((label, index) => <li className={index < stage ? 'done' : index === stage ? 'active' : ''} key={label}>
          <span className="thinking-stage-icon">{index < stage ? '✓' : index + 1}</span><span>{label}</span>
        </li>)}
      </ol>
    </section>
  )
}

interface RagAnswerProps {
  response: RagResponse
}

function renderAnswerText(value: string) {
  // Gemini sometimes escapes Markdown stars in its response (\*\*bold\*\*).
  const normalized = value.replace(/\\\*/g, '*')
  return normalized.split(/(\*\*[\s\S]+?\*\*)/g).map((part, index) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return <strong key={`bold-${index}`}>{part.slice(2, -2)}</strong>
    }
    return <span key={`text-${index}`}>{part}</span>
  })
}

export function RagAnswer({ response }: RagAnswerProps) {
  const [highlightedSource, setHighlightedSource] = useState<string | null>(null)
  const sourceMap = useMemo(() => new Map<string, RagSource>(response.sources.map((source) => [source.citation_id, source])), [response.sources])
  const sources = response.sources
  const answerParts = response.answer.split(/(\[S\d+\])/g)
  return (
    <div className="answer-grid">
      <div>
        <section className="answer-card">
          <div className="answer-header"><h2 className="section-title">Answer</h2><span>from {sources.length} sources · {response.model}</span></div>
          <div className="answer-text" aria-live="polite">
            {answerParts.map((part, index) => {
              const source = sourceMap.get(part)
              if (!source) return <span key={`answer-${index}`}>{renderAnswerText(part)}</span>
              return <button id={`citation-${source.doc_id}`} className={`citation ${highlightedSource === source.doc_id ? 'is-highlighted' : ''}`} type="button" data-cite={source.doc_id} key={`${source.citation_id}-${index}`} title={`View source ${source.rank}`} onMouseEnter={() => setHighlightedSource(source.doc_id)} onMouseLeave={() => setHighlightedSource(null)} onFocus={() => setHighlightedSource(source.doc_id)} onBlur={() => setHighlightedSource(null)} onClick={() => document.getElementById(`source-${source.doc_id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' })}>
                <span className="citation-num">{source.rank}</span>{source.source || 'Source'}, {source.published_at ? formatDate(source.published_at) : 'date unavailable'}
              </button>
            })}
          </div>
          <p className="grounding">Open a cited source to read the original article.</p>
        </section>
      </div>
      <aside className="sources-panel">
        <h2>Sources <span className="source-count">({sources.length})</span></h2>
        <div className="source-list">
          {sources.map((source) => {
            const href = safeExternalUrl(source.url)
            return <article className={`source-card ${highlightedSource === source.doc_id ? 'is-highlighted' : ''}`} id={`source-${source.doc_id}`} data-source={source.doc_id} key={source.doc_id} onMouseEnter={() => setHighlightedSource(source.doc_id)} onMouseLeave={() => setHighlightedSource(null)}>
              <div className="source-card-meta"><span className="source-number">{source.rank}</span><span className="source-card-name">{source.source || 'Source'}</span>{source.published_at && <time className="source-card-date" dateTime={source.published_at}>{formatDate(source.published_at, true)}</time>}</div>
              <h3>{href ? <a href={href} target="_blank" rel="noopener noreferrer">{source.title}</a> : source.title}</h3>
              <p className="source-card-excerpt">{shortText(source.excerpt, 220)}</p>
            </article>
          })}
        </div>
      </aside>
    </div>
  )
}
