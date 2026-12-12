import { Routes, Route, Navigate } from 'react-router-dom'
import { Layout } from './components/Layout'
import { Dashboard } from './pages/Dashboard'
import { Employees } from './pages/Employees'
import { EmployeeProfile } from './pages/EmployeeProfile'
import { Projects } from './pages/Projects'
import { ProjectDetail } from './pages/ProjectDetail'
import { ProjectIntake } from './pages/ProjectIntake'
import { TalentMatch } from './pages/TalentMatch'
import { GapAnalysis } from './pages/GapAnalysis'
import { Settings } from './pages/Settings'

function App() {
  return (
    <Routes>
      <Route path="/" element={<Layout />}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="employees" element={<Employees />} />
        <Route path="employees/:id" element={<EmployeeProfile />} />
        <Route path="projects" element={<Projects />} />
        <Route path="projects/new" element={<ProjectIntake />} />
        <Route path="projects/:id" element={<ProjectDetail />} />
        <Route path="projects/:id/match" element={<TalentMatch />} />
        <Route path="gap-analysis" element={<GapAnalysis />} />
        <Route path="settings" element={<Settings />} />
      </Route>
    </Routes>
  )
}

export default App