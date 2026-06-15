import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { getProducts, getNPSHistory, getReviews } from '../api/client'
import NPSChart from '../components/NPSChart'
import NPSGauge from '../components/NPSGauge'
import PeriodSelector from '../components/PeriodSelector'

const STARS = [5, 4, 3, 2, 1]
const STAR_COLORS = { 5: 'bg-green-500', 4: 'bg-lime-500', 3: 'bg-yellow-400', 2: 'bg-orange-400', 1: 'bg-red-500' }

export default function ProductDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [product, setProduct] = useState(null)
  const [npsData, setNpsData] = useState(null)
  const [reviews, setReviews] = useState([])
  const [period, setPeriod] = useState('1m')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      getProducts(),
      getNPSHistory(id, period),
      getReviews(id, 20),
    ]).then(([products, nps, revs]) => {
      setProduct(products.find(p => p.id === parseInt(id)))
      setNpsData(nps)
      setReviews(revs)
      setLoading(false)
    })
  }, [id, period])

  if (loading) return <div className="min-h-screen flex items-center justify-center text-gray-400">Загрузка...</div>
  if (!product) return <div className="min-h-screen flex items-center justify-center text-gray-400">Продукт не найден</div>

  const total = (npsData?.nps_history || []).reduce((s, d) => s + d.total, 0)

  return (
    <div className="min-h-screen bg-slate-50">
      <div className="bg-white border-b border-gray-100">
        <div className="max-w-5xl mx-auto px-6 py-4 flex items-center gap-4">
          <button onClick={() => navigate('/')} className="text-indigo-600 hover:text-indigo-800 text-sm">
            ← Назад
          </button>
          <h1 className="text-lg font-bold text-gray-900 flex-1 truncate">{product.name}</h1>
          <NPSGauge score={product.current_nps} />
        </div>
      </div>

      <div className="max-w-5xl mx-auto px-6 py-8 space-y-8">
        {/* NPS Stats */}
        {npsData && (
          <div className="grid grid-cols-3 gap-4">
            <div className="bg-green-50 rounded-2xl p-4 text-center">
              <div className="text-2xl font-bold text-green-600">{npsData.promoters_pct?.toFixed(0) ?? '—'}%</div>
              <div className="text-xs text-green-700 mt-1">Промоутеры (5★)</div>
            </div>
            <div className="bg-yellow-50 rounded-2xl p-4 text-center">
              <div className="text-2xl font-bold text-yellow-600">{npsData.passives_pct?.toFixed(0) ?? '—'}%</div>
              <div className="text-xs text-yellow-700 mt-1">Пассивные (4★)</div>
            </div>
            <div className="bg-red-50 rounded-2xl p-4 text-center">
              <div className="text-2xl font-bold text-red-600">{npsData.detractors_pct?.toFixed(0) ?? '—'}%</div>
              <div className="text-xs text-red-700 mt-1">Критики (1-3★)</div>
            </div>
          </div>
        )}

        {/* NPS Chart */}
        <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-base font-semibold text-gray-800">Динамика NPS</h2>
            <PeriodSelector value={period} onChange={setPeriod} />
          </div>
          <NPSChart data={npsData?.nps_history || []} />
        </div>

        {/* Recent Reviews */}
        <div className="bg-white rounded-2xl shadow-sm border border-gray-100 p-6">
          <h2 className="text-base font-semibold text-gray-800 mb-4">Последние отзывы</h2>
          {reviews.length === 0 ? (
            <p className="text-gray-400 text-sm text-center py-8">Отзывов нет</p>
          ) : (
            <div className="space-y-4">
              {reviews.map(r => (
                <div key={r.id} className="border-b border-gray-50 pb-4 last:border-0">
                  <div className="flex items-center gap-2 mb-1">
                    <div className="flex gap-0.5">
                      {[1,2,3,4,5].map(s => (
                        <span key={s} className={`text-sm ${s <= r.rating ? 'text-yellow-400' : 'text-gray-200'}`}>★</span>
                      ))}
                    </div>
                    <span className="text-xs text-gray-400">{r.author}</span>
                    <span className="text-xs text-gray-300 ml-auto">
                      {new Date(r.created_at).toLocaleDateString('ru-RU')}
                    </span>
                  </div>
                  {r.text && <p className="text-sm text-gray-600">{r.text}</p>}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
