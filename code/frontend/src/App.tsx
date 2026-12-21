import { useRef, useState } from 'react'
import './App.css'
import { askQuestion, searchDocuments } from './api.ts'
import type { QaResponse, SearchResponse } from './api.ts'
import QaResult from './QaResult.tsx'
import ResultList from './ResultList.tsx'
import SearchBar from './SearchBar.tsx'

type Mode = 'search' | 'qa'

type QueryState =
  | { status: 'idle' }
  | { status: 'empty' }
  | { status: 'loading' }
  | { status: 'search_done'; response: SearchResponse }
  | { status: 'qa_done'; response: QaResponse }
  | { status: 'error'; message: string }

export default function App() {
  const [mode, setMode] = useState<Mode>('search')
  const [state, setState] = useState<QueryState>({ status: 'idle' })
  const [indexedCount, setIndexedCount] = useState<number | null>(null)
  const abortRef = useRef<AbortController | null>(null)

  function changeMode(nextMode: Mode) {
    if (mode === nextMode) return
    abortRef.current?.abort()
    setMode(nextMode)
    setState({ status: 'idle' })
  }

  async function handleSubmit(rawQuery: string) {
    abortRef.current?.abort()
    const query = rawQuery.trim()
    if (!query) {
      setState({ status: 'empty' })
      return
    }

    const controller = new AbortController()
    abortRef.current = controller
    setState({ status: 'loading' })

    try {
      if (mode === 'qa') {
        const response = await askQuestion(rawQuery, controller.signal)
        if (!controller.signal.aborted) setState({ status: 'qa_done', response })
        return
      }

      const response = await searchDocuments(query, controller.signal)
      if (controller.signal.aborted) return
      // 已索引頁數來自搜尋回應的 indexed_count（後端沒有獨立的 stats 端點）
      setIndexedCount(response.indexedCount)
      setState({ status: 'search_done', response })
    } catch (error) {
      if (controller.signal.aborted) return
      const message = error instanceof Error ? error.message : '未知錯誤'
      setState({ status: 'error', message })
    }
  }

  return (
    <main className="app">
      <header className="app-header">
        <h1>Web Search Engine</h1>
        <p className="app-subtitle">
          {indexedCount === null
            ? '小型主題式搜尋引擎'
            : `已索引 ${indexedCount} 個網頁`}
        </p>
      </header>

      <div className="query-modes" role="group" aria-label="查詢模式">
        <button type="button" aria-pressed={mode === 'search'} onClick={() => changeMode('search')}>
          關鍵字搜尋
        </button>
        <button type="button" aria-pressed={mode === 'qa'} onClick={() => changeMode('qa')}>
          文件問答
        </button>
      </div>

      <SearchBar questionMode={mode === 'qa'} loading={state.status === 'loading'} onSearch={handleSubmit} />

      <section className="app-content" aria-live="polite">
        {state.status === 'idle' && (
          <p className="message">
            {mode === 'qa' ? '輸入關於 PostgreSQL 的問題。' : '輸入關鍵字開始搜尋。'}
          </p>
        )}
        {state.status === 'empty' && (
          <p className="message message-warning">
            {mode === 'qa' ? '請輸入要查詢的問題。' : '請輸入至少一個關鍵字。'}
          </p>
        )}
        {state.status === 'loading' && (
          <p className="message">{mode === 'qa' ? '正在查找文件並產生答案…' : '搜尋中…'}</p>
        )}
        {state.status === 'error' && (
          <p className="message message-error">
            {mode === 'qa' ? '問答失敗' : '搜尋失敗'}：{state.message}
          </p>
        )}
        {state.status === 'search_done' && (
          <>
            <p className="summary">
              「{state.response.query}」共 {state.response.results.length} 筆結果
              （從 {state.response.indexedCount} 個已索引網頁中）
            </p>
            {state.response.results.length === 0 ? (
              <p className="message">
                找不到符合「{state.response.query}」的結果，請換個關鍵字再試試。
              </p>
            ) : (
              <ResultList results={state.response.results} />
            )}
          </>
        )}
        {state.status === 'qa_done' && <QaResult response={state.response} />}
      </section>
    </main>
  )
}
