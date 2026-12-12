import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Users, FolderKanban, Target, TrendingUp, Building2, Zap, ArrowUpRight, Clock, CheckCircle, AlertTriangle } from 'lucide-react'
import { analyticsApi } from '../lib/api'
import { DashboardMetrics } from '../lib/api'

export function Dashboard() {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchMetrics = async () => {
      try {
        const response = await analyticsApi.dashboardMetrics()
        setMetrics(response.data)
      } catch (err) {
        setError('Failed to load dashboard metrics')
        console.error(err)
      } finally {
        setLoading(false)
      }
    }
    fetchMetrics()
  }, [])

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-4 border-primary-500 border-t-transparent" />
      </div>
    )
  }

  if (error || !metrics) {
    return (
      <div className="text-center py-12">
        <AlertTriangle className="w-12 h-12 text-danger-500 mx-auto mb-4" />
        <h2 className="text-lg font-medium text-secondary-900 mb-2">Unable to load dashboard</h2>
        <p className="text-secondary-500 mb-4">{error}</p>
      </div>
    )
  }

  const statCards = [
    {
      name: 'Total Employees',
      value: metrics.total_employees,
      icon: Users,
      color: 'primary',
      change: '+5 this month',
      trend: 'up',
      href: '/employees',
    },
    {
      name: 'Active Projects',
      value: metrics.active_projects,
      icon: FolderKanban,
      color: 'secondary',
      change: `${metrics.total_projects} total`,
      trend: 'neutral',
      href: '/projects',
    },
    {
      name: 'Available Talent',
      value: metrics.available_employees,
      icon: Target,
      color: 'success',
      change: `${Math.round(metrics.available_employees / metrics.total_employees * 100)}% of workforce`,
      trend: 'up',
      href: '/employees?availability=available',
    },
    {
      name: 'Skills Tracked',
      value: metrics.total_skills,
      icon: TrendingUp,
      color: 'warning',
      change: `${metrics.skills_per_employee} avg per person`,
      trend: 'up',
      href: '/settings',
    },
  ]

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Dashboard</h1>
          <p className="text-secondary-500 mt-1">Nimbus Retail — Skills Intelligence Overview</p>
        </div>
        <Link to="/projects/new" className="btn-primary btn-lg">
          <Zap className="w-5 h-5 mr-2" />
          New Project Intake
        </Link>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((stat) => (
          <Link key={stat.name} to={stat.href} className="card-hover p-5 group">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-sm font-medium text-secondary-500 mb-1">{stat.name}</p>
                <p className="text-3xl font-bold text-secondary-900">{stat.value}</p>
                <p className="text-sm text-secondary-500 mt-1">{stat.change}</p>
              </div>
              <div className={`w-12 h-12 rounded-xl bg-${stat.color}-100 flex items-center justify-center text-${stat.color}-600 group-hover:scale-110 transition-transform`}>
                <stat.icon className="w-6 h-6" aria-hidden="true" />
              </div>
            </div>
          </Link>
        ))}
      </div>

      {/* Quick Actions & Insights */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Quick Actions */}
        <div className="card p-6">
          <h2 className="text-lg font-semibold text-secondary-900 mb-4 flex items-center gap-2">
            <Zap className="w-5 h-5 text-primary-600" />
            Quick Actions
          </h2>
          <div className="space-y-3">
            <Link to="/projects/new" className="flex items-center gap-4 p-4 card-hover group">
              <div className="w-10 h-10 rounded-lg bg-primary-100 flex items-center justify-center text-primary-600 group-hover:bg-primary-200 transition-colors">
                <FileText className="w-5 h-5" />
              </div>
              <div className="flex-1">
                <p className="font-medium text-secondary-900">Create Project Intake</p>
                <p className="text-sm text-secondary-500">Describe a project in plain language, extract required skills</p>
              </div>
              <ArrowUpRight className="w-5 h-5 text-secondary-400 group-hover:text-primary-600 transition-colors" />
            </Link>
            <Link to="/gap-analysis" className="flex items-center gap-4 p-4 card-hover group">
              <div className="w-10 h-10 rounded-lg bg-success-100 flex items-center justify-center text-success-600 group-hover:bg-success-200 transition-colors">
                <BarChart2 className="w-5 h-5" />
              </div>
              <div className="flex-1">
                <p className="font-medium text-secondary-900">Run Gap Analysis</p>
                <p className="text-sm text-secondary-500">See skills needed vs available across teams and projects</p>
              </div>
              <ArrowUpRight className="w-5 h-5 text-secondary-400 group-hover:text-primary-600 transition-colors" />
            </Link>
            <Link to="/employees" className="flex items-center gap-4 p-4 card-hover group">
              <div className="w-10 h-10 rounded-lg bg-warning-100 flex items-center justify-center text-warning-600 group-hover:bg-warning-200 transition-colors">
                <Users className="w-5 h-5" />
              </div>
              <div className="flex-1">
                <p className="font-medium text-secondary-900">Browse Employees</p>
                <p className="text-sm text-secondary-500">Search and filter by skills, department, availability</p>
              </div>
              <ArrowUpRight className="w-5 h-5 text-secondary-400 group-hover:text-primary-600 transition-colors" />
            </Link>
          </div>
        </div>

        {/* Key Insights */}
        <div className="card p-6">
          <h2 className="text-lg font-semibold text-secondary-900 mb-4 flex items-center gap-2">
            <TrendingUp className="w-5 h-5 text-success-600" />
            Key Insights
          </h2>
          <div className="space-y-4">
            <div className="flex items-start gap-3 p-3 bg-success-50 rounded-lg">
              <CheckCircle className="w-5 h-5 text-success-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-medium text-secondary-900">High Internal Fill Potential</p>
                <p className="text-sm text-secondary-600">Most roles can be filled internally. The system identifies hidden talent beyond job titles.</p>
              </div>
            </div>
            <div className="flex items-start gap-3 p-3 bg-primary-50 rounded-lg">
              <Zap className="w-5 h-5 text-primary-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-medium text-secondary-900">Evidence-Based Proficiency</p>
                <p className="text-sm text-secondary-600">Skills are weighted by source: certificates > projects > manager reviews > self-reports > extracted.</p>
              </div>
            </div>
            <div className="flex items-start gap-3 p-3 bg-warning-50 rounded-lg">
              <AlertTriangle className="w-5 h-5 text-warning-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-medium text-secondary-900">Availability Matters</p>
                <p className="text-sm text-secondary-600">{metrics.total_employees - metrics.available_employees} employees currently booked. Matching considers availability.</p>
              </div>
            </div>
            <div className="flex items-start gap-3 p-3 bg-secondary-50 rounded-lg">
              <Building2 className="w-5 h-5 text-secondary-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="font-medium text-secondary-900">{metrics.departments.length} Departments Connected</p>
                <p className="text-sm text-secondary-600">Cross-functional talent discovery across Engineering, Finance, Retail Ops, Product, and more.</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Top Skills */}
      <div className="card">
        <div className="p-6 border-b border-secondary-200">
          <h2 className="text-lg font-semibold text-secondary-900 flex items-center gap-2">
            <TrendingUp className="w-5 h-5 text-primary-600" />
            Top Skills Across Organization
          </h2>
        </div>
        <div className="p-6">
          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Skill</th>
                  <th>Category</th>
                  <th className="text-right">Employees</th>
                  <th>Proficiency Trend</th>
                </tr>
              </thead>
              <tbody>
                {metrics.top_skills.slice(0, 10).map((skill, index) => (
                  <tr key={skill.skill}>
                    <td className="font-medium text-secondary-900">{skill.skill}</td>
                    <td>
                      <span className="badge badge-secondary">{skill.category}</span>
                    </td>
                    <td className="text-right font-mono text-secondary-700">{skill.employees}</td>
                    <td>
                      <div className="progress-bar w-32">
                        <div
                          className="progress-fill bg-primary-500"
                          style={{ width: `${Math.min(100, (skill.employees / metrics.total_employees) * 100 + 20)}%` }}
                        />
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Demo Scenario Callout */}
      <div className="card bg-primary-50 border-primary-200">
        <div className="p-6">
          <div className="flex items-start gap-4">
            <div className="w-10 h-10 rounded-lg bg-primary-600 flex items-center justify-center text-white flex-shrink-0">
              <Zap className="w-5 h-5" />
            </div>
            <div className="flex-1">
              <h3 className="text-lg font-semibold text-primary-900 mb-1">Demo Scenario: Demand Forecasting Dashboard</h3>
              <p className="text-primary-700 mb-3">
                Nimbus Retail (60 people) needs to staff a demand-forecasting dashboard project.
                The system will find hidden talent — like a Finance Analyst with forecasting experience
                and a Store Operations Manager with retail domain knowledge.
              </p>
              <Link to="/projects/new" className="btn-primary">
                Try Project Intake →
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}