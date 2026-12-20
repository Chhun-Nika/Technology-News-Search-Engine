import type { ArticleDocument } from '../types'
import { formatDate, highlightText, safeExternalUrl } from '../utils'

interface ArticleDetailProps {
  article: ArticleDocument
  query: string
  onBack: () => void
}

export function ArticleDetail({ article, query, onBack }: ArticleDetailProps) {
  const href = safeExternalUrl(article.url)

  return (
    <div className="detail-layout">
      <button className="back-button" type="button" onClick={onBack}>&lt;- Back to results</button>
      <article className="detail-card">
        <h1 className="detail-title">{highlightText(article.title, query)}</h1>
        {article.published_at && <p className="detail-published">Published {formatDate(article.published_at, true)}</p>}
        <div className="detail-content">{highlightText(article.content, query)}</div>
        {href && <a className="primary original-link" href={href} target="_blank" rel="noopener noreferrer">Read the original article</a>}
      </article>
    </div>
  )
}
