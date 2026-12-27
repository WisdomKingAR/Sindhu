// A stand-in server that answers in the shape of docs/02 section 6.
// It only knows a few example questions and says so.
import {
  AMRAVATI_CHANGE,
  DISTRICT_STAGE_2025,
  JALGAON_2025,
  SAMPLE_PROFILE,
  SOURCES,
} from './mockData.js'

const DELAY_MS = 600
const THRESHOLDS = [70, 90, 100]

const WORDS = {
  en: {
    sample: 'Sample answer from the built-in mock, not from the server.',
    stage: 'Stage of extraction (%)',
    taluka: 'Taluka',
    district: 'District',
    jalgaon:
      'In the 2025 assessment, 2 of 15 talukas in Jalgaon district are over-exploited: Raver (135.34%) and Yawal (109.48%).',
    nashik:
      'In the 2025 assessment, Nashik district as a whole is Safe, with 57.59% stage of extraction. Some of its talukas are not: ask about them one by one.',
    compare: 'In the 2025 assessment, Pune district is at 63.23% and Nashik district at 57.59%.',
    change:
      'Between the 2024 and 2025 assessments, 1 of 14 talukas in Amravati district changed category: Nandgaon moved from Semi-critical to Safe.',
    watershed:
      'Maharashtra assesses by watershed and divides the result among talukas. Boundaries can change between years.',
    ocean: 'This is how a salinity profile looks in Sindhu. The values are made up, so read nothing into them.',
    oceanWarn: 'Made-up sample values, not measurements. No source applies.',
    salinity: 'Salinity (PSU), sample values',
    pressure: 'Pressure (dbar)',
    profileName: 'Sample profile',
    columns: ['2024 category', '2025 category', '2024 stage %', '2025 stage %'],
    clarify: 'Which district do you mean?',
    clarifyChoices: [
      'Is groundwater in Nashik district safe?',
      'Which talukas in Jalgaon district are over-exploited?',
    ],
    forecast:
      'I cannot forecast or explain causes. The data only records past assessments and measurements.',
    unknown: 'The sample mock only knows a few example questions. Try one of these.',
    suggestions: [
      'Which talukas in Jalgaon district are over-exploited?',
      'Which talukas in Amravati changed category between 2024 and 2025?',
      'Compare Pune and Nashik districts',
    ],
  },
  hi: {
    sample: 'यह सर्वर का नहीं, अंदर बने मॉक का नमूना जवाब है।',
    stage: 'दोहन का स्तर (%)',
    taluka: 'तालुका',
    district: 'ज़िला',
    jalgaon:
      '2025 के आकलन में जलगाँव ज़िले के 15 में से 2 तालुके अति-दोहित हैं: रावेर (135.34%) और यावल (109.48%)।',
    nashik:
      '2025 के आकलन में नाशिक ज़िला कुल मिलाकर सुरक्षित है, दोहन का स्तर 57.59% है। पर उसके कुछ तालुके सुरक्षित नहीं हैं।',
    compare: '2025 के आकलन में पुणे ज़िला 63.23% पर और नाशिक ज़िला 57.59% पर है।',
    change:
      '2024 और 2025 के आकलन के बीच अमरावती ज़िले के 14 में से 1 तालुके की श्रेणी बदली: नांदगाँव अर्ध-गंभीर से सुरक्षित हुआ।',
    watershed:
      'महाराष्ट्र जलग्रहण क्षेत्र के हिसाब से आकलन करता है और नतीजा तालुकों में बाँटता है। सीमाएँ साल-दर-साल बदल सकती हैं।',
    ocean: 'सिंधु में खारेपन की प्रोफ़ाइल ऐसी दिखती है। ये आँकड़े बनावटी हैं, इनसे कोई नतीजा न निकालें।',
    oceanWarn: 'बनावटी नमूना आँकड़े, मापे हुए नहीं। इनका कोई स्रोत नहीं है।',
    salinity: 'खारापन (PSU), नमूना आँकड़े',
    pressure: 'दाब (dbar)',
    profileName: 'नमूना प्रोफ़ाइल',
    columns: ['2024 श्रेणी', '2025 श्रेणी', '2024 दोहन %', '2025 दोहन %'],
    clarify: 'आप किस ज़िले की बात कर रहे हैं?',
    clarifyChoices: ['नाशिक ज़िले में भूजल कितना सुरक्षित है?', 'जलगाँव के कौन से तालुके अति-दोहित हैं?'],
    forecast: 'मैं भविष्य या कारण नहीं बता सकता। आँकड़ों में सिर्फ़ पिछले आकलन और माप दर्ज हैं।',
    unknown: 'नमूना मॉक को कुछ ही उदाहरण सवाल पता हैं। इनमें से कोई पूछें।',
    suggestions: ['जलगाँव के कौन से तालुके अति-दोहित हैं?', 'पुणे और नाशिक ज़िलों की तुलना करें'],
  },
  mr: {
    sample: 'हे सर्व्हरचे नव्हे, आतल्या मॉकचे नमुना उत्तर आहे.',
    stage: 'उपशाची पातळी (%)',
    taluka: 'तालुका',
    district: 'जिल्हा',
    jalgaon:
      '2025 च्या मूल्यांकनात जळगाव जिल्ह्यातील 15 पैकी 2 तालुके अतिशोषित आहेत: रावेर (135.34%) आणि यावल (109.48%).',
    nashik:
      '2025 च्या मूल्यांकनात नाशिक जिल्हा एकूण सुरक्षित आहे, उपशाची पातळी 57.59% आहे. पण त्यातील काही तालुके सुरक्षित नाहीत.',
    compare: '2025 च्या मूल्यांकनात पुणे जिल्हा 63.23% वर आणि नाशिक जिल्हा 57.59% वर आहे.',
    change:
      '2024 आणि 2025 च्या मूल्यांकनांमध्ये अमरावती जिल्ह्यातील 14 पैकी 1 तालुक्याची श्रेणी बदलली: नांदगाव अंशतः शोषित वरून सुरक्षित झाला.',
    watershed:
      'महाराष्ट्र पाणलोट क्षेत्रानुसार मूल्यांकन करतो आणि निकाल तालुक्यांमध्ये विभागतो. वर्षानुसार सीमा बदलू शकतात.',
    ocean: 'सिंधूमध्ये क्षारतेचा आलेख असा दिसतो. हे आकडे बनावट आहेत, त्यावरून निष्कर्ष काढू नका.',
    oceanWarn: 'बनावट नमुना आकडे, मोजलेले नाहीत. त्यांना कोणताही स्रोत नाही.',
    salinity: 'क्षारता (PSU), नमुना आकडे',
    pressure: 'दाब (dbar)',
    profileName: 'नमुना प्रोफाइल',
    columns: ['2024 श्रेणी', '2025 श्रेणी', '2024 उपसा %', '2025 उपसा %'],
    clarify: 'तुम्हाला कोणता जिल्हा म्हणायचा आहे?',
    clarifyChoices: ['नाशिक जिल्ह्यात भूजल किती सुरक्षित आहे?', 'जळगावमधील कोणते तालुके अतिशोषित आहेत?'],
    forecast: 'मी भविष्य किंवा कारणे सांगू शकत नाही. आकड्यांमध्ये फक्त मागील मूल्यांकने आणि मोजमापे आहेत.',
    unknown: 'नमुना मॉकला काही उदाहरण प्रश्नच माहीत आहेत. यापैकी एक विचारा.',
    suggestions: ['जळगावमधील कोणते तालुके अतिशोषित आहेत?', 'पुणे आणि नाशिक जिल्ह्यांची तुलना करा'],
  },
}

