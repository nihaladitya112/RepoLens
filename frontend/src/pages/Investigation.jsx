import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import ReactMarkdown from 'react-markdown';
import { api } from '../api';
import { Loader2, AlertCircle, CheckCircle, PlayCircle, BookOpen, Clock } from 'lucide-react';

function Investigation({ analysis, status, setStatus, result, setResult }) {
  const navigate = useNavigate();
  const [timeline, setTimeline] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    let interval;
    if (status === 'running') {
      interval = setInterval(async () => {
        try {
          const statusData = await api.getInvestigationStatus();
          setTimeline(statusData.timeline || []);
          if (statusData.status === 'complete') {
            const { data: inv } = await api.getInvestigation();
            setResult(inv);
            setStatus('complete');
          } else if (statusData.status === 'error') {
            setError(statusData.error);
            setStatus('error');
          }
        } catch (e) {
          console.error('Error polling status', e);
        }
      }, 2000);
    }
    return () => clearInterval(interval);
  }, [status, setStatus, setResult]);

  const handleStart = async () => {
    try {
      setStatus('running');
      setTimeline([]);
      setError(null);
      await api.startInvestigation();
    } catch (e) {
      setError(e.message);
      setStatus('error');
    }
  };

  if (!analysis) return null;

  const renderAgentCards = (reports = {}, timelineData = []) => {
    const agents = [
      { id: 'ARCHITECTURE', icon: '🏗️', name: 'Architecture' },
      { id: 'EXECUTION_FLOW', icon: '🔄', name: 'Execution Flow' },
      { id: 'API_DATA', icon: '🌐', name: 'API & Data' },
      { id: 'SETUP', icon: '⚙️', name: 'Setup' },
      { id: 'REVIEWER', icon: '🔍', name: 'Reviewer' },
      { id: 'SYNTHESIZER', icon: '📘', name: 'Synthesizer' }
    ];

    // Determine current running agent from latest timeline event
    const latestEvent = timelineData.length > 0 ? timelineData[timelineData.length - 1] : null;
    const currentRunningId = latestEvent && status === 'running' ? latestEvent.agent_type : null;
    
    // Determine completed agents from timeline
    const completedIds = new Set(timelineData.filter(e => e.event.toLowerCase().includes('completed')).map(e => e.agent_type));

    return (
      <div className="agent-grid">
        {agents.map(agent => {
          const report = reports[agent.id];
          
          let agentStatus = 'Idle';
          let statusColor = 'text-slate';
          let dotClass = 'idle';
          let detail = 'Waiting...';

          if (report?.status === 'FAILED') {
            agentStatus = 'Failed';
            statusColor = 'text-danger';
            dotClass = 'failed';
            detail = 'Check errors';
          } else if (status === 'complete' || report?.status === 'COMPLETED' || completedIds.has(agent.id)) {
            agentStatus = 'Completed';
            statusColor = 'text-success';
            dotClass = 'completed';
            if (agent.id === 'REVIEWER') {
              detail = 'Reviews Finished';
            } else if (agent.id === 'SYNTHESIZER') {
              detail = 'Guide Generated';
            } else {
              detail = report ? `${report.findings?.length || 0} findings` : 'Ready';
            }
          } else if (agent.id === currentRunningId || report?.status === 'RUNNING') {
            agentStatus = 'Running';
            statusColor = 'text-info';
            dotClass = 'running';
            detail = agent.id === 'REVIEWER' ? 'Reviewing...' : agent.id === 'SYNTHESIZER' ? 'Synthesizing...' : 'Investigating...';
          }

          return (
            <div key={agent.id} className="agent-card">
              <div className="agent-icon">{agent.icon}</div>
              <div className="agent-name">{agent.name}</div>
              <div className={`agent-status ${statusColor}`}>
                <span className={`status-dot ${dotClass}`}></span>
                {agentStatus}
              </div>
              <div className="agent-detail mt-2">
                {detail.includes('findings') ? (
                  <span className="inline-block bg-info-bg text-info px-2.5 py-1 rounded-md font-bold text-xs border border-info-border shadow-sm">{detail}</span>
                ) : (
                  <span>{detail}</span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    );
  };

  return (
    <div className="investigation-page">
      <div className="page-header flex justify-between items-end">
        <div>
          <h1>AI Investigation</h1>
          <p>Multi-agent team analyzing <strong className="text-ink">{analysis.repository_info.name}</strong></p>
        </div>
        
        {status === 'complete' && result?.onboarding_guide && (
          <button className="btn btn-primary btn-lg" onClick={() => navigate('/onboarding')}>
            <BookOpen size={18} /> View Onboarding Guide
          </button>
        )}
      </div>

      {status === 'idle' && (
        <div className="empty-state card">
          <PlayCircle className="empty-icon text-primary" />
          <h3 className="text-lg font-bold text-ink mb-2">Ready to Investigate</h3>
          <p className="mb-6">The AI agents will read the codebase, trace execution flows, and compile a comprehensive guide tailored to your role.</p>
          <button className="btn btn-primary btn-lg" onClick={handleStart}>
            Start Investigation
          </button>
        </div>
      )}

      {status === 'error' && (
        <div className="alert alert-error">
          <AlertCircle size={20} />
          <div>
            <strong>Investigation failed.</strong>
            <div className="text-sm mt-1">{error}</div>
            <button className="btn btn-sm btn-ghost mt-2" onClick={handleStart}>Try Again</button>
          </div>
        </div>
      )}

      {(status === 'running' || status === 'complete') && (
        <>
          {renderAgentCards(result?.agent_reports, timeline)}

          <div className="divider"></div>

          <div className="grid" style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '32px', alignItems: 'start' }}>
            <div className="card scrollable-card">
              <h3 className="section-title"><Clock size={18} /> Timeline</h3>
              <div className="timeline mt-6">
                {[...timeline].reverse().map((ev, i) => (
                  <div key={i} className="timeline-event">
                    <div className="event-time">{new Date(ev.timestamp).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit', second:'2-digit'})}</div>
                    <div className="event-title">{ev.agent_type}: {ev.event}</div>
                    {ev.detail && <div className="event-detail">{ev.detail}</div>}
                  </div>
                ))}
                {timeline.length === 0 && <p className="text-muted text-sm">Initializing agents...</p>}
              </div>
            </div>

            <div className="card scrollable-card">
              <h3 className="section-title"><CheckCircle size={18} /> Live Findings</h3>
              
              {status === 'running' && (
                <div className="flex items-center gap-3 text-info bg-info-bg p-4 rounded-md mb-6">
                  <Loader2 className="spinner" size={20} />
                  <span className="font-medium">Agents are currently investigating the codebase. Findings will appear when complete.</span>
                </div>
              )}

              {result?.agent_reports ? (
                <div>
                  {Object.entries(result.agent_reports).map(([agentType, report]) => {
                    if (!report.findings || report.findings.length === 0) return null;
                    
                    const avgConf = report.findings.reduce((sum, f) => sum + (f.confidence || 1), 0) / report.findings.length;
                    const isHigh = avgConf >= 0.8;
                    const isMed = avgConf >= 0.5 && avgConf < 0.8;
                    const boxClass = isHigh ? 'bg-white border-ice border-l-4 border-l-success' : isMed ? 'bg-white border-ice border-l-4 border-l-warning' : 'bg-white border-ice border-l-4 border-l-danger';
                    const titleClass = isHigh ? 'text-success-dark' : isMed ? 'text-warning-dark' : 'text-danger-dark';
                    const dotClass = isHigh ? 'bg-success' : isMed ? 'bg-warning' : 'bg-danger';
                    const badgeClass = isHigh ? 'badge-success border border-success/30' : isMed ? 'badge-warning border border-warning/30' : 'badge-danger border border-danger/30';
                    const dividerClass = 'border-mist';

                    return (
                      <div key={agentType} className="flex flex-col items-center group/finding">
                        <div className={`w-full border rounded-xl p-6 shadow-sm hover:shadow-md transition-shadow ${boxClass}`}>
                          <div className={`flex items-center gap-3 mb-6 border-b pb-4 ${dividerClass}`}>
                            <div className={`w-2.5 h-2.5 rounded-full shadow-sm ${dotClass}`}></div>
                            <h4 className={`font-bold text-lg uppercase tracking-wide ${titleClass}`}>{agentType.replace('_', ' ')} Findings</h4>
                            <span className={`badge ${badgeClass} ml-auto font-bold px-3 py-1 text-sm shadow-sm`}>{report.findings.length} findings</span>
                          </div>
                          <div className="flex flex-col gap-6">
                            {report.findings.map((f, i) => {
                              const fHigh = f.confidence >= 0.8;
                              const fMed = f.confidence >= 0.5 && f.confidence < 0.8;
                              const borderLeftClass = fHigh ? 'border-l-success' : fMed ? 'border-l-warning' : 'border-l-danger';
                              
                              return (
                                <div key={i} className={`review-card hover:shadow-md transition-shadow bg-white border border-ice border-l-4 ${borderLeftClass}`}>
                                <div className="flex justify-between items-start mb-4 border-b border-mist pb-4">
                                  <h5 className="font-bold text-ink text-lg flex items-center gap-2">
                                    {f.title}
                                  </h5>
                                  <div className="flex gap-2">
                                    <span className="badge badge-primary">{f.category || 'General'}</span>
                                    <span className={`badge ${f.confidence >= 0.8 ? 'badge-success' : f.confidence >= 0.5 ? 'badge-warning' : 'badge-danger'}`}>
                                      {(f.confidence * 100).toFixed(0)}% Conf
                                    </span>
                                  </div>
                                </div>
                                
                                <div className="prose prose-sm max-w-none mb-6 text-charcoal">
                                  <ReactMarkdown>{f.description}</ReactMarkdown>
                                </div>
                                
                                {f.evidence && f.evidence.length > 0 && (
                                  <div className="mt-5 pt-5 border-t border-mist">
                                    <h6 className="text-[11px] font-bold text-slate uppercase tracking-widest mb-4 flex items-center gap-2">
                                      <BookOpen size={14} className="text-primary" /> Supporting Evidence
                                    </h6>
                                    <div className="flex flex-col gap-5">
                                      {f.evidence.map((ev, j) => (
                                        <div key={j} className="text-sm relative pl-4 border-l-2 border-ice hover:border-primary transition-colors group">
                                          <div className="flex items-center gap-3 mb-2">
                                            <div className="font-mono text-ink text-xs font-semibold bg-snow px-2 py-1 rounded">
                                              {ev.file_path || 'Repository Source'}
                                            </div>
                                            {ev.line_numbers && (
                                              <div className="text-slate text-xs font-mono">L{ev.line_numbers}</div>
                                            )}
                                            <div className="flex-1 border-b border-dashed border-ice group-hover:border-mist transition-colors"></div>
                                            <div className="text-[10px] uppercase tracking-wider font-bold text-slate">
                                              Relevance: <span className={ev.relevance === 'High' ? 'text-success' : 'text-primary'}>{ev.relevance}</span>
                                            </div>
                                          </div>
                                          <div className="font-mono text-[13px] text-charcoal leading-relaxed whitespace-pre-wrap pl-1">
                                            {ev.content}
                                          </div>
                                        </div>
                                      ))}
                                    </div>
                                  </div>
                                )}
                              </div>
                            );
                          })}
                        </div>
                        </div>
                        
                        {/* Elegant 3-dot visual separator */}
                        <div className="my-8 flex gap-3 opacity-20 group-last/finding:hidden">
                          <div className="w-1.5 h-1.5 rounded-full bg-ink"></div>
                          <div className="w-1.5 h-1.5 rounded-full bg-ink"></div>
                          <div className="w-1.5 h-1.5 rounded-full bg-ink"></div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="empty-state p-8">
                  <p>No findings generated yet.</p>
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}

export default Investigation;
