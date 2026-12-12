import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Users, Search, Filter, ChevronDown, Building2, Briefcase, MapPin, Clock, CheckCircle, Star, Award } from 'lucide-react'
import { employeesApi, EmployeeSummary } from '../lib/api'

export function Employees() {
  const [employees, setEmployees] = useState<EmployeeSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [departmentFilter, setDepartmentFilter] = useState<string>('')
  const [teamFilter, setTeamFilter] = useState<string>('')
  const [skillFilter, setSkillFilter] = useState<string>('')
  const [availabilityFilter, setAvailabilityFilter] = useState<string>('')
  const [departments, setDepartments] = useState<string[]>([])
  const [teams, setTeams] = useState<string[]>([])

  useEffect(() => {
    const fetchEmployees = async () => {
      try {
        setLoading(true)
        const response = await employeesApi.list({
          department: departmentFilter || undefined,
          team: teamFilter || undefined,
          skill: skillFilter || undefined,
          availability: availabilityFilter || undefined,
          limit: 100,
        })
        setEmployees(response.data)

        // Extract unique departments and teams
        const depts = [...new Set(response.data.map(e => e.department).filter(Boolean))] as string[]
        const tms = [...new Set(response.data.map(e => e.team).filter(Boolean))] as string[]
        setDepartments(depts)
        setTeams(tms)
      } catch (err) {
        setError('Failed to load employees')
        console.error(err)
      } finally {
        setLoading(false)
      }
    }
    fetchEmployees()
  }, [departmentFilter, teamFilter, skillFilter, availabilityFilter])

  const filteredEmployees = employees.filter(e =>
    e.name.toLowerCase().includes(search.toLowerCase()) ||
    e.job_title?.toLowerCase().includes(search.toLowerCase()) ||
    e.department?.toLowerCase().includes(search.toLowerCase()) ||
    e.team?.toLowerCase().includes(search.toLowerCase())
  )

  const getAvailabilityBadge = (status: string) => {
    switch (status) {
      case 'available': return { label: 'Available', className: 'badge-success', icon: CheckCircle }
      case 'partial': return { label: 'Partial', className: 'badge-warning', icon: Clock }
      case 'booked': return { label: 'Booked', className: 'badge-secondary', icon: Briefcase }
      default: return { label: status, className: 'badge-secondary', icon: Briefcase }
    }
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-secondary-900 flex items-center gap-2">
          <Users className="w-6 h-6 text-primary-600" />
          Employees
        </h1>
        <p className="text-secondary-500 mt-1">Browse and search talent across the organization</p>
      </div>

      {/* Stats Bar */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="card p-4">
          <p className="text-sm font-medium text-secondary-500">Total Employees</p>
          <p className="text-2xl font-bold text-secondary-900">{employees.length}</p>
        </div>
        <div className="card p-4">
          <p className="text-sm font-medium text-secondary-500">Available</p>
          <p className="text-2xl font-bold text-success-600">
            {employees.filter(e => e.availability_status === 'available').length}
          </p>
        </div>
        <div className="card p-4">
          <p className="text-sm font-medium text-secondary-500">Departments</p>
          <p className="text-2xl font-bold text-secondary-900">{departments.length}</p>
        </div>
        <div className="card p-4">
          <p className="text-sm font-medium text-secondary-500">Avg Skills</p>
          <p className="text-2xl font-bold text-secondary-900">
            {employees.length > 0
              ? (employees.reduce((sum, e) => sum + e.skills_count, 0) / employees.length).toFixed(1)
              : 0}
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="card p-4">
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-secondary-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search name, title, department..."
              className="input pl-10"
            />
          </div>

          <div className="relative">
            <Building2 className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-secondary-400" />
            <select
              value={departmentFilter}
              onChange={(e) => setDepartmentFilter(e.target.value)}
              className="input pl-10 pr-8 appearance-none"
            >
              <option value="">All Departments</option>
              {departments.map(d => <option key={d} value={d}>{d}</option>)}
            </select>
            <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-400 pointer-events-none" />
          </div>

          <div className="relative">
            <Briefcase className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-secondary-400" />
            <select
              value={teamFilter}
              onChange={(e) => setTeamFilter(e.target.value)}
              className="input pl-10 pr-8 appearance-none"
            >
              <option value="">All Teams</option>
              {teams.map(t => <option key={t} value={t}>{t}</option>)}
            </select>
            <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-400 pointer-events-none" />
          </div>

          <div className="relative">
            <Clock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-secondary-400" />
            <select
              value={availabilityFilter}
              onChange={(e) => setAvailabilityFilter(e.target.value)}
              className="input pl-10 pr-8 appearance-none"
            >
              <option value="">All Availability</option>
              <option value="available">Available</option>
              <option value="partial">Partial</option>
              <option value="booked">Booked</option>
            </select>
            <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-400 pointer-events-none" />
          </div>
        </div>
      </div>

      {/* Employees Table */}
      <div className="card">
        {loading ? (
          <div className="p-8 text-center">
            <div className="animate-spin rounded-full h-8 w-8 border-4 border-primary-500 border-t-transparent mx-auto mb-4" />
            <p className="text-secondary-500">Loading employees...</p>
          </div>
        ) : error ? (
          <div className="p-8 text-center text-danger-600">Failed to load employees</div>
        ) : filteredEmployees.length === 0 ? (
          <div className="p-8 text-center">
            <Users className="w-12 h-12 text-secondary-300 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-secondary-900 mb-1">No employees found</h3>
            <p className="text-secondary-500">Try adjusting your search or filters</p>
          </div>
        ) : (
          <>
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Employee</th>
                    <th>Role</th>
                    <th>Department</th>
                    <th>Team</th>
                    <th>Availability</th>
                    <th>Skills</th>
                    <th className="text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredEmployees.map((employee) => {
                    const availability = getAvailabilityBadge(employee.availability_status)
                    const AvailabilityIcon = availability.icon
                    return (
                      <tr key={employee.id}>
                        <td>
                          <Link to={`/employees/${employee.id}`} className="font-medium text-secondary-900 hover:text-primary-600 transition-colors">
                            {employee.name}
                          </Link>
                          <p className="text-sm text-secondary-500">{employee.employee_id}</p>
                        </td>
                        <td className="text-secondary-600">{employee.job_title || '—'}</td>
                        <td>
                          <span className="badge badge-secondary">{employee.department || '—'}</span>
                        </td>
                        <td className="text-secondary-600">{employee.team || '—'}</td>
                        <td>
                          <span className={`badge ${availability.className} flex items-center gap-1`}>
                            <AvailabilityIcon className="w-3 h-3" />
                            {availability.label}
                          </span>
                        </td>
                        <td className="font-mono text-secondary-700">{employee.skills_count}</td>
                        <td className="text-right">
                          <Link to={`/employees/${employee.id}`} className="btn-secondary btn-sm">
                            View Profile
                          </Link>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
            <div className="p-4 border-t border-secondary-200 flex items-center justify-between text-sm text-secondary-500">
              <span>Showing {filteredEmployees.length} of {employees.length} employees</span>
            </div>
          </>
        )}
      </div>
    </div>
  )
}