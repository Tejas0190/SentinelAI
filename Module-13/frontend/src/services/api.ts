
export class ApiError extends Error {

  readonly status: number

  constructor(status: number, message: string) {

    super(message)

    this.name = 'ApiError'
    this.status = status

  }

}


export async function apiRequest<T>(

  endpoint: string,

  options: RequestInit = {},

): Promise<T> {

  const headers = new Headers(options.headers)

  headers.set('Accept', 'application/json')

  if (options.body && !headers.has('Content-Type')) {

    headers.set(
      'Content-Type',
      'application/json'
    )

  }

  const response = await fetch(endpoint, {

    ...options,

    headers,

    credentials: 'same-origin',

    cache: 'no-store',

    redirect: 'error',

  })

  if (!response.ok) {

    const payload = await response
      .json()
      .catch(() => null)

    throw new ApiError(

      response.status,

      typeof payload?.detail === 'string'
        ? payload.detail
        : `Request failed (${response.status})`,

    )

  }

  return await response.json() as T

}


export function getErrorMessage(
  error: unknown
): string {

  if (error instanceof ApiError) {

    return error.message

  }

  return 'Unable to communicate with the SentinelAI backend.'

}
