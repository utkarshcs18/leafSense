import { useEffect, useRef, useState } from 'react'
import {
  AlertTriangle,
  BookOpen,
  Camera,
  CheckCircle2,
  Columns2,
  Eye,
  ExternalLink,
  HelpCircle,
  Home,
  Image as ImageIcon,
  KeyRound,
  Leaf,
  Loader2,
  RefreshCw,
  Settings,
  Sparkles,
  Upload,
  X,
} from 'lucide-react'

/** Downscale large phone camera photos (max 1024px) before upload to save mobile bandwidth. */
async function compressImageForUpload(file, maxEdge = 1024) {
  if (!file.type.startsWith('image/')) return file
  const bitmap = await createImageBitmap(file)
  const { width, height } = bitmap
  if (Math.max(width, height) <= maxEdge && file.size <= 1.5 * 1024 * 1024) {
    bitmap.close()
    return file
  }
  const scale = Math.min(1, maxEdge / Math.max(width, height))
  const canvas = document.createElement('canvas')
  canvas.width = Math.round(width * scale)
  canvas.height = Math.round(height * scale)
  const ctx = canvas.getContext('2d')
  ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height)
  bitmap.close()

  const blob = await new Promise((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.88))
  if (!blob) return file
  return new File([blob], file.name.replace(/\.[^.]+$/, '.jpg'), { type: 'image/jpeg' })
}
import AdviceMarkdown from './components/AdviceMarkdown'
import SettingsModal from './components/SettingsModal'
import { API_BASE, CLASS_LABELS, PROVIDERS, UI_TEXT } from './constants'

