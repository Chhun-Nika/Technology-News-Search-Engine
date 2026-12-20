export type SearchMode = 'search' | 'ask'

export interface ArticleDocument {
  doc_id: string
  source_row_number?: number
  title: string
  content: string
  published_at?: string | null
  url?: string | null
  source?: string | null
  word_count?: number | null
  quality_score?: number | null
  content_hash?: string | null
  bias_analysis?: string | Record<string, unknown> | null
}

export interface ArticleHit {
  article: ArticleDocument
  score: number
  rank?: number
}

export interface AnswerSentence {
  text: string
  cite?: string | null
}
