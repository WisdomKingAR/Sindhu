// Loaded on demand (see ChartPanel), so the chart library stays out of the first download.
import Plotly from 'plotly.js-basic-dist-min'
import { useMemo, useState } from 'react'
import createPlotlyComponent from 'react-plotly.js/factory'
import { useI18n } from '../../shared/i18n/I18nContext.jsx'
import { buildSpec, readTheme } from './chartSpec.js'

const Plot = createPlotlyComponent(Plotly)
const CONFIG = { displayModeBar: false, responsive: true }

export default function PlotlyChart({ chart }) {
  const { lang, t } = useI18n()
  const spec = useMemo(
    () => buildSpec(chart, readTheme(), { seaSurface: t('seaSurface') }),
    [chart, lang],
  )
  // Plotly reports drawing errors here; rethrow so ChartBoundary shows the values instead.
  const [failure, setFailure] = useState(null)
  if (failure) throw failure

  return (
    <Plot
      onError={setFailure}
      data={spec.data}
      layout={spec.layout}
      config={CONFIG}
      useResizeHandler
      style={{ width: '100%', height: spec.height }}
    />
  )
}