const MATCHERS = [
  ['forecast', /2030|forecast|will .*run out|predict|why|भविष्य|क्यों|का संपेल/i],
  ['ocean', /salin|ocean|arabian|sea|depth|temperature|खारा|खारेपन|सागर|समुद्र|क्षार|गहराई|खोली/i],
  ['change', /chang|category between|श्रेणी|बदल/i],
  ['compare', /compar|तुलना/i],
  ['jalgaon', /jalgaon|जलगाँव|जलगांव|जळगाव/i],
  ['nashik', /nashik|nasik|नाशिक|नासिक/i],
  ['clarify', /groundwater|भूजल/i],
]

function detectLanguage(message) {
  if (!/[\u0900-\u097f]/.test(message)) return 'en'
  return /आहे|आणि|मध्ये|कोणत|किती|जिल्ह|करा|संपेल|[ळ]/.test(message) ? 'mr' : 'hi'
}

// Illustrative plan and SQL, so the "Show the query" panel has something to show.
function sampleQuery(intent, districts, rowCount, years = [2025]) {
  return {
    id: `sample-${intent}`,
    plan: {
      action: 'query',
      domain: 'groundwater',
      intent,
      metric: 'stage_pct',
      places: districts.map((name) => ({ level: 'district', name, state: 'Maharashtra' })),
      years,
    },
    sql: '-- Sample SQL, not run by the mock.\nSELECT u.unit_name, g.stage_pct, g.category\nFROM gw_assessment g JOIN unit u ON u.unit_id = g.unit_id\nWHERE u.district = :district AND g.assessment_year = :year;',
    row_count: rowCount,
  }
}

