import { useQuery } from '@tanstack/react-query'
import { routeApi } from '../services/api'
import { BarChart3, Clock, Database, TrendingUp, Activity } from 'lucide-react'

function MetricsDashboard() {
  const { data: metrics, isLoading: metricsLoading } = useQuery({
    queryKey: ['metrics'],
    queryFn: routeApi.getMetrics,
    refetchInterval: 10000, // Refresh every 10 seconds
  })

  const { data: routes, isLoading: routesLoading } = useQuery({
    queryKey: ['routes'],
    queryFn: () => routeApi.getRoutes(1, 10),
    refetchInterval: 30000, // Refresh every 30 seconds
  })

  if (metricsLoading || routesLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <Activity className="h-8 w-8 animate-spin text-primary-600 mx-auto mb-2" />
          <p className="text-gray-600">Loading metrics...</p>
        </div>
      </div>
    )
  }

  const formatNumber = (num) => {
    if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`
    if (num >= 1000) return `${(num / 1000).toFixed(1)}K`
    return num?.toFixed(0) || '0'
  }

  const formatPercentage = (num) => {
    return `${(num * 100).toFixed(1)}%`
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Metrics Dashboard</h1>
        <div className="text-sm text-gray-500">
          Last updated: {new Date().toLocaleTimeString()}
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <div className="card p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Total Requests</p>
              <p className="text-2xl font-bold text-gray-900">
                {formatNumber(metrics?.total_requests || 0)}
              </p>
            </div>
            <Database className="h-8 w-8 text-blue-600" />
          </div>
        </div>

        <div className="card p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Cache Hit Rate</p>
              <p className="text-2xl font-bold text-gray-900">
                {formatPercentage(metrics?.cache_hit_rate || 0)}
              </p>
            </div>
            <TrendingUp className="h-8 w-8 text-green-600" />
          </div>
        </div>

        <div className="card p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">Avg Latency</p>
              <p className="text-2xl font-bold text-gray-900">
                {(metrics?.avg_latency_ms || 0).toFixed(0)}ms
              </p>
            </div>
            <Clock className="h-8 w-8 text-yellow-600" />
          </div>
        </div>

        <div className="card p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600">OSRM Success Rate</p>
              <p className="text-2xl font-bold text-gray-900">
                {formatPercentage(metrics?.osrm_success_rate || 0)}
              </p>
            </div>
            <BarChart3 className="h-8 w-8 text-purple-600" />
          </div>
        </div>
      </div>

      {/* Detailed Performance Metrics */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Performance Metrics</h3>
          
          <div className="space-y-4">
            <div className="flex justify-between items-center py-2 border-b border-gray-100">
              <span className="text-sm font-medium text-gray-600">Average Latency</span>
              <span className="text-sm font-bold text-gray-900">
                {(metrics?.avg_latency_ms || 0).toFixed(1)} ms
              </span>
            </div>
            
            <div className="flex justify-between items-center py-2 border-b border-gray-100">
              <span className="text-sm font-medium text-gray-600">95th Percentile Latency</span>
              <span className="text-sm font-bold text-gray-900">
                {(metrics?.p95_latency_ms || 0).toFixed(1)} ms
              </span>
            </div>
            
            <div className="flex justify-between items-center py-2 border-b border-gray-100">
              <span className="text-sm font-medium text-gray-600">Cache Hit Rate</span>
              <span className="text-sm font-bold text-gray-900">
                {formatPercentage(metrics?.cache_hit_rate || 0)}
              </span>
            </div>
            
            <div className="flex justify-between items-center py-2">
              <span className="text-sm font-medium text-gray-600">OSRM Success Rate</span>
              <span className="text-sm font-bold text-gray-900">
                {formatPercentage(metrics?.osrm_success_rate || 0)}
              </span>
            </div>
          </div>
        </div>

        {/* Recent Routes */}
        <div className="card p-6">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Recent Routes</h3>
          
          {routes?.routes?.length > 0 ? (
            <div className="space-y-3">
              {routes.routes.slice(0, 5).map((route) => (
                <div key={route.id} className="flex justify-between items-center py-2 border-b border-gray-100 last:border-b-0">
                  <div>
                    <p className="text-sm font-medium text-gray-900">
                      Route #{route.id}
                    </p>
                    <p className="text-xs text-gray-500">
                      {route.num_stops} stops • {new Date(route.created_at).toLocaleString()}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-bold text-gray-900">
                      {(route.total_distance / 1000).toFixed(1)} km
                    </p>
                    <p className="text-xs text-gray-500">
                      {Math.floor(route.total_duration / 60)}m
                    </p>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <BarChart3 className="h-12 w-12 text-gray-300 mx-auto mb-2" />
              <p className="text-gray-500">No routes found</p>
            </div>
          )}
        </div>
      </div>

      {/* System Status */}
      <div className="card p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">System Performance</h3>
        
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="text-center p-4 bg-gray-50 rounded-lg">
            <div className="text-2xl font-bold text-gray-900 mb-1">
              {formatNumber(metrics?.total_requests || 0)}
            </div>
            <div className="text-sm text-gray-600">Total Requests</div>
          </div>
          
          <div className="text-center p-4 bg-gray-50 rounded-lg">
            <div className="text-2xl font-bold text-gray-900 mb-1">
              {formatPercentage(metrics?.cache_hit_rate || 0)}
            </div>
            <div className="text-sm text-gray-600">Cache Efficiency</div>
          </div>
          
          <div className="text-center p-4 bg-gray-50 rounded-lg">
            <div className="text-2xl font-bold text-gray-900 mb-1">
              {(metrics?.avg_latency_ms || 0).toFixed(0)}ms
            </div>
            <div className="text-sm text-gray-600">Response Time</div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default MetricsDashboard
