
import { useEffect, useState } from 'react'

import {
  apiRequest,
  ApiError,
  getErrorMessage,
} from '../services/api'


interface RequestState<T> {

  key: string
  data?: T
  error?: string

}


export default function useSecureData<T>(

  endpoint: string,

  onUnauthorized: () => void,

) {

  const [revision, setRevision] = useState(0)

  const [state, setState] =
    useState<RequestState<T>>()

  const requestKey = `${endpoint}:${revision}`


  useEffect(() => {

    const controller = new AbortController()

    apiRequest<T>(endpoint, {
      signal: controller.signal,
    })

      .then((data) => {

        if (controller.signal.aborted) return

        setState({
          key: requestKey,
          data,
        })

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

        setState({

          key: requestKey,

          error: getErrorMessage(error),

        })

      })

    return () => controller.abort()

  }, [endpoint, requestKey, onUnauthorized])


  const current = state?.key === requestKey
    ? state
    : undefined


  return {

    data: current?.data,

    error: current?.error,

    loading: !current,

    refresh: () => setRevision(
      (value) => value + 1
    ),

  }

}
