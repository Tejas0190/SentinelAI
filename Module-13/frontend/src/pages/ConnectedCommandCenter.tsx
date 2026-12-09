
import { useEffect, useState } from 'react'

import { RefreshCw } from 'lucide-react'

import CommandCenter from './CommandCenter'

import type {
  DashboardSnapshot,
} from './CommandCenter'

import {
  apiRequest,
  ApiError,
  getErrorMessage,
} from '../services/api'


export default function ConnectedCommandCenter({

  onUnauthorized,

}: {

  onUnauthorized: () => void

}) {

  const [data, setData] =
    useState<DashboardSnapshot>()

  const [loading, setLoading] =
    useState(true)

  const [error, setError] =
    useState('')

  const [lastUpdated, setLastUpdated] =
    useState('')

  const [refresh, setRefresh] =
    useState(0)


  useEffect(() => {

    const controller = new AbortController()

    apiRequest<DashboardSnapshot>(

      '/api/dashboard',

      {
        signal: controller.signal,
      }

    )

      .then((snapshot) => {

        if (controller.signal.aborted) return

        setData(snapshot)

        setLastUpdated(
          new Date().toLocaleString()
        )

        setError('')

      })

      .catch((error) => {

        if (controller.signal.aborted) return

        if (
          error instanceof ApiError
          && error.status === 401
        ) {

          onUnauthorized()

          return

        }

        setData(undefined)

        setError(getErrorMessage(error))

      })

      .finally(() => {

        if (!controller.signal.aborted) {

          setLoading(false)

        }

      })

    return () => controller.abort()

  }, [refresh, onUnauthorized])


  function refreshTelemetry() {

    setLoading(true)

    setError('')

    setData(undefined)

    setRefresh((value) => value + 1)

  }


  return (

    <>

      <div className="telemetry-toolbar">

        <span
          className="telemetry-timestamp"
          aria-live="polite"
        >

          {loading
            ? 'Retrieving security telemetry...'
            : data
              ? `Last updated: ${lastUpdated}`
              : 'Telemetry unavailable'}

        </span>

        <button
          type="button"
          className="refresh-button"
          disabled={loading}
          onClick={refreshTelemetry}
        >

          <RefreshCw
            size={14}
            className={
              loading ? 'auth-spinner' : ''
            }
          />

          Refresh Telemetry

        </button>

      </div>

      {error && (

        <div
          className="auth-error"
          role="alert"
          style={{ marginBottom: 16 }}
        >

          {error}

        </div>

      )}

      <CommandCenter data={data} />

    </>

  )

}
