'use client'

import { useState } from 'react'

type Triage = {
  concepts: string[]
  difficulty_level: string
  recommended_agent: string
}

type Concept = {
  concept: string
  explanation: string
  examples: string[]
  related_concepts: string[]
  resources: { title: string; url: string }[]
}

type LearningPathResponse = {
  triage: Triage
  concepts: Concept
}

type ApiError = {
  error?: string
}

export default function Home() {
  const [query, setQuery] = useState('')
  const [userId, setUserId] = useState('demo-learner')
  const [response, setResponse] = useState<LearningPathResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setLoading(true)
    setError(null)
    setResponse(null)

    try {
      const result = await fetch('/api/learning-path', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, userId }),
      })

      const data = (await result.json()) as LearningPathResponse | ApiError
      if (!result.ok) {
        const message = 'error' in data && data.error ? data.error : `Request failed with status ${result.status}`
        throw new Error(message)
      }

      setResponse(data as LearningPathResponse)
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : 'Unable to reach LearnFlow services')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 p-8">
      <div className="mx-auto max-w-4xl">
        <h1 className="mb-2 text-4xl font-bold text-indigo-900">LearnFlow</h1>
        <p className="mb-8 text-gray-600">AI-Powered Personalized Learning</p>

        <div className="mb-6 rounded-lg bg-white p-6 shadow-lg">
          <form onSubmit={handleSubmit}>
            <div className="mb-4">
              <label htmlFor="query" className="mb-2 block text-sm font-medium text-gray-700">
                What would you like to learn?
              </label>
              <input
                id="query"
                type="text"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="e.g., How do I learn Python?"
                className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:border-transparent focus:ring-2 focus:ring-indigo-500"
                required
              />
            </div>

            <div className="mb-4">
              <label htmlFor="userId" className="mb-2 block text-sm font-medium text-gray-700">
                Learner ID
              </label>
              <input
                id="userId"
                type="text"
                value={userId}
                onChange={(event) => setUserId(event.target.value)}
                className="w-full rounded-lg border border-gray-300 px-4 py-2 focus:border-transparent focus:ring-2 focus:ring-indigo-500"
                required
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-lg bg-indigo-600 px-4 py-2 text-white transition-colors hover:bg-indigo-700 disabled:bg-gray-400"
            >
              {loading ? 'Processing...' : 'Get Learning Path'}
            </button>
          </form>
        </div>

        {error && (
          <div role="alert" className="rounded-lg bg-white p-6 text-red-600 shadow-lg">
            {error}
          </div>
        )}

        {response && (
          <div className="rounded-lg bg-white p-6 shadow-lg">
            <section className="mb-6">
              <h2 className="mb-3 text-2xl font-semibold text-gray-800">Analysis</h2>
              <div className="space-y-2">
                <p>
                  <strong>Concepts:</strong> {response.triage.concepts.join(', ')}
                </p>
                <p>
                  <strong>Difficulty:</strong> {response.triage.difficulty_level}
                </p>
                <p>
                  <strong>Recommended agent:</strong> {response.triage.recommended_agent}
                </p>
              </div>
            </section>

            <section>
              <h2 className="mb-3 text-2xl font-semibold text-gray-800">{response.concepts.concept}</h2>
              <p className="mb-4 text-gray-700">{response.concepts.explanation}</p>

              <div className="mb-4">
                <h3 className="mb-2 text-lg font-semibold text-gray-800">Examples</h3>
                <ul className="list-inside list-disc space-y-1">
                  {response.concepts.examples.map((example) => (
                    <li key={example} className="text-gray-700">
                      {example}
                    </li>
                  ))}
                </ul>
              </div>

              <div className="mb-4">
                <h3 className="mb-2 text-lg font-semibold text-gray-800">Related Concepts</h3>
                <div className="flex flex-wrap gap-2">
                  {response.concepts.related_concepts.map((concept) => (
                    <span
                      key={concept}
                      className="rounded-full bg-indigo-100 px-3 py-1 text-sm text-indigo-800"
                    >
                      {concept}
                    </span>
                  ))}
                </div>
              </div>

              <div>
                <h3 className="mb-2 text-lg font-semibold text-gray-800">Resources</h3>
                <ul className="space-y-2">
                  {response.concepts.resources.map((resource) => (
                    <li key={resource.url}>
                      <a href={resource.url} className="text-indigo-600 hover:underline">
                        {resource.title}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            </section>
          </div>
        )}
      </div>
    </main>
  )
}
