import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { FolderKanban, ArrowLeft, Clock, CheckCircle, PauseCircle, AlertTriangle, Users, Target, Edit, Zap, Trash2 } from 'lucide-react'
import { projectsApi, Project } from '../lib/api'

export function ProjectDetail() {
  const { id } = useParams<{ id: string }>()
  const [project, setProject] = useState<Project | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchProject = async () => {
      try {
        setLoading(true)
        const response = await projectsApi.get(parseInt(id!))
        setProject(response.data)
      } catch (err) {
        setError('Failed to load project')
        console.error(err)
      } finally {
        setLoading(false)
      }
    }
    fetchProject()
  }, [id])

  const getStatusConfig = (status: string) => {
    switch (status) {
      case 'planning': return { label: 'Planning', className: 'badge-primary', icon: Clock, bg: 'bg-primary-50', text: 'text-primary-700' }
      case 'active': return { label: 'Active', className: 'badge-success', icon: CheckCircle, bg: 'bg-success-50', text: 'text-success-700' }
      case 'on_hold': return { label: 'On Hold', className: 'badge-warning', icon: PauseCircle, bg: 'bg-warning-50', text: 'text-warning-700' }
      case 'completed': return { label: 'Completed', className: 'badge-secondary', icon: CheckCircle, bg: 'bg-secondary-50', text: 'text-secondary-700' }
      default: return { label: status, className: 'badge-secondary', icon: AlertTriangle, bg: 'bg-secondary-50', text: 'text-secondary-700' }
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-4 border-primary-500 border-t-transparent" />
      </div>
    )
  }

  if (error || !project) {
    return (
      <div className="text-center py-12">
        <AlertTriangle className="w-12 h-12 text-danger-500 mx-auto mb-4" />
        <h2 className="text-lg font-medium text-secondary-900 mb-2">Project not found</h2>
        <Link to="/projects" className="btn-primary">Back to Projects</Link>
      </div>
    )
  }

  const statusConfig = getStatusConfig(project.status)
  const StatusIcon = statusConfig.icon

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-4">
          <Link to="/projects" className="btn-ghost">
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-secondary-900 flex items-center gap-2">
              <FolderKanban className="w-6 h-6 text-primary-600" />
              {project.name}
            </h1>
            <div className="flex items-center gap-4 mt-1 text-sm text-secondary-500">
              <span className="font-mono">{project.project_id}</span>
              <span>•</span>
              <span>{project.department || 'No department'}</span>
            </div>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <Link to={`/projects/${project.id}/match`} className="btn-primary">
            <Zap className="w-4 h-4 mr-2" />
            Match Talent
          </Link>
        </div>
      </div>

      {/* Project Info Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Status & Timeline */}
        <div className={`card p-5 ${statusConfig.bg}`}>
          <div className="flex items-center gap-2 mb-2">
            <StatusIcon className={`w-5 h-5 ${statusConfig.text}`} />
            <h3 className="font-semibold text-secondary-900">Status</h3>
          </div>
          <p className={`text-lg font-medium ${statusConfig.text}`}>{statusConfig.label}</p>
        </div>

        {/* Team Size */}
        <div className="card p-5">
          <div className="flex items-center gap-2 mb-2">
            <Users className="w-5 h-5 text-primary-600" />
            <h3 className="font-semibold text-secondary-900">Team</h3>
          </div>
          <p className="text-2xl font-bold text-secondary-900">{project.team_members.length} members</p>
        </div>

        {/* Required Skills Count */}
        <div className="card p-5">
          <div className="flex items-center gap-2 mb-2">
            <Target className="w-5 h-5 text-success-600" />
            <h3 className="font-semibold text-secondary-900">Required Skills</h3>
          </div>
          <p className="text-2xl font-bold text-secondary-900">{project.required_skills.length}</p>
        </div>
      </div>

      {/* Description */}
      {project.description && (
        <div className="card p-6">
          <h2 className="text-lg font-semibold text-secondary-900 mb-3">Description</h2>
          <p className="text-secondary-600 whitespace-pre-wrap">{project.description}</p>
        </div>
      )}

      {/* Required Skills & Team */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Required Skills */}
        <div className="card">
          <div className="p-5 border-b border-secondary-200 flex items-center justify-between">
            <h2 className="text-lg font-semibold text-secondary-900 flex items-center gap-2">
              <Target className="w-5 h-5 text-primary-600" />
              Required Skills
            </h2>
          </div>
          <div className="p-5">
            {project.required_skills.length === 0 ? (
              <p className="text-secondary-500 text-center py-8">No skills defined for this project</p>
            ) : (
              <div className="space-y-3">
                {project.required_skills.map((rs) => (
                  <div key={rs.skill_id} className="flex items-center justify-between p-3 bg-secondary-50 rounded-lg">
                    <div className="flex items-center gap-3">
                      <span className="badge badge-secondary">{rs.category}</span>
                      <span className="font-medium text-secondary-900">{rs.skill_name}</span>
                    </div>
                    <div className="flex items-center gap-3">
                      <div className="progress-bar w-24">
                        <div
                          className={`progress-fill ${rs.required_level >= 0.7 ? 'bg-danger-500' : rs.required_level >= 0.5 ? 'bg-warning-500' : 'bg-primary-500'}`}
                          style={{ width: `${rs.required_level * 100}%` }}
                        />
                      </div>
                      <span className="text-sm font-mono text-secondary-600 w-12 text-right">
                        {Math.round(rs.required_level * 100)}%
                      </span>
                      {rs.is_critical && (
                        <span className="badge badge-danger">Critical</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Current Team */}
        <div className="card">
          <div className="p-5 border-b border-secondary-200 flex items-center justify-between">
            <h2 className="text-lg font-semibold text-secondary-900 flex items-center gap-2">
              <Users className="w-5 h-5 text-primary-600" />
              Current Team
            </h2>
          </div>
          <div className="p-5">
            {project.team_members.length === 0 ? (
              <p className="text-secondary-500 text-center py-8">No team members assigned yet</p>
            ) : (
              <div className="space-y-3">
                {project.team_members.map((member) => (
                  <Link
                    key={member.id}
                    to={`/employees/${member.id}`}
                    className="flex items-center gap-3 p-3 bg-secondary-50 rounded-lg hover:bg-secondary-100 transition-colors"
                  >
                    <div className="w-10 h-10 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-medium">
                      {member.name.split(' ').map(n => n[0]).join('')}
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-secondary-900 truncate">{member.name}</p>
                      <p className="text-sm text-secondary-500 truncate">{member.job_title || 'No title'}</p>
                    </div>
                    <span className={`badge ${
                      member.availability_status === 'available' ? 'badge-success' :
                      member.availability_status === 'partial' ? 'badge-warning' : 'badge-secondary'
                    }`}>
                      {member.availability_status}
                    </span>
                  </Link>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Timeline */}
      {(project.start_date || project.end_date) && (
        <div className="card p-6">
          <h2 className="text-lg font-semibold text-secondary-900 mb-4 flex items-center gap-2">
            <Clock className="w-5 h-5 text-primary-600" />
            Timeline
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {project.start_date && (
              <div className="p-4 bg-secondary-50 rounded-lg">
                <p className="text-sm font-medium text-secondary-500">Start Date</p>
                <p className="text-lg font-semibold text-secondary-900">
                  {new Date(project.start_date).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' })}
                </p>
              </div>
            )}
            {project.end_date && (
              <div className="p-4 bg-secondary-50 rounded-lg">
                <p className="text-sm font-medium text-secondary-500">End Date</p>
                <p className="text-lg font-semibold text-secondary-900">
                  {new Date(project.end_date).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' })}
                </p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Actions */}
      <div className="card p-6 border-t border-secondary-200 bg-secondary-50">
        <h3 className="font-medium text-secondary-900 mb-4">Actions</h3>
        <div className="flex flex-wrap gap-3">
          <Link to={`/projects/${project.id}/match`} className="btn-primary">
            <Zap className="w-4 h-4 mr-2" />
            Find Internal Talent
          </Link>
          <Link to="/gap-analysis" className="btn-secondary">
            <Target className="w-4 h-4 mr-2" />
            Run Gap Analysis
          </Link>
        </div>
      </div>
    </div>
  )
}