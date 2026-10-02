import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { ShieldCheck, CheckCircle, XCircle, AlertCircle } from 'lucide-react';

function Review({ report }) {
  const [filter, setFilter] = useState('All');

  if (!report) return null;

  const filteredReviews = filter === 'All' 
    ? report.reviews 
    : report.reviews.filter(r => r.verdict === filter);

  return (
    <div className="review-page">
      <div className="page-header">
        <h1>Reviewer Dashboard</h1>
        <p>Validation results of all findings produced by the specialist agents.</p>
      </div>

      <div className="metrics-row mb-8">
        <div className="metric-card">
          <div className="metric-label">Total Findings</div>
          <div className="metric-value">{report.reviews.length}</div>
        </div>
        <div className="metric-card">
          <div className="metric-label text-success">Approved</div>
          <div className="metric-value text-success">{report.total_approved}</div>
        </div>
        <div className="metric-card">
          <div className="metric-label text-danger">Rejected</div>
          <div className="metric-value text-danger">{report.total_rejected}</div>
        </div>
        <div className="metric-card">
          <div className="metric-label">Overall Confidence</div>
          <div className="metric-value small">{(report.overall_confidence * 100).toFixed(1)}%</div>
        </div>
      </div>

      <div className="card">
        <div className="flex justify-between items-center mb-6">
          <h3 className="section-title mb-0">Finding Reviews</h3>
          <select 
            className="input w-48"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          >
            <option value="All">All Statuses</option>
            <option value="APPROVED">Approved</option>
            <option value="REJECTED">Rejected</option>
            <option value="UNCERTAIN">Uncertain</option>
          </select>
        </div>

        <div className="flex flex-col gap-4">
          {filteredReviews.map((review, i) => {
            const isApproved = review.verdict === 'APPROVED';
            const isRejected = review.verdict === 'REJECTED';
            const cardClass = isApproved ? 'approved' : isRejected ? 'rejected' : 'uncertain';
            
            return (
              <div key={i} className={`review-card ${cardClass}`}>
                <div className="review-card-header">
                  <div>
                    <div className="flex items-center gap-2 mb-1">
                      {isApproved ? <CheckCircle className="text-success" size={20} /> : isRejected ? <XCircle className="text-danger" size={20} /> : <AlertCircle className="text-warning" size={20} />}
                      <h4 className="font-bold text-xl text-ink">{review.finding_title}</h4>
                    </div>
                    <div className="text-xs text-slate uppercase tracking-wider font-bold ml-7">
                      Agent: <span className="text-primary-dark">{review.agent_type}</span>
                    </div>
                  </div>
                  <div className={`badge ${isApproved ? 'badge-success' : isRejected ? 'badge-danger' : 'badge-warning'}`}>
                    {review.verdict}
                  </div>
                </div>

                <div className="review-analysis-box">
                  <strong className="text-ink text-base block mb-2">Reviewer's Analysis</strong>
                  <p className="leading-relaxed text-charcoal mb-4">{review.reason}</p>
                  <div className="text-xs font-semibold text-charcoal bg-white inline-block px-3 py-1 rounded border border-mist">
                    Confidence: {(review.confidence * 100).toFixed(0)}%
                  </div>
                </div>

                <div className="review-original-box">
                  <strong className="block mb-2 text-ink">Original Finding:</strong>
                  <div className="prose prose-sm max-w-none text-charcoal leading-relaxed">
                    <ReactMarkdown>{review.original_finding.description}</ReactMarkdown>
                  </div>
                </div>
              </div>
            );
          })}
          
          {filteredReviews.length === 0 && (
            <p className="text-center text-muted py-8">No findings match the selected filter.</p>
          )}
        </div>
      </div>
    </div>
  );
}

export default Review;
