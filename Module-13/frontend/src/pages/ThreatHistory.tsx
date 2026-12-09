
import { useState } from 'react'

import {
  History,
  Search,
  Download,
  RefreshCw,
  ChevronLeft,
  ChevronRight,
  Database,
  LoaderCircle,
} from 'lucide-react'

import useSecureData from '../hooks/useSecureData'

import './SecurityAnalytics.css'


type Classification = 'All' | 'Attack' | 'Normal'


interface PredictionRecord {

  prediction_id: number
  record_index: number | null
  prediction: number
  label: string
  attack_probability: number
  normal_probability: number
  threshold: number
  status: string
  source_file: string
  created_at: string

}


interface HistoryResponse {

  total_records: number
  page: number
  page_size: number
  total_pages: number
  results: PredictionRecord[]

}


const PAGE_SIZE = 20


export default function ThreatHistory({

  onUnauthorized,

}: {

  onUnauthorized: () => void

}) {

  const [page, setPage] = useState(1)

  const [classification, setClassification] =
    useState<Classification>('All')

  const [searchInput, setSearchInput] =
    useState('')

  const [search, setSearch] =
    useState('')


  const parameters = new URLSearchParams({

    page: String(page),

    page_size: String(PAGE_SIZE),

    classification,

    search,

  })


  const {
    data,
    loading,
    error,
    refresh,
  } = useSecureData<HistoryResponse>(

    `/api/analytics/history?${parameters}`,

    onUnauthorized,

  )


  function exportHistory() {

    if (!data) return

    const blob = new Blob(

      [JSON.stringify(data, null, 2)],

      { type: 'application/json' },

    )

    const url = URL.createObjectURL(blob)

    const anchor = document.createElement('a')

    anchor.href = url

    anchor.download =
      `sentinelai_history_page_${page}_${Date.now()}.json`

    document.body.appendChild(anchor)

    anchor.click()

    anchor.remove()

    window.setTimeout(
      () => URL.revokeObjectURL(url),
      1000,
    )

  }


  return (

    <div className="analytics-workspace">

      <div className="page-heading">

        <div className="section-label">

          SECURITY TELEMETRY ARCHIVE

        </div>

        <h1>Threat History</h1>

        <p>

          Investigate historical predictions
          and review recorded security activity.

        </p>

      </div>


      <div className="analytics-summary">

        <Database size={25} />

        <div>

          <span>Matching prediction records</span>

          <strong>

            {data?.total_records.toLocaleString() ?? '—'}

          </strong>

        </div>

      </div>


      <section className="detection-panel">

        <div className="detection-panel-header">

          <History size={19} />

          <h2>Prediction History</h2>

        </div>


        {/* Search and filters */}

        <div className="analytics-toolbar">

          <form
            className="analytics-search"
            onSubmit={(event) => {

              event.preventDefault()

              setPage(1)

              setSearch(searchInput.trim())

            }}
          >

            <Search size={16} />

            <input
              type="search"
              aria-label="Search prediction history"
              placeholder="Prediction ID or source file"
              maxLength={255}
              value={searchInput}
              onChange={(event) =>
                setSearchInput(event.target.value)
              }
            />

            <button
              type="submit"
              className="refresh-button"
            >

              Search

            </button>

          </form>


          <select

            aria-label="Classification filter"

            value={classification}

            onChange={(event) => {

              setPage(1)

              setClassification(
                event.target.value as Classification
              )

            }}

          >

            <option value="All">All classifications</option>

            <option value="Attack">Attack only</option>

            <option value="Normal">Normal only</option>

          </select>


          <button
            className="refresh-button"
            onClick={() => {

              setPage(1)
              setSearchInput('')
              setSearch('')
              setClassification('All')
              refresh()

            }}
          >

            Reset filters

          </button>


          <button
            className="refresh-button"
            onClick={refresh}
            disabled={loading}
          >

            <RefreshCw
              size={15}
              className={loading ? 'auth-spinner' : ''}
            />

            Refresh

          </button>


          <button
            className="refresh-button"
            onClick={exportHistory}
            disabled={!data || loading}
          >

            <Download size={15} />

            Export page

          </button>

        </div>


        {error && (

          <div className="analytics-error auth-error" role="alert">

            {error}

          </div>

        )}


        {loading ? (

          <div className="analytics-empty">

            <LoaderCircle
              className="auth-spinner"
              size={28}
            />

            Retrieving prediction history...

          </div>

        ) : data && data.results.length > 0 ? (

          <div className="soc-table-wrapper">

            <table className="soc-table history-table">

              <thead>

                <tr>

                  <th>Prediction ID</th>
                  <th>Classification</th>
                  <th>Attack Probability</th>
                  <th>Normal Probability</th>
                  <th>Source File</th>
                  <th>Recorded At</th>

                </tr>

              </thead>

              <tbody>

                {data.results.map((record) => (

                  <tr key={record.prediction_id}>

                    <td>#{record.prediction_id}</td>

                    <td>

                      <span className={`classification-tag ${
                        record.prediction === 1
                          ? 'attack'
                          : 'normal'
                      }`}>

                        {record.label}

                      </span>

                    </td>

                    <td>

                      {(record.attack_probability * 100)
                        .toFixed(2)}%

                    </td>

                    <td>

                      {(record.normal_probability * 100)
                        .toFixed(2)}%

                    </td>

                    <td>{record.source_file}</td>

                    <td>

                      {new Date(record.created_at)
                        .toLocaleString()}

                    </td>

                  </tr>

                ))}

              </tbody>

            </table>

          </div>

        ) : data && (

          <div className="analytics-empty">

            <Database size={30} />

            No prediction records match your filters.

          </div>

        )}


        {/* Pagination */}

        {data && (

          <div className="analytics-pagination">

            <span>

              {data.results.length > 0

                ? `Showing ${
                    (page - 1) * PAGE_SIZE + 1
                  }–${
                    (page - 1) * PAGE_SIZE
                    + data.results.length
                  } of ${data.total_records}`

                : `${data.total_records} records found`}

            </span>

            <div>

              <button
                className="refresh-button"
                disabled={page <= 1}
                onClick={() =>
                  setPage((value) => value - 1)
                }
              >

                <ChevronLeft size={16} />

                Previous

              </button>

              <span>

                Page {data.total_pages === 0 ? 0 : page}
                {' / '}
                {data.total_pages}

              </span>

              <button
                className="refresh-button"
                disabled={page >= data.total_pages}
                onClick={() =>
                  setPage((value) => value + 1)
                }
              >

                Next

                <ChevronRight size={16} />

              </button>

            </div>

          </div>

        )}

      </section>


      <p className="detection-model-notice">

        Historical records are read-only in this workspace.
        Export contains the current filtered page.
        Predictions are model classifications,
        not independently confirmed security incidents.

      </p>

    </div>

  )

}
