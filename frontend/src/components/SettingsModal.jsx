import { useEffect, useState } from 'react'
import { CheckCircle2, Eye, EyeOff, KeyRound, ShieldAlert, X } from 'lucide-react'
import { CUSTOM_BASE_URL_PRESETS, PROVIDERS } from '../constants'

export default function SettingsModal({
  isOpen,
  onClose,
  provider,
  model,
  baseUrl,
  apiKeys,
  onSave,
}) {
  const [draftProvider, setDraftProvider] = useState(provider)
  const [draftModel, setDraftModel] = useState(model)
  const [draftBaseUrl, setDraftBaseUrl] = useState(baseUrl)
  const [draftKeys, setDraftKeys] = useState(apiKeys)
  const [showKey, setShowKey] = useState(false)

  useEffect(() => {
    if (isOpen) {
      setDraftProvider(provider)
      setDraftModel(model)
      setDraftBaseUrl(baseUrl)
      setDraftKeys(apiKeys)
      setShowKey(false)
    }
  }, [isOpen, provider, model, baseUrl, apiKeys])

  if (!isOpen) return null

  const activeProviderMeta = PROVIDERS.find((p) => p.id === draftProvider) || PROVIDERS[0]
  const currentKey = draftKeys[draftProvider] || ''
  const hasKey = Boolean(currentKey.trim())

  const handleSelectProvider = (nextId) => {
    setDraftProvider(nextId)
    const found = PROVIDERS.find((p) => p.id === nextId)
    if (found && found.models.length > 0) {
      setDraftModel(found.models[0].id)
    }
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    onSave({
      provider: draftProvider,
      model: draftModel.trim() || activeProviderMeta.models[0].id,
      baseUrl: draftBaseUrl.trim(),
      apiKeys: draftKeys,
    })
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="w-full max-w-lg max-h-[90vh] overflow-y-auto bg-white rounded-3xl border border-slate-200/80 shadow-2xl animate-in fade-in zoom-in-95 duration-150"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="px-4 sm:px-6 pt-5 pb-4 flex items-center justify-between sticky top-0 bg-white/95 backdrop-blur-sm z-10 border-b border-slate-100">
          <div className="flex items-center gap-2.5">
            <KeyRound className="w-5 h-5 text-emerald-600" />
            <h2 className="text-lg font-bold text-slate-900 tracking-tight">
              BYOK Provider Settings
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close settings"
            className="w-8 h-8 rounded-full flex items-center justify-center text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="px-4 sm:px-6 pb-6 pt-4 space-y-5">
          {/* Amber Notice Banner */}
          <div className="rounded-2xl border border-amber-200 bg-amber-50/90 px-4 py-3 flex items-start gap-2.5 text-xs leading-relaxed text-amber-900">
            <ShieldAlert className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
            <p>
              <span className="font-semibold">Choose one provider:</span> Select OpenAI, Gemini,
              Anthropic, or Custom below and enter that provider&apos;s API key. Your key is held in
              React memory only and cleared on reload.
            </p>
          </div>

          {/* Provider Horizontal Pills */}
          <div className="space-y-2">
            <label className="block text-sm font-semibold text-slate-800">Provider</label>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {PROVIDERS.map((item) => {
                const isSelected = item.id === draftProvider
                const shortName =
                  item.id === 'openai'
                    ? 'OpenAI'
                    : item.id === 'gemini'
                      ? 'Gemini'
                      : item.id === 'anthropic'
                        ? 'Anthropic'
                        : 'Custom'

                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => handleSelectProvider(item.id)}
                    className={`py-2.5 px-2 rounded-2xl text-xs sm:text-sm font-medium border transition-all ${
                      isSelected
                        ? 'border-emerald-600 text-emerald-700 bg-emerald-50/40 ring-1 ring-emerald-600/20'
                        : 'border-slate-200 text-slate-600 bg-white hover:border-slate-300 hover:bg-slate-50'
                    }`}
                  >
                    {shortName}
                  </button>
                )
              })}
            </div>
          </div>

          {/* Model Input + Quick Select Pills */}
          <div className="space-y-2">
            <label className="block text-sm font-semibold text-slate-800">Model</label>
            <input
              type="text"
              value={draftModel}
              onChange={(e) => setDraftModel(e.target.value)}
              placeholder={activeProviderMeta.models[0].id}
              className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500/30 focus:border-emerald-500 transition"
            />
            <div className="flex flex-wrap gap-1.5 pt-0.5">
              {activeProviderMeta.models.map((m) => (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => setDraftModel(m.id)}
                  className={`px-2.5 py-1 rounded-lg text-[11px] font-medium border transition ${
                    draftModel === m.id
                      ? 'bg-emerald-50 text-emerald-700 border-emerald-300'
                      : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100'
                  }`}
                >
                  {m.id}
                </button>
              ))}
            </div>
          </div>

          {/* Custom Base URL */}
          {draftProvider === 'custom' && (
            <div className="space-y-2">
              <div className="flex items-center justify-between gap-2">
                <label className="block text-sm font-semibold text-slate-800">Base URL</label>
                <div className="flex gap-1.5">
                  {CUSTOM_BASE_URL_PRESETS.map((preset) => (
                    <button
                      key={preset.label}
                      type="button"
                      onClick={() => setDraftBaseUrl(preset.url)}
                      className={`px-2 py-0.5 rounded-md text-[11px] font-medium border transition ${
                        draftBaseUrl === preset.url
                          ? 'bg-emerald-50 text-emerald-700 border-emerald-300'
                          : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-slate-100'
                      }`}
                    >
                      {preset.label}
                    </button>
                  ))}
                </div>
              </div>
              <input
                type="url"
                value={draftBaseUrl}
                onChange={(e) => setDraftBaseUrl(e.target.value)}
                placeholder="https://api.groq.com/openai/v1"
                className="w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-emerald-500/30 focus:border-emerald-500 transition"
              />
            </div>
          )}

          {/* API Key */}
          <div className="space-y-2">
            <label className="block text-sm font-semibold text-slate-800">
              API Key <span className="font-normal text-slate-400">(session memory only)</span>
            </label>
            <div className="relative">
              <input
                type={showKey ? 'text' : 'password'}
                value={currentKey}
                onChange={(e) =>
                  setDraftKeys((prev) => ({ ...prev, [draftProvider]: e.target.value }))
                }
                placeholder="Paste your provider API key..."
                autoComplete="off"
                className="w-full rounded-2xl border border-slate-200 bg-white pl-4 pr-11 py-3 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-emerald-500/30 focus:border-emerald-500 transition"
              />
              <button
                type="button"
                onClick={() => setShowKey((prev) => !prev)}
                aria-label={showKey ? 'Hide API key' : 'Show API key'}
                className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700"
              >
                {showKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          {/* Footer */}
          <div className="pt-2 flex items-center justify-between gap-3">
            <div className="flex items-center gap-1.5 text-xs font-medium text-slate-500">
              <CheckCircle2
                className={`w-4 h-4 ${hasKey ? 'text-emerald-600' : 'text-emerald-500'}`}
              />
              <span>{hasKey ? 'Key set in memory' : 'No key set'}</span>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2.5 rounded-full text-sm font-medium text-slate-600 hover:text-slate-900 hover:bg-slate-100 transition"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-5 py-2.5 rounded-full bg-slate-900 hover:bg-slate-800 text-white text-sm font-semibold shadow-sm transition"
              >
                Save in Memory
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  )
}
