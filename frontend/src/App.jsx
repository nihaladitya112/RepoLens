import React, { useState, useEffect } from 'react';
import { Routes, Route, useNavigate, useLocation } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import Landing from './pages/Landing';
import Dashboard from './pages/Dashboard';
import Investigation from './pages/Investigation';
import Onboarding from './pages/Onboarding';
import Review from './pages/Review';
import Chat from './pages/Chat';
import { api } from './api';

function App() {
  const navigate = useNavigate();
  const location = useLocation();
  const [sessionActive, setSessionActive] = useState(!!api.sessionId);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [investigationStatus, setInvestigationStatus] = useState('idle');
  const [investigationResult, setInvestigationResult] = useState(null);

  // Check session and load state on mount
  useEffect(() => {
    const checkState = async () => {
      if (api.sessionId) {
        setSessionActive(true);
        try {
          const { data: analysis } = await api.getAnalysis();
          setAnalysisResult(analysis);
          
          if (location.pathname === '/') {
            navigate('/dashboard');
          }

          try {
            const statusData = await api.getInvestigationStatus();
            setInvestigationStatus(statusData.status);
            
            if (statusData.status === 'complete') {
              const { data: inv } = await api.getInvestigation();
              setInvestigationResult(inv);
            }
          } catch (e) {
            // Investigation might not be started yet, that's fine
          }
        } catch (e) {
          // Session invalid or analysis failed
          console.error("Failed to restore session", e);
          api.resetSession();
          setSessionActive(false);
          setAnalysisResult(null);
          navigate('/');
        }
      }
    };
    checkState();
  }, [navigate, location.pathname]);

  const handleStartNew = async () => {
    await api.deleteSession();
    setSessionActive(false);
    setAnalysisResult(null);
    setInvestigationResult(null);
    setInvestigationStatus('idle');
    navigate('/');
  };

  const isLanding = location.pathname === '/';

  return (
    <div className="app-layout">
      {!isLanding && sessionActive && (
        <Sidebar 
          onStartNew={handleStartNew} 
          hasInvestigation={investigationStatus === 'complete'}
          hasOnboarding={!!investigationResult?.onboarding_guide}
          hasReview={!!investigationResult?.review_report}
        />
      )}
      
      <main className={`main-content ${isLanding ? 'w-full !ml-0 !p-0' : ''}`}>
        <Routes>
          <Route path="/" element={<Landing onAnalysisComplete={(data) => {
            setAnalysisResult(data);
            setSessionActive(true);
            navigate('/dashboard');
          }} />} />
          
          <Route path="/dashboard" element={<Dashboard analysis={analysisResult} />} />
          
          <Route path="/investigation" element={
            <Investigation 
              analysis={analysisResult} 
              status={investigationStatus}
              setStatus={setInvestigationStatus}
              result={investigationResult}
              setResult={setInvestigationResult}
            />
          } />
          
          <Route path="/onboarding" element={<Onboarding guide={investigationResult?.onboarding_guide} />} />
          
          <Route path="/review" element={<Review report={investigationResult?.review_report} />} />
          
          <Route path="/chat" element={
            <Chat 
              analysis={analysisResult} 
              hasInvestigation={!!investigationResult} 
            />
          } />
        </Routes>
      </main>
    </div>
  );
}

export default App;
