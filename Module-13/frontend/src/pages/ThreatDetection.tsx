
import { useEffect, useRef, useState } from 'react'

import type { ChangeEvent } from 'react'

import ReactECharts from 'echarts-for-react'

import type { EChartsOption } from 'echarts'

import {
  ShieldCheck,
  ShieldAlert,
  UploadCloud,
  FileJson,
  FileSpreadsheet,
  ScanLine,
  Download,
  Activity,
  Database,
  LoaderCircle,
  AlertCircle,
  CheckCircle,
  BrainCircuit,
} from 'lucide-react'

import {
  apiRequest,
  ApiError,
  getErrorMessage,
} from '../services/api'

import './ThreatDetection.css'


// ================================================
// DATA CONTRACT
// ================================================

type DetectionMode = 'single' | 'batch'

type Severity = 'Critical' | 'High' | 'Medium' | 'Low'

interface Prediction {

  record_index: number | null
  prediction: number
  label: 'Attack' | 'Normal'
  attack_probability: number
  normal_probability: number
  threshold: number
  status: string
  prediction_id: number
  alert_id: number | null
  severity: Severity | null
  source_file: string
  created_at: string

}

interface DetectionResponse {

  status: string
  total_records: number
  detected_threats: number
  normal_records: number
  alerts_created: number
  results: Prediction[]

}

const MAX_FILE_SIZE = 2 * 1024 * 1024

const severityColors: Record<Severity, string> = {

  Critical: '#ef4444',
  High: '#f97316',
  Medium: '#f59e0b',
  Low: '#38bdf8',

}


function percentage(value: number) {

  return `${(value * 100).toFixed(2)}%`

}


// ================================================
// THREAT DETECTION WORKSPACE
// ================================================

