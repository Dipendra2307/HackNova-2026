import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { FileText, Zap, ArrowRight, Loader2, CheckCircle, AlertCircle, Sparkles } from 'lucide-react'
import { projectsApi, ProjectSkillRequirement, ProjectIntakeResponse } from '../lib/api'

const demoDescription = `Build a demand-forecasting dashboard for retail planning teams.
The dashboard will ingest historical sales data from our data warehouse, apply time-series forecasting models (Prophet/ARIMA) to predict future demand by store and SKU, and visualize predictions with confidence intervals in an interactive React frontend.

Key requirements:
- Data engineering: Build reliable ETL pipelines to ingest daily sales data from PostgreSQL/Snowflake, handle missing data, and create features for modeling
- Machine learning: Implement time-series forecasting using Prophet and/or ARIMA models, with automated model selection and backtesting
- Frontend development: Create an interactive React/TypeScript dashboard with charts, filters for store/SKU/date ranges, and export capabilities
- Retail domain knowledge: Understand retail calendars, seasonality, promotions, stockouts, and merchandising cycles to engineer relevant features and validate model outputs

Team size: 4 people. Timeline: 3 months. Need to integrate with existing AWS infrastructure.`

export function ProjectIntake() {
  const navigate = useNavigate()
  const [description, setDescription] = useState(demoDescription)
  const [extractedSkills, setExtractedSkills] = useState<ProjectSkillRequirement[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)
  const [projectId, setProjectId] = useState<number | null>(null)

  const handleExtract = async () => {
    if (!description.trim()) {
      setError('Please enter a project description')
      return
    }

    setLoading(true)
    setError(null)
    setSuccess(false)

    try {
      const response = await projectsApi.intake({ description })
      setExtractedSkills(response.data.required_skills)
      setSuccess(true)
    } catch (err) {
      setError('Failed to extract skills. Please try again.')
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const handleCreateProject = async () => {
    if (extractedSkills.length === 0) return

    setLoading(true)
    try {
      const response = await projectsApi.create({
        project_id: `PROJ-${Date.now()}`,
        name: 'Demand Forecasting Dashboard',
        description,
        status: 'planning',
        department: 'Engineering',
        required_skills: extractedSkills,
      })
      setProjectId(response.data.id)
      navigate(`/projects/${response.data.id}/match`)
    } catch (err) {
      setError('Failed to create project. Please try again.')
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const getProficiencyLabel = (level: number) => {
    if (level >= 0.8) return { label: 'Expert', color: 'danger' }
    if (level >= 0.6) return { label: 'Advanced', color: 'warning' }
    if (level >= 0.4) return { label: 'Intermediate', color: 'primary' }
    return { label: 'Basic', color: 'secondary' }
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-secondary-900 flex items-center gap-2">
          <FileText className="w-6 h-6 text-primary-600" />
          Project Intake
        </h1>
        <p className="text-secondary-500 mt-1">
          Describe your project in plain language. Our AI will extract required skills and proficiency levels.
        </p>
      </div>

      {/* Input Section */}
      <div className="card">
        <div className="p-6 border-b border-secondary-200">
          <h2 className="text-lg font-semibold text-secondary-900">Project Description</h2>
        </div>
        <div className="p-6">
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="input font-mono text-sm min-h-[200px] resize-y"
            placeholder="Describe the project, tech stack, domain knowledge needed, team size, timeline..."
            aria-label="Project description"
          />
          <div className="flex flex-wrap gap-3 mt-4">
            <button
              onClick={handleExtract}
              disabled={loading || !description.trim()}
              className="btn-primary"
            >
              {loading ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Extracting...
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4 mr-2" />
                  Extract Skills with AI
                </>
              )}
            </button>
            <button
              onClick={() => setDescription(demoDescription)}
              className="btn-secondary"
            >
              Load Demo Scenario
            </button>
          </div>

          {error && (
            <div className="mt-4 p-4 bg-danger-50 border border-danger-200 rounded-lg flex items-center gap-3 text-danger-700">
              <AlertCircle className="w-5 h-5 flex-shrink-0" />
              <span>{error}</span>
            </div>
          )}
        </div>
      </div>

      {/* Extracted Skills */}
      {extractedSkills.length > 0 && (
        <div className="card">
          <div className="p-6 border-b border-secondary-200 flex items-center justify-between">
            <h2 className="text-lg font-semibold text-secondary-900 flex items-center gap-2">
              <CheckCircle className="w-5 h-5 text-success-600" />
              Extracted Skills ({extractedSkills.length})
            </h2>
            {success && (
              <span className="badge badge-success">Ready to create project</span>
            )}
          </div>
          <div className="p-6">
            <div className="space-y-3">
              {extractedSkills.map((skill, index) => {
                const proficiency = getProficiencyLabel(skill.required_level)
                return (
                  <div
                    key={index}
                    className="flex items-center gap-4 p-4 bg-secondary-50 rounded-lg border border-secondary-200"
                  >
                    <span className="w-8 text-center text-secondary-400 font-mono">{index + 1}</span>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-medium text-secondary-900 truncate">{skill.skill_name}</span>
                        <span className={`badge badge-${proficiency.color}`}>{proficiency.label}</span>
                        {skill.is_critical && (
                          <span className="badge badge-danger">Critical</span>
                        )}
                      </div>
                      <div className="progress-bar mt-2" style={{ width: '150px' }}>
                        <div
                          className={`progress-fill bg-${proficiency.color}-500`}
                          style={{ width: `${skill.required_level * 100}%` }}
                        />
                      </div>
                    </div>
                    <div className="text-right text-sm text-secondary-500">
                      {Math.round(skill.required_level * 100)}% proficiency
                    </div>
                  </div>
                )
              })}
            </div>

            <div className="mt-6 flex gap-3">
              <button
                onClick={handleCreateProject}
                disabled={loading}
                className="btn-primary btn-lg flex-1"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Creating Project...
                  </>
                ) : (
                  <>
                    <Zap className="w-4 h-4 mr-2" />
                    Create Project & Find Talent
                  </>
                )}
              </button>
              <Link to="/projects" className="btn-secondary btn-lg">
                View All Projects
              </Link>
            </div>
          </div>
        </div>
      )}

      {/* How it works */}
      <div className="card bg-primary-50 border-primary-200">
        <div className="p-6">
          <h3 className="text-lg font-semibold text-primary-900 mb-4 flex items-center gap-2">
            <Zap className="w-5 h-5 text-primary-600" />
            How Project Intake Works
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-sm">
            <div className="flex items-start gap-3">
              <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center text-primary-600 font-bold flex-shrink-0">1</div>
              <div>
                <p className="font-medium text-primary-800">Natural Language Processing</p>
                <p className="text-primary-700">We parse your description using NLP and pattern matching against our skills taxonomy</p>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center text-primary-600 font-bold flex-shrink-0">2</div>
              <div>
                <p className="font-medium text-primary-800">Skill Normalization</p>
                <p className="text-primary-700">Variations like "ReactJS", "React.js", "React" map to canonical "React" skill</p>
              </div>
            </div>
            <div className="flex items-start gap-3">
              <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center text-primary-600 font-bold flex-shrink-0">3</div>
              <div>
                <p className="font-medium text-primary-800">Proficiency Inference</p>
                <p className="text-primary-700">Required levels inferred from context: explicit mentions = higher, implied = lower</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}