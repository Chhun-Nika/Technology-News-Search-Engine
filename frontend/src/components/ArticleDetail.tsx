import type { ArticleDocument } from '../types'
import { formatDate, safeExternalUrl } from '../utils'

interface ArticleDetailProps {
  article: ArticleDocument
  onBack: () => void
}

export function ArticleDetail({ article, onBack }: ArticleDetailProps) {
  const href = safeExternalUrl(article.url)

  return (
    <div className="detail-layout">
      <button className="back-button" type="button" onClick={onBack}>&lt;- Back to results</button>
      <article className="detail-card">
        <h1 className="detail-title">{article.title}</h1>
        {article.published_at && <p className="detail-published">Published {formatDate(article.published_at, true)}</p>}
        <div className="detail-content">{article.content}</div>
        {href && <a className="primary original-link" href={href} target="_blank" rel="noopener noreferrer">Read the original article</a>}
      </article>
    </div>
  )
}
