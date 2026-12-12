import { useEffect, useState } from 'react'
import { BarChart2, Target, TrendingUp, GraduationCap, Users, Briefcase, AlertCircle, CheckCircle, Loader2, Filter, ChevronDown, Zap } from 'lucide-react'
import { analyticsApi, GapAnalysisResponse } from '../lib/api'

export function GapAnalysis() {
  const [gapData, setGapData] = useState<GapAnalysisResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [department, setDepartment] = useState<string>('')

  const departments = [
    'Engineering',
    'Data & Analytics',
    'Finance',
    'Retail Operations',
    'Product',
    'Marketing',
    'Sales',
    'Customer Success',
    'HR',
  ]

  const runAnalysis = async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await analyticsApi.gapAnalysis({ department: department || undefined })
      setGapData(response.data)
    } catch (err) {
      setError('Failed to run gap analysis')
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    runAnalysis()
  }, [])

  if (loading && !gapData) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-4 border-primary-500 border-t-transparent" />
      </div>
    )
  }

  return (
    <div className="max-w-7xl mx-auto space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900 flex items-center gap-2">
            <BarChart2 className="w-6 h-6 text-primary-600" />
            Gap Analysis
          </h1>
          <p className="text-secondary-500 mt-1">Compare skills needed by projects vs. skills available in the organization</p>
        </div>
        <button
          onClick={runAnalysis}
          disabled={loading}
          className="btn-primary"
        >
          {loading ? (
            <>
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
              Analyzing...
            </>
          ) : (
            <>
              <Zap className="w-4 h-4 mr-2" />
              Run Analysis
            </>
          )}
        </button>
      </div>

      {/* Department Filter */}
      <div className="card p-4">
        <div className="flex flex-col sm:flex-row gap-4 items-start sm:items-center">
          <label className="flex items-center gap-2 text-sm font-medium text-secondary-700">
            <Filter className="w-4 h-4" />
            Department:
          </label>
          <div className="relative flex-1 sm:w-64">
            <select
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="input pr-8 appearance-none"
              disabled={loading}
            >
              <option value="">All Departments</option>
              {departments.map(d => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
            <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-400 pointer-events-none" />
          </div>
          <button
            onClick={runAnalysis}
            disabled={loading}
            className="btn-secondary"
          >
            Apply Filter
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-danger-50 border border-danger-200 rounded-lg flex items-center gap-3 text-danger-700">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {gapData && (
        <>
          {/* Summary Metrics */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="card p-5">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-secondary-500">Skills Needed</p>
                  <p className="text-3xl font-bold text-secondary-900">{gapData.skills_needed.length}</p>
                </div>
                <Target className="w-10 h-10 text-primary-600 bg-primary-100 rounded-lg" />
              </div>
            </div>
            <div className="card p-5">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-secondary-500">Skills Available</p>
                  <p className="text-3xl font-bold text-secondary-900">{gapData.skills_available.length}</p>
                </div>
                <CheckCircle className="w-10 h-10 text-success-600 bg-success-100 rounded-lg" />
              </div>
            </div>
            <div className="card p-5 bg-success-50 border-success-200">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-success-700">Internal Fill Rate</p>
                  <p className="text-3xl font-bold text-success-700">{gapData.internal_fill_rate}%</p>
                </div>
                <TrendingUp className="w-10 h-10 text-success-600 bg-success-100 rounded-lg" />
              </div>
            </div>
            <div className="card p-5 bg-warning-50 border-warning-200">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-warning-700">Hidden Talent Rate</p>
                  <p className="text-3xl font-bold text-warning-700">{gapData.hidden_talent_rate}%</p>
                </div>
                <Users className="w-10 h-10 text-warning-600 bg-warning-100 rounded-lg" />
              </div>
            </div>
          </div>

          {/* Gaps Table */}
          <div className="card">
            <div className="p-5 border-b border-secondary-200 flex items-center justify-between">
              <h2 className="text-lg font-semibold text-secondary-900 flex items-center gap-2">
                <Target className="w-5 h-5 text-danger-600" />
                Skill Gaps ({gapData.gaps.length})
              </h2>
            </div>
            <div className="p-5">
              {gapData.gaps.length === 0 ? (
                <div className="text-center py-8">
                  <CheckCircle className="w-12 h-12 text-success-500 mx-auto mb-4" />
                  <h3 className="text-lg font-medium text-secondary-900 mb-1">No significant gaps found!</h3>
                  <p className="text-secondary-500">The organization has sufficient skills to cover current project needs.</p>
                </div>
              ) : (
                <div className="table-container">
                  <table className="table">
                    <thead>
                      <tr>
                        <th>Skill</th>
                        <th>Category</th>
                        <th>Required</th>
                        <th>Available</th>
                        <th>Gap</th>
                        <th>Priority</th>
                        <th>Projects</th>
                        <th>Top Candidates</th>
                      </tr>
                    </thead>
                    <tbody>
                      {gapData.gaps.map((gap) => (
                        <tr key={gap.skill}>
                          <td className="font-medium text-secondary-900">{gap.skill}</td>
                          <td><span className="badge badge-secondary">{gap.category}</span></td>
                          <td>
                            <div className="progress-bar w-20">
                              <div className="progress-fill bg-primary-500" style={{ width: `${gap.required_level * 100}%` }} />
                            </div>
                          </td>
                          <td>
                            <div className="progress-bar w-20">
                              <div className="progress-fill bg-success-500" style={{ width: `${gap.available_level * 100}%` }} />
                            </div>
                          </td>
                          <td>
                            <span className={`font-mono font-semibold ${
                              gap.gap > 0.5 ? 'text-danger-600' : gap.gap > 0.2 ? 'text-warning-600' : 'text-success-600'
                            }`}>
                              {Math.round(gap.gap * 100)}%
                            </span>
                          </td>
                          <td>
                            <span className={`badge ${gap.critical ? 'badge-danger' : 'badge-warning'}`}>
                              {gap.critical ? 'Critical' : 'Nice to Have'}
                            </span>
                          </td>
                          <td className="text-sm text-secondary-500 max-w-xs truncate">
                            {gap.projects.join(', ')}
                          </td>
                          <td>
                            <div className="flex flex-wrap gap-1">
                              {gap.candidates.slice(0, 3).map((c) => (
                                <span key={c.id} className="skill-tag badge-primary" title={`${c.name} (${Math.round(c.proficiency * 100)}%)`}>
                                  {c.name.split(' ').map(n => n[0]).join('')}
                                </span>
                              ))}
                              {gap.candidates.length > 3 && (
                                <span className="skill-tag badge-secondary">+{gap.candidates.length - 3}</span>
                              )}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>

          {/* Train / Move / Hire Recommendations */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {/* Train */}
            <div className="card">
              <div className="p-5 border-b border-secondary-200 bg-success-50">
                <h2 className="text-lg font-semibold text-success-800 flex items-center gap-2">
                  <GraduationCap className="w-5 h-5" />
                  Train ({gapData.train_move_hire.train.length})
                </h2>
              </div>
              <div className="p-5">
                {gapData.train_move_hire.train.length === 0 ? (
                  <p className="text-secondary-500 text-center py-8">No training recommendations</p>
                ) : (
                  <div className="space-y-3">
                    {gapData.train_move_hire.train.map((t, idx) => (
                      <div key={idx} className="p-3 bg-success-50 rounded-lg border border-success-100">
                        <div className="flex items-center justify-between">
                          <span className="font-medium text-secondary-900">{t.skill}</span>
                          <span className="badge badge-success">{t.confidence}</span>
                        </div>
                        <p className="text-sm text-secondary-600 mt-1">
                          Based on: {t.based_on.join(', ')}
                        </p>
                        <p className="text-sm text-secondary-500 mt-1">
                          Estimated: {t.estimated_weeks} weeks
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Move */}
            <div className="card">
              <div className="p-5 border-b border-secondary-200 bg-primary-50">
                <h2 className="text-lg font-semibold text-primary-800 flex items-center gap-2">
                  <Users className="w-5 h-5" />
                  Internal Move ({gapData.train_move_hire.move.length})
                </h2>
              </div>
              <div className="p-5">
                {gapData.train_move_hire.move.length === 0 ? (
                  <p className="text-secondary-500 text-center py-8">No internal move recommendations</p>
                ) : (
                  <div className="space-y-3">
                    {gapData.train_move_hire.move.map((m, idx) => (
                      <div key={idx} className="p-3 bg-primary-50 rounded-lg border border-primary-100">
                        <span className="font-medium text-secondary-900">{m.skill}</span>
                        <p className="text-sm text-secondary-600 mt-1">{m.note}</p>
                        <span className="badge badge-primary">{m.confidence}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Hire */}
            <div className="card">
              <div className="p-5 border-b border-secondary-200 bg-danger-50">
                <h2 className="text-lg font-semibold text-danger-800 flex items-center gap-2">
                  <Briefcase className="w-5 h-5" />
                  External Hire ({gapData.train_move_hire.hire.length})
                </h2>
              </div>
              <div className="p-5">
                {gapData.train_move_hire.hire.length === 0 ? (
                  <p className="text-secondary-500 text-center py-8">No external hire needed</p>
                ) : (
                  <div className="space-y-3">
                    {gapData.train_move_hire.hire.map((h, idx) => (
                      <div key={idx} className="p-3 bg-danger-50 rounded-lg border border-danger-100">
                        <span className="font-medium text-secondary-900">{h.skill}</span>
                        <p className="text-sm text-secondary-600 mt-1">{h.note}</p>
                        <p className="text-sm text-secondary-500 mt-1">
                          Estimated hiring time: {h.estimated_weeks} weeks
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Skills Available Overview */}
          <div className="card">
            <div className="p-5 border-b border-secondary-200">
              <h2 className="text-lg font-semibold text-secondary-900 flex items-center gap-2">
                <TrendingUp className="w-5 h-5 text-success-600" />
                Skills Available in Organization
              </h2>
            </div>
            <div className="p-5">
              <div className="table-container">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Skill</th>
                      <th>Category</th>
                      <th>Max Proficiency</th>
                      <th>Employees with Skill</th>
                    </tr>
                  </thead>
                  <tbody>
                    {gapData.skills_available
                      .sort((a, b) => b.max_proficiency - a.max_proficiency)
                      .slice(0, 20)
                      .map((skill) => (
                        <tr key={skill.skill}>
                          <td className="font-medium text-secondary-900">{skill.skill}</td>
                          <td><span className="badge badge-secondary">{skill.category}</span></td>
                          <td>
                            <div className="progress-bar w-32">
                              <div className="progress-fill bg-success-500" style={{ width: `${skill.max_proficiency * 100}%` }} />
                            </div>
                          </td>
                          <td className="font-mono text-secondary-700">{skill.employee_count}</td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  )
}