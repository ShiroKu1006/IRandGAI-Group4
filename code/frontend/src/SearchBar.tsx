import { useState } from 'react'

type SearchBarProps = {
  loading: boolean
  questionMode: boolean
  onSearch: (query: string) => void
}

export default function SearchBar({ loading, questionMode, onSearch }: SearchBarProps) {
  const [value, setValue] = useState('')
  const submitLabel = questionMode ? '提問' : '搜尋'

  return (
    <form
      className="search-bar"
      role={questionMode ? undefined : 'search'}
      onSubmit={(event) => {
        event.preventDefault()
        onSearch(value)
      }}
    >
      <input
        type={questionMode ? 'text' : 'search'}
        value={value}
        onChange={(event) => setValue(event.target.value)}
        placeholder={questionMode ? '例如：VACUUM 如何處理失效資料列？' : '輸入關鍵字，例如 inverted index'}
        aria-label={questionMode ? 'PostgreSQL 問題' : '搜尋關鍵字'}
        autoFocus
      />
      <button type="submit" disabled={loading}>
        {loading ? `${submitLabel}中…` : submitLabel}
      </button>
    </form>
  )
}
