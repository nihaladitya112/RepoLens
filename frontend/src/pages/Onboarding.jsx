import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Download, Layout, Folder, GitBranch, FileCode, Map, Settings, AlertCircle, ShieldCheck, FileText } from 'lucide-react';

function Onboarding({ guide }) {
  const [activeSection, setActiveSection] = useState('Overview');

  if (!guide) return null;

  const getConfidenceBadge = (sectionName) => {
    if (!guide?.confidence_indicators) return null;
    const ind = guide.confidence_indicators.find(i => i.section === sectionName || i.section.includes(sectionName));
    if (!ind) return null;
    
    const conf = ind.confidence;
    const colorClass = conf >= 0.8 ? 'badge-success' : conf >= 0.5 ? 'badge-warning' : 'badge-danger';
    return (
      <span className={`badge ${colorClass} ml-auto`}>
        {(conf * 100).toFixed(0)}% Confidence
      </span>
    );
  };

  const sections = [
    { id: 'Overview', icon: Layout },
    { id: 'Architecture', icon: Folder },
    { id: 'Folder Guide & Files', icon: FileCode },
    { id: 'Execution Flows', icon: GitBranch },
    { id: 'API Explorer', icon: ServerIcon },
    { id: 'Setup & Environment', icon: Settings },
    { id: 'Confidence Indicators', icon: ShieldCheck },
  ];

  const handleDownload = () => {
    // Basic markdown generation (omitting full impl for brevity, similar to python version)
    let md = `# Onboarding Guide: ${guide.repository_overview.name}\n\n`;
    md += `**Role:** ${guide.role}\n\n`;
    md += `## Overview\n${guide.repository_overview.description}\n\n`;
    md += `## Architecture\n${guide.architecture_explanation}\n\n`;
    
    const blob = new Blob([md], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `onboarding_${guide.repository_overview.name}.md`;
    a.click();
  };

  return (
    <div className="onboarding-page">
      <div className="page-header flex justify-between items-end border-b border-mist pb-6 mb-6">
        <div>
          <h1>Interactive Onboarding Guide</h1>
          <p>Generated for <strong className="text-primary">{guide.role}</strong></p>
        </div>
        <button className="btn btn-secondary" onClick={handleDownload}>
          <Download size={16} /> Download Markdown
        </button>
      </div>

      <div className="grid" style={{ display: 'grid', gridTemplateColumns: '220px 1fr', gap: '32px' }}>
        <div className="guide-nav">
          <div className="flex flex-col gap-1 sticky top-6">
            <h3 className="text-xs uppercase tracking-wider text-slate font-bold mb-2 px-3">Guide Sections</h3>
            {sections.map(sec => {
              const Icon = sec.icon;
              return (
                <button
                  key={sec.id}
                  className={`nav-item ${activeSection === sec.id ? 'active' : ''}`}
                  onClick={() => setActiveSection(sec.id)}
                >
                  <Icon className="nav-icon" size={16} />
                  <span className="truncate">{sec.id}</span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="guide-content">
          <div className="card">
            {activeSection === 'Overview' && (
              <div className="animate-in">
                <h2 className="text-2xl font-bold mb-6 flex items-center gap-3">
                  <Layout className="text-primary"/> Repository Overview
                  {getConfidenceBadge('Repository Overview')}
                </h2>
                
                <div className="flex flex-col gap-6">
                  {/* Mental Model Box */}
                  <div className="review-card hover:shadow-md transition-shadow bg-white border border-ice border-l-4 border-l-primary p-6 rounded-xl">
                    <div className="flex justify-between items-start mb-4 border-b border-mist pb-3">
                      <h5 className="font-bold text-ink text-lg flex items-center gap-2">
                        <ShieldCheck className="text-primary" size={20} /> Mental Model
                      </h5>
                    </div>
                    <div className="prose prose-sm max-w-none text-charcoal leading-relaxed">
                      <ReactMarkdown>{guide.mental_model}</ReactMarkdown>
                    </div>
                  </div>

                  {/* Metrics Box */}
                  <div className="review-card hover:shadow-md transition-shadow bg-white border border-ice border-l-4 border-l-info p-6 rounded-xl">
                    <div className="flex justify-between items-start mb-4 border-b border-mist pb-3">
                      <h5 className="font-bold text-ink text-lg flex items-center gap-2">
                        <Layout className="text-info" size={20} /> Technical Stack
                      </h5>
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                      <div className="bg-snow p-4 rounded-lg border border-ice">
                        <h6 className="text-[10px] font-bold text-slate uppercase tracking-widest mb-3 flex items-center gap-2"><FileCode size={14} className="text-primary"/> Languages</h6>
                        <div className="flex flex-wrap gap-2">
                          {guide.repository_overview.languages?.length > 0 ? (
                            guide.repository_overview.languages.map(l => <span key={l} className="bg-white px-3 py-1.5 rounded-md border border-mist shadow-sm text-sm font-bold text-ink">{l}</span>)
                          ) : (
                            <span className="bg-white px-3 py-1.5 rounded-md border border-mist shadow-sm text-sm text-slate italic">N/A</span>
                          )}
                        </div>
                      </div>
                      <div className="bg-snow p-4 rounded-lg border border-ice">
                        <h6 className="text-[10px] font-bold text-slate uppercase tracking-widest mb-3 flex items-center gap-2"><Layout size={14} className="text-info"/> Frameworks</h6>
                        <div className="flex flex-wrap gap-2">
                          {guide.repository_overview.frameworks?.length > 0 ? (
                            guide.repository_overview.frameworks.map(f => <span key={f} className="bg-white px-3 py-1.5 rounded-md border border-mist shadow-sm text-sm font-bold text-ink">{f}</span>)
                          ) : (
                            <span className="bg-white px-3 py-1.5 rounded-md border border-mist shadow-sm text-sm text-slate italic">None</span>
                          )}
                        </div>
                      </div>
                      <div className="bg-snow p-4 rounded-lg border border-ice">
                        <h6 className="text-[10px] font-bold text-slate uppercase tracking-widest mb-3 flex items-center gap-2"><Folder size={14} className="text-warning"/> Architecture Style</h6>
                        <div className="bg-white px-3 py-1.5 rounded-md border border-mist shadow-sm text-sm font-bold text-ink inline-block">
                          {guide.repository_overview.architecture_style || 'Unknown'}
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Description Box */}
                  <div className="review-card hover:shadow-md transition-shadow bg-white border border-ice border-l-4 border-l-warning p-6 rounded-xl">
                    <div className="flex justify-between items-start mb-4 border-b border-mist pb-3">
                      <h5 className="font-bold text-ink text-lg flex items-center gap-2">
                        <FileText className="text-warning" size={20} /> Description
                      </h5>
                    </div>
                    <div className="prose prose-sm max-w-none text-charcoal leading-relaxed">
                      <ReactMarkdown>{guide.repository_overview.description}</ReactMarkdown>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {activeSection === 'Architecture' && (
              <div className="animate-in">
                <h2 className="text-2xl font-bold mb-6 flex items-center gap-3">
                  <Folder className="text-primary"/> Architecture
                  {getConfidenceBadge('Architecture')}
                </h2>
                <div className="prose max-w-none text-charcoal leading-relaxed mb-8">
                  <ReactMarkdown>{guide.architecture_explanation}</ReactMarkdown>
                </div>

              </div>
            )}

            {activeSection === 'Folder Guide & Files' && (
              <div className="animate-in">
                <h2 className="text-2xl font-bold mb-6 flex items-center gap-3">
                  <Folder className="text-primary"/> Folder Guide
                  {getConfidenceBadge('Folder Guide')}
                </h2>
                <div className="grid grid-cols-1 xl:grid-cols-2 gap-5 mb-12">
                  {guide.folder_guide.map((folder, i) => (
                    <div key={i} className={`review-card hover:shadow-md transition-shadow bg-white border border-ice border-l-4 p-6 rounded-xl ${folder.importance === 'high' ? 'border-l-danger' : folder.importance === 'medium' ? 'border-l-warning' : 'border-l-success'}`}>
                      <div className="flex items-center gap-3 mb-4 border-b border-mist pb-3">
                        <span className="text-2xl">📁</span>
                        <h4 className="font-mono font-bold text-ink text-base">{folder.path}</h4>
                      </div>
                      <div className="flex flex-wrap gap-2 mb-4">
                         <span className={`text-[10px] font-bold px-2 py-1 rounded-md uppercase tracking-wider ${folder.importance === 'high' ? 'bg-danger-bg text-danger border border-danger/20' : folder.importance === 'medium' ? 'bg-warning-bg text-warning border border-warning/20' : 'bg-success-bg text-success border border-success/20'}`}>
                           {folder.importance} PRIORITY
                         </span>
                         {folder.read_first && <span className="text-[10px] font-bold px-2 py-1 rounded-md uppercase tracking-wider bg-primary-bg text-primary border border-primary/20">READ FIRST</span>}
                      </div>
                      <div className="prose prose-sm max-w-none text-charcoal leading-relaxed">
                        <ReactMarkdown>{folder.purpose}</ReactMarkdown>
                      </div>
                    </div>
                  ))}
                </div>

                <h2 className="text-2xl font-bold mb-6 flex items-center gap-3">
                  <FileText className="text-primary"/> Important Files
                  {getConfidenceBadge('Important Files')}
                </h2>
                <div className="flex flex-col gap-6">
                  {guide.important_files.sort((a,b)=>a.rank-b.rank).map((file, i) => (
                    <div key={i} className="review-card hover:shadow-md transition-shadow bg-white border border-ice border-l-4 border-l-primary rounded-xl overflow-hidden flex flex-col md:flex-row">
                      <div className="bg-primary/10 text-primary w-full md:w-24 flex md:flex-col items-center justify-center p-3 gap-1 border-r border-ice">
                        <span className="text-[10px] uppercase tracking-widest font-bold">Rank</span>
                        <span className="text-3xl font-black">{file.rank}</span>
                      </div>
                      <div className="p-6 flex-1">
                        <div className="mb-5 flex justify-between items-start border-b border-mist pb-3">
                          <h4 className="font-mono text-ink font-bold text-lg flex items-center gap-2">
                            <FileCode className="text-primary" size={20}/> {file.file_path}
                          </h4>
                        </div>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-5 mb-4">
                          <div className="bg-snow p-4 rounded-lg border border-ice">
                            <h5 className="text-[11px] font-black text-ink uppercase tracking-wider mb-2 flex items-center gap-2">
                              <FileText size={14} className="text-primary"/> PURPOSE
                            </h5>
                            <div className="prose prose-sm max-w-none text-charcoal leading-relaxed font-medium">
                              <ReactMarkdown>{file.purpose}</ReactMarkdown>
                            </div>
                          </div>
                          <div className="bg-snow p-4 rounded-lg border border-ice">
                            <h5 className="text-[11px] font-black text-ink uppercase tracking-wider mb-2 flex items-center gap-2">
                              <ShieldCheck size={14} className="text-warning"/> WHY IT MATTERS
                            </h5>
                            <div className="prose prose-sm max-w-none text-charcoal leading-relaxed font-medium">
                              <ReactMarkdown>{file.why_it_matters}</ReactMarkdown>
                            </div>
                          </div>
                        </div>
                        {file.dependencies?.length > 0 && (
                          <div className="mt-5 pt-5 border-t border-mist">
                            <h5 className="text-[10px] font-bold text-slate uppercase tracking-wider mb-3">Dependencies</h5>
                            <div className="flex flex-wrap gap-2">
                              {file.dependencies.map(dep => (
                                <span key={dep} className="font-mono text-xs bg-snow border border-ice px-2.5 py-1 rounded-md text-ink">{dep}</span>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {activeSection === 'Execution Flows' && (
              <div className="animate-in">
                <h2 className="text-2xl font-bold mb-6 flex items-center gap-3">
                  <GitBranch className="text-primary"/> Execution Flows
                  {getConfidenceBadge('Execution Flows')}
                </h2>
                {guide.execution_flows?.length > 0 ? (
                  <div className="flex flex-col gap-8">
                    {guide.execution_flows.map((flow, i) => (
                      <div key={i} className="border border-ice rounded-lg p-6 bg-snow">
                        <h3 className="text-xl font-bold mb-4">{flow.name}</h3>
                        
                        {flow.mermaid_diagram && (
                          <pre className="bg-white border border-mist p-4 rounded-md text-xs mb-6 overflow-x-auto">
                            {flow.mermaid_diagram}
                          </pre>
                        )}

                        <div className="timeline">
                          {flow.steps.map((step, j) => (
                            <div key={j} className="timeline-event">
                              <div className="event-title">{step.component || `Step ${j+1}`}</div>
                              <div className="event-detail mt-1 text-charcoal">{step.description || step.detail}</div>
                              {step.file && <div className="text-xs font-mono text-primary mt-1">{step.file}</div>}
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-muted">No execution flows documented.</p>
                )}
              </div>
            )}

            {activeSection === 'API Explorer' && (
              <div className="animate-in">
                <h2 className="text-2xl font-bold mb-6 flex items-center gap-3">
                  <Map className="text-primary"/> API Endpoints
                  {getConfidenceBadge('API Endpoints')}
                </h2>
                {guide.api_explorer?.length > 0 ? (
                  <div className="flex flex-col gap-5">
                    {guide.api_explorer.map((api, i) => (
                      <div key={i} className="bg-white border border-mist rounded-xl p-0 overflow-hidden shadow-sm hover:shadow-md transition-shadow">
                        <div className="flex flex-col sm:flex-row sm:items-center gap-4 bg-snow px-6 py-4 border-b border-ice">
                          <span className={`method-badge method-${api.method} px-3 py-1 rounded text-xs font-bold uppercase tracking-wider`}>{api.method}</span>
                          <span className="font-mono text-ink font-bold text-lg">{api.path}</span>
                        </div>
                        <div className="p-6 grid grid-cols-1 md:grid-cols-2 gap-6">
                           <div>
                             <h5 className="text-[11px] font-bold text-slate uppercase tracking-wider mb-2">Purpose</h5>
                             <p className="text-charcoal text-sm leading-relaxed">{api.purpose}</p>
                           </div>
                           <div>
                             <h5 className="text-[11px] font-bold text-slate uppercase tracking-wider mb-2">Handler Function</h5>
                             <div className="font-mono text-sm bg-snow border border-ice px-3 py-2 rounded-md text-primary-dark break-all inline-block hover:border-primary transition-colors cursor-default">{api.handler_function}</div>
                           </div>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-muted text-sm bg-snow p-6 rounded-lg border border-mist text-center">No API endpoints documented.</p>
                )}
              </div>
            )}


            {activeSection === 'Setup & Environment' && (
              <div className="animate-in">
                <h2 className="text-2xl font-bold mb-6 flex items-center gap-3">
                  <Settings className="text-primary"/> Setup Guide
                  {getConfidenceBadge('Setup Guide')}
                </h2>
                
                <div className="mb-10">
                  <h3 className="text-xl font-bold mb-5 flex items-center gap-3 text-ink">
                    <span className="bg-primary/10 text-primary text-sm w-8 h-8 rounded-lg flex items-center justify-center">1</span> 
                    Installation Steps
                  </h3>
                  <div className="flex flex-col gap-4 pl-4 border-l-2 border-mist ml-4">
                    {guide.setup_guide.installation_steps
                      .flatMap(s => s.split('\n'))
                      .filter(s => s.trim() !== '')
                      .map((stepStr, i) => (
                      <div key={i} className="relative pl-6">
                        <div className="absolute -left-[25px] top-1/2 -translate-y-1/2 w-3 h-3 rounded-full bg-snow border-2 border-primary"></div>
                        <div className="bg-white border border-ice rounded-lg p-4 shadow-sm text-sm text-charcoal leading-relaxed font-medium">
                          {stepStr}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="mb-10">
                  <h3 className="text-xl font-bold mb-5 flex items-center gap-3 text-ink">
                    <span className="bg-primary/10 text-primary text-sm w-8 h-8 rounded-lg flex items-center justify-center">2</span> 
                    Run Commands
                  </h3>
                  <div className="flex flex-col gap-5 ml-4">
                    {guide.setup_guide.run_commands.map((cmd, i) => {
                      const isString = typeof cmd === 'string';
                      const commandStr = isString ? cmd : cmd.command;
                      const descriptionStr = isString ? null : cmd.description;
                      
                      return (
                        <div key={i} className="bg-midnight rounded-xl overflow-hidden shadow-md border border-ink">
                          {descriptionStr && (
                            <div className="bg-ink text-slate px-4 py-2.5 border-b border-black text-xs font-bold tracking-wide uppercase">
                              {descriptionStr}
                            </div>
                          )}
                          <div className="p-5 flex flex-col gap-4 bg-midnight">
                            {commandStr.split('\n').filter(l => l.trim() !== '').map((line, idx) => (
                              <div key={idx} className="flex items-start gap-3">
                                <span className="text-primary-dark font-mono select-none mt-0.5 opacity-60">$</span>
                                <code className="text-snow font-mono text-[13px] leading-relaxed break-all">
                                  {line}
                                </code>
                              </div>
                            ))}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>

                {guide.setup_guide.environment_variables?.length > 0 && (
                  <div className="mt-12">
                    <h3 className="text-xl font-bold mb-5 flex items-center gap-3 text-ink">
                      <span className="bg-primary/10 text-primary text-sm w-8 h-8 rounded-lg flex items-center justify-center">3</span> 
                      Environment Variables
                    </h3>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-5 ml-4">
                      {guide.setup_guide.environment_variables.map((env, i) => {
                        const name = env.name || Object.keys(env)[0];
                        const desc = env.description || Object.values(env)[0];
                        return (
                          <div key={i} className="bg-white border border-mist rounded-xl p-5 shadow-sm hover:shadow-md transition-shadow relative overflow-hidden">
                            <div className="absolute left-0 top-0 w-1 h-full bg-warning"></div>
                            <h4 className="font-mono font-bold text-ink mb-3 text-sm flex items-center gap-2">
                              <span className="text-warning">🔒</span> {name}
                            </h4>
                            <p className="text-charcoal text-sm leading-relaxed">{desc}</p>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>
            )}


            {activeSection === 'Confidence Indicators' && (
              <div className="animate-in">
                <h2 className="text-2xl font-bold mb-6">Confidence Indicators</h2>
                <p className="text-muted mb-6">This shows the AI's confidence in the generated onboarding guide sections based on evidence found in the codebase.</p>
                
                <div className="flex flex-col gap-4">
                  {guide.confidence_indicators.map((ind, i) => {
                    const level = ind.confidence > 0.8 ? 'high' : ind.confidence > 0.5 ? 'medium' : 'low';
                    return (
                      <div key={i} className="flex items-center gap-4">
                        <div className="w-1/4 font-medium text-sm">{ind.section}</div>
                        <div className="w-1/2">
                          <div className="confidence-bar">
                            <div className="bar-track">
                              <div className={`bar-fill ${level}`} style={{ width: `${ind.confidence * 100}%` }}></div>
                            </div>
                          </div>
                        </div>
                        <div className="w-1/4 text-sm font-mono text-slate">{(ind.confidence * 100).toFixed(0)}%</div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

const ServerIcon = ({size}) => <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="2" y="2" width="20" height="8" rx="2" ry="2"></rect><rect x="2" y="14" width="20" height="8" rx="2" ry="2"></rect><line x1="6" y1="6" x2="6.01" y2="6"></line><line x1="6" y1="18" x2="6.01" y2="18"></line></svg>;

export default Onboarding;
