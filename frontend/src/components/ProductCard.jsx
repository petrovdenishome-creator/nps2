import { useNavigate } from 'react-router-dom'
import NPSGauge from './NPSGauge'
import NPSSparkline from './NPSSparkline'

export default function ProductCard({ product, npsHistory }) {
  const navigate = useNavigate()

  return (
    <div
      className="bg-white rounded-2xl shadow-sm border border-gray-100 p-5 cursor-pointer hover:shadow-md transition-shadow"
      onClick={() => navigate(`/product/${product.id}`)}
    >
      <div className="flex items-start justify-between mb-3">
        <h3 className="text-sm font-semibold text-gray-800 leading-tight flex-1 mr-3">
          {product.name}
        </h3>
        <NPSGauge score={product.current_nps} />
      </div>

      <div className="mb-3">
        <NPSSparkline data={npsHistory} />
      </div>

      <div className="text-xs text-gray-400">
        {product.total_reviews} отзывов всего
      </div>
    </div>
  )
}
