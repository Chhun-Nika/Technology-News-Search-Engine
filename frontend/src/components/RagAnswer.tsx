import { useEffect, useMemo, useState } from 'react'
import type { ArticleDocument, ArticleHit, AnswerSentence } from '../types'
import { formatDate, highlightText, shortText } from '../utils'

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
  answer: AnswerSentence[]
  hits: ArticleHit[]
  query: string
}

export function RagAnswer({ answer, hits, query }: RagAnswerProps) {
  const [visibleCharacters, setVisibleCharacters] = useState(0)
  const [highlightedSource, setHighlightedSource] = useState<string | null>(null)
  const citedIds = useMemo(() => [...new Set(answer.map((sentence) => sentence.cite).filter((id): id is string => Boolean(id)))], [answer])
  const sourceMap = useMemo(() => new Map<string, ArticleDocument>(hits.map((hit): [string, ArticleDocument] => [hit.article.doc_id, hit.article])), [hits])
  const sources = citedIds.map((id) => sourceMap.get(id)).filter((article): article is ArticleDocument => Boolean(article))
  const allTextLength = answer.reduce((total, sentence) => total + sentence.text.length, 0)
  const dates = sources.map((source) => source.published_at).filter((date): date is string => Boolean(date)).sort()

  useEffect(() => {
    setVisibleCharacters(0)
    const timer = window.setInterval(() => setVisibleCharacters((visible) => {
      if (visible >= allTextLength) {
        window.clearInterval(timer)
        return allTextLength
      }
      return Math.min(allTextLength, visible + 2)
    }), 24)
    return () => window.clearInterval(timer)
  }, [answer, allTextLength])

  let remaining = visibleCharacters
  return (
    <div className="answer-grid">
      <div>
        <section className="answer-card">
          <div className="answer-header"><h2 className="section-title">Answer</h2><span>from {sources.length} articles</span></div>
          <div className="answer-text" aria-live="polite">
            {answer.map((sentence, index) => {
              const shown = Math.min(sentence.text.length, Math.max(0, remaining))
              remaining -= shown
              const source = sentence.cite ? sourceMap.get(sentence.cite) : undefined
              return <span key={`${sentence.cite ?? 'answer'}-${index}`}>
                {sentence.text.slice(0, shown)}
                {shown === sentence.text.length && source && <button id={`citation-${source.doc_id}`} className={`citation ${highlightedSource === source.doc_id ? 'is-highlighted' : ''}`} type="button" data-cite={source.doc_id} title={`View source ${citedIds.indexOf(source.doc_id) + 1}`} onMouseEnter={() => setHighlightedSource(source.doc_id)} onMouseLeave={() => setHighlightedSource(null)} onFocus={() => setHighlightedSource(source.doc_id)} onBlur={() => setHighlightedSource(null)} onClick={() => document.getElementById(`source-${source.doc_id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' })}>
                  <span className="citation-num">{citedIds.indexOf(source.doc_id) + 1}</span>{source.source || 'Source'}, {formatDate(source.published_at)}
                </button>}{' '}
              </span>
            })}
          </div>
          <p className="coverage">{dates.length
            ? `Based on ${sources.length} of ${hits.length} matching articles, published between ${formatDate(dates[0])} and ${formatDate(dates[dates.length - 1])} ${new Date(dates[dates.length - 1]).getUTCFullYear()}.`
            : 'No matching article could support an answer.'}</p>
          <p className="grounding">This answer is generated only from the sources listed here. Follow a source to read the original article.</p>
        </section>
      </div>
      <aside className="sources-panel">
        <h2>Sources <span className="source-count">({sources.length})</span></h2>
        <div className="source-list">
          {sources.map((source, index) => <article className={`source-card ${highlightedSource === source.doc_id ? 'is-highlighted' : ''}`} id={`source-${source.doc_id}`} data-source={source.doc_id} key={source.doc_id} tabIndex={0} role="button" aria-label={`Jump to answer citation ${index + 1}`} onMouseEnter={() => setHighlightedSource(source.doc_id)} onMouseLeave={() => setHighlightedSource(null)} onFocus={() => setHighlightedSource(source.doc_id)} onBlur={() => setHighlightedSource(null)} onClick={() => document.getElementById(`citation-${source.doc_id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' })} onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); document.getElementById(`citation-${source.doc_id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' }) } }}>
            <div className="source-card-meta"><span className="source-number">{index + 1}</span><span className="source-card-name">{source.source || 'Source'}</span>{source.published_at && <time className="source-card-date" dateTime={source.published_at}>{formatDate(source.published_at, true)}</time>}</div>
            <h3>{highlightText(source.title, query)}</h3>
            <p className="source-card-excerpt">{highlightText(shortText(source.content, 170), query)}</p>
          </article>)}
        </div>
      </aside>
    </div>
  )
}