export default function App() {
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [language, setLanguage] = useState('en')

  const [previewUrl, setPreviewUrl] = useState('')
  const [fileName, setFileName] = useState('')
  const [prediction, setPrediction] = useState(null)
  const [predicting, setPredicting] = useState(false)
  const [predictError, setPredictError] = useState('')
  const [viewMode, setViewMode] = useState('both') // 'both' | 'heatmap' | 'original'

  // BYOK state kept strictly in React memory only (never localStorage/sessionStorage)
  const [provider, setProvider] = useState('gemini')
  const [model, setModel] = useState(PROVIDERS[0].models[0].id)
  const [baseUrl, setBaseUrl] = useState('https://api.groq.com/openai/v1')
  const [apiKeys, setApiKeys] = useState({
    gemini: '',
    openai: '',
    anthropic: '',
    custom: '',
  })

  const [explanation, setExplanation] = useState(null)
  const [explaining, setExplaining] = useState(false)
  const [explainError, setExplainError] = useState('')

  const fileInputRef = useRef(null)
  const t = UI_TEXT[language]
  const activeKey = (apiKeys[provider] || '').trim()

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl)
    }
  }, [previewUrl])

  const fetchExplanation = async (
    disease,
    lang,
    keyOverride = activeKey,
    providerOverride = provider,
    modelOverride = model,
    baseUrlOverride = baseUrl
  ) => {
    setExplaining(true)
    setExplainError('')
    try {
      const headers = { 'Content-Type': 'application/json' }
      if (keyOverride) {
        headers['X-LLM-Key'] = keyOverride
      }
      const res = await fetch(`${API_BASE}/explain`, {
        method: 'POST',
        headers,
        body: JSON.stringify({
          disease,
          language: lang,
          provider: providerOverride,
          model: modelOverride.trim() || undefined,
          base_url: providerOverride === 'custom' ? baseUrlOverride.trim() || undefined : undefined,
        }),
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || 'Failed to load explanation.')
      }
      setExplanation(data)
    } catch (err) {
      setExplainError(err.message || 'Could not generate advice.')
    } finally {
      setExplaining(false)
    }
  }

  useEffect(() => {
    if (prediction && prediction.quality_ok) {
      fetchExplanation(prediction.disease, language, activeKey)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [language])

  const handleFile = async (file) => {
    if (!file) return
    if (previewUrl) URL.revokeObjectURL(previewUrl)
    const objUrl = URL.createObjectURL(file)
    setPreviewUrl(objUrl)
    setFileName(file.name)
    setPrediction(null)
    setExplanation(null)
    setPredictError('')
    setExplainError('')
    setPredicting(true)

    try {
      const uploadFile = await compressImageForUpload(file)
      const formData = new FormData()
      formData.append('file', uploadFile)
      const res = await fetch(`${API_BASE}/predict`, {
        method: 'POST',
        body: formData,
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || 'Prediction failed.')
      }
      setPrediction(data)
      setViewMode(data.heatmap ? 'both' : 'original')

      if (data.quality_ok) {
        await fetchExplanation(data.disease, language, activeKey)
      }
    } catch (err) {
      setPredictError(err.message || 'Could not connect to backend.')
    } finally {
      setPredicting(false)
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    const file = e.dataTransfer.files?.[0]
    if (file) handleFile(file)
  }

  const handleReset = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl)
    setPreviewUrl('')
    setFileName('')
    setPrediction(null)
    setExplanation(null)
    setPredictError('')
    setExplainError('')
    if (fileInputRef.current) fileInputRef.current.value = ''
  }

  const handleSaveSettings = ({
    provider: nextProvider,
    model: nextModel,
    baseUrl: nextBaseUrl,
    apiKeys: nextApiKeys,
  }) => {
    setProvider(nextProvider)
    setModel(nextModel)
    setBaseUrl(nextBaseUrl)
    setApiKeys(nextApiKeys)
    setSettingsOpen(false)

    const nextKey = (nextApiKeys[nextProvider] || '').trim()
    if (prediction && prediction.quality_ok) {
      fetchExplanation(
        prediction.disease,
        language,
        nextKey,
        nextProvider,
        nextModel,
        nextBaseUrl
      )
    }
  }

  const diseaseMeta = prediction ? CLASS_LABELS[prediction.disease] || CLASS_LABELS.not_sure : null
  const confidencePct = prediction ? Math.round(prediction.confidence * 100) : 0

  return (
    <div className="min-h-screen flex flex-col bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-emerald-50/70 via-slate-50 to-slate-50 text-slate-900">
      {/* Sleek Frosted Navbar */}
      <header className="sticky top-0 z-30 bg-white/80 backdrop-blur-xl border-b border-slate-200/80">
        <div className="w-full px-3 sm:px-8 h-14 sm:h-16 flex items-center justify-between gap-2 sm:gap-4">
          {/* Extreme Left: Brand */}
          <button
            type="button"
            onClick={handleReset}
            className="flex items-center gap-2 sm:gap-3 text-left group shrink-0"
          >
            <div className="w-8 h-8 sm:w-9 sm:h-9 rounded-xl bg-slate-900 text-emerald-400 flex items-center justify-center shadow-sm group-hover:bg-emerald-600 group-hover:text-white transition-colors">
              <Leaf className="w-4 h-4 sm:w-5 sm:h-5" />
            </div>
            <span className="font-bold text-base sm:text-lg tracking-tight text-slate-900">LeafSense</span>
          </button>

          {/* Extreme Right: Home, Settings, Language */}
          <div className="flex items-center gap-1.5 sm:gap-3 shrink-0">
            <button
              type="button"
              onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
              aria-label={t.navHome}
              className="inline-flex items-center gap-1.5 px-2.5 sm:px-3.5 py-1.5 sm:py-2 rounded-full text-xs font-semibold bg-slate-900 text-white shadow-sm hover:bg-slate-800 transition"
            >
              <Home className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">{t.navHome}</span>
            </button>

            <button
              type="button"
              onClick={() => setSettingsOpen(true)}
              aria-label={t.navSettings}
              className="inline-flex items-center gap-1.5 px-2.5 sm:px-3.5 py-1.5 sm:py-2 rounded-full text-xs font-semibold border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 hover:border-slate-300 shadow-sm transition"
            >
              <Settings className="w-3.5 h-3.5 text-slate-500" />
              <span className="hidden xs:inline sm:inline">{t.navSettings}</span>
              <span
                className={`w-2 h-2 rounded-full ${
                  activeKey ? 'bg-emerald-500' : 'bg-slate-300'
                }`}
                title={activeKey ? 'API key configured' : 'No API key set'}
              />
            </button>

            <div className="inline-flex rounded-full border border-slate-200 bg-slate-100/90 p-0.5">
              <button
                type="button"
                onClick={() => setLanguage('en')}
                className={`px-2.5 py-1 text-[11px] font-semibold rounded-full transition ${
                  language === 'en'
                    ? 'bg-white text-slate-900 shadow-sm'
                    : 'text-slate-500 hover:text-slate-900'
                }`}
              >
                EN
              </button>
              <button
                type="button"
                onClick={() => setLanguage('hi')}
                className={`px-2.5 py-1 text-[11px] font-semibold rounded-full transition ${
                  language === 'hi'
                    ? 'bg-white text-slate-900 shadow-sm'
                    : 'text-slate-500 hover:text-slate-900'
                }`}
              >
                हिंदी
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-8 space-y-6">
        {/* Upload Zone: Full Hero when idle, Compact Bar when image is loaded */}
        {!previewUrl ? (
          <section className="bg-white rounded-3xl border border-slate-200/80 shadow-[0_1px_3px_rgba(15,23,42,0.04),0_12px_32px_rgba(15,23,42,0.04)] p-6 sm:p-10">
            <div className="max-w-2xl mx-auto text-center space-y-3 mb-7">
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200/80">
                <Sparkles className="w-3.5 h-3.5" />
                Visual CAM + Cited Guidance
              </span>
              <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900">
                {t.uploadTitle}
              </h1>
              <p className="text-sm text-slate-500">{t.uploadSubtitle}</p>
            </div>

            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              className="max-w-2xl mx-auto group border-2 border-dashed border-slate-300 hover:border-emerald-500 rounded-2xl p-8 sm:p-12 text-center cursor-pointer transition-all bg-slate-50/70 hover:bg-emerald-50/30"
            >
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => handleFile(e.target.files?.[0])}
              />
              <input
                id="camera-capture-input"
                type="file"
                accept="image/*"
                capture="environment"
                className="hidden"
                onChange={(e) => handleFile(e.target.files?.[0])}
              />
              <div className="w-14 h-14 rounded-2xl bg-white border border-slate-200/90 shadow-sm text-emerald-600 group-hover:bg-emerald-600 group-hover:text-white group-hover:border-emerald-600 flex items-center justify-center mx-auto mb-4 transition-all">
                <Upload className="w-6 h-6" />
              </div>
              <p className="text-sm font-semibold text-slate-800">{t.uploadHint}</p>
              <div className="mt-4 flex flex-wrap items-center justify-center gap-2 text-[11px] font-medium text-slate-400">
                <span className="px-2.5 py-0.5 rounded-full bg-white border border-slate-200">
                  JPEG
                </span>
                <span className="px-2.5 py-0.5 rounded-full bg-white border border-slate-200">
                  PNG
                </span>
                <span className="px-2.5 py-0.5 rounded-full bg-white border border-slate-200">
                  WebP
                </span>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation()
                    document.getElementById('camera-capture-input')?.click()
                  }}
                  className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200 hover:bg-emerald-100 transition"
                >
                  <Camera className="w-3 h-3" />
                  {language === 'hi' ? 'कैमरे से फोटो लें' : 'Take Field Photo'}
                </button>
              </div>
            </div>

            {predictError && (
              <div className="max-w-2xl mx-auto mt-4 rounded-2xl border border-rose-200 bg-rose-50 p-3.5 text-sm text-rose-800 flex items-start gap-2.5">
                <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
                <span>{predictError}</span>
              </div>
            )}
          </section>
        ) : (
          <section className="bg-white rounded-2xl border border-slate-200/80 shadow-sm px-5 py-3.5 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-9 h-9 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center shrink-0">
                <ImageIcon className="w-4 h-4" />
              </div>
              <div className="min-w-0">
                <p className="text-xs font-semibold text-slate-900 truncate">{fileName}</p>
                <p className="text-[11px] text-slate-500">
                  {predicting ? t.analyzing : 'Analysis complete'}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => handleFile(e.target.files?.[0])}
              />
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-slate-900 hover:bg-slate-800 text-white text-xs font-semibold transition"
              >
                <Upload className="w-3.5 h-3.5" />
                {t.clear}
              </button>
              <button
                type="button"
                onClick={handleReset}
                aria-label="Clear image"
                className="w-8 h-8 rounded-full border border-slate-200 text-slate-500 hover:text-slate-900 hover:bg-slate-50 flex items-center justify-center transition"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          </section>
        )}

        {predicting && previewUrl && (
          <div className="bg-white rounded-2xl border border-slate-200/80 p-5 flex items-center gap-3 text-sm font-medium text-emerald-700 shadow-sm">
            <Loader2 className="w-5 h-5 animate-spin shrink-0" />
            <span>{t.analyzing}</span>
          </div>
        )}

        {predictError && previewUrl && (
          <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 flex items-start gap-2.5">
            <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0" />
            <span>{predictError}</span>
          </div>
        )}

        {/* Results Grid */}
        {prediction && (
          <>
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
              {/* Left: Visual Inspection & Confidence (5 cols) */}
              <section className="lg:col-span-5 bg-white rounded-3xl border border-slate-200/80 p-4 sm:p-6 shadow-[0_1px_3px_rgba(15,23,42,0.04),0_8px_24px_rgba(15,23,42,0.03)] space-y-5 min-w-0">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="font-bold text-base text-slate-900">{t.diagnosisTitle}</h2>
                  {prediction.quality_ok && diseaseMeta && (
                    <span
                      className={`text-xs font-semibold px-3 py-1 rounded-full border ${diseaseMeta.badge}`}
                    >
                      {diseaseMeta[language]}
                    </span>
                  )}
                </div>

                {!prediction.quality_ok ? (
                  <div className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900 flex items-start gap-2.5">
                    <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
                    <div>
                      <p className="font-semibold">Photo Quality Check</p>
                      <p className="mt-1 text-amber-800">{prediction.quality_message}</p>
                    </div>
                  </div>
                ) : (
                  <>
                    {prediction.demo_model && (
                      <div className="rounded-xl border border-sky-200/80 bg-sky-50/80 px-3.5 py-2.5 text-xs text-sky-800">
                        {t.demoBanner}
                      </div>
                    )}

                    {prediction.not_sure && (
                      <div className="rounded-xl border border-amber-200 bg-amber-50/80 p-3 text-xs text-amber-900 flex items-start gap-2">
                        <HelpCircle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                        <span>{t.notSureBanner}</span>
                      </div>
                    )}

                    {/* Image View Mode Switcher */}
                    <div className="space-y-3">
                      <div className="grid grid-cols-3 sm:inline-flex rounded-full border border-slate-200 bg-slate-100/90 p-1 w-full sm:w-auto">
                        <button
                          type="button"
                          onClick={() => setViewMode('both')}
                          disabled={!prediction.heatmap}
                          className={`inline-flex items-center justify-center gap-1 px-2 sm:px-3 py-1.5 text-[11px] sm:text-xs font-semibold rounded-full whitespace-nowrap transition ${
                            viewMode === 'both'
                              ? 'bg-white text-slate-900 shadow-sm'
                              : 'text-slate-600 hover:text-slate-900'
                          }`}
                        >
                          <Columns2 className="w-3.5 h-3.5 shrink-0" />
                          <span className="truncate">{t.sideBySideTab}</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => setViewMode('heatmap')}
                          disabled={!prediction.heatmap}
                          className={`inline-flex items-center justify-center gap-1 px-2 sm:px-3 py-1.5 text-[11px] sm:text-xs font-semibold rounded-full whitespace-nowrap transition ${
                            viewMode === 'heatmap'
                              ? 'bg-white text-slate-900 shadow-sm'
                              : 'text-slate-600 hover:text-slate-900'
                          }`}
                        >
                          <Eye className="w-3.5 h-3.5 shrink-0" />
                          <span className="truncate">{t.heatmapTab}</span>
                        </button>
                        <button
                          type="button"
                          onClick={() => setViewMode('original')}
                          className={`inline-flex items-center justify-center gap-1 px-2 sm:px-3 py-1.5 text-[11px] sm:text-xs font-semibold rounded-full whitespace-nowrap transition ${
                            viewMode === 'original'
                              ? 'bg-white text-slate-900 shadow-sm'
                              : 'text-slate-600 hover:text-slate-900'
                          }`}
                        >
                          <ImageIcon className="w-3.5 h-3.5 shrink-0" />
                          <span className="truncate">{t.originalTab}</span>
                        </button>
                      </div>

                      {viewMode === 'both' && prediction.heatmap ? (
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-2.5">
                          <div className="space-y-1.5">
                            <span className="text-[11px] font-medium text-slate-500 block">
                              {t.originalTab}
                            </span>
                            <div className="rounded-2xl overflow-hidden border border-slate-200 bg-slate-950 aspect-square flex items-center justify-center">
                              <img
                                src={previewUrl}
                                alt="Original uploaded image"
                                className="w-full h-full object-contain"
                              />
                            </div>
                          </div>
                          <div className="space-y-1.5">
                            <span className="text-[11px] font-medium text-slate-500 block">
                              {t.heatmapTab}
                            </span>
                            <div className="rounded-2xl overflow-hidden border border-slate-200 bg-slate-950 aspect-square flex items-center justify-center">
                              <img
                                src={prediction.heatmap}
                                alt="CAM Heatmap"
                                className="w-full h-full object-contain"
                              />
                            </div>
                          </div>
                        </div>
                      ) : (
                        <div className="rounded-2xl overflow-hidden border border-slate-200 bg-slate-950 flex items-center justify-center max-h-80">
                          <img
                            src={
                              viewMode === 'heatmap' && prediction.heatmap
                                ? prediction.heatmap
                                : previewUrl
                            }
                            alt={viewMode === 'heatmap' ? 'CAM Heatmap' : 'Original uploaded image'}
                            className="max-h-80 w-auto object-contain"
                          />
                        </div>
                      )}
                    </div>

                    {/* Confidence Meter */}
                    <div className="rounded-2xl bg-slate-50 border border-slate-200/80 p-4 space-y-2">
                      <div className="flex items-center justify-between text-xs font-semibold">
                        <span className="text-slate-600">{t.confidence}</span>
                        <span
                          className={`text-sm font-bold ${
                            prediction.not_sure ? 'text-amber-700' : 'text-emerald-700'
                          }`}
                        >
                          {confidencePct}%
                        </span>
                      </div>
                      <div className="w-full h-2.5 rounded-full bg-slate-200 overflow-hidden">
                        <div
                          className={`h-full rounded-full transition-all duration-500 ${
                            prediction.not_sure ? 'bg-amber-500' : 'bg-emerald-600'
                          }`}
                          style={{ width: `${confidencePct}%` }}
                        />
                      </div>
                    </div>

                    {/* Class Probabilities */}
                    <div className="space-y-2.5 pt-1">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                        {t.classBreakdown}
                      </p>
                      <div className="space-y-2">
                        {Object.entries(prediction.probabilities).map(([cls, prob]) => {
                          const pct = (prob * 100).toFixed(1)
                          const meta = CLASS_LABELS[cls]
                          return (
                            <div key={cls} className="space-y-1">
                              <div className="flex items-center justify-between text-xs">
                                <span className="font-medium text-slate-700">
                                  {meta?.[language] || cls}
                                </span>
                                <span className="font-mono text-slate-600">{pct}%</span>
                              </div>
                              <div className="w-full h-1.5 rounded-full bg-slate-100 overflow-hidden">
                                <div
                                  className={`h-full rounded-full ${meta?.bar || 'bg-slate-400'}`}
                                  style={{ width: `${Math.min(100, prob * 100)}%` }}
                                />
                              </div>
                            </div>
                          )
                        })}
                      </div>
                    </div>
                  </>
                )}
              </section>

              {/* Right: AI Guidance & Markdown Response (7 cols) */}
              {prediction.quality_ok && (
                <section className="lg:col-span-7 bg-white rounded-3xl border border-slate-200/80 p-4 sm:p-6 shadow-[0_1px_3px_rgba(15,23,42,0.04),0_8px_24px_rgba(15,23,42,0.03)] space-y-4 min-w-0">
                  <div className="flex flex-wrap items-start justify-between gap-3 pb-3.5 border-b border-slate-100">
                    <div className="min-w-0">
                      <h2 className="font-bold text-base text-slate-900 flex items-center gap-2">
                        <Sparkles className="w-4 h-4 text-emerald-600 shrink-0" />
                        {t.adviceTitle}
                      </h2>
                      <p className="text-xs text-slate-500 mt-0.5">{t.adviceSubtitle}</p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2 max-w-full">
                      {explanation?.used_llm && (
                        <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-emerald-700 bg-emerald-50 border border-emerald-200/80 px-2.5 py-1 rounded-full max-w-full truncate">
                          <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                          <span className="truncate">{explanation.provider} / {explanation.model}</span>
                        </span>
                      )}

                      {activeKey ? (
                        <button
                          type="button"
                          disabled={explaining}
                          onClick={() => fetchExplanation(prediction.disease, language, activeKey)}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border border-slate-200 bg-slate-50 hover:bg-slate-100 text-xs font-medium text-slate-700 disabled:opacity-50 transition"
                        >
                          <RefreshCw className={`w-3.5 h-3.5 ${explaining ? 'animate-spin' : ''}`} />
                          {t.regenerateBtn}
                        </button>
                      ) : (
                        <button
                          type="button"
                          onClick={() => setSettingsOpen(true)}
                          className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-slate-900 hover:bg-slate-800 text-xs font-semibold text-white shadow-sm transition"
                        >
                          <KeyRound className="w-3.5 h-3.5" />
                          {t.configureKeyBtn}
                        </button>
                      )}
                    </div>
                  </div>

                  {!activeKey && !explanation?.used_llm && (
                    <div className="rounded-2xl border border-slate-200/80 bg-slate-50 px-4 py-2.5 text-xs text-slate-600">
                      {t.noKeyHint}
                    </div>
                  )}

                  {explaining && (
                    <div className="flex items-center gap-2.5 text-sm font-medium text-emerald-700 py-4">
                      <Loader2 className="w-4 h-4 animate-spin" />
                      {t.explaining}
                    </div>
                  )}

                  {explainError && (
                    <div className="rounded-2xl border border-rose-200 bg-rose-50 p-3.5 text-xs text-rose-800 flex items-start gap-2">
                      <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                      <span>{explainError}</span>
                    </div>
                  )}

                  {explanation && !explaining && (
                    <div className="rounded-2xl bg-slate-50/70 border border-slate-200/70 p-4 sm:p-5">
                      <AdviceMarkdown content={explanation.advice} />
                    </div>
                  )}
                </section>
              )}
            </div>

            {/* Separate Retrieved Sources Section */}
            {prediction.quality_ok && explanation?.sources?.length > 0 && (
              <section className="bg-white rounded-3xl border border-slate-200/80 p-5 sm:p-6 shadow-[0_1px_3px_rgba(15,23,42,0.04),0_8px_24px_rgba(15,23,42,0.03)] space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
                  <div className="flex items-center gap-2.5">
                    <div className="w-8 h-8 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center">
                      <BookOpen className="w-4 h-4" />
                    </div>
                    <div>
                      <h2 className="font-bold text-base text-slate-900">{t.sourcesTitle}</h2>
                      <p className="text-xs text-slate-500">{t.sourcesSubtitle}</p>
                    </div>
                  </div>
                  <span className="text-xs font-semibold px-3 py-1 rounded-full bg-slate-100 text-slate-700 border border-slate-200">
                    {explanation.sources.length} sources
                  </span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
                  {explanation.sources.map((src) => (
                    <div
                      key={src.id}
                      className="rounded-2xl border border-slate-200/90 bg-slate-50/70 p-4 flex flex-col justify-between gap-3 hover:border-emerald-300 transition"
                    >
                      <div className="space-y-2">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="inline-flex items-center gap-1.5 text-xs font-bold text-emerald-800 min-w-0">
                            <span className="px-2 py-0.5 rounded-md bg-emerald-100 border border-emerald-200 font-mono text-[11px] shrink-0">
                              {src.id}
                            </span>
                            <span className="break-words">{src.source}</span>
                          </span>
                          <a
                            href={src.url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700 hover:text-emerald-800 hover:underline shrink-0"
                          >
                            Open <ExternalLink className="w-3 h-3" />
                          </a>
                        </div>
                        <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">{src.text}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            )}
          </>
        )}
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200/80 bg-white/80 py-4 px-4 text-center text-xs text-slate-500">
        {t.disclaimer}
      </footer>

      {/* BYOK Provider Settings Modal */}
      <SettingsModal
        isOpen={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        provider={provider}
        model={model}
        baseUrl={baseUrl}
        apiKeys={apiKeys}
        onSave={handleSaveSettings}
      />
    </div>
  )
}
