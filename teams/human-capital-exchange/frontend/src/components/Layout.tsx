import { Outlet, Link, useLocation } from 'react-router-dom'
import { LayoutDashboard, Users, FolderKanban, FileText, Search, BarChart2, Settings, Building2, Zap, Lightbulb } from 'lucide-react'
import { useState } from 'react'

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Project Intake', href: '/projects/new', icon: FileText, highlight: true },
  { name: 'Projects', href: '/projects', icon: FolderKanban },
  { name: 'Talent Match', href: '/projects/1/match', icon: Search },
  { name: 'Gap Analysis', href: '/gap-analysis', icon: BarChart2 },
  { name: 'Employees', href: '/employees', icon: Users },
  { name: 'Settings', href: '/settings', icon: Settings },
]

export function Layout() {
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const location = useLocation()

  return (
    <div className="min-h-screen bg-secondary-50 flex">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 bg-white border-r border-secondary-200 transition-all duration-300 flex flex-col ${
          sidebarOpen ? 'w-64' : 'w-20'
        }`}
      >
        <div className="flex h-16 items-center justify-between px-4 border-b border-secondary-200">
          <Link to="/dashboard" className="flex items-center gap-2" aria-label="Human Capital Exchange Home">
            <div className="w-8 h-8 rounded-lg bg-primary-600 flex items-center justify-center">
              <Zap className="w-5 h-5 text-white" />
            </div>
            {sidebarOpen && (
              <span className="font-semibold text-secondary-900 text-lg">Human Capital Exchange</span>
            )}
          </Link>
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="p-2 rounded-lg hover:bg-secondary-100 text-secondary-500 transition-colors"
            aria-label={sidebarOpen ? 'Collapse sidebar' : 'Expand sidebar'}
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              {sidebarOpen ? (
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 19l-7-7 7-7m8 14l-7-7 7-7" />
              ) : (
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 5l7 7-7 7M5 5l7 7-7 7" />
              )}
            </svg>
          </button>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto" aria-label="Main navigation">
          {navigation.map((item) => {
            const isActive = location.pathname === item.href ||
              (item.href !== '/dashboard' && location.pathname.startsWith(item.href))
            return (
              <Link
                key={item.name}
                to={item.href}
                className={`sidebar-link ${isActive ? 'sidebar-link-active' : ''} ${
                  item.highlight ? 'relative' : ''
                }`}
                aria-current={isActive ? 'page' : undefined}
              >
                <item.icon className="w-5 h-5 flex-shrink-0" aria-hidden="true" />
                {sidebarOpen && (
                  <>
                    <span>{item.name}</span>
                    {item.highlight && (
                      <span className="ml-auto px-1.5 py-0.5 text-xs font-bold bg-primary-100 text-primary-700 rounded-full">
                        MVP
                      </span>
                    )}
                  </>
                )}
              </Link>
            )
          })}
        </nav>

        {sidebarOpen && (
          <div className="p-4 border-t border-secondary-200">
            <div className="bg-primary-50 rounded-lg p-4">
              <Lightbulb className="w-5 h-5 text-primary-600 mb-2" aria-hidden="true" />
              <p className="text-sm text-primary-800">
                <strong>Demo:</strong> Enter a project description in Project Intake, then click "Find Talent" to see internal matches with hidden talent discovery.
              </p>
            </div>
          </div>
        )}
      </aside>

      {/* Main Content */}
      <main className={`flex-1 transition-all duration-300 ${sidebarOpen ? 'ml-64' : 'ml-20'}`}>
        <div className="p-6 lg:p-8">
          <Outlet />
        </div>
      </main>
    </div>
  )
}