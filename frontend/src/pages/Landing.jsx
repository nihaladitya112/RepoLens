import React, { useState } from 'react';
import { api } from '../api';
import { Code, Upload, Loader2 } from 'lucide-react';

function Landing({ onAnalysisComplete }) {
  const [sourceMode, setSourceMode] = useState('github');
  const [githubUrl, setGithubUrl] = useState('');
  const [zipFile, setZipFile] = useState(null);
  const [role, setRole] = useState('Full Stack Developer');
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const roles = [
    'Backend Developer',
    'Frontend Developer',
    'Full Stack Developer',
    'QA Engineer',
    'DevOps Engineer'
  ];

  const handleAnalyze = async () => {
    setError('');
    
    if (sourceMode === 'github' && !githubUrl) {
      setError('Please enter a GitHub URL.');
      return;
    }
    if (sourceMode === 'zip' && !zipFile) {
      setError('Please upload a ZIP file.');
      return;
    }

    setLoading(true);
    try {
      let res;
      if (sourceMode === 'github') {
        res = await api.analyzeGithub(githubUrl, role, question);
      } else {
        res = await api.analyzeZip(zipFile, role, question);
      }
      onAnalysisComplete(res.data);
    } catch (err) {
      setError(err.message || 'Analysis failed');
    } finally {
      setLoading(false);
    }
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setZipFile(e.target.files[0]);
    }
  };

  if (loading) {
    return (
      <div className="landing-page">
        <div className="loading-container">
          <Loader2 className="spinner text-primary" size={48} />
          <h2 className="text-xl font-bold mt-4">Analyzing Repository...</h2>
          <p className="text-muted">This may take a minute or two depending on repository size.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="landing-page">
      <div className="hero">
        <h1 className="hero-title">RepoLens</h1>
        <p className="hero-subtitle">
          AI-Powered Multi-Agent Codebase Onboarding Assistant. Get up to speed on any codebase in minutes.
        </p>
        
        <div className="hero-features">
          <div className="hero-feature">
            <div className="feature-icon purple"><Search size={20} /></div>
            <span>Deep Static Analysis</span>
          </div>
          <div className="hero-feature">
            <div className="feature-icon blue"><Zap size={20} /></div>
            <span>Multi-Agent AI</span>
          </div>
          <div className="hero-feature">
            <div className="feature-icon green"><BookOpen size={20} /></div>
            <span>Tailored Onboarding</span>
          </div>
        </div>
      </div>

      <div className="landing-form">
        {error && <div className="alert alert-error mb-6">{error}</div>}
        
        <div className="card">
          <div className="form-grid">
            <div className="col-source">
              <h3 className="section-title mb-4">1. Select Source</h3>
              
              <div className="radio-group mb-6 inline-flex">
                <button 
                  className={`radio-option ${sourceMode === 'github' ? 'active' : ''}`}
                  onClick={() => setSourceMode('github')}
                >
                  <Code size={14} className="inline mr-2" /> GitHub URL
                </button>
                <button 
                  className={`radio-option ${sourceMode === 'zip' ? 'active' : ''}`}
                  onClick={() => setSourceMode('zip')}
                >
                  <Upload size={14} className="inline mr-2" /> ZIP Upload
                </button>
              </div>

              {sourceMode === 'github' ? (
                <div className="input-group">
                  <label>Repository URL</label>
                  <input 
                    type="text" 
                    className="input w-full" 
                    placeholder="https://github.com/username/repo"
                    value={githubUrl}
                    onChange={(e) => setGithubUrl(e.target.value)}
                  />
                </div>
              ) : (
                <div className={`file-upload ${zipFile ? 'has-file' : ''}`}>
                  <input type="file" accept=".zip" onChange={handleFileChange} />
                  <Upload className="upload-icon mx-auto" />
                  <div className="font-semibold text-ink mt-2">
                    {zipFile ? zipFile.name : 'Click or drag ZIP file here'}
                  </div>
                  {!zipFile && <div className="text-slate text-sm mt-1">Max 500MB</div>}
                </div>
              )}
            </div>

            <div className="col-context">
              <h3 className="section-title mb-4">2. Your Context</h3>
              
              <div className="input-group mb-4">
                <label>Your Role</label>
                <select 
                  className="input w-full"
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                >
                  {roles.map(r => <option key={r} value={r}>{r}</option>)}
                </select>
              </div>

              <div className="input-group">
                <label>Specific Question (Optional)</label>
                <textarea 
                  className="input w-full" 
                  placeholder="e.g., How does authentication work here?"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                ></textarea>
              </div>
            </div>

            <div className="form-divider"></div>
            
            <div className="form-actions">
              <button className="btn btn-primary btn-lg" onClick={handleAnalyze}>
                <Search size={18} /> Analyze Repository
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// Inline icons for hero
const Search = ({size}) => <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>;
const Zap = ({size}) => <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"></polygon></svg>;
const BookOpen = ({size}) => <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"></path><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"></path></svg>;

export default Landing;
