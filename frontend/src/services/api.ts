import type { ArticleDocument, ArticleHit, AnswerSentence } from '../types'
import { mockAnswer, mockArticles } from './mockData'

interface SearchApiResponse {
  results: Array<ArticleHit | (ArticleDocument & { score?: number })>
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') ?? ''
const USE_MOCK_DATA = import.meta.env.VITE_USE_MOCK_DATA !== 'false'

function terms(text: string): string[] {
  return [...new Set(text.toLocaleLowerCase().match(/[\p{L}\p{N}]+/gu) ?? [])]
}

export function fromDoc(value: ArticleDocument): ArticleDocument {
  return {
    doc_id: value.doc_id,
    source_row_number: value.source_row_number,
    title: value.title,
    content: value.content,
    published_at: value.published_at ?? null,
    url: value.url ?? null,
    source: value.source ?? null,
    word_count: value.word_count ?? null,
    quality_score: value.quality_score ?? null,
    content_hash: value.content_hash ?? null,
    bias_analysis: value.bias_analysis ?? null,
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  if (!API_BASE_URL) {
    throw new Error('Set VITE_API_BASE_URL before switching off mock data.')
  }
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  if (!response.ok) {
    const detail = await response.text().catch(() => '')
    throw new Error(detail || `Backend request failed (${response.status}).`)
  }
  return response.json() as Promise<T>
}

function mockSearch(query: string): ArticleHit[] {
  const queryTerms = terms(query).filter((term) => term.length > 1)
  return mockArticles
    .map((article) => {
      const title = article.title.toLocaleLowerCase()
      const content = article.content.toLocaleLowerCase()
      const score = queryTerms.reduce((total, term) => {
        const titleHits = title.includes(term) ? 3 : 0
        const contentHits = content.split(term).length - 1
        return total + titleHits + Math.min(contentHits, 5) * 0.45
      }, 0)
      const recencyScore = Date.parse(article.published_at ?? '') / 1e13
      return { article, rawScore: queryTerms.length ? score : recencyScore }
    })
    .filter(({ rawScore }) => queryTerms.length === 0 || rawScore > 0)
    .sort((left, right) => right.rawScore - left.rawScore)
    .map(({ article, rawScore }, index) => ({
      article: fromDoc(article),
      score: queryTerms.length ? Math.min(1, rawScore / (4 + queryTerms.length * 1.2)) : rawScore,
      rank: index + 1,
    }))
}

/**
 * Expected backend contract: GET /search?query=...&top_k=...
 * Keep this adapter aligned with the API schema issue before enabling API mode.
 */
export async function searchAPI(query: string, topK = 10): Promise<ArticleHit[]> {
  if (USE_MOCK_DATA) return mockSearch(query).slice(0, topK)
  const params = new URLSearchParams({ query, top_k: String(topK) })
  const payload = await request<SearchApiResponse>(`/search?${params.toString()}`)
  return payload.results.map((item, index) => {
    if ('article' in item) return { ...item, article: fromDoc(item.article), rank: item.rank ?? index + 1 }
    return { article: fromDoc(item), score: item.score ?? 0, rank: index + 1 }
  })
}

/** Expected backend contract: POST /rag with { question, top_k }. */
export async function ragAPI(question: string, hits: ArticleHit[], topK = 3): Promise<AnswerSentence[]> {
  if (USE_MOCK_DATA) {
    await new Promise((resolve) => window.setTimeout(resolve, 700))
    const hitIds = new Set(hits.map((hit) => hit.article.doc_id))
    const answer = mockAnswer.filter((sentence) => sentence.cite && hitIds.has(sentence.cite)).slice(0, topK)
    if (answer.length) return answer
    return [{ text: `I could not find a matching article that supports an answer about "${question}". Try a broader question or search the collection.` }]
  }
  const payload = await request<AnswerSentence[] | { answer: AnswerSentence[] }>('/rag', {
    method: 'POST',
    body: JSON.stringify({ question, top_k: topK }),
  })
  const sentences = Array.isArray(payload) ? payload : payload.answer
  return sentences.map((sentence) => ({ text: sentence.text, cite: sentence.cite ?? null }))
}

/** Similar-article API is not in the current backend contract; mock mode supplies local examples. */
export function relatedAPI(document: ArticleDocument): ArticleDocument[] {
  if (!USE_MOCK_DATA) return []
  const queryTerms = terms(document.title)
  return mockArticles
    .filter((article) => article.doc_id !== document.doc_id)
    .map((article) => ({
      article,
      overlap: queryTerms.filter((term) => `${article.title} ${article.content}`.toLocaleLowerCase().includes(term)).length,
    }))
    .sort((left, right) => right.overlap - left.overlap || Date.parse(right.article.published_at ?? '') - Date.parse(left.article.published_at ?? ''))
    .slice(0, 3)
    .map(({ article }) => fromDoc(article))
}

export const usesMockData = USE_MOCK_DATA
