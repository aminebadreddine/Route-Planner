import { useState } from 'react'
import { useForm, useFieldArray } from 'react-hook-form'
import { Plus, Trash2, MapPin } from 'lucide-react'
import toast from 'react-hot-toast'

function RouteForm({ onSubmit, isLoading }) {
  const { control, handleSubmit, register, formState: { errors } } = useForm({
    defaultValues: {
      stops: [
        { lat: '', lon: '' },
        { lat: '', lon: '' }
      ]
    }
  })

  const { fields, append, remove } = useFieldArray({
    control,
    name: 'stops'
  })

  const [currentLocation, setCurrentLocation] = useState(null)

  const getCurrentLocation = () => {
    if (!navigator.geolocation) {
      toast.error('Geolocation is not supported by this browser')
      return
    }

    toast.loading('Getting current location...')
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setCurrentLocation({
          lat: position.coords.latitude,
          lon: position.coords.longitude
        })
        toast.dismiss()
        toast.success('Location obtained!')
      },
      (error) => {
        toast.dismiss()
        toast.error('Failed to get location: ' + error.message)
      }
    )
  }

  const addCurrentLocation = () => {
    if (currentLocation) {
      append({ lat: currentLocation.lat.toString(), lon: currentLocation.lon.toString() })
    }
  }

  const onFormSubmit = (data) => {
    // Validate that we have at least 2 stops
    if (data.stops.length < 2) {
      toast.error('Please add at least 2 stops')
      return
    }

    // Convert string coordinates to numbers
    const stops = data.stops.map(stop => ({
      lat: parseFloat(stop.lat),
      lon: parseFloat(stop.lon)
    }))

    // Validate coordinates
    for (let i = 0; i < stops.length; i++) {
      const stop = stops[i]
      if (isNaN(stop.lat) || isNaN(stop.lon)) {
        toast.error(`Invalid coordinates for stop ${i + 1}`)
        return
      }
      if (stop.lat < -90 || stop.lat > 90) {
        toast.error(`Invalid latitude for stop ${i + 1}`)
        return
      }
      if (stop.lon < -180 || stop.lon > 180) {
        toast.error(`Invalid longitude for stop ${i + 1}`)
        return
      }
    }

    onSubmit(stops)
  }

  return (
    <div className="card p-6">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-xl font-semibold text-gray-900">Route Planner</h2>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={getCurrentLocation}
            className="btn btn-secondary flex items-center gap-2"
          >
            <MapPin className="h-4 w-4" />
            Get Location
          </button>
          {currentLocation && (
            <button
              type="button"
              onClick={addCurrentLocation}
              className="btn btn-primary"
            >
              Add Current Location
            </button>
          )}
        </div>
      </div>

      <form onSubmit={handleSubmit(onFormSubmit)} className="space-y-4">
        <div className="space-y-3">
          {fields.map((field, index) => (
            <div key={field.id} className="flex gap-3 items-start">
              <div className="flex-1 grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Latitude {index + 1}
                  </label>
                  <input
                    type="number"
                    step="any"
                    className="input"
                    placeholder="e.g., 43.7384"
                    {...register(`stops.${index}.lat`, { 
                      required: 'Latitude is required',
                      valueAsNumber: true
                    })}
                  />
                  {errors.stops?.[index]?.lat && (
                    <p className="text-red-500 text-xs mt-1">
                      {errors.stops[index].lat.message}
                    </p>
                  )}
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Longitude {index + 1}
                  </label>
                  <input
                    type="number"
                    step="any"
                    className="input"
                    placeholder="e.g., 7.4246"
                    {...register(`stops.${index}.lon`, { 
                      required: 'Longitude is required',
                      valueAsNumber: true
                    })}
                  />
                  {errors.stops?.[index]?.lon && (
                    <p className="text-red-500 text-xs mt-1">
                      {errors.stops[index].lon.message}
                    </p>
                  )}
                </div>
              </div>
              {fields.length > 2 && (
                <button
                  type="button"
                  onClick={() => remove(index)}
                  className="mt-6 p-2 text-red-500 hover:text-red-700 hover:bg-red-50 rounded-lg transition-colors"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              )}
            </div>
          ))}
        </div>

        <div className="flex gap-3">
          <button
            type="button"
            onClick={() => append({ lat: '', lon: '' })}
            className="btn btn-secondary flex items-center gap-2"
          >
            <Plus className="h-4 w-4" />
            Add Stop
          </button>
          
          <button
            type="submit"
            disabled={isLoading}
            className="btn btn-primary flex-1"
          >
            {isLoading ? 'Optimizing Route...' : 'Optimize Route'}
          </button>
        </div>
      </form>

      <div className="mt-4 p-3 bg-amber-50 border border-amber-200 rounded-lg">
        <p className="text-sm text-amber-900">
          <strong>⚠️ Important:</strong> Please use coordinates within Monaco area. 
          The routing service is currently configured for Monaco locations.
        </p>
        <p className="text-sm text-amber-800 mt-2">
          <strong>Example coordinates:</strong> Monaco-Ville (43.7384, 7.4246), 
          Monte Carlo (43.7404, 7.4276), Fontvieille (43.7272, 7.4189)
        </p>
      </div>
    </div>
  )
}

export default RouteForm