function answer(language, fields) {
  return {
    type: 'answer',
    language,
    text: '',
    chart: null,
    map: null,
    sources: [],
    query: null,
    suggestions: [],
    ...fields,
    warnings: [WORDS[language].sample, ...(fields.warnings ?? [])],
  }
}

function chartOf(kind, x, series, extra = {}) {
  return { kind, x, series, x_label: '', y_label: '', invert_y: false, thresholds: [], ...extra }
}

export function buildReply(message, chosen) {
  const language = WORDS[chosen] ? chosen : detectLanguage(message)
  const w = WORDS[language]
  const [topic] = MATCHERS.find(([, pattern]) => pattern.test(message)) ?? ['unknown']
  const stage = { y_label: w.stage, thresholds: THRESHOLDS }

  switch (topic) {
    case 'jalgaon':
      return answer(language, {
        text: w.jalgaon,
        chart: chartOf(
          'hbar',
          JALGAON_2025.map(([unit]) => unit),
          [{ name: w.stage, y: JALGAON_2025.map(([, value]) => value) }],
          { ...stage, x_label: w.taluka },
        ),
        sources: [SOURCES[2025]],
        query: sampleQuery('rank', ['Jalgaon'], JALGAON_2025.length),
        warnings: [w.watershed],
      })
    case 'nashik':
      return answer(language, {
        text: w.nashik,
        chart: chartOf('stat', ['Nashik'], [{ name: w.stage, y: [DISTRICT_STAGE_2025.Nashik] }], stage),
        sources: [SOURCES[2025]],
        query: sampleQuery('value', ['Nashik'], 1),
        warnings: [w.watershed],
      })
    case 'compare':
      return answer(language, {
        text: w.compare,
        chart: chartOf(
          'bar',
          ['Pune', 'Nashik'],
          [{ name: w.stage, y: [DISTRICT_STAGE_2025.Pune, DISTRICT_STAGE_2025.Nashik] }],
          { ...stage, x_label: w.district },
        ),
        sources: [SOURCES[2025]],
        query: sampleQuery('compare', ['Pune', 'Nashik'], 2),
        warnings: [w.watershed],
      })
    case 'change': {
      const { unit, from, to } = AMRAVATI_CHANGE
      const cells = [from.category, to.category, from.stage, to.stage]
      return answer(language, {
        text: w.change,
        chart: chartOf(
          'table',
          [unit],
          w.columns.map((name, index) => ({ name, y: [cells[index]] })),
          { x_label: w.taluka },
        ),
        sources: [SOURCES[2024], SOURCES[2025]],
        query: sampleQuery('category_change', ['Amravati'], 1, [2024, 2025]),
        warnings: [w.watershed],
      })
    }
    case 'ocean':
      return answer(language, {
        text: w.ocean,
        chart: chartOf(
          'profile',
          SAMPLE_PROFILE.salinity,
          [{ name: w.profileName, y: SAMPLE_PROFILE.pressure }],
          { x_label: w.salinity, y_label: w.pressure, invert_y: true },
        ),
        warnings: [w.oceanWarn],
      })
    case 'clarify':
      return answer(language, { type: 'clarify', text: w.clarify, suggestions: w.clarifyChoices })
    case 'forecast':
      return answer(language, { type: 'refuse', text: w.forecast, suggestions: w.suggestions })
    default:
      return answer(language, { type: 'refuse', text: w.unknown, suggestions: w.suggestions })
  }
}

const reply = (status, body) => ({ ok: status < 400, status, json: async () => body })

function wait(signal) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(resolve, DELAY_MS)
    signal?.addEventListener('abort', () => {
      clearTimeout(timer)
      reject(new DOMException('Aborted', 'AbortError'))
    })
  })
}

export async function mockFetch(url, init = {}) {
  if (url.endsWith('/api/catalog')) return reply(200, { languages: ['en', 'hi', 'mr'] })
  // The mock cannot hear, so it offers no microphone.
  if (url.endsWith('/api/voice')) return reply(200, { languages: [], beta_languages: [] })
  // Nor can it speak.
  if (url.endsWith('/api/speech')) return reply(200, { languages: [] })
  await wait(init.signal)
  const { message, language } = JSON.parse(init.body)
  // Typing "sample error" shows the error and Retry state.
  if (/sample error/i.test(message)) {
    return reply(503, { error: { code: 'LLM_UNAVAILABLE', message: 'Sample error from the mock.' } })
  }
  return reply(200, buildReply(message, language))
}
