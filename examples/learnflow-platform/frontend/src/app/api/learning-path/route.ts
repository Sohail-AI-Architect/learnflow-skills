import { NextResponse } from 'next/server'

const TRIAGE_AGENT_URL = (process.env.TRIAGE_AGENT_URL ?? 'http://triage-agent:8000').replace(/\/+$/, '')
const CONCEPTS_AGENT_URL = (process.env.CONCEPTS_AGENT_URL ?? 'http://concepts-agent:8001').replace(/\/+$/, '')
const REQUEST_TIMEOUT_MS = 10_000

type IncomingPayload = {
  query?: unknown
  userId?: unknown
}

type AgentCallResult = {
  ok: boolean
  status: number
  data: unknown
}

function errorResponse(message: string, status: number) {
  return NextResponse.json({ error: message }, { status })
}

async function callAgent(url: string, payload: unknown): Promise<AgentCallResult> {
  try {
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      cache: 'no-store',
      signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    })

    let data: unknown = null
    try {
      data = await response.json()
    } catch {
      data = null
    }

    return { ok: response.ok, status: response.status, data }
  } catch {
    return { ok: false, status: 502, data: null }
  }
}

export async function POST(request: Request) {
  let payload: IncomingPayload
  try {
    payload = (await request.json()) as IncomingPayload
  } catch {
    return errorResponse('Invalid JSON request body', 400)
  }

  if (typeof payload.query !== 'string' || payload.query.trim().length === 0) {
    return errorResponse('query is required', 400)
  }
  if (typeof payload.userId !== 'string' || payload.userId.trim().length === 0) {
    return errorResponse('userId is required', 400)
  }

  const query = payload.query.trim()
  const userId = payload.userId.trim()

  const triage = await callAgent(`${TRIAGE_AGENT_URL}/triage`, {
    user_query: query,
    user_id: userId,
  })
  if (!triage.ok) {
    return errorResponse('Triage agent request failed', 502)
  }

  const triageData = triage.data as { concepts?: unknown; difficulty_level?: unknown } | null
  if (
    !triageData ||
    !Array.isArray(triageData.concepts) ||
    triageData.concepts.length === 0 ||
    typeof triageData.difficulty_level !== 'string'
  ) {
    return errorResponse('Triage agent returned an invalid response', 502)
  }

  const concepts = await callAgent(`${CONCEPTS_AGENT_URL}/explain`, {
    concepts: triageData.concepts,
    user_id: userId,
    difficulty_level: triageData.difficulty_level,
  })
  if (!concepts.ok) {
    return errorResponse('Concepts agent request failed', 502)
  }

  return NextResponse.json({
    triage: triageData,
    concepts: concepts.data,
  })
}
