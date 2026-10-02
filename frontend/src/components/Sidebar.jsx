import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { 
  BarChart2, 
  Search, 
  BookOpen, 
  ShieldCheck, 
  MessageSquare,
  LogOut,
  Code
} from 'lucide-react';

function Sidebar({ onStartNew, hasInvestigation, hasOnboarding, hasReview }) {
  const location = useLocation();

  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <div className="sidebar-logo">
          <div className="logo-icon">🔍</div>
          RepoLens
        </div>
        <div className="sidebar-meta">
          <div className="text-xs text-slate">Workspace context active</div>
        </div>
      </div>

      <nav className="sidebar-nav">
        <div className="sidebar-section-title">Navigation</div>
        
        <NavLink to="/dashboard" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <BarChart2 className="nav-icon" size={18} />
          Raw Analysis
        </NavLink>

        <NavLink to="/investigation" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
          <Search className="nav-icon" size={18} />
          AI Investigation
        </NavLink>

        {hasOnboarding && (
          <NavLink to="/onboarding" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <BookOpen className="nav-icon" size={18} />
            Onboarding Guide
          </NavLink>
        )}

        {hasReview && (
          <NavLink to="/review" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
            <ShieldCheck className="nav-icon" size={18} />
            Review Dashboard
          </NavLink>
        )}

        {hasInvestigation && (
          <>
            <div className="sidebar-section-title mt-4">Interactive</div>
            <NavLink to="/chat" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}>
              <MessageSquare className="nav-icon" size={18} />
              Repository Chat
            </NavLink>
          </>
        )}
      </nav>

      <div className="sidebar-footer">
        <button onClick={onStartNew} className="btn-back">
          <LogOut size={16} />
          Load New Repository
        </button>
      </div>
    </aside>
  );
}

export default Sidebar;
