import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import {
  User, ArrowLeft, Briefcase, Building2, MapPin, Calendar, Mail, Phone,
  Star, Award, BookOpen, CheckCircle, Clock, Zap, GraduationCap,
  Edit, Trash2, Plus, Eye, Download
} from 'lucide-react'
import { employeesApi, Employee, EmployeeSkill } from '../lib/api'

export function EmployeeProfile() {
  const { id } = useParams<{ id: string }>()
  const [employee, setEmployee] = useState<Employee | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'overview' | 'skills' | 'projects'>('overview')

  useEffect(() => {
    const fetchEmployee = async () => {
      try {
        setLoading(true)
        const response = await employeesApi.get(parseInt(id!))
        setEmployee(response.data)
      } catch (err) {
        setError('Failed to load employee')
        console.error(err)
      } finally {
        setLoading(false)
      }
    }
    fetchEmployee()
  }, [id])

  const getProficiencyColor = (proficiency: number) => {
    if (proficiency >= 0.8) return 'text-success-600 bg-success-100'
    if (proficiency >= 0.6) return 'text-primary-600 bg-primary-100'
    if (proficiency >= 0.4) return 'text-warning-600 bg-warning-100'
    return 'text-secondary-600 bg-secondary-100'
  }

  const getProficiencyLabel = (proficiency: number) => {
    if (proficiency >= 0.8) return 'Expert'
    if (proficiency >= 0.6) return 'Advanced'
    if (proficiency >= 0.4) return 'Intermediate'
    return 'Basic'
  }

  const getSourceBadge = (sourceType: string) => {
    switch (sourceType) {
      case 'certificate': return { label: 'Certificate', color: 'badge-primary', icon: Award }
      case 'project': return { label: 'Project', color: 'badge-success', icon: Briefcase }
      case 'manager_review': return { label: 'Manager Review', color: 'badge-warning', icon: Star }
      case 'self_report': return { label: 'Self-reported', color: 'badge-secondary', icon: User }
      case 'cv': return { label: 'CV/Resume', color: 'badge-primary', icon: BookOpen }
      case 'extracted': return { label: 'AI Extracted', color: 'badge-secondary', icon: Zap }
      default: return { label: sourceType, color: 'badge-secondary', icon: BookOpen }
    }
  }

  const getAvailabilityBadge = (status: string) => {
    switch (status) {
      case 'available': return { label: 'Available', className: 'badge-success', icon: CheckCircle }
      case 'partial': return { label: 'Partial', className: 'badge-warning', icon: Clock }
      case 'booked': return { label: 'Booked', className: 'badge-secondary', icon: Briefcase }
      default: return { label: status, className: 'badge-secondary', icon: Briefcase }
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-4 border-primary-500 border-t-transparent" />
      </div>
    )
  }

  if (error || !employee) {
    return (
      <div className="text-center py-12">
        <User className="w-12 h-12 text-danger-500 mx-auto mb-4" />
        <h2 className="text-lg font-medium text-secondary-900 mb-2">Employee not found</h2>
        <Link to="/employees" className="btn-primary">Back to Employees</Link>
      </div>
    )
  }

  const availability = getAvailabilityBadge(employee.availability_status)
  const AvailabilityIcon = availability.icon

  // Group skills by category
  const skillsByCategory = employee.skills?.reduce((acc, skill) => {
    const cat = skill.category || 'Other'
    if (!acc[cat]) acc[cat] = []
    acc[cat].push(skill)
    return acc
  }, {} as Record<string, EmployeeSkill[]>) || {}

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-4">
          <Link to="/employees" className="btn-ghost">
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <div className="w-20 h-20 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-bold text-2xl">
            {employee.name.split(' ').map(n => n[0]).join('')}
          </div>
          <div>
            <h1 className="text-2xl font-bold text-secondary-900 flex items-center gap-2">
              {employee.name}
              {employee.hidden_talent_skills && employee.hidden_talent_skills.length > 0 && (
                <span className="badge badge-primary flex items-center gap-1">
                  <Star className="w-3 h-3" />
                  Hidden Talent
                </span>
              )}
            </h1>
            <p className="text-secondary-500">{employee.job_title}</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className={`badge ${availability.className} flex items-center gap-1`}>
            <AvailabilityIcon className="w-3 h-3" />
            {availability.label}
          </span>
        </div>
      </div>

      {/* Info Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="card p-4">
          <div className="flex items-center gap-2 text-secondary-500 text-sm">
            <Building2 className="w-4 h-4" />
            <span>{employee.department}</span>
          </div>
        </div>
        <div className="card p-4">
          <div className="flex items-center gap-2 text-secondary-500 text-sm">
            <Briefcase className="w-4 h-4" />
            <span>{employee.team}</span>
          </div>
        </div>
        <div className="card p-4">
          <div className="flex items-center gap-2 text-secondary-500 text-sm">
            <MapPin className="w-4 h-4" />
            <span>{employee.location}</span>
          </div>
        </div>
        <div className="card p-4">
          <div className="flex items-center gap-2 text-secondary-500 text-sm">
            <Calendar className="w-4 h-4" />
            <span>{employee.hire_date ? new Date(employee.hire_date).toLocaleDateString() : '—'}</span>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="card">
        <div className="border-b border-secondary-200">
          <nav className="flex gap-1 p-1" aria-label="Profile tabs">
            <button
              onClick={() => setActiveTab('overview')}
              className={`flex-1 py-2 px-4 rounded-lg text-sm font-medium transition-colors ${
                activeTab === 'overview'
                  ? 'bg-primary-100 text-primary-700'
                  : 'text-secondary-600 hover:bg-secondary-100'
              }`}
            >
              Overview
            </button>
            <button
              onClick={() => setActiveTab('skills')}
              className={`flex-1 py-2 px-4 rounded-lg text-sm font-medium transition-colors ${
                activeTab === 'skills'
                  ? 'bg-primary-100 text-primary-700'
                  : 'text-secondary-600 hover:bg-secondary-100'
              }`}
            >
              Skills ({employee.skills?.length || 0})
            </button>
            <button
              onClick={() => setActiveTab('projects')}
              className={`flex-1 py-2 px-4 rounded-lg text-sm font-medium transition-colors ${
                activeTab === 'projects'
                  ? 'bg-primary-100 text-primary-700'
                  : 'text-secondary-600 hover:bg-secondary-100'
              }`}
            >
              Projects
            </button>
          </nav>
        </div>

        <div className="p-6">
          {/* Overview Tab */}
          {activeTab === 'overview' && (
            <div className="space-y-6">
              {employee.bio && (
                <div>
                  <h3 className="text-lg font-semibold text-secondary-900 mb-2">About</h3>
                  <p className="text-secondary-600 whitespace-pre-wrap">{employee.bio}</p>
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-4 bg-secondary-50 rounded-lg">
                  <h4 className="font-medium text-secondary-900 mb-2">Contact</h4>
                  <div className="space-y-2 text-sm">
                    <div className="flex items-center gap-2 text-secondary-600">
                      <Mail className="w-4 h-4" />
                      <a href={`mailto:${employee.email}`} className="hover:text-primary-600">{employee.email}</a>
                    </div>
                    <div className="flex items-center gap-2 text-secondary-600">
                      <User className="w-4 h-4" />
                      <span>{employee.employee_id}</span>
                    </div>
                  </div>
                </div>

                <div className="p-4 bg-secondary-50 rounded-lg">
                  <h4 className="font-medium text-secondary-900 mb-2">Availability</h4>
                  <div className="space-y-2 text-sm">
                    <div className="flex items-center gap-2">
                      <AvailabilityIcon className={`w-4 h-4 ${availability.className.replace('badge-', 'text-').replace(' ', '-600')}`} />
                      <span className={`font-medium ${availability.className.replace('badge-', 'text-').replace(' ', '-700')}`}>
                        {availability.label}
                      </span>
                    </div>
                    {employee.availability_note && (
                      <p className="text-secondary-600 ml-6">{employee.availability_note}</p>
                    )}
                    {employee.availability_until && (
                      <p className="text-secondary-500 ml-6">
                        Until {new Date(employee.availability_until).toLocaleDateString()}
                      </p>
                    )}
                  </div>
                </div>
              </div>

              <div className="p-4 bg-primary-50 rounded-lg border border-primary-200">
                <h4 className="font-medium text-primary-900 mb-2 flex items-center gap-2">
                  <Zap className="w-4 h-4" />
                  Skill Evidence Sources
                </h4>
                <p className="text-primary-700 text-sm">
                  Skills are weighted by evidence quality: Certificates > Projects > Manager Reviews > Self-reports > AI Extracted.
                  This ensures proficiency levels reflect verified experience, not just claims.
                </p>
              </div>
            </div>
          )}

          {/* Skills Tab */}
          {activeTab === 'skills' && (
            <div>
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-secondary-900">
                  Skills Profile ({employee.skills?.length || 0} skills)
                </h3>
              </div>

              {Object.entries(skillsByCategory).length === 0 ? (
                <div className="text-center py-12">
                  <BookOpen className="w-12 h-12 text-secondary-300 mx-auto mb-4" />
                  <h4 className="text-lg font-medium text-secondary-900 mb-1">No skills recorded</h4>
                  <p className="text-secondary-500">Skills will appear here after CV extraction or manual entry</p>
                </div>
              ) : (
                <div className="space-y-6">
                  {Object.entries(skillsByCategory)
                    .sort(([a], [b]) => a.localeCompare(b))
                    .map(([category, skills]) => (
                      <div key={category}>
                        <h4 className="font-medium text-secondary-900 mb-3 flex items-center gap-2">
                          <span className="badge badge-secondary">{category}</span>
                          <span className="text-sm font-normal text-secondary-500">({skills.length} skills)</span>
                        </h4>
                        <div className="space-y-2">
                          {skills
                            .sort((a, b) => b.proficiency - a.proficiency)
                            .map((skill) => {
                              const color = getProficiencyColor(skill.proficiency)
                              const label = getProficiencyLabel(skill.proficiency)
                              const evidence = skill.evidence[0]
                              const source = evidence ? getSourceBadge(evidence.source_type) : { label: 'Unknown', color: 'badge-secondary', icon: BookOpen }
                              const SourceIcon = source.icon

                              return (
                                <div key={skill.skill_id} className="flex items-center gap-4 p-3 bg-secondary-50 rounded-lg">
                                  <div className="flex-1 min-w-0">
                                    <div className="flex items-center gap-2 flex-wrap">
                                      <span className="font-medium text-secondary-900">{skill.skill_name}</span>
                                      <span className={`badge ${color}`}>{label}</span>
                                    </div>
                                    <div className="progress-bar mt-1" style={{ width: '200px' }}>
                                      <div className={`progress-fill ${color.replace('text-', 'bg-').replace('bg-100', 'bg-500')}`} style={{ width: `${skill.proficiency * 100}%` }} />
                                    </div>
                                  </div>
                                  <div className="flex items-center gap-3 text-sm text-secondary-500">
                                    {evidence && (
                                      <span className={`badge ${source.color} flex items-center gap-1`}>
                                        <SourceIcon className="w-3 h-3" />
                                        {source.label}
                                      </span>
                                    )}
                                    {evidence?.verified && (
                                      <CheckCircle className="w-4 h-4 text-success-600" title="Verified" />
                                    )}
                                  </div>
                                </div>
                              )
                            })}
                        </div>
                      </div>
                    ))}
                </div>
              )}
            </div>
          )}

          {/* Projects Tab */}
          {activeTab === 'projects' && (
            <div>
              <h3 className="text-lg font-semibold text-secondary-900 mb-4">Project History</h3>
              <div className="text-center py-8 text-secondary-500">
                <Briefcase className="w-12 h-12 text-secondary-300 mx-auto mb-4" />
                <p>Project history integration coming soon</p>
                <p className="text-sm">This will show past projects, roles, and skills applied</p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}