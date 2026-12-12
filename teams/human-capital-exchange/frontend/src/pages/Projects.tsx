import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { FolderKanban, Plus, Search, Filter, ChevronDown, Clock, CheckCircle, PauseCircle, AlertTriangle } from 'lucide-react'
import { projectsApi, Project, ProjectSummary } from '../lib/api'

export function Projects() {
  const [projects, setProjects] = useState<Project[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('')

  useEffect(() => {
    const fetchProjects = async () => {
      try {
        setLoading(true)
        const response = await projectsApi.list({ status: statusFilter || undefined })
        setProjects(response.data)
      } catch (err) {
        setError('Failed to load projects')
        console.error(err)
      } finally {
        setLoading(false)
      }
    }
    fetchProjects()
  }, [statusFilter])

  const filteredProjects = projects.filter(p =>
    p.name.toLowerCase().includes(search.toLowerCase()) ||
    p.project_id.toLowerCase().includes(search.toLowerCase()) ||
    p.description?.toLowerCase().includes(search.toLowerCase())
  )

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'planning': return { label: 'Planning', className: 'badge-primary', icon: Clock }
      case 'active': return { label: 'Active', className: 'badge-success', icon: CheckCircle }
      case 'on_hold': return { label: 'On Hold', className: 'badge-warning', icon: PauseCircle }
      case 'completed': return { label: 'Completed', className: 'badge-secondary', icon: CheckCircle }
      default: return { label: status, className: 'badge-secondary', icon: AlertTriangle }
    }
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900 flex items-center gap-2">
            <FolderKanban className="w-6 h-6 text-primary-600" />
            Projects
          </h1>
          <p className="text-secondary-500 mt-1">Manage project requirements and track staffing</p>
        </div>
        <Link to="/projects/new" className="btn-primary">
          <Plus className="w-4 h-4 mr-2" />
          New Project Intake
        </Link>
      </div>

      {/* Search & Filters */}
      <div className="card p-4">
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-secondary-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search projects..."
              className="input pl-10"
            />
          </div>
          <div className="relative">
            <Filter className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-secondary-400" />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="input pl-10 pr-8 appearance-none"
            >
              <option value="">All Statuses</option>
              <option value="planning">Planning</option>
              <option value="active">Active</option>
              <option value="on_hold">On Hold</option>
              <option value="completed">Completed</option>
            </select>
            <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-400 pointer-events-none" />
          </div>
        </div>
      </div>

      {/* Projects Table */}
      <div className="card">
        {loading ? (
          <div className="p-8 text-center">
            <div className="animate-spin rounded-full h-8 w-8 border-4 border-primary-500 border-t-transparent mx-auto mb-4" />
            <p className="text-secondary-500">Loading projects...</p>
          </div>
        ) : error ? (
          <div className="p-8 text-center text-danger-600">Failed to load projects</div>
        ) : filteredProjects.length === 0 ? (
          <div className="p-8 text-center">
            <FolderKanban className="w-12 h-12 text-secondary-300 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-secondary-900 mb-1">No projects found</h3>
            <p className="text-secondary-500 mb-4">
              {search || statusFilter ? 'Try adjusting your search or filters' : 'Create your first project to get started'}
            </p>
            {!search && !statusFilter && (
              <Link to="/projects/new" className="btn-primary inline-flex">
                <Plus className="w-4 h-4 mr-2" />
                Create Project
              </Link>
            )}
          </div>
        ) : (
          <>
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Project</th>
                    <th>ID</th>
                    <th>Department</th>
                    <th>Status</th>
                    <th>Required Skills</th>
                    <th>Team</th>
                    <th>Timeline</th>
                    <th className="text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredProjects.map((project) => {
                    const status = getStatusBadge(project.status)
                    const StatusIcon = status.icon
                    return (
                      <tr key={project.id}>
                        <td>
                          <Link to={`/projects/${project.id}`} className="font-medium text-secondary-900 hover:text-primary-600 transition-colors">
                            {project.name}
                          </Link>
                        </td>
                        <td className="font-mono text-sm text-secondary-500">{project.project_id}</td>
                        <td>
                          <span className="badge badge-secondary">{project.department || '—'}</span>
                        </td>
                        <td>
                          <span className={`badge ${status.className} flex items-center gap-1`}>
                            <StatusIcon className="w-3 h-3" />
                            {status.label}
                          </span>
                        </td>
                        <td>
                          <div className="flex flex-wrap gap-1">
                            {project.required_skills.slice(0, 3).map((rs) => (
                              <span key={rs.skill_id} className="skill-tag">
                                {rs.skill_name}
                              </span>
                            ))}
                            {project.required_skills.length > 3 && (
                              <span className="skill-tag badge-secondary">+{project.required_skills.length - 3} more</span>
                            )}
                          </div>
                        </td>
                        <td className="font-mono text-secondary-700">{project.team_members.length}</td>
                        <td className="text-sm text-secondary-500">
                          {project.start_date ? new Date(project.start_date).toLocaleDateString() : 'Not set'}
                          {project.end_date && ` – ${new Date(project.end_date).toLocaleDateString()}`}
                        </td>
                        <td className="text-right">
                          <div className="flex items-center justify-end gap-2">
                            <Link to={`/projects/${project.id}/match`} className="btn-secondary btn-sm">
                              Match Talent
                            </Link>
                            <Link to={`/projects/${project.id}`} className="btn-ghost btn-sm">
                              View
                            </Link>
                          </div>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
            <div className="p-4 border-t border-secondary-200 flex items-center justify-between text-sm text-secondary-500">
              <span>Showing {filteredProjects.length} of {projects.length} projects</span>
            </div>
          </>
        )}
      </div>
    </div>
  )
}