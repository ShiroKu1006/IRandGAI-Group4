import type { QaResponse } from './api.ts'
import { toSafeHref } from './safeHref.ts'

export default function QaResult({ response }: { response: QaResponse }) {
  const { status, answer, citations, sources } = response

  return (
    <div className="qa-result">
      {status === 'no_match' && <p className="message">找不到與這個問題相關的文件。</p>}
      {status === 'insufficient_evidence' && (
        <p className="message message-warning">找到相關文件，但證據不足以回答。</p>
      )}
      {answer && <p className="qa-answer">{answer}</p>}
      {citations.status === 'invalid' && (
        <p className="message message-warning">回答含無效引用 {citations.invalid_ids.join('、')}。</p>
      )}
      {status === 'answered' && citations.status === 'missing' && (
        <p className="message message-warning">這個回答缺少來源引用。</p>
      )}
      {sources.length > 0 && (
        <div className="qa-sources">
          <h2>來源</h2>
          <ul>
            {sources.map((source) => {
              const href = toSafeHref(source.url)
              const label = `[${source.citation_id}] ${source.title}`
              return (
                <li key={source.citation_id}>
                  {href ? <a href={href} target="_blank" rel="noopener noreferrer">{label}</a> : label}
                </li>
              )
            })}
          </ul>
        </div>
      )}
    </div>
  )
}
