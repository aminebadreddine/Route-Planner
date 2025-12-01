import { Download, Clock, MapPin, Navigation, TrendingUp } from 'lucide-react'
import { format } from 'date-fns'

function RouteResults({ route, onExportCSV, onExportGeoJSON }) {
  if (!route) {
    return null
  }

  const formatDuration = (seconds) => {
    const hours = Math.floor(seconds / 3600)
    const minutes = Math.floor((seconds % 3600) / 60)
    if (hours > 0) {
      return `${hours}h ${minutes}m`
    }
    return `${minutes}m`
  }

  const formatDistance = (meters) => {
    if (meters >= 1000) {
      return `${(meters / 1000).toFixed(2)} km`
    }
    return `${meters.toFixed(0)} m`
  }

  return (
    <div className="space-y-6">
      {/* Route Summary */}
      <div className="card p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-900">Route Summary</h3>
          <div className="flex gap-2">
            <button
              onClick={onExportCSV}
              className="btn btn-secondary flex items-center gap-2"
            >
              <Download className="h-4 w-4" />
              Export CSV
            </button>
            <button
              onClick={onExportGeoJSON}
              className="btn btn-secondary flex items-center gap-2"
            >
              <Download className="h-4 w-4" />
              Export GeoJSON
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="flex items-center gap-3 p-3 bg-blue-50 rounded-lg">
            <Navigation className="h-6 w-6 text-blue-600" />
            <div>
              <p className="text-sm text-blue-600 font-medium">Total Distance</p>
              <p className="text-lg font-bold text-blue-900">
                {formatDistance(route.total_distance)}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3 p-3 bg-green-50 rounded-lg">
            <Clock className="h-6 w-6 text-green-600" />
            <div>
              <p className="text-sm text-green-600 font-medium">Total Duration</p>
              <p className="text-lg font-bold text-green-900">
                {formatDuration(route.total_duration)}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3 p-3 bg-purple-50 rounded-lg">
            <MapPin className="h-6 w-6 text-purple-600" />
            <div>
              <p className="text-sm text-purple-600 font-medium">Stops</p>
              <p className="text-lg font-bold text-purple-900">
                {route.num_stops}
              </p>
            </div>
          </div>
        </div>

        {route.optimization_method && (
          <div className="mt-4 p-3 bg-yellow-50 rounded-lg">
            <div className="flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-yellow-600" />
              <span className="text-sm text-yellow-800">
                Optimized using {route.optimization_method.replace('_', ' ')} algorithm
              </span>
            </div>
          </div>
        )}
      </div>

      {/* Stops List */}
      <div className="card p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Optimized Route</h3>
        
        <div className="space-y-3">
          {route.stops.map((stop, index) => (
            <div key={index} className="flex items-center gap-4 p-3 border border-gray-200 rounded-lg">
              <div className="w-8 h-8 bg-primary-600 text-white rounded-full flex items-center justify-center text-sm font-bold">
                {index + 1}
              </div>
              
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <MapPin className="h-4 w-4 text-gray-500" />
                  <span className="font-medium text-gray-900">Stop {index + 1}</span>
                </div>
                
                <div className="text-sm text-gray-600">
                  <p>Coordinates: {stop.lat.toFixed(6)}, {stop.lon.toFixed(6)}</p>
                  
                  {stop.eta && (
                    <div className="flex items-center gap-1 mt-1">
                      <Clock className="h-3 w-3" />
                      <span>ETA: {format(new Date(stop.eta), 'HH:mm:ss')}</span>
                    </div>
                  )}
                  
                  {stop.distance_from_previous > 0 && (
                    <p className="mt-1">
                      Distance from previous: {formatDistance(stop.distance_from_previous)}
                    </p>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

export default RouteResults
