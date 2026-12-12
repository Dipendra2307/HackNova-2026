import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

// Types
export interface Skill {
  id: number
  name: string
  category: string
  aliases: string[]
  description: string | null
  related_skills: string[]
  created_at: string
}

export interface EmployeeSkillEvidence {
  source_type: string
  source_detail: string
  proficiency: number | null
  verified: boolean
}

export interface EmployeeSkill {
  skill_id: number
  skill_name: string
  category: string
  proficiency: number
  evidence: EmployeeSkillEvidence[]
  last_updated: string
}

export interface Employee {
  id: number
  employee_id: string
  name: string
  email: string
  job_title: string | null
  department: string | null
  team: string | null
  location: string | null
  hire_date: string | null
  bio: string | null
  cv_text: string | null
  availability_status: string
  availability_note: string | null
  availability_until: string | null
  is_active: boolean
  created_at: string
  updated_at: string
  skills?: EmployeeSkill[]
}

export interface EmployeeSummary {
  id: number
  employee_id: string
  name: string
  job_title: string | null
  department: string | null
  team: string | null
  availability_status: string
  skills_count: number
}

export interface ProjectSkillRequirement {
  skill_name: string
  required_level: number
  is_critical: boolean
}

export interface ProjectSkill {
  skill_id: number
  skill_name: string
  category: string
  required_level: number
  is_critical: boolean
}

export interface Project {
  id: number
  project_id: string
  name: string
  description: string | null
  status: string
  start_date: string | null
  end_date: string | null
  department: string | null
  lead_id: number | null
  required_skills: ProjectSkill[]
  team_members: EmployeeSummary[]
  created_at: string
  updated_at: string
}

export interface SkillExtractionRequest {
  text: string
  source_type: string
}

export interface SkillExtractionResponse {
  extracted_skills: Array<{
    name: string
    confidence: number
    evidence: string
    context: string
  }>
  normalized_skills: Array<{
    canonical_name: string
    original_name: string
    confidence: number
    category: string
    evidence: string
    context: string
  }>
}

export interface ProjectIntakeRequest {
  description: string
  department?: string
}

export interface ProjectIntakeResponse {
  required_skills: ProjectSkillRequirement[]
  extracted_from: string
}

export interface CandidateMatch {
  employee: EmployeeSummary
  overall_score: number
  skill_matches: Array<{
    skill: string
    required_level: number
    employee_proficiency: number
    gap: number
    match_score: number
    evidence: EmployeeSkillEvidence[]
    is_hidden_talent: boolean
    matched_from: string
  }>
  missing_critical: string[]
  missing_nice_to_have: string[]
  hidden_talent_skills: string[]
  availability_match: boolean
  train_move_hire: {
    train: Array<{ skill: string; estimated_weeks: number; based_on: string[]; confidence: string }>
    move: Array<{ skill: string; note: string; confidence: string }>
    hire: Array<{ skill: string; estimated_weeks: number; note: string; confidence: string }>
  }
}

export interface ProjectMatchResponse {
  project_id: number
  project_name: string
  candidates: CandidateMatch[]
  summary: {
    total_candidates: number
    roles_needed: number
    roles_fillable_internally: number
    internal_fill_rate: number
    hidden_talent_found: number
    hidden_talent_rate: number
    available_candidates: number
  }
}

export interface GapAnalysisResponse {
  skills_needed: Array<{
    skill: string
    category: string
    required_level: number
    critical: boolean
    projects: string[]
  }>
  skills_available: Array<{
    skill: string
    category: string
    max_proficiency: number
    employee_count: number
  }>
  gaps: Array<{
    skill: string
    category: string
    required_level: number
    available_level: number
    gap: number
    critical: boolean
    projects: string[]
    candidates: Array<{
      id: number
      name: string
      title: string | null
      proficiency: number
      availability: string
    }>
  }>
  train_move_hire: {
    train: Array<{ skill: string; estimated_weeks: number; based_on: string[]; confidence: string }>
    move: Array<{ skill: string; note: string; confidence: string }>
    hire: Array<{ skill: string; estimated_weeks: number; note: string; confidence: string }>
  }
  internal_fill_rate: number
  hidden_talent_rate: number
}

export interface DashboardMetrics {
  total_employees: number
  total_skills: number
  total_projects: number
  skills_per_employee: number
  active_projects: number
  available_employees: number
  departments: string[]
  top_skills: Array<{ skill: string; category: string; employees: number }>
}

// API Functions
export const skillsApi = {
  getTaxonomy: (category?: string) =>
    api.get<Skill[]>('/skills/taxonomy', { params: { category } }),
  getCategories: () => api.get<string[]>('/skills/taxonomy/categories'),
  search: (q: string, limit = 10) => api.get('/skills/search', { params: { q, limit } }),
  extract: (request: SkillExtractionRequest) =>
    api.post<SkillExtractionResponse>('/skills/extract', request),
  getAll: () => api.get('/skills/taxonomy'),
}

export const employeesApi = {
  list: (params?: {
    department?: string
    team?: string
    skill?: string
    availability?: string
    limit?: number
    offset?: number
  }) => api.get<EmployeeSummary[]>('/employees', { params }),
  get: (id: number) => api.get<Employee>(`/employees/${id}`),
  create: (data: Partial<Employee>) => api.post<Employee>('/employees', data),
  update: (id: number, data: Partial<Employee>) => api.patch<Employee>(`/employees/${id}`, data),
  extractSkills: (id: number) => api.post(`/employees/${id}/skills/extract`),
  updateSkill: (id: number, skillId: number, proficiency: number, evidence: string) =>
    api.post(`/me/skills/${skillId}/update`, { proficiency, evidence }, { params: { employee_id: id } }),
  getProfile: (employeeId: number) => api.get<Employee>('/me/profile', { params: { employee_id: employeeId } }),
}

export const projectsApi = {
  list: (params?: { status?: string; department?: string; limit?: number; offset?: number }) =>
    api.get<Project[]>('/projects', { params }),
  get: (id: number) => api.get<Project>(`/projects/${id}`),
  create: (data: { project_id: string; name: string; description?: string; status?: string; start_date?: string; end_date?: string; department?: string; lead_id?: number; required_skills: ProjectSkillRequirement[] }) =>
    api.post<Project>('/projects', data),
  update: (id: number, data: Partial<Project>) => api.patch<Project>(`/projects/${id}`, data),
  intake: (request: ProjectIntakeRequest) =>
    api.post<ProjectIntakeResponse>('/projects/intake', request),
  match: (id: number) => api.post<ProjectMatchResponse>(`/projects/${id}/match`),
}

export const analyticsApi = {
  gapAnalysis: (request: { team_id?: number; department?: string; project_ids?: number[] }) =>
    api.post<GapAnalysisResponse>('/analytics/gap-analysis', request),
  dashboardMetrics: () => api.get<DashboardMetrics>('/dashboard/metrics'),
}

export default api