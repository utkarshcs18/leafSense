export const API_BASE = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '')

export const PROVIDERS = [
  {
    id: 'gemini',
    name: 'Google Gemini',
    badge: 'Recommended',
    description: 'Fast, accurate summaries with generous free-tier quota.',
    keyPlaceholder: 'AIzaSy...',
    models: [
      { id: 'gemini-2.5-flash', label: 'Gemini 2.5 Flash', tag: 'Fast & Balanced' },
      { id: 'gemini-2.0-flash', label: 'Gemini 2.0 Flash', tag: 'Lightweight' },
      { id: 'gemini-2.5-pro', label: 'Gemini 2.5 Pro', tag: 'Deep Reasoning' },
    ],
  },
  {
    id: 'openai',
    name: 'OpenAI',
    badge: 'Popular',
    description: 'GPT-4o and GPT-4.1 models for clear structured guidance.',
    keyPlaceholder: 'sk-...',
    models: [
      { id: 'gpt-4o-mini', label: 'GPT-4o Mini', tag: 'Fast & Low Cost' },
      { id: 'gpt-4o', label: 'GPT-4o', tag: 'Flagship' },
      { id: 'gpt-4.1-mini', label: 'GPT-4.1 Mini', tag: 'Next-Gen Mini' },
    ],
  },
  {
    id: 'anthropic',
    name: 'Anthropic Claude',
    badge: 'Nuanced',
    description: 'Claude Sonnet & Haiku for natural, well-cited explanations.',
    keyPlaceholder: 'sk-ant-...',
    models: [
      { id: 'claude-sonnet-4-20250514', label: 'Claude Sonnet 4', tag: 'Balanced' },
      { id: 'claude-3-5-haiku-20241022', label: 'Claude 3.5 Haiku', tag: 'Ultra Fast' },
      { id: 'claude-3-7-sonnet-20250219', label: 'Claude 3.7 Sonnet', tag: 'Detailed' },
    ],
  },
  {
    id: 'custom',
    name: 'Custom Provider',
    badge: 'OpenAI-Compatible',
    description: 'Connect Groq, OpenRouter, Ollama, or any OpenAI-compatible API.',
    keyPlaceholder: 'gsk_... or sk-or-...',
    models: [
      { id: 'llama-3.3-70b-versatile', label: 'Llama 3.3 70B', tag: 'Groq' },
      { id: 'meta-llama/llama-3.3-70b-instruct', label: 'Llama 3.3 70B Instruct', tag: 'OpenRouter' },
      { id: 'qwen2.5:7b', label: 'Qwen 2.5 7B', tag: 'Local Ollama' },
    ],
  },
]

export const CUSTOM_BASE_URL_PRESETS = [
  { label: 'Groq', url: 'https://api.groq.com/openai/v1' },
  { label: 'OpenRouter', url: 'https://openrouter.ai/api/v1' },
  { label: 'Ollama (Local)', url: 'http://localhost:11434/v1' },
]

export const CLASS_LABELS = {
  healthy: {
    en: 'Healthy',
    hi: 'स्वस्थ',
    badge: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    bar: 'bg-emerald-500',
  },
  early_blight: {
    en: 'Early Blight',
    hi: 'अगेती झुलसा',
    badge: 'bg-amber-50 text-amber-800 border-amber-200',
    bar: 'bg-amber-500',
  },
  late_blight: {
    en: 'Late Blight',
    hi: 'पछेती झुलसा',
    badge: 'bg-rose-50 text-rose-700 border-rose-200',
    bar: 'bg-rose-500',
  },
  leaf_mould: {
    en: 'Leaf Mould',
    hi: 'लीफ मोल्ड',
    badge: 'bg-purple-50 text-purple-700 border-purple-200',
    bar: 'bg-purple-500',
  },
  not_sure: {
    en: 'Not Sure',
    hi: 'अनिश्चित',
    badge: 'bg-stone-100 text-stone-700 border-stone-300',
    bar: 'bg-stone-400',
  },
}

