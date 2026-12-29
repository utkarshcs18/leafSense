import React from 'react'
import ReactMarkdown from 'react-markdown'

const CITATION_REGEX = /(\[[A-Za-z0-9_-]+\])/g

function renderWithCitations(children) {
  return React.Children.map(children, (child) => {
    if (typeof child !== 'string') return child
    const parts = child.split(CITATION_REGEX)
    return parts.map((part, idx) => {
      if (/^\[[A-Za-z0-9_-]+\]$/.test(part)) {
        return (
          <span
            key={idx}
            className="inline-flex items-center px-1.5 py-0.5 mx-0.5 rounded-md text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200/80 align-baseline"
          >
            {part}
          </span>
        )
      }
      return part
    })
  })
}

export default function AdviceMarkdown({ content }) {
  if (!content) return null

  return (
    <div className="space-y-3 text-[14.5px] leading-relaxed text-slate-700">
      <ReactMarkdown
        components={{
          h1: ({ children }) => (
            <h3 className="text-base font-bold text-slate-900 pt-2 pb-1.5 border-b border-slate-200/70">
              {renderWithCitations(children)}
            </h3>
          ),
          h2: ({ children }) => (
            <h4 className="text-[15px] font-bold text-slate-900 pt-2">
              {renderWithCitations(children)}
            </h4>
          ),
          h3: ({ children }) => (
            <h5 className="text-sm font-semibold text-emerald-800 pt-1.5">
              {renderWithCitations(children)}
            </h5>
          ),
          p: ({ children }) => (
            <p className="text-slate-700 leading-7">{renderWithCitations(children)}</p>
          ),
          ul: ({ children }) => (
            <ul className="space-y-2 pl-5 list-disc marker:text-emerald-600">{children}</ul>
          ),
          ol: ({ children }) => (
            <ol className="space-y-2 pl-5 list-decimal marker:text-emerald-700 marker:font-semibold">
              {children}
            </ol>
          ),
          li: ({ children }) => (
            <li className="pl-1 leading-7 text-slate-700">{renderWithCitations(children)}</li>
          ),
          strong: ({ children }) => (
            <strong className="font-semibold text-slate-900">{renderWithCitations(children)}</strong>
          ),
          em: ({ children }) => <em className="italic text-slate-700">{children}</em>,
          blockquote: ({ children }) => (
            <blockquote className="border-l-4 border-emerald-500 bg-emerald-50/60 pl-4 pr-3 py-2.5 rounded-r-xl text-slate-700 text-sm">
              {children}
            </blockquote>
          ),
          code: ({ children }) => (
            <code className="px-1.5 py-0.5 rounded-md bg-slate-100 text-slate-800 font-mono text-xs">
              {children}
            </code>
          ),
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  )
}
