import { useEffect, useRef } from 'react'
import { MapContainer, TileLayer, Polyline, Marker, Popup } from 'react-leaflet'
import L from 'leaflet'
import { MapPin, Clock, Navigation } from 'lucide-react'
import { format } from 'date-fns'

// Fix for default markers in react-leaflet
delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
})

function RouteMap({ route, height = '400px' }) {
  const mapRef = useRef()

  useEffect(() => {
    if (route && route.stops && mapRef.current) {
      // Fit map to show all stops
      const bounds = L.latLngBounds(route.stops.map(stop => [stop.lat, stop.lon]))
      mapRef.current.fitBounds(bounds, { padding: [20, 20] })
    }
  }, [route])

  if (!route || !route.stops || route.stops.length === 0) {
    return (
      <div className="card p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">Route Map</h3>
        <div 
          className="flex items-center justify-center bg-gray-100 rounded-lg text-gray-500"
          style={{ height }}
        >
          <div className="text-center">
            <MapPin className="h-12 w-12 mx-auto mb-2 opacity-50" />
            <p>No route to display</p>
          </div>
        </div>
      </div>
    )
  }

  // Use geometry from OSRM if available (follows roads), otherwise fall back to straight lines
  const routePath = route.geometry || route.stops.map(stop => [stop.lat, stop.lon])
  const center = route.stops[0] ? [route.stops[0].lat, route.stops[0].lon] : [0, 0]

  return (
    <div className="card p-6">
      <h3 className="text-lg font-semibold text-gray-900 mb-4">Route Map</h3>
      
      <div style={{ height }} className="rounded-lg overflow-hidden">
        <MapContainer
          center={center}
          zoom={13}
          ref={mapRef}
          style={{ height: '100%', width: '100%' }}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          
          {/* Route polyline - now follows actual roads! */}
          <Polyline
            positions={routePath}
            color="#3b82f6"
            weight={4}
            opacity={0.8}
          />
          
          {/* Stop markers */}
          {route.stops.map((stop, index) => (
            <Marker key={index} position={[stop.lat, stop.lon]}>
              <Popup>
                <div className="p-2">
                  <div className="flex items-center gap-2 mb-2">
                    <div className="w-6 h-6 bg-primary-600 text-white rounded-full flex items-center justify-center text-xs font-bold">
                      {index + 1}
                    </div>
                    <span className="font-medium">Stop {index + 1}</span>
                  </div>
                  
                  <div className="space-y-1 text-sm">
                    <div className="flex items-center gap-2">
                      <Navigation className="h-3 w-3 text-gray-500" />
                      <span>{stop.lat.toFixed(6)}, {stop.lon.toFixed(6)}</span>
                    </div>
                    
                    {stop.eta && (
                      <div className="flex items-center gap-2">
                        <Clock className="h-3 w-3 text-gray-500" />
                        <span>ETA: {format(new Date(stop.eta), 'HH:mm')}</span>
                      </div>
                    )}
                    
                    {stop.distance_from_previous > 0 && (
                      <div className="text-xs text-gray-500">
                        Distance from previous: {(stop.distance_from_previous / 1000).toFixed(2)} km
                      </div>
                    )}
                  </div>
                </div>
              </Popup>
            </Marker>
          ))}
        </MapContainer>
      </div>
    </div>
  )
}

export default RouteMap
