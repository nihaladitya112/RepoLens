import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Zap, Server, Code, FileText, Database, Package, Settings, Cpu } from 'lucide-react';

function Dashboard({ analysis }) {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState('overview');

  if (!analysis) return null;

  const { repository_info: repo, statistics: stats, tech_stack: tech, entry_points, api_endpoints, env_variables } = analysis;

  const startInvestigation = () => {
    navigate('/investigation');
  };

  return (
    <div className="dashboard-page">
      <div className="page-header flex justify-between items-start">
        <div>
          <h1>Repository Analysis Dashboard</h1>
          <p>Static analysis complete for <strong className="text-ink">{repo.name}</strong></p>
        </div>
        <button className="btn btn-primary btn-lg" onClick={startInvestigation}>
          <Zap size={18} fill="currentColor" /> Start AI Investigation
        </button>
      </div>

      <div className="metrics-row mb-6">
        <div className="metric-card">
          <div className="metric-label">Source Type</div>
          <div className="metric-value small">{repo.source.source_type}</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Total Files</div>
          <div className="metric-value">{stats.total_files}</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Source Files</div>
          <div className="metric-value">{stats.total_source_files}</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Analysis Time</div>
          <div className="metric-value small">{(analysis.duration_seconds || 0).toFixed(2)}s</div>
        </div>
      </div>

      <div className="card">
        <div className="tab-bar">
          <button className={`tab-item ${activeTab === 'overview' ? 'active' : ''}`} onClick={() => setActiveTab('overview')}>Overview & Tech Stack</button>
          <button className={`tab-item ${activeTab === 'entry' ? 'active' : ''}`} onClick={() => setActiveTab('entry')}>Entry Points & APIs</button>
          <button className={`tab-item ${activeTab === 'env' ? 'active' : ''}`} onClick={() => setActiveTab('env')}>Environment</button>
        </div>

        {activeTab === 'overview' && (
          <div className="grid" style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '32px' }}>
            <div>
              <h3 className="section-title"><Cpu size={18} /> Detected Tech Stack</h3>
              
              {Object.entries(tech.items.reduce((acc, item) => {
                acc[item.category] = acc[item.category] || [];
                acc[item.category].push(item);
                return acc;
              }, {})).map(([category, items]) => (
                <div key={category} className="mb-4">
                  <h4 className="text-sm text-slate uppercase tracking-wider mb-2">{category.replace('_', ' ')}</h4>
                  <div>
                    {items.sort((a, b) => b.confidence - a.confidence).map(item => (
                      <span key={item.name} className={`tech-badge ${category.toLowerCase()}`}>
                        {item.name}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
              {tech.items.length === 0 && <p className="text-muted">No specific technologies detected.</p>}
            </div>
            
            <div>
              <h3 className="section-title"><Code size={18} /> Languages</h3>
              <div className="mt-4">
                {Object.entries(stats.languages_breakdown).map(([lang, count]) => (
                  <div key={lang} className="flex items-center justify-between mb-2">
                    <span className="font-medium text-charcoal">{lang}</span>
                    <span className="text-muted text-sm">{count} files</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'entry' && (
          <div>
            <h3 className="section-title mb-4"><Server size={18} /> Application Entry Points</h3>
            {entry_points.length > 0 ? (
              <table className="data-table mb-8">
                <thead>
                  <tr>
                    <th>Confidence</th>
                    <th>File</th>
                    <th>Line</th>
                    <th>Description</th>
                  </tr>
                </thead>
                <tbody>
                  {entry_points.map((ep, i) => (
                    <tr key={i}>
                      <td><span className="badge badge-success">{(ep.confidence * 100).toFixed(0)}%</span></td>
                      <td className="font-mono text-sm">{ep.file_path}</td>
                      <td className="text-muted">{ep.line_number}</td>
                      <td>{ep.description}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div className="empty-state bg-snow border border-mist rounded-lg mb-8" style={{ padding: '32px 20px' }}>
                <Server className="empty-icon mx-auto" size={32} />
                <p>No entry points confidently detected.</p>
              </div>
            )}

            <h3 className="section-title mb-4"><Zap size={18} /> API Endpoints</h3>
            {api_endpoints.length > 0 ? (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Method</th>
                    <th>Path</th>
                    <th>Framework</th>
                    <th>File</th>
                  </tr>
                </thead>
                <tbody>
                  {api_endpoints.map((ep, i) => (
                    <tr key={i}>
                      <td><span className={`method-badge method-${ep.method}`}>{ep.method}</span></td>
                      <td className="font-mono text-sm font-semibold">{ep.path}</td>
                      <td className="text-sm">{ep.framework}</td>
                      <td className="text-xs text-slate">{ep.file_path}:{ep.line_number}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div className="empty-state bg-snow border border-mist rounded-lg" style={{ padding: '32px 20px' }}>
                <Zap className="empty-icon mx-auto" size={32} />
                <p>No API endpoints detected.</p>
              </div>
            )}
          </div>
        )}

        {activeTab === 'env' && (
          <div>
            <h3 className="section-title mb-4"><Settings size={18} /> Environment Variables</h3>
            {env_variables.length > 0 ? (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Variable Name</th>
                    <th>Found In</th>
                    <th>Access Method</th>
                  </tr>
                </thead>
                <tbody>
                  {env_variables.map((env, i) => (
                    <tr key={i}>
                      <td className="font-mono font-bold text-primary-dark">{env.name}</td>
                      <td className="text-sm text-slate">{env.file_path}:{env.line_number}</td>
                      <td className="text-sm">{env.access_method}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div className="empty-state">
                <FileText className="empty-icon" />
                <p>No environment variables explicitly detected in the codebase.</p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default Dashboard;
