import type { ArticleHit } from '../types'
import { formatDate, shortText } from '../utils'

interface ArticleCardProps {
  hit: ArticleHit
  onOpen: (hit: ArticleHit) => void
}

export function ArticleCard({ hit, onOpen }: ArticleCardProps) {
  const { article } = hit
  return (
    <a className="article-card" href={`#doc-${article.source_row_number ?? article.doc_id}`} onClick={(event) => { event.preventDefault(); onOpen(hit) }}>
      <div className="card-meta">
        <span className="source"><span className="avatar">{(article.source || '?').slice(0, 1).toUpperCase()}</span>{article.source || 'Unknown source'}</span>
        {article.published_at && <time className="date" dateTime={article.published_at}>{formatDate(article.published_at, true)}</time>}
      </div>
      <h2 className="article-title">{article.title}</h2>
      <p className="excerpt">{shortText(article.content, 230)}</p>
    </a>
  )
}
