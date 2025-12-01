import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import RoutePlanner from './pages/RoutePlanner'
import MetricsDashboard from './pages/MetricsDashboard'
import { Toaster } from 'react-hot-toast'

function App() {
  return (
    <div className="min-h-screen bg-gray-50">
      <Layout>
        <Routes>
          <Route path="/" element={<RoutePlanner />} />
          <Route path="/metrics" element={<MetricsDashboard />} />
        </Routes>
      </Layout>
      <Toaster position="top-right" />
    </div>
  )
}

export default App
