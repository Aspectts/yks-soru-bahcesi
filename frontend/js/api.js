// API Service for YKS Study System

const API_BASE = '/api';

const api = {
  getProfile() {
    try {
      const p = localStorage.getItem('yks_profile');
      return p === 'misafir' ? 'misafir' : 'gulse';
    } catch {
      return 'gulse';
    }
  },

  setProfile(profile) {
    const clean = profile === 'misafir' ? 'misafir' : 'gulse';
    try {
      localStorage.setItem('yks_profile', clean);
    } catch {}
    return clean;
  },

  async _fetchWithTimeout(url, options = {}, timeoutMs = 15000) {
    const controller = typeof AbortController !== 'undefined' ? new AbortController() : null;
    const timer = controller ? setTimeout(() => controller.abort(), timeoutMs) : null;
    try {
      return await fetch(url, controller ? { ...options, signal: controller.signal } : options);
    } finally {
      if (timer) clearTimeout(timer);
    }
  },

  async get(endpoint) {
    try {
      const res = await this._fetchWithTimeout(`${API_BASE}${endpoint}`, {
        headers: { 'X-Profile': this.getProfile() }
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (err) {
      const msg = err.name === 'AbortError' ? 'Bağlantı zaman aşımına uğradı.' : err.message;
      console.warn(`[API GET Hata] ${endpoint}:`, msg);
      return { success: false, error: msg };
    }
  },

  async post(endpoint, data = {}) {
    try {
      const res = await this._fetchWithTimeout(`${API_BASE}${endpoint}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Profile': this.getProfile()
        },
        body: JSON.stringify(data)
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (err) {
      const msg = err.name === 'AbortError' ? 'Bağlantı zaman aşımına uğradı.' : err.message;
      console.warn(`[API POST Hata] ${endpoint}:`, msg);
      return { success: false, error: msg };
    }
  },

  // Subjects & Topics
  getSubjects() {
    return this.get('/subjects');
  },

  getTopics(subjectId = null) {
    const q = subjectId ? `?subject_id=${subjectId}` : '';
    return this.get(`/topics${q}`);
  },

  // Summaries (Hap Bilgiler)
  getSummary({ topic_id, topic_name, subject_id } = {}) {
    let q = '';
    if (topic_id) q = `?topic_id=${topic_id}`;
    else if (topic_name) q = `?topic_name=${encodeURIComponent(topic_name)}`;
    else if (subject_id) q = `?subject_id=${subject_id}`;
    return this.get(`/summaries${q}`);
  },

  // Quiz Engine
  startQuiz({ subject_id, topic_id, difficulty, mode, count, exclude_ids }) {
    return this.post('/quizzes/start', {
      subject_id,
      topic_id,
      difficulty,
      mode,
      count,
      exclude_ids
    });
  },

  startMiniDeneme() {
    return this.startExam('tyt_mini_deneme');
  },

  startExam(mode) {
    return this.post('/quizzes/start', { mode });
  },

  getQuestionById(id) {
    return this.get(`/questions?id=${encodeURIComponent(id)}&limit=1`);
  },

  submitAnswer({ quiz_id, question_id, selected_option, time_spent, is_blank = false }) {
    return this.post('/quizzes/answer', {
      quiz_id,
      question_id,
      selected_option,
      time_spent,
      is_blank
    });
  },

  // Favorites
  getFavorites() {
    return this.get('/favorites');
  },

  toggleFavorite(question_id, note = '') {
    return this.post('/favorites/toggle', { question_id, note });
  },

  finishQuiz(quiz_id) {
    return this.post('/quizzes/finish', { quiz_id });
  },

  // Wrong Notebook & Reinforcement
  getWrongNotebook(subjectId = null) {
    const q = subjectId ? `?subject_id=${subjectId}` : '';
    return this.get(`/wrong-notebook${q}`);
  },

  getReinforcementQuestions(limit = 10, subjectId = null) {
    let q = `?limit=${limit}`;
    if (subjectId) q += `&subject_id=${subjectId}`;
    return this.get(`/reinforcement${q}`);
  },

  // Analytics
  getAnalyticsOverview() {
    return this.get('/analytics/overview');
  },

  // Notes
  getNotes() {
    return this.get('/notes');
  },

  addNote(title, message) {
    return this.post('/notes', { title, message });
  },

  // PDF Text Parser
  parsePdfText(text, subject_id, topic_name) {
    return this.post('/upload/pdf-text', { text, subject_id, topic_name });
  },

  addManualQuestion(qData) {
    return this.post('/questions/manual', qData);
  }
};
