import { useEffect, useState } from 'react'
import {
  Settings, Database, Zap, Shield, Users, BookOpen, Plus, Trash2, Edit,
  Download, Upload, Cloud, Key, Search, Filter, ChevronDown, GraduationCap
} from 'lucide-react'
import { skillsApi, Skill } from '../lib/api'

export function Settings() {
  const [activeTab, setActiveTab] = useState<'skills' | 'integrations' | 'taxonomy' | 'about'>('skills')
  const [skills, setSkills] = useState<Skill[]>([])
  const [loading, setLoading] = useState(true)
  const [categories, setCategories] = useState<string[]>([])

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true)
        const [skillsRes, catsRes] = await Promise.all([
          skillsApi.getTaxonomy(),
          skillsApi.getCategories(),
        ])
        setSkills(skillsRes.data)
        setCategories(catsRes.data)
      } catch (err) {
        console.error('Failed to load settings:', err)
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [])

  const tabs = [
    { id: 'skills', label: 'Skills Taxonomy', icon: BookOpen, count: skills.length },
    { id: 'integrations', label: 'Integrations', icon: Cloud },
    { id: 'taxonomy', label: 'Manage Taxonomy', icon: Zap },
    { id: 'about', label: 'About', icon: Shield },
  ]

  return (
    <div className="max-w-4xl mx-auto space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-secondary-900 flex items-center gap-2">
          <Settings className="w-6 h-6 text-primary-600" />
          Settings
        </h1>
        <p className="text-secondary-500 mt-1">Configure skills taxonomy, integrations, and platform settings</p>
      </div>

      {/* Tab Navigation */}
      <div className="card">
        <div className="border-b border-secondary-200">
          <nav className="flex gap-1 p-1 overflow-x-auto" aria-label="Settings tabs">
            {tabs.map((tab) => {
              const Icon = tab.icon
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id as any)}
                  className={`flex items-center gap-2 py-2 px-4 rounded-lg text-sm font-medium transition-colors whitespace-nowrap ${
                    activeTab === tab.id
                      ? 'bg-primary-100 text-primary-700'
                      : 'text-secondary-600 hover:bg-secondary-100'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {tab.label}
                  {tab.count !== undefined && (
                    <span className="badge badge-primary">{tab.count}</span>
                  )}
                </button>
              )
            })}
          </nav>
        </div>

        <div className="p-6">
          {/* Skills Taxonomy Tab */}
          {activeTab === 'skills' && (
            <SkillsTaxonomyTab skills={skills} categories={categories} loading={loading} />
          )}

          {/* Integrations Tab */}
          {activeTab === 'integrations' && (
            <IntegrationsTab />
          )}

          {/* Manage Taxonomy Tab */}
          {activeTab === 'taxonomy' && (
            <ManageTaxonomyTab skills={skills} categories={categories} />
          )}

          {/* About Tab */}
          {activeTab === 'about' && (
            <AboutTab />
          )}
        </div>
      </div>
    </div>
  )
}

function SkillsTaxonomyTab({ skills, categories, loading }: { skills: Skill[]; categories: string[]; loading: boolean }) {
  const [filterCategory, setFilterCategory] = useState<string>('')
  const [search, setSearch] = useState('')

  const filteredSkills = skills.filter(s => {
    if (filterCategory && s.category !== filterCategory) return false
    if (search && !s.name.toLowerCase().includes(search.toLowerCase())) return false
    return true
  })

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-4 border-primary-500 border-t-transparent" />
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-secondary-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search skills..."
            className="input pl-10"
          />
        </div>
        <div className="relative">
          <Filter className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-secondary-400" />
          <select
            value={filterCategory}
            onChange={(e) => setFilterCategory(e.target.value)}
            className="input pl-10 pr-8 appearance-none"
          >
            <option value="">All Categories</option>
            {categories.map(c => <option key={c} value={c}>{c}</option>)}
          </select>
          <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-secondary-400 pointer-events-none" />
        </div>
      </div>

      {/* Skills Table */}
      <div className="table-container">
        <table className="table">
          <thead>
            <tr>
              <th>Skill</th>
              <th>Category</th>
              <th>Aliases</th>
              <th>Related Skills</th>
            </tr>
          </thead>
          <tbody>
            {filteredSkills.map((skill) => (
              <tr key={skill.id}>
                <td className="font-medium text-secondary-900">{skill.name}</td>
                <td><span className="badge badge-secondary">{skill.category}</span></td>
                <td className="max-w-xs">
                  <div className="flex flex-wrap gap-1">
                    {skill.aliases.slice(0, 5).map((alias, i) => (
                      <span key={i} className="skill-tag badge-secondary text-xs">{alias}</span>
                    ))}
                    {skill.aliases.length > 5 && (
                      <span className="skill-tag badge-secondary text-xs">+{skill.aliases.length - 5} more</span>
                    )}
                  </div>
                </td>
                <td className="max-w-xs">
                  <div className="flex flex-wrap gap-1">
                    {skill.related_skills.slice(0, 3).map((rel, i) => (
                      <span key={i} className="skill-tag badge-primary text-xs">{rel}</span>
                    ))}
                    {skill.related_skills.length > 3 && (
                      <span className="skill-tag badge-secondary text-xs">+{skill.related_skills.length - 3} more</span>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {filteredSkills.length === 0 && (
        <div className="text-center py-8 text-secondary-500">No skills match your filters</div>
      )}
    </div>
  )
}

function IntegrationsTab() {
  const integrations = [
    {
      name: 'HRMS (Workday, BambooHR, Rippling)',
      description: 'Sync employee profiles, org structure, job titles',
      status: 'configured',
      icon: Users,
    },
    {
      name: 'Project Tools (Jira, Asana, Linear)',
      description: 'Extract project history, roles, and contributions',
      status: 'pending',
      icon: BookOpen,
    },
    {
      name: 'Code Hosts (GitHub, GitLab, Bitbucket)',
      description: 'Analyze commits, PRs, and tech stack usage',
      status: 'pending',
      icon: Cloud,
    },
    {
      name: 'Learning Platforms (Coursera, Udemy, Pluralsight)',
      description: 'Import certifications and course completions',
      status: 'pending',
      icon: GraduationCap,
    },
    {
      name: 'Identity (Okta, Azure AD, Google Workspace)',
      description: 'SSO authentication and user provisioning',
      status: 'configured',
      icon: Key,
    },
  ]

  return (
    <div className="space-y-4">
      <div className="p-4 bg-primary-50 rounded-lg border border-primary-200">
        <h3 className="font-medium text-primary-900 mb-2">Data Sources for Day One</h3>
        <p className="text-primary-700 text-sm">
          The platform needs integrations to populate skills on day one. Configure these to automatically
          build evidence-based profiles without manual entry.
        </p>
      </div>

      <div className="space-y-3">
        {integrations.map((integration, idx) => (
          <div key={idx} className="card p-4 flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-primary-100 flex items-center justify-center text-primary-600">
              <integration.icon className="w-6 h-6" />
            </div>
            <div className="flex-1">
              <h4 className="font-medium text-secondary-900">{integration.name}</h4>
              <p className="text-sm text-secondary-500">{integration.description}</p>
            </div>
            <div className="flex items-center gap-3">
              <span className={`badge ${
                integration.status === 'configured' ? 'badge-success' : 'badge-warning'
              }`}>
                {integration.status === 'configured' ? 'Configured' : 'Not Configured'}
              </span>
              <button className="btn-secondary btn-sm">
                {integration.status === 'configured' ? 'Manage' : 'Configure'}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

function ManageTaxonomyTab({ skills, categories }: { skills: Skill[]; categories: string[] }) {
  const [newSkill, setNewSkill] = useState({ name: '', category: '', aliases: '', related: '' })

  const handleAddSkill = (e: React.FormEvent) => {
    e.preventDefault()
    // In a real app, this would call an API
    alert('Skill creation would call the backend API')
  }

  return (
    <div className="space-y-6">
      {/* Add Skill Form */}
      <div className="card p-6 border-primary-200 bg-primary-50">
        <h3 className="text-lg font-semibold text-primary-900 mb-4">Add New Skill to Taxonomy</h3>
        <form onSubmit={handleAddSkill} className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-secondary-700 mb-1">Skill Name</label>
              <input
                type="text"
                value={newSkill.name}
                onChange={(e) => setNewSkill({...newSkill, name: e.target.value})}
                className="input"
                placeholder="e.g., Rust"
                required
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-secondary-700 mb-1">Category</label>
              <select
                value={newSkill.category}
                onChange={(e) => setNewSkill({...newSkill, category: e.target.value})}
                className="input"
                required
              >
                <option value="">Select category</option>
                {categories.map(c => <option key={c} value={c}>{c}</option>)}
                <option value="Other">Other</option>
              </select>
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-secondary-700 mb-1">Aliases (comma-separated)</label>
              <input
                type="text"
                value={newSkill.aliases}
                onChange={(e) => setNewSkill({...newSkill, aliases: e.target.value})}
                className="input"
                placeholder="rust, rustlang, rs"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-secondary-700 mb-1">Related Skills (comma-separated)</label>
              <input
                type="text"
                value={newSkill.related}
                onChange={(e) => setNewSkill({...newSkill, related: e.target.value})}
                className="input"
                placeholder="cargo, tokio, serde"
              />
            </div>
          </div>
          <button type="submit" className="btn-primary">
            <Plus className="w-4 h-4 mr-2" />
            Add Skill
          </button>
        </form>
      </div>

      {/* Export/Import */}
      <div className="card p-6">
        <h3 className="text-lg font-semibold text-secondary-900 mb-4">Taxonomy Management</h3>
        <div className="flex flex-wrap gap-4">
          <button className="btn-secondary">
            <Download className="w-4 h-4 mr-2" />
            Export Taxonomy (JSON)
          </button>
          <button className="btn-secondary">
            <Upload className="w-4 h-4 mr-2" />
            Import Taxonomy
          </button>
          <button className="btn-secondary">
            <Cloud className="w-4 h-4 mr-2" />
            Sync with ESCO/O*NET
          </button>
        </div>
      </div>

      {/* Current Taxonomy Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="card p-5">
          <p className="text-sm font-medium text-secondary-500">Total Skills</p>
          <p className="text-3xl font-bold text-secondary-900">{skills.length}</p>
        </div>
        <div className="card p-5">
          <p className="text-sm font-medium text-secondary-500">Categories</p>
          <p className="text-3xl font-bold text-secondary-900">{categories.length}</p>
        </div>
        <div className="card p-5">
          <p className="text-sm font-medium text-secondary-500">Avg Aliases/Skill</p>
          <p className="text-3xl font-bold text-secondary-900">
            {(skills.reduce((sum, s) => sum + s.aliases.length, 0) / skills.length).toFixed(1)}
          </p>
        </div>
      </div>
    </div>
  )
}

function AboutTab() {
  return (
    <div className="space-y-6">
      <div className="card p-6">
        <h3 className="text-lg font-semibold text-secondary-900 mb-4">Human Capital Exchange</h3>
        <p className="text-secondary-600 mb-4">
          A skills intelligence platform that maps employee capabilities, identifies organizational gaps,
          and recommends internal talent for projects.
        </p>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
          <div>
            <p className="font-medium text-secondary-900">Version</p>
            <p className="text-secondary-500">1.0.0 (Hackathon MVP)</p>
          </div>
          <div>
            <p className="font-medium text-secondary-900">Built For</p>
            <p className="text-secondary-500">Track 2: Human Capital Exchange</p>
          </div>
          <div>
            <p className="font-medium text-secondary-900">Demo Company</p>
            <p className="text-secondary-500">Nimbus Retail (60 employees)</p>
          </div>
          <div>
            <p className="font-medium text-secondary-900">Tech Stack</p>
            <p className="text-secondary-500">FastAPI, React, SQLite, spaCy, RapidFuzz</p>
          </div>
        </div>
      </div>

      <div className="card p-6">
        <h3 className="text-lg font-semibold text-secondary-900 mb-4">Core Principles</h3>
        <ul className="space-y-3 text-secondary-600">
          <li className="flex items-start gap-3">
            <Shield className="w-5 h-5 text-primary-600 flex-shrink-0 mt-0.5" />
            <span><strong>Evidence for every skill.</strong> A skill with no source is a guess. Show the source.</span>
          </li>
          <li className="flex items-start gap-3">
            <Shield className="w-5 h-5 text-primary-600 flex-shrink-0 mt-0.5" />
            <span><strong>No protected attributes.</strong> Recommendations must not use gender, age, religion, caste, disability, or proxies.</span>
          </li>
          <li className="flex items-start gap-3">
            <Shield className="w-5 h-5 text-primary-600 flex-shrink-0 mt-0.5" />
            <span><strong>Recommend, do not decide.</strong> The system suggests. A human approves every assignment.</span>
          </li>
          <li className="flex items-start gap-3">
            <Shield className="w-5 h-5 text-primary-600 flex-shrink-0 mt-0.5" />
            <span><strong>Employee visibility.</strong> An employee can see their own profile and correct it.</span>
          </li>
          <li className="flex items-start gap-3">
            <Shield className="w-5 h-5 text-primary-600 flex-shrink-0 mt-0.5" />
            <span><strong>No surveillance.</strong> Do not infer skills from private messages or activity monitoring.</span>
          </li>
        </ul>
      </div>

      <div className="card p-6 bg-primary-50 border-primary-200">
        <h3 className="text-lg font-semibold text-primary-900 mb-4">Demo Scenario: Demand Forecasting Dashboard</h3>
        <p className="text-primary-700 mb-4">
          Nimbus Retail, a company of 60 people, wins a project to build a demand-forecasting dashboard.
          It needs: one data engineer, one person with time-series forecasting, one frontend developer,
          and one person with retail domain knowledge.
        </p>
        <p className="text-primary-700">
          The system finds hidden talent — a <strong>Finance Analyst</strong> with forecasting experience
          from a past project, and a <strong>Store Operations Manager</strong> with deep retail domain knowledge.
          Neither job title suggests these skills, but evidence in their profiles proves them.
        </p>
      </div>
    </div>
  )
}