import { useCallback, useEffect, useRef, useState } from 'react'
import type { ArticleDocument, ArticleHit, RagResponse, RetrievalMethod, SearchMode } from '../types'
import { ragAPI, searchAPI, usesMockData } from '../services/api'
import { ArticleCard } from '../components/ArticleCard'
import { ArticleDetail } from '../components/ArticleDetail'
import { RagAnswer, RetrievalProgress } from '../components/RagAnswer'
import { SearchHero } from '../components/SearchHero'
import { SiteHeader } from '../components/SiteHeader'
import { formatDate } from '../utils'

const retrievalMethodLabels: Record<RetrievalMethod, string> = {
  bm25: 'BM25',
  tfidf: 'TF-IDF',
  dense: 'Dense',
  hybrid: 'Hybrid',
}

export function SearchPage() {
  const [mode, setMode] = useState<SearchMode>('search')
  const [retrievalMethod, setRetrievalMethod] = useState<RetrievalMethod>('hybrid')
  const [theme, setTheme] = useState<'light' | 'dark'>(() => window.localStorage.getItem('technews-theme') === 'dark' ? 'dark' : 'light')
  const [hasSearched, setHasSearched] = useState(false)
  const [query, setQuery] = useState('')
  const [activeQuery, setActiveQuery] = useState('')
  const [hits, setHits] = useState<ArticleHit[]>([])
  const [ragResponse, setRagResponse] = useState<RagResponse | null>(null)
  const [detail, setDetail] = useState<ArticleDocument | null>(null)
  const [loading, setLoading] = useState(false)
  const [ragStage, setRagStage] = useState(-1)
  const [error, setError] = useState('')
  const requestId = useRef(0)
  const articleCache = useRef(new Map<string, ArticleDocument>())
  const scrollPosition = useRef(0)

  const rememberHits = useCallback((newHits: ArticleHit[]) => {
    newHits.forEach((hit) => articleCache.current.set(hit.article.doc_id, hit.article))
    setHits(newHits)
  }, [])

  const loadSearch = useCallback(async (searchQuery: string) => {
    const id = ++requestId.current
    setHasSearched(true)
    setQuery(searchQuery)
    setActiveQuery(searchQuery)
    setMode('search')
    setLoading(true)
    setError('')
    setRagResponse(null)
    setRagStage(-1)
    try {
      const results = await searchAPI(searchQuery, 10, retrievalMethod)
      if (id !== requestId.current) return
      rememberHits(results)
    } catch (reason) {
      if (id !== requestId.current) return
      setError(reason instanceof Error ? reason.message : 'Could not load search results.')
      rememberHits([])
    } finally {
      if (id === requestId.current) setLoading(false)
    }
  }, [rememberHits, retrievalMethod])

  const askQuestion = useCallback(async (question: string) => {
    const trimmedQuestion = question.trim()
    if (!trimmedQuestion) return
    const id = ++requestId.current
    setHasSearched(true)
    setQuery(trimmedQuestion)
    setActiveQuery(trimmedQuestion)
    setMode('ask')
    setLoading(true)
    setError('')
    setRagResponse(null)
    setHits([])
    setRagStage(0)
    try {
      const response = await ragAPI(trimmedQuestion, 3)
      if (id !== requestId.current) return
      setRagResponse(response)
      setRagStage(4)
    } catch (reason) {
      if (id !== requestId.current) return
      setError(reason instanceof Error ? reason.message : 'Could not generate an answer.')
    } finally {
      if (id === requestId.current) setLoading(false)
    }
  }, [])

  useEffect(() => {
    function onPopState(event: PopStateEvent) {
      const articleId = event.state?.articleId as string | undefined
      if (articleId) {
        const article = articleCache.current.get(articleId)
        if (article) {
          setDetail(article)
          window.scrollTo(0, 0)
          return
        }
      }
      setDetail(null)
      window.requestAnimationFrame(() => window.scrollTo(0, event.state?.scrollY ?? scrollPosition.current))
    }
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape' && history.state?.articleId) history.back()
    }
    window.addEventListener('popstate', onPopState)
    window.addEventListener('keydown', onKeyDown)
    return () => {
      window.removeEventListener('popstate', onPopState)
      window.removeEventListener('keydown', onKeyDown)
    }
  }, [])

  useEffect(() => {
    window.localStorage.setItem('technews-theme', theme)
    document.documentElement.dataset.theme = theme
    document.documentElement.style.colorScheme = theme
  }, [theme])

  function changeMode(nextMode: SearchMode) {
    ++requestId.current
    setMode(nextMode)
    setHasSearched(false)
    setQuery('')
    setHits([])
    setActiveQuery('')
    setRagResponse(null)
    setError('')
    setLoading(false)
    setRagStage(-1)
  }

  function submit(value: string) {
    if (mode === 'ask') void askQuestion(value)
    else void loadSearch(value)
  }

  function openArticle(article: ArticleDocument) {
    articleCache.current.set(article.doc_id, article)
    scrollPosition.current = window.scrollY
    history.replaceState({ ...history.state, scrollY: scrollPosition.current }, '')
    history.pushState({ articleId: article.doc_id }, '', `#doc-${article.source_row_number ?? article.doc_id}`)
    setDetail(article)
    window.scrollTo(0, 0)
  }

  function backToResults() {
    if (history.state?.articleId) history.back()
    else setDetail(null)
  }

  function returnHome() {
    ++requestId.current
    setMode('search')
    setHasSearched(false)
    setQuery('')
    setActiveQuery('')
    setHits([])
    setRagResponse(null)
    setDetail(null)
    setLoading(false)
    setRagStage(-1)
    setError('')
    history.pushState({}, '', '#home')
    window.scrollTo(0, 0)
  }

  const latestRange = hits.map((hit) => hit.article.published_at).filter((date): date is string => Boolean(date)).sort()
  const resultCaption = activeQuery
    ? `${hits.length} article${hits.length === 1 ? '' : 's'} found for "${activeQuery}"`
    : `Latest articles${latestRange.length ? ` | ${formatDate(latestRange[latestRange.length - 1], true)} and earlier` : ''} | ${hits.length} results`

  return (
    <div className="app" data-theme={theme}>
      <div className="container">
        <SiteHeader onHome={returnHome} theme={theme} onThemeChange={setTheme} />
        {detail ? (
          <main>
            <ArticleDetail article={detail} onBack={backToResults} />
          </main>
        ) : (
          <main>
            <SearchHero mode={mode} retrievalMethod={retrievalMethod} query={query} showExamples onModeChange={changeMode} onRetrievalMethodChange={setRetrievalMethod} onQueryChange={setQuery} onSubmit={submit} />
            {mode === 'search' ? (
              hasSearched && <section className="results" aria-live="polite">
                <p className="countline">{loading ? `Searching for “${activeQuery}”…` : `${resultCaption} · ${retrievalMethodLabels[retrievalMethod]}`}</p>
                {usesMockData && !loading && <p className="mock-mode-note">Mock mode is on; switch it off in frontend/.env to compare live retrieval methods.</p>}
                {loading ? <div className="search-loading" role="status"><span className="spinner" aria-hidden="true" />Searching the article collection</div>
                  : error ? <div className="empty"><h2>Search is unavailable.</h2><p>{error}</p></div>
                    : hits.length ? <div className="article-list">{hits.map((hit) => <ArticleCard key={hit.article.doc_id} hit={hit} onOpen={(selected) => openArticle(selected.article)} />)}</div>
                      : <div className="empty"><h2>No articles match.</h2><p>Try fewer words or a broader topic.</p></div>}
              </section>
            ) : (
              hasSearched && query.trim() ? (
                <section className="results" aria-live="polite">
                  <>
                    {(loading || ragResponse) && <RetrievalProgress stage={loading ? ragStage : 4} resultCount={ragResponse?.sources.length ?? 0} />}
                    {error ? <div className="empty"><h2>Could not generate an answer.</h2><p>{error}</p></div>
                      : ragResponse && <RagAnswer response={ragResponse} />}
                  </>
                </section>
              ) : null
            )}
          </main>
        )}
      </div>
    </div>
  )
}