export default function ThreatDetection({

  mode,
  onUnauthorized,

}: {

  mode: DetectionMode
  onUnauthorized: () => void

}) {

  const isBatch = mode === 'batch'

  const inputRef = useRef<HTMLInputElement>(null)

  const requestRef = useRef<AbortController | null>(
    null
  )

  const [file, setFile] = useState<File | null>(null)

  const [loading, setLoading] = useState(false)

  const [error, setError] = useState('')

  const [result, setResult] =
    useState<DetectionResponse | null>(null)

  const [filter, setFilter] =
    useState<'All' | 'Attack' | 'Normal'>('All')


  useEffect(() => {

    return () => requestRef.current?.abort()

  }, [])


  // ==============================================
  // FILE VALIDATION
  // ==============================================

  function handleFileChange(
    event: ChangeEvent<HTMLInputElement>
  ) {

    const selected = event.target.files?.[0]

    setError('')
    setResult(null)
    setFile(null)
    setFilter('All')

    if (!selected) return

    const extension = isBatch ? '.csv' : '.json'

    if (!selected.name.toLowerCase().endsWith(extension)) {

      setError(`Please select a valid ${extension} file.`)

      event.target.value = ''

      return

    }

    if (selected.size === 0) {

      setError('The selected file is empty.')

      event.target.value = ''

      return

    }

    if (selected.size > MAX_FILE_SIZE) {

      setError('File exceeds the 2 MiB upload limit.')

      event.target.value = ''

      return

    }

    setFile(selected)

  }


  // ==============================================
  // RUN DETECTION
  // ==============================================

  async function runDetection() {

    if (!file || loading || requestRef.current) return

    const controller = new AbortController()

    requestRef.current = controller

    setLoading(true)
    setError('')
    setResult(null)
    setFilter('All')

    try {

      const response = await apiRequest<DetectionResponse>(

        `/api/detection/${mode}?filename=${
          encodeURIComponent(file.name)
        }`,

        {

          method: 'POST',

          headers: {

            'Content-Type': isBatch
              ? 'text/csv'
              : 'application/json',

          },

          body: file,

          signal: controller.signal,

        }

      )

      if (controller.signal.aborted) return

      if (
        response.status !== 'success'
        || !Array.isArray(response.results)
        || response.results.length === 0
      ) {

        throw new Error('Invalid detection response.')

      }

      setResult(response)

    } catch (error) {

      if (controller.signal.aborted) return

      if (
        error instanceof ApiError
        && error.status === 401
      ) {

        onUnauthorized()

        return

      }

      setError(getErrorMessage(error))

    } finally {

      requestRef.current = null

      if (!controller.signal.aborted) {

        setLoading(false)

      }

    }

  }


  // ==============================================
  // EXPORT RESULTS
  // ==============================================

  function exportResults() {

    if (!result) return

    const blob = new Blob(

      [JSON.stringify(result, null, 2)],

      { type: 'application/json' },

    )

    const url = URL.createObjectURL(blob)

    const anchor = document.createElement('a')

    anchor.href = url

    anchor.download = `sentinelai_${mode}_${
      Date.now()
    }.json`

    document.body.appendChild(anchor)

    anchor.click()

    anchor.remove()

    window.setTimeout(
      () => URL.revokeObjectURL(url),
      1000
    )

  }


  const prediction = result?.results[0]

  const isAttack = prediction?.prediction === 1

  const visibleResults = result?.results.filter(

    (item) => filter === 'All' || item.label === filter

  ) ?? []


  // ==============================================
  // SINGLE PREDICTION GAUGE
  // ==============================================

  const gaugeOption: EChartsOption = {

    backgroundColor: 'transparent',

    series: [

      {

        type: 'gauge',

        startAngle: 200,

        endAngle: -20,

        min: 0,

        max: 100,

        radius: '94%',

        center: ['50%', '65%'],

        splitNumber: 5,

        progress: {

          show: true,

          width: 16,

          roundCap: true,

          itemStyle: {

            color: isAttack ? '#ef4444' : '#10b981',

          },

        },

        pointer: {

          show: false,

        },

        axisLine: {

          lineStyle: {

            width: 16,

            color: [[1, '#22313d']],

          },

        },

        axisTick: {

          show: false,

        },

        splitLine: {

          distance: 6,

          length: 7,

          lineStyle: {

            color: '#526675',

          },

        },

        axisLabel: {

          distance: 12,

          color: '#718494',

          fontSize: 10,

        },

        detail: {

          valueAnimation: true,

          formatter: '{value}%',

          color: isAttack ? '#ef4444' : '#10b981',

          fontSize: 32,

          offsetCenter: [0, '-8%'],

        },

        title: {

          color: '#94a3b8',

          fontSize: 12,

          offsetCenter: [0, '20%'],

        },

        data: [

          {

            value: Number(
              ((prediction?.attack_probability ?? 0) * 100)
                .toFixed(2)
            ),

            name: 'Attack Probability',

          },

        ],

      },

    ],

  }


  // ==============================================
  // BATCH DISTRIBUTION CHART
  // ==============================================

  const batchOption: EChartsOption = {

    backgroundColor: 'transparent',

    tooltip: {

      trigger: 'item',

      formatter: '{b}: {c} ({d}%)',

    },

    legend: {

      bottom: 12,

      textStyle: {

        color: '#94a3b8',

      },

    },

    series: [

      {

        type: 'pie',

        radius: ['58%', '80%'],

        center: ['50%', '43%'],

        label: {

          show: true,

          color: '#e2e8f0',

          formatter: '{d}%',

        },

        itemStyle: {

          borderColor: '#0b1218',

          borderWidth: 3,

        },

        data: [

          {

            name: 'Attack',

            value: result?.detected_threats ?? 0,

            itemStyle: {

              color: '#ef4444',

            },

          },

          {

            name: 'Normal',

            value: result?.normal_records ?? 0,

            itemStyle: {

              color: '#10b981',

            },

          },

        ],

      },

    ],

  }


  return (

    <div className="detection-workspace">

      {/* PAGE HEADING */}

      <div className="page-heading">

        <div className="section-label">

          AI THREAT DETECTION ENGINE

        </div>

        <h1>

          {isBatch ? 'Batch Analysis' : 'Threat Analysis'}

        </h1>

        <p>

          {isBatch
            ? 'Analyze multiple network traffic records using the trained machine learning model.'
            : 'Inspect a network traffic record and identify potential malicious activity.'}

        </p>

      </div>


      {/* UPLOAD AND RESULTS */}

      <div className="detection-main-grid">

        <section className="detection-panel">

          <div className="detection-panel-header">

            <UploadCloud size={19} />

            <h2>Security Data Input</h2>

          </div>

          <div className="detection-panel-body">

            <input

              ref={inputRef}

              type="file"

              accept={isBatch ? '.csv' : '.json'}

              onChange={handleFileChange}

              disabled={loading}

              className="detection-file-input"

            />

            <button

              type="button"

              className="detection-upload-zone"

              disabled={loading}

              onClick={() => inputRef.current?.click()}

            >

              {isBatch
                ? <FileSpreadsheet size={45} strokeWidth={1.3} />
                : <FileJson size={45} strokeWidth={1.3} />}

              <strong>

                Upload {isBatch ? 'CSV' : 'JSON'} File

              </strong>

              <span>

                Click to browse security records

              </span>

              <small>

                Maximum 2 MiB · 194 model features

              </small>

            </button>

            {file && (

              <div className="detection-selected-file">

                <CheckCircle size={20} />

                <div>

                  <strong>{file.name}</strong>

                  <span>

                    {(file.size / 1024).toFixed(2)} KB

                  </span>

                </div>

              </div>

            )}

            <div className="detection-requirements">

              <h3>Input Requirements</h3>

              <div>

                <CheckCircle size={14} />

                Exactly 194 unique model features

              </div>

              <div>

                <CheckCircle size={14} />

                Finite numeric feature values

              </div>

              <div>

                <CheckCircle size={14} />

                UTF-8 encoded {isBatch ? 'CSV' : 'JSON'}

              </div>

              <div>

                <CheckCircle size={14} />

                {isBatch
                  ? 'Maximum 100 records per batch'
                  : 'One network traffic record'}

              </div>

            </div>

            {error && (

              <div className="auth-error" role="alert">

                <AlertCircle size={18} />

                {error}

              </div>

            )}

            <button

              type="button"

              className="detection-run-button"

              disabled={!file || loading}

              onClick={runDetection}

            >

              {loading
                ? <LoaderCircle size={19} className="auth-spinner" />
                : <ScanLine size={19} />}

              {loading
                ? 'Analyzing security data...'
                : 'Run Threat Detection'}

            </button>

            <p className="detection-note">

              Each successful analysis creates new
              prediction records and applicable alerts.

            </p>

          </div>

        </section>


        {/* DETECTION RESULT */}

        <section className="detection-panel">

          <div className="detection-panel-header">

            <Activity size={19} />

            <h2>

              {isBatch
                ? 'Classification Distribution'
                : 'Detection Result'}

            </h2>

          </div>

          {!result ? (

            <div className="detection-empty">

              {loading
                ? <LoaderCircle size={38} className="auth-spinner" />
                : <ScanLine size={42} strokeWidth={1.2} />}

              <strong>

                {loading
                  ? 'Detection in progress'
                  : 'Awaiting security data'}

              </strong>

              <span>

                {loading
                  ? 'Processing the uploaded network records.'
                  : 'Upload a valid file and run threat detection.'}

              </span>

            </div>

          ) : isBatch ? (

            <div className="detection-panel-body">

              <ReactECharts

                option={batchOption}

                style={{ height: 300 }}

              />

              <div className="detection-classification-summary">

                <span>Total processed records</span>

                <strong>{result.total_records}</strong>

              </div>

              <div className="detection-classification-summary">

                <span>Attack classifications</span>

                <strong style={{ color: '#ef4444' }}>

                  {result.detected_threats}

                </strong>

              </div>

              <div className="detection-classification-summary">

                <span>Normal classifications</span>

                <strong style={{ color: '#10b981' }}>

                  {result.normal_records}

                </strong>

              </div>

              <div className="detection-classification-summary">

                <span>Security alerts created</span>

                <strong>{result.alerts_created}</strong>

              </div>

            </div>

          ) : prediction && (

            <div className="detection-panel-body">

              <div className={`detection-verdict ${
                isAttack ? 'attack' : 'normal'
              }`}>

                {isAttack
                  ? <ShieldAlert size={30} />
                  : <ShieldCheck size={30} />}

                <div>

                  <strong>{prediction.label}</strong>

                  <span>{prediction.status}</span>

                </div>

              </div>

              <ReactECharts

                option={gaugeOption}

                style={{ height: 245 }}

              />

              <div className="detection-classification-summary">

                <span>Attack probability</span>

                <strong>

                  {percentage(prediction.attack_probability)}

                </strong>

              </div>

              <div className="detection-classification-summary">

                <span>Normal probability</span>

                <strong>

                  {percentage(prediction.normal_probability)}

                </strong>

              </div>

              <div className="detection-classification-summary">

                <span>Decision threshold</span>

                <strong>

                  {percentage(prediction.threshold)}

                </strong>

              </div>

              <div className="detection-classification-summary">

                <span>Alert severity</span>

                <strong style={{

                  color: prediction.severity

                    ? severityColors[prediction.severity]

                    : '#10b981',

                }}>

                  {prediction.severity ?? 'No alert'}

                </strong>

              </div>

            </div>

          )}

        </section>

      </div>


      {/* RESULTS TABLE */}

      {result && (

        <section className="detection-panel">

          <div className="detection-panel-header">

            <Database size={19} />

            <h2>Saved Prediction Results</h2>

            <div className="detection-table-actions">

              <select

                value={filter}

                aria-label="Filter predictions"

                onChange={(event) =>

                  setFilter(
                    event.target.value as
                      'All' | 'Attack' | 'Normal'
                  )

                }

              >

                <option value="All">All classifications</option>

                <option value="Attack">Attack only</option>

                <option value="Normal">Normal only</option>

              </select>

              <button

                type="button"

                className="refresh-button"

                onClick={exportResults}

              >

                <Download size={15} />

                Export JSON

              </button>

            </div>

          </div>

          <div className="soc-table-wrapper">

            <table className="soc-table detection-table">

              <thead>

                <tr>

                  <th>Prediction ID</th>
                  <th>Record</th>
                  <th>Classification</th>
                  <th>Attack Probability</th>
                  <th>Normal Probability</th>
                  <th>Severity</th>
                  <th>Alert ID</th>

                </tr>

              </thead>

              <tbody>

                {visibleResults.map((item) => (

                  <tr key={item.prediction_id}>

                    <td>#{item.prediction_id}</td>

                    <td>{item.record_index ?? '—'}</td>

                    <td style={{

                      color: item.prediction === 1

                        ? '#ef4444'

                        : '#10b981',

                    }}>

                      {item.label}

                    </td>

                    <td>

                      {percentage(item.attack_probability)}

                    </td>

                    <td>

                      {percentage(item.normal_probability)}

                    </td>

                    <td style={{

                      color: item.severity

                        ? severityColors[item.severity]

                        : '#718494',

                    }}>

                      {item.severity ?? '—'}

                    </td>

                    <td>

                      {item.alert_id !== null
                        ? `#${item.alert_id}`
                        : '—'}

                    </td>

                  </tr>

                ))}

              </tbody>

            </table>

            {visibleResults.length === 0 && (

              <div className="detection-empty">

                No predictions match the selected filter.

              </div>

            )}

          </div>

          <div className="detection-result-footer">

            <CheckCircle size={15} />

            Predictions and applicable alerts saved successfully.

          </div>

        </section>

      )}


      {/* MODEL INFORMATION */}

      <section className="detection-panel">

        <div className="detection-panel-header">

          <BrainCircuit size={19} />

          <h2>Detection Engine Configuration</h2>

        </div>

        <div className="detection-engine-grid">

          <div>

            <span>Machine Learning Model</span>

            <strong>Random Forest</strong>

          </div>

          <div>

            <span>Input Features</span>

            <strong>194</strong>

          </div>

          <div>

            <span>Decision Threshold</span>

            <strong>40%</strong>

          </div>

          <div>

            <span>Classification</span>

            <strong>Binary</strong>

          </div>

        </div>

        <p className="detection-model-notice">

          Model classifications indicate potential
          malicious activity and do not independently
          establish a confirmed security breach.

        </p>

      </section>

    </div>

  )

}
