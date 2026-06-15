import { useEffect, useState } from 'react'
import { getProducts, getNPSHistory, getSummaries, triggerSync, triggerAnalysis, createMockData } from '../api/client'
import ProductCard from '../components/ProductCard'
import PeriodSelector from '../components/PeriodSelector'
import SummaryAlert from '../components/SummaryAlert'

export default function Dashboard() {
  const [products, setProducts] = useState([])
  const [histories, setHistories] = useState({})
  const [summaries, setSummaries] = useState([])
  const [period, setPeriod] = useState('1m')
  const [loading, setLoading] = useState(true)
  const [syncing, setSyncing] = useState(false)
  const [message, setMessage] = useState('')

  const loadData = async () => {
    setLoading(true)
    try {
      const [prods, sums] = await Promise.all([getProducts(), getSummaries()])
      setProducts(prods)
      setSummaries(sums)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { loadData() }, [])

  useEffect(() => {
    if (products.length === 0) return
    Promise.all(
      products.map(p => getNPSHistory(p.id, period).then(h => ({ id: p.id, history: h.nps_history })))
    ).then(results => {
      const map = {}
      results.forEach(r => { map[r.id] = r.history })
      setHistories(map)
    })
  }, [products, period])

  const handleSync = async () => {
    setSyncing(true)
    setMessage('')
    try {
      await triggerSync()
      setMessage('Синхронизация завершена')
      await loadData()
    } catch (e) {
      setMessage('Ошибка синхронизации')
    } finally {
      setSyncing(false)
    }
  }

  const handleMockData = async () => {
    setSyncing(true)
    try {
      const res = await createMockData()
      setMessage(res.message)
      await loadData()
    } catch (e) {
      setMessage('Ошибка создания тестовых данных')
    } finally {
      setSyncing(false)
    }
  }

  const handleAnalyze = async () => {
    setSyncing(true)
    try {
      await triggerAnalysis()
      setMessage('Анализ завершён')
      const sums = await getSummaries()
      setSummaries(sums)
    } catch (e) {
      setMessage('Ошибка анализа')
    } finally {
      setSyncing(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <div className="bg-white border-b border-gray-100 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div>
            <h1 className="text-xl font-bold text-gray-900">Drinksome NPS Analytics</h1>
            <p className="text-xs text-gray-400">Ozon Marketplace · Анализ отзывов</p>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={handleMockData}
              disabled={syncing}
              className="text-xs px-3 py-2 rounded-lg border border-gray-200 text-gray-600 hover:bg-gray-50 disabled:opacity-50"
            >
              Тестовые данные
            </button>
            <button
              onClick={handleAnalyze}
              disabled={syncing}
              className="text-xs px-3 py-2 rounded-lg border border-indigo-200 text-indigo-600 hover:bg-indigo-50 disabled:opacity-50"
            >
              Запустить анализ
            </button>
            <button
              onClick={handleSync}
              disabled={syncing}
              className="text-xs px-4 py-2 rounded-lg bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              {syncing ? 'Загрузка...' : 'Синхронизация'}
            </button>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-6 py-8">
        {message && (
          <div className="mb-4 px-4 py-3 bg-blue-50 border border-blue-200 rounded-xl text-sm text-blue-700">
            {message}
          </div>
        )}

        {/* Period selector + products */}
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold text-gray-800">Продукты</h2>
          <PeriodSelector value={period} onChange={setPeriod} />
        </div>

        {loading ? (
          <div className="text-center py-16 text-gray-400">Загрузка...</div>
        ) : products.length === 0 ? (
          <div className="text-center py-16 text-gray-400">
            <p className="text-lg mb-2">Продукты не найдены</p>
            <p className="text-sm">Нажмите «Тестовые данные» для заполнения или «Синхронизация» для загрузки из Ozon</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4 mb-10">
            {products.map(p => (
              <ProductCard
                key={p.id}
                product={p}
                npsHistory={histories[p.id] || []}
              />
            ))}
          </div>
        )}

        {/* Daily summaries */}
        <div>
          <h2 className="text-lg font-semibold text-gray-800 mb-4">Ежедневная сводка</h2>
          <SummaryAlert summaries={summaries} />
        </div>
      </div>
    </div>
  )
}