export const UI_TEXT = {
  en: {
    navHome: 'Home',
    navSettings: 'Settings',
    subtitle: 'AI leaf & plant disease inspector with CAM heatmap and cited guidance',
    uploadTitle: 'Upload an image',
    uploadSubtitle: 'Drop any leaf, plant, or crop photo to analyze',
    uploadHint: 'Drag & drop an image here, or click to browse (JPEG, PNG, WebP)',
    analyzing: 'Analyzing image and generating CAM heatmap...',
    diagnosisTitle: 'Visual Inspection & Confidence',
    sideBySideTab: 'Side by Side',
    heatmapTab: 'CAM Heatmap',
    originalTab: 'Original Photo',
    confidence: 'Model Confidence',
    notSureBanner:
      'Confidence is below the 60% threshold. Review the heatmap and consider uploading a clearer, well-lit close-up.',
    demoBanner:
      'Demo ONNX model active — train on PlantVillage + PlantDoc and run training/export_onnx.py for field accuracy.',
    adviceTitle: 'AI Guidance & Explanation',
    adviceSubtitle: 'Clear, structured next steps grounded in agricultural extension passages',
    explaining: 'Generating clear explanation...',
    noKeyHint: 'Showing direct extension passages. Add an API key in Settings for an AI-summarized response.',
    configureKeyBtn: 'Configure API Key',
    regenerateBtn: 'Regenerate',
    sourcesTitle: 'Retrieved Sources',
    sourcesSubtitle: 'Verified agricultural extension references used for this diagnosis',
    disclaimer:
      'Educational tool — not a substitute for an agricultural specialist. Confirm with your local Krishi Vigyan Kendra (KVK) or agriculture officer before applying treatments.',
    clear: 'New Image',
    classBreakdown: 'Class Probabilities',
    settingsTitle: 'AI Provider & Model Settings',
    settingsSubtitle:
      'Choose your preferred AI provider, select a model, and enter your API key. Keys stay in browser memory only.',
    providerSection: '1. Select AI Provider',
    modelSection: '2. Choose Model',
    customModelLabel: 'Or enter a custom model ID',
    apiKeySection: '3. API Key & Endpoint',
    apiKeyLabel: 'API Key',
    baseUrlLabel: 'Base URL (OpenAI-compatible)',
    applySettingsBtn: 'Save & Return to Home',
    savedToast: 'Settings applied',
    memoryNote:
      'Privacy guarantee: Your API keys are held strictly in React memory for this tab session and are wiped on refresh.',
  },
  hi: {
    navHome: 'होम',
    navSettings: 'सेटिंग्स',
    subtitle: 'CAM हीटमैप और संदर्भित सलाह के साथ AI पत्ती व पौधा रोग निरीक्षक',
    uploadTitle: 'इमेज अपलोड करें',
    uploadSubtitle: 'जांच के लिए किसी भी पत्ती, पौधे या फसल की फोटो अपलोड करें',
    uploadHint: 'फोटो यहाँ खींचें या चुनने के लिए क्लिक करें (JPEG, PNG, WebP)',
    analyzing: 'इमेज की जांच और CAM हीटमैप तैयार हो रहा है...',
    diagnosisTitle: 'दृश्य जांच और विश्वास स्तर',
    sideBySideTab: 'दोनों साथ में',
    heatmapTab: 'CAM हीटमैप',
    originalTab: 'मूल फोटो',
    confidence: 'मॉडल विश्वास स्तर',
    notSureBanner:
      'विश्वास स्तर 60% सीमा से कम है। हीटमैप देखें और बेहतर रोशनी में स्पष्ट फोटो अपलोड करने पर विचार करें।',
    demoBanner:
      'डेमो ONNX मॉडल सक्रिय है — सटीक फील्ड परिणामों के लिए PlantVillage + PlantDoc पर प्रशिक्षित मॉडल एक्सपोर्ट करें।',
    adviceTitle: 'AI सलाह और विवरण',
    adviceSubtitle: 'कृषि विस्तार स्रोतों पर आधारित स्पष्ट और व्यवस्थित मार्गदर्शन',
    explaining: 'स्पष्ट सलाह तैयार हो रही है...',
    noKeyHint: 'सीधे संदर्भ अंश दिखाए जा रहे हैं। AI सारांश के लिए सेटिंग्स में API कुंजी जोड़ें।',
    configureKeyBtn: 'API कुंजी सेट करें',
    regenerateBtn: 'पुनः तैयार करें',
    sourcesTitle: 'संदर्भ स्रोत (Retrieved Sources)',
    sourcesSubtitle: 'इस पहचान के लिए उपयोग किए गए प्रमाणित कृषि संदर्भ',
    disclaimer:
      'यह एक शिक्षण उपकरण है, कृषि विशेषज्ञ का विकल्प नहीं। किसी भी उपचार से पहले नजदीकी कृषि विज्ञान केंद्र (KVK) या कृषि अधिकारी से पुष्टि करें।',
    clear: 'नई इमेज',
    classBreakdown: 'सभी श्रेणियों की संभावना',
    settingsTitle: 'AI प्रदाता और मॉडल सेटिंग्स',
    settingsSubtitle:
      'अपना पसंदीदा AI प्रदाता चुनें, मॉडल तय करें और API कुंजी दर्ज करें। कुंजी केवल ब्राउज़र मेमोरी में रहती है।',
    providerSection: '1. AI प्रदाता चुनें',
    modelSection: '2. मॉडल चुनें',
    customModelLabel: 'या कस्टम मॉडल ID लिखें',
    apiKeySection: '3. API कुंजी और एंडपॉइंट',
    apiKeyLabel: 'API कुंजी',
    baseUrlLabel: 'बेस URL (OpenAI-compatible)',
    applySettingsBtn: 'सहेजें और होम पर लौटें',
    savedToast: 'सेटिंग्स लागू हो गईं',
    memoryNote:
      'गोपनीयता सुरक्षा: आपकी API कुंजियाँ केवल इस टैब की ब्राउज़र मेमोरी में रहती हैं और रिफ्रेश करने पर हट जाती हैं।',
  },
}
