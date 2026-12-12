import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import {
  Search, Users, Target, Zap, AlertCircle, CheckCircle, Clock,
  Eye, BookOpen, GraduationCap, Briefcase, ArrowLeft, Filter,
  ChevronDown, Star, Award, TrendingUp
} from 'lucide-react'
import { projectsApi, ProjectMatchResponse, CandidateMatch } from '../lib/api'

export function TalentMatch() {
  const { id } = useParams<{ id: string }>()
  const [matchData, setMatchData] = useState<ProjectMatchResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [filterAvailability, setFilterAvailability] = useState<string>('')
  const [filterHiddenTalent, setFilterHiddenTalent] = useState(false)
  const [sortBy, setSortBy] = useState<'score' | 'availability' | 'hidden'>('score')

  useEffect(() => {
    const fetchMatches = async () => {
      try {
        setLoading(true)
        const response = await projectsApi.match(parseInt(id!))
        setMatchData(response.data)
      } catch (err) {
        setError('Failed to load talent matches')
        console.error(err)
      } finally {
        setLoading(false)
      }
    }
    fetchMatches()
  }, [id])

  const filteredCandidates = matchData?.candidates
    ?.filter(c => {
      if (filterAvailability === 'available' && !c.availability_match) return false
      if (filterAvailability === 'partial' && c.employee.availability_status !== 'partial') return false
      if (filterAvailability === 'booked' && c.employee.availability_status !== 'booked') return false
      if (filterHiddenTalent && c.hidden_talent_skills.length === 0) return false
      if (search && !c.employee.name.toLowerCase().includes(search.toLowerCase()) &&
          !c.employee.job_title?.toLowerCase().includes(search.toLowerCase()) &&
          !c.skill_matches.some(sm => sm.skill.toLowerCase().includes(search.toLowerCase()))) {
        return false
      }
      return true
    })
    ?.sort((a, b) => {
      if (sortBy === 'score') return b.overall_score - a.overall_score
      if (sortBy === 'availability') return (a.availability_match ? 0 : 1) - (b.availability_match ? 0 : 1)
      if (sortBy === 'hidden') return b.hidden_talent_skills.length - a.hidden_talent_skills.length
      return 0
    }) || []

  const getScoreColor = (score: number) => {
    if (score >= 0.8) return 'text-success-600 bg-success-100'
    if (score >= 0.6) return 'text-primary-600 bg-primary-100'
    if (score >= 0.4) return 'text-warning-600 bg-warning-100'
    return 'text-danger-600 bg-danger-100'
  }

  const getAvailabilityBadge = (status: string) => {
    switch (status) {
      case 'available': return { label: 'Available', className: 'badge-success', icon: CheckCircle }
      case 'partial': return { label: 'Partial', className: 'badge-warning', icon: Clock }
      case 'booked': return { label: 'Booked', className: 'badge-secondary', icon: BookOpen }
      default: return { label: status, className: 'badge-secondary', icon: BookOpen }
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-4 border-primary-500 border-t-transparent" />
      </div>
    )
  }

  if (error || !matchData) {
    return (
      <div className="text-center py-12">
        <AlertCircle className="w-12 h-12 text-danger-500 mx-auto mb-4" />
        <h2 className="text-lg font-medium text-secondary-900 mb-2">Failed to load matches</h2>
        <Link to="/projects" className="btn-primary">Back to Projects</Link>
      </div>
    )
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-4">
          <Link to={`/projects/${id}`} className="btn-ghost">
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-secondary-900 flex items-center gap-2">
              <Zap className="w-6 h-6 text-primary-600" />
              Talent Match
            </h1>
            <p className="text-secondary-500 mt-1">{matchData.project_name}</p>
          </div>
        </div>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <div className="card p-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-secondary-500">Roles Needed</p>
              <p className="text-3xl font-bold text-secondary-900">{matchData.summary.roles_needed}</p>
            </div>
            <Target className="w-10 h-10 text-primary-600 bg-primary-100 rounded-lg" />
          </div>
        </div>
        <div className="card p-5 bg-success-50 border-success-200">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-success-700">Fillable Internally</p>
              <p className="text-3xl font-bold text-success-700">{matchData.summary.roles_fillable_internally}</p>
            </div>
            <CheckCircle className="w-10 h-10 text-success-600 bg-success-100 rounded-lg" />
          </div>
        </div>
        <div className="card p-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-secondary-500">Internal Fill Rate</p>
              <p className="text-3xl font-bold text-secondary-900">{matchData.summary.internal_fill_rate}%</p>
            </div>
            <TrendingUp className="w-10 h-10 text-success-600 bg-success-100 rounded-lg" />
          </div>
        </div>
        <div className="card p-5 bg-warning-50 border-warning-200">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-warning-700">Hidden Talent Found</p>
              <p className="text-3xl font-bold text-warning-700">{matchData.summary.hidden_talent_found}</p>
            </div>
            <Star className="w-10 h-10 text-warning-600 bg-warning-100 rounded-lg" />
          </div>
        </div>
        <div className="card p-5">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-secondary-500">Available Candidates</p>
              <p className="text-3xl font-bold text-secondary-900">{matchData.summary.available_candidates}</p>
            </div>
            <Users className="w-10 h-10 text-primary-600 bg-primary-100 rounded-lg" />
          </div>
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
              placeholder="Search candidates, skills, titles..."
              className="input pl-10"
            />
          </div>
          <div className="relative">
            <Filter className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-secondary-400" />
            <select
              value={filterAvailability}
              onChange={(e) => setFilterAvailability(e.target.value)}
              className="input pl-10 pr-8 appearance-none"
            >
              <option value="">All Availability</option>
              <option value="available">Available</option>
              <option value="partial">Partial</option>
              <option value="booked">Booked</option>
            </select>
            <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-400 pointer-events-none" />
          </div>
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={filterHiddenTalent}
              onChange={(e) => setFilterHiddenTalent(e.target.checked)}
              className="w-4 h-4 rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
            />
            <span className="text-sm text-secondary-700">Hidden talent only</span>
          </label>
          <div className="relative">
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as any)}
              className="input pr-8 appearance-none"
            >
              <option value="score">Sort: Match Score</option>
              <option value="availability">Sort: Availability</option>
              <option value="hidden">Sort: Hidden Talent</option>
            </select>
            <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-400 pointer-events-none" />
          </div>
        </div>
      </div>

      {/* Candidates List */}
      <div className="card">
        <div className="p-5 border-b border-secondary-200">
          <h2 className="text-lg font-semibold text-secondary-900">
            Top {filteredCandidates.length} Candidates
            {filteredCandidates.length !== matchData.candidates.length && (
              <span className="ml-2 text-sm font-normal text-secondary-500">
                (filtered from {matchData.candidates.length})
              </span>
            )}
          </h2>
        </div>
        <div className="divide-y divide-secondary-200">
          {filteredCandidates.map((candidate, index) => (
            <CandidateCard
              key={candidate.employee.id}
              candidate={candidate}
              rank={index + 1}
            />
          ))}
          {filteredCandidates.length === 0 && (
            <div className="p-8 text-center">
              <Users className="w-12 h-12 text-secondary-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-secondary-900 mb-1">No candidates match filters</h3>
              <p className="text-secondary-500">Try adjusting your search or filters</p>
            </div>
          )}
        </div>
      </div>

      {/* Hidden Talent Insight */}
      {matchData.summary.hidden_talent_found > 0 && (
        <div className="card bg-primary-50 border-primary-200">
          <div className="p-6">
            <div className="flex items-start gap-4">
              <div className="w-10 h-10 rounded-lg bg-primary-600 flex items-center justify-center text-white flex-shrink-0">
                <Star className="w-5 h-5" />
              </div>
              <div className="flex-1">
                <h3 className="text-lg font-semibold text-primary-900 mb-2">Hidden Talent Discovered!</h3>
                <p className="text-primary-700 mb-3">
                  {matchData.summary.hidden_talent_found} candidate(s) have relevant skills not reflected in their job titles.
                  This is the power of evidence-based skill profiling — finding talent beyond org charts.
                </p>
                <div className="flex flex-wrap gap-2">
                  {matchData.candidates
                    .filter(c => c.hidden_talent_skills.length > 0)
                    .flatMap(c => c.hidden_talent_skills)
                    .filter((skill, idx, arr) => arr.indexOf(skill) === idx)
                    .map(skill => (
                      <span key={skill} className="badge badge-primary">
                        {skill} <Star className="w-3 h-3 ml-1" />
                      </span>
                    ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function CandidateCard({ candidate, rank }: { candidate: CandidateMatch; rank: number }) {
  const availability = getAvailabilityBadge(candidate.employee.availability_status)

  const matchedSkills = candidate.skill_matches.filter(sm => sm.match_score > 0.5)
  const gapSkills = candidate.skill_matches.filter(sm => sm.gap > 0.15)

  return (
    <div className="p-5 hover:bg-secondary-50 transition-colors">
      <div className="flex flex-col lg:flex-row lg:items-start gap-6">
        {/* Rank & Avatar */}
        <div className="flex items-center gap-4 flex-shrink-0">
          <span className="w-8 h-8 rounded-full bg-primary-100 text-primary-700 font-bold flex items-center justify-center text-lg">
            {rank}
          </span>
          <div className="w-14 h-14 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-bold text-xl">
            {candidate.employee.name.split(' ').map(n => n[0]).join('')}
          </div>
          <div>
            <Link to={`/employees/${candidate.employee.id}`} className="font-semibold text-secondary-900 hover:text-primary-600 transition-colors">
              {candidate.employee.name}
            </Link>
            <p className="text-sm text-secondary-500">{candidate.employee.job_title}</p>
            <p className="text-xs text-secondary-400">{candidate.employee.department} • {candidate.employee.team}</p>
          </div>
        </div>

        {/* Match Score */}
        <div className="flex items-center gap-4 flex-shrink-0">
          <div className="text-center">
            <div className={`text-3xl font-bold ${getScoreColor(candidate.overall_score)}`}>
              {Math.round(candidate.overall_score * 100)}%
            </div>
            <p className="text-xs text-secondary-500">Overall Match</p>
          </div>
          <div className="w-px h-12 bg-secondary-200 lg:w-px lg:h-auto lg:w-px lg:h-12 hidden lg:block" />
        </div>

        {/* Skill Matches */}
        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap gap-2 mb-3">
            {matchedSkills.slice(0, 4).map((sm) => (
              <span key={sm.skill} className={`skill-tag ${sm.match_score >= 0.8 ? 'skill-tag-high' : sm.match_score >= 0.6 ? 'skill-tag-medium' : 'skill-tag-low'}`}>
                {sm.skill} {Math.round(sm.match_score * 100)}%
                {sm.is_hidden_talent && <Star className="w-3 h-3 ml-1" />}
              </span>
            ))}
            {matchedSkills.length > 4 && (
              <span className="skill-tag badge-secondary">+{matchedSkills.length - 4} more</span>
            )}
          </div>

          {/* Gaps */}
          {gapSkills.length > 0 && (
            <div className="flex flex-wrap gap-2 mb-3">
              {gapSkills.slice(0, 3).map((sm) => (
                <span key={sm.skill} className="skill-tag badge-danger">
                  Gap: {sm.skill} ({Math.round(sm.gap * 100)}%)
                </span>
              ))}
              {gapSkills.length > 3 && (
                <span className="skill-tag badge-secondary">+{gapSkills.length - 3} more gaps</span>
              )}
            </div>
          )}

          {/* Hidden Talent Badge */}
          {candidate.hidden_talent_skills.length > 0 && (
            <div className="flex items-center gap-2 text-sm text-primary-700 bg-primary-50 px-3 py-1.5 rounded-lg inline-flex">
              <Star className="w-4 h-4" />
              <span className="font-medium">Hidden talent:</span>
              <span>{candidate.hidden_talent_skills.join(', ')}</span>
            </div>
          )}

          {/* Availability */}
          <div className="flex items-center gap-3 mt-3">
            <availability.icon className={`w-4 h-4 ${availability.className.replace('badge-', 'text-').replace(' ', '-600')}`} />
            <span className={`badge ${availability.className}`}>{availability.label}</span>
            {candidate.train_move_hire.train.length > 0 && (
              <span className="badge badge-primary">
                <GraduationCap className="w-3 h-3 mr-1" />
                Trainable: {candidate.train_move_hire.train.map(t => t.skill).join(', ')}
              </span>
            )}
          </div>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2 flex-shrink-0 lg:ml-auto">
          <Link to={`/employees/${candidate.employee.id}`} className="btn-ghost btn-sm">
            <Eye className="w-4 h-4" />
            <span className="hidden sm:inline">Profile</span>
          </Link>
        </div>
      </div>
    </div>
  )
}

function getAvailabilityBadge(status: string) {
  switch (status) {
    case 'available': return { label: 'Available', className: 'badge-success', icon: CheckCircle }
    case 'partial': return { label: 'Partial', className: 'badge-warning', icon: Clock }
    case 'booked': return { label: 'Booked', className: 'badge-secondary', icon: BookOpen }
    default: return { label: status, className: 'badge-secondary', icon: BookOpen }
  }
}

function getScoreColor(score: number) {
  if (score >= 0.8) return 'text-success-600'
  if (score >= 0.6) return 'text-primary-600'
  if (score >= 0.4) return 'text-warning-600'
  return 'text-danger-600'
}