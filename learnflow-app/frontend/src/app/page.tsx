'use client'

import { useState } from 'react'

export default function Home() {
  const [query, setQuery] = useState('')
  const [userId, setUserId] = useState('user-123')
  const [response, setResponse] = useState<any>(null)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)

    try {
      // Call triage agent
      const triageRes = await fetch('http://triage-agent:8000/triage', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_query: query, user_id: userId })
      })
      const triageData = await triageRes.json()

      // Call concepts agent
      const conceptsRes = await fetch('http://concepts-agent:8001/explain', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          concepts: triageData.concepts,
          user_id: userId,
          difficulty_level: triageData.difficulty_level
        })
      })
      const conceptsData = await conceptsRes.json()

      setResponse({ triage: triageData, concepts: conceptsData })
    } catch (error) {
      console.error('Error:', error)
      setResponse({ error: 'Failed to fetch data' })
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 p-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-4xl font-bold text-indigo-900 mb-2">LearnFlow</h1>
        <p className="text-gray-600 mb-8">AI-Powered Personalized Learning</p>

        <div className="bg-white rounded-lg shadow-lg p-6 mb-6">
          <form onSubmit={handleSubmit}>
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                What would you like to learn?
              </label>
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="e.g., How do I learn Python?"
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
                required
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-indigo-600 text-white py-2 px-4 rounded-lg hover:bg-indigo-700 disabled:bg-gray-400 transition-colors"
            >
              {loading ? 'Processing...' : 'Get Learning Path'}
            </button>
          </form>
        </div>

        {response && (
          <div className="bg-white rounded-lg shadow-lg p-6">
            {response.error ? (
              <div className="text-red-600">{response.error}</div>
            ) : (
              <>
                <div className="mb-6">
                  <h2 className="text-2xl font-semibold text-gray-800 mb-3">Analysis</h2>
                  <div className="space-y-2">
                    <p><strong>Concepts:</strong> {response.triage?.concepts?.join(', ')}</p>
                    <p><strong>Difficulty:</strong> {response.triage?.difficulty_level}</p>
                  </div>
                </div>

                {response.concepts && (
                  <div>
                    <h2 className="text-2xl font-semibold text-gray-800 mb-3">
                      {response.concepts.concept}
                    </h2>
                    <p className="text-gray-700 mb-4">{response.concepts.explanation}</p>

                    <div className="mb-4">
                      <h3 className="text-lg font-semibold text-gray-800 mb-2">Examples</h3>
                      <ul className="list-disc list-inside space-y-1">
                        {response.concepts.examples?.map((ex: string, i: number) => (
                          <li key={i} className="text-gray-700">{ex}</li>
                        ))}
                      </ul>
                    </div>

                    <div className="mb-4">
                      <h3 className="text-lg font-semibold text-gray-800 mb-2">Related Concepts</h3>
                      <div className="flex flex-wrap gap-2">
                        {response.concepts.related_concepts?.map((concept: string, i: number) => (
                          <span key={i} className="bg-indigo-100 text-indigo-800 px-3 py-1 rounded-full text-sm">
                            {concept}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div>
                      <h3 className="text-lg font-semibold text-gray-800 mb-2">Resources</h3>
                      <ul className="space-y-2">
                        {response.concepts.resources?.map((resource: any, i: number) => (
                          <li key={i}>
                            <a href={resource.url} className="text-indigo-600 hover:underline">
                              {resource.title}
                            </a>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                )}
              </>
            )}
          </div>
        )}
      </div>
    </main>
  )
}
