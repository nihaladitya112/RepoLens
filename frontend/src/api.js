const API_BASE = '/api';

class ApiClient {
  constructor() {
    this.sessionId = localStorage.getItem('repolens_session_id') || null;
  }

  async createSession() {
    const res = await fetch(`${API_BASE}/sessions`, { method: 'POST' });
    const data = await res.json();
    this.sessionId = data.session_id;
    localStorage.setItem('repolens_session_id', this.sessionId);
    return this.sessionId;
  }

  async ensureSession() {
    if (!this.sessionId) {
      await this.createSession();
    }
    return this.sessionId;
  }

  async analyzeGithub(githubUrl, role, question) {
    await this.ensureSession();
    const res = await fetch(`${API_BASE}/sessions/${this.sessionId}/analyze/github`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ github_url: githubUrl, role, question }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Analysis failed');
    }
    return res.json();
  }

  async analyzeZip(file, role, question) {
    await this.ensureSession();
    const formData = new FormData();
    formData.append('file', file);
    formData.append('role', role);
    if (question) formData.append('question', question);

    const res = await fetch(`${API_BASE}/sessions/${this.sessionId}/analyze/zip`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Analysis failed');
    }
    return res.json();
  }

  async getAnalysis() {
    await this.ensureSession();
    const res = await fetch(`${API_BASE}/sessions/${this.sessionId}/analysis`);
    if (!res.ok) throw new Error('No analysis result');
    return res.json();
  }

  async startInvestigation(role, question) {
    await this.ensureSession();
    const res = await fetch(`${API_BASE}/sessions/${this.sessionId}/investigate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ role, question }),
    });
    return res.json();
  }

  async getInvestigationStatus() {
    await this.ensureSession();
    const res = await fetch(`${API_BASE}/sessions/${this.sessionId}/investigation/status`);
    return res.json();
  }

  async getInvestigation() {
    await this.ensureSession();
    const res = await fetch(`${API_BASE}/sessions/${this.sessionId}/investigation`);
    if (!res.ok) throw new Error('No investigation result');
    return res.json();
  }

  async getOnboardingGuide() {
    await this.ensureSession();
    const res = await fetch(`${API_BASE}/sessions/${this.sessionId}/onboarding`);
    if (!res.ok) throw new Error('No onboarding guide');
    return res.json();
  }

  async getReviewReport() {
    await this.ensureSession();
    const res = await fetch(`${API_BASE}/sessions/${this.sessionId}/review`);
    if (!res.ok) throw new Error('No review report');
    return res.json();
  }

  async sendChatMessage(message, chatSessionId) {
    await this.ensureSession();
    const res = await fetch(`${API_BASE}/sessions/${this.sessionId}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, chat_session_id: chatSessionId }),
    });
    if (!res.ok) throw new Error('Chat failed');
    return res.json();
  }

  async getChatHistory() {
    await this.ensureSession();
    const res = await fetch(`${API_BASE}/sessions/${this.sessionId}/chat/history`);
    return res.json();
  }

  async deleteSession() {
    if (!this.sessionId) return;
    await fetch(`${API_BASE}/sessions/${this.sessionId}`, { method: 'DELETE' });
    localStorage.removeItem('repolens_session_id');
    this.sessionId = null;
  }

  resetSession() {
    localStorage.removeItem('repolens_session_id');
    this.sessionId = null;
  }
}

export const api = new ApiClient();
