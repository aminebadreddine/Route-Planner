import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { routeApi } from '../services/api'
import RouteForm from '../components/RouteForm'
import RouteMap from '../components/RouteMap'
import RouteResults from '../components/RouteResults'
import toast from 'react-hot-toast'

function RoutePlanner() {
  const [optimizedRoute, setOptimizedRoute] = useState(null)
  const queryClient = useQueryClient()

  // Health check query
  const { data: healthStatus } = useQuery({
    queryKey: ['health'],
    queryFn: routeApi.healthCheck,
    refetchInterval: 30000, // Check every 30 seconds
  })

  // Route optimization mutation
  const optimizeRouteMutation = useMutation({
    mutationFn: routeApi.optimizeRoute,
    onSuccess: (data) => {
      setOptimizedRoute(data)
      toast.success('Route optimized successfully!')
      // Invalidate routes query to refresh recent routes
      queryClient.invalidateQueries(['routes'])
    },
    onError: (error) => {
      toast.error(error.response?.data?.error || 'Failed to optimize route')
    },
  })

  const handleRouteOptimization = (stops) => {
    optimizeRouteMutation.mutate(stops)
  }

  const exportToCSV = () => {
    if (!optimizedRoute) return

    const csvContent = [
      ['Stop', 'Latitude', 'Longitude', 'ETA', 'Distance from Previous (km)'],
      ...optimizedRoute.stops.map((stop, index) => [
        index + 1,
        stop.lat,
        stop.lon,
        stop.eta ? new Date(stop.eta).toISOString() : '',
        stop.distance_from_previous ? (stop.distance_from_previous / 1000).toFixed(2) : ''
      ])
    ].map(row => row.join(',')).join('\n')

    const blob = new Blob([csvContent], { type: 'text/csv' })
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `route_${new Date().toISOString().split('T')[0]}.csv`
    a.click()
    window.URL.revokeObjectURL(url)
    
    toast.success('Route exported to CSV')
  }

  const exportToGeoJSON = () => {
    if (!optimizedRoute) return

    const geojson = {
      type: 'FeatureCollection',
      features: [
        {
          type: 'Feature',
          properties: {
            name: 'Optimized Route',
            total_distance: optimizedRoute.total_distance,
            total_duration: optimizedRoute.total_duration,
            num_stops: optimizedRoute.num_stops
          },
          geometry: {
            type: 'LineString',
            coordinates: optimizedRoute.stops.map(stop => [stop.lon, stop.lat])
          }
        },
        ...optimizedRoute.stops.map((stop, index) => ({
          type: 'Feature',
          properties: {
            name: `Stop ${index + 1}`,
            stop_number: index + 1,
            eta: stop.eta,
            distance_from_previous: stop.distance_from_previous
          },
          geometry: {
            type: 'Point',
            coordinates: [stop.lon, stop.lat]
          }
        }))
      ]
    }

    const blob = new Blob([JSON.stringify(geojson, null, 2)], { type: 'application/json' })
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `route_${new Date().toISOString().split('T')[0]}.geojson`
    a.click()
    window.URL.revokeObjectURL(url)
    
    toast.success('Route exported to GeoJSON')
  }

  return (
    <div className="space-y-6">
      {/* Health Status */}
      {healthStatus && (
        <div className={`p-4 rounded-lg ${
          healthStatus.status === 'healthy' 
            ? 'bg-green-50 border border-green-200' 
            : 'bg-yellow-50 border border-yellow-200'
        }`}>
          <div className="flex items-center justify-between">
            <div>
              <h3 className={`font-medium ${
                healthStatus.status === 'healthy' ? 'text-green-800' : 'text-yellow-800'
              }`}>
                System Status: {healthStatus.status}
              </h3>
              <p className={`text-sm ${
                healthStatus.status === 'healthy' ? 'text-green-600' : 'text-yellow-600'
              }`}>
                Database: {healthStatus.services.database} | 
                Redis: {healthStatus.services.redis} | 
                OSRM: {healthStatus.services.osrm}
              </p>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Route Form */}
        <div>
          <RouteForm
            onSubmit={handleRouteOptimization}
            isLoading={optimizeRouteMutation.isLoading}
          />
        </div>

        {/* Route Map */}
        <div>
          <RouteMap route={optimizedRoute} />
        </div>
      </div>

      {/* Route Results */}
      {optimizedRoute && (
        <RouteResults
          route={optimizedRoute}
          onExportCSV={exportToCSV}
          onExportGeoJSON={exportToGeoJSON}
        />
      )}
    </div>
  )
}

export default RoutePlanner
