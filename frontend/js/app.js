// Main Application Controller for Gülse'nin YKS Soru Bahçesi

const appState = {
  activeView: 'dashboard', // dashboard, quiz, wrong_notebook, analytics, pdf_upload
  currentSubject: null,
  currentTopic: null,
  activeQuiz: null,
  quizIndex: 0,
  quizTimer: 0,
  quizTimerInterval: null,
  questionStartTime: 0,
  isAnswerSubmitted: false,
  soundEnabled: true,
  notesList: [],
  // Sınırsız mod için
  infiniteMode: false,
  infiniteParams: null,       // { subject_id, topic_id, difficulty }
  seenQuestionIds: [],        // Bu oturumda görülen soru id'leri
  infiniteSessionCorrect: 0,
  infiniteSessionWrong: 0,
  infiniteSessionTotal: 0,
};

// ---------------- INITIALIZATION ----------------
window.addEventListener('DOMContentLoaded', async () => {
  applyThemeStyles();
  setupEventListeners();
  await loadDashboardData();
  await loadSurpriseNotes();
});

function setupEventListeners() {
  // Theme selector buttons
  document.querySelectorAll('.theme-selector-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
      const theme = btn.dataset.theme;
      setTheme(theme);
    });
  });

  // Sound toggle button
  const soundBtn = document.getElementById('soundToggleBtn');
  if (soundBtn) {
    soundBtn.addEventListener('click', () => {
      appState.soundEnabled = !appState.soundEnabled;
      soundBtn.innerText = appState.soundEnabled ? '🔔' : '🔕';
      soundBtn.title = appState.soundEnabled ? 'Sesler Açık' : 'Sesler Kapalı';
    });
  }
}

// ---------------- VIEW ROUTING ----------------
function switchView(viewId) {
  appState.activeView = viewId;
  
  // Hide all view sections
  document.querySelectorAll('.app-view').forEach(el => {
    el.classList.add('hidden');
    el.classList.remove('fade-in');
  });

  // Show target view
  const target = document.getElementById(`view-${viewId}`);
  if (target) {
    target.classList.remove('hidden');
    target.classList.add('fade-in');
  }

  // Update Bottom Navigation Active Styles
  document.querySelectorAll('.nav-item').forEach(btn => {
    const v = btn.dataset.view;
    if (v === viewId) {
      btn.classList.add('font-bold', 'opacity-100');
      btn.classList.remove('opacity-60');
    } else {
      btn.classList.remove('font-bold', 'opacity-100');
      btn.classList.add('opacity-60');
    }
  });

  // Load view-specific data
  if (viewId === 'dashboard') loadDashboardData();
  if (viewId === 'wrong_notebook') loadWrongNotebookData();
  if (viewId === 'analytics') loadAnalyticsData();
  if (viewId === 'pdf_upload') loadPdfUploadView();

  window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ---------------- DASHBOARD ----------------
async function loadDashboardData() {
  const [subjRes, ovRes] = await Promise.all([
    api.getSubjects(),
    api.getAnalyticsOverview()
  ]);

  if (subjRes.success && subjRes.subjects) {
    renderSubjectCards(subjRes.subjects);
  }

  if (ovRes.success && ovRes.overall) {
    renderQuickStats(ovRes.overall);
  }

  if (ovRes.success) {
    if (ovRes.target_200k) renderTarget200k(ovRes.target_200k);
    if (ovRes.daily_quest) renderDailyQuest(ovRes.daily_quest);
  }
}

function renderTarget200k(target) {
  const stageEl = document.getElementById('targetStageBadge');
  const countEl = document.getElementById('targetQuestionsSolved');
  const barEl = document.getElementById('targetProgressBar');

  if (stageEl) stageEl.innerText = target.rank_stage || 'Temel Seviye 🚀';
  if (countEl) countEl.innerText = `${target.current_solved || 0} / ${target.goal_questions || 600} Soru`;
  if (barEl) barEl.style.width = `${Math.max(target.progress_pct, 3)}%`;
}

function renderDailyQuest(quest) {
  const progressText = document.getElementById('dailyQuestProgressText');
  let completedCount = 0;
  if (quest.mini_deneme_completed) completedCount++;
  if (quest.solved_completed) completedCount++;
  if (quest.reinforce_completed) completedCount++;

  if (progressText) {
    progressText.innerText = `${completedCount} / 3 Tamamlandı`;
    if (completedCount === 3) progressText.innerText = `🎉 3/3 Tamamlandı! Harikasın!`;
  }

  // Deneme quest
  const checkDeneme = document.getElementById('questCheckDeneme');
  const countDeneme = document.getElementById('questCountDeneme');
  if (checkDeneme) checkDeneme.innerText = quest.mini_deneme_completed ? '✅' : '⭕';
  if (countDeneme) countDeneme.innerText = `${quest.today_mini_deneme || 0}/${quest.goal_mini_deneme || 1}`;

  // Solved quest
  const checkSolved = document.getElementById('questCheckSolved');
  const countSolved = document.getElementById('questCountSolved');
  if (checkSolved) checkSolved.innerText = quest.solved_completed ? '✅' : '⭕';
  if (countSolved) countSolved.innerText = `${quest.today_solved || 0}/${quest.goal_solved || 20}`;

  // Reinforce quest
  const checkReinforce = document.getElementById('questCheckReinforce');
  const countReinforce = document.getElementById('questCountReinforce');
  if (checkReinforce) checkReinforce.innerText = quest.reinforce_completed ? '✅' : '⭕';
  if (countReinforce) countReinforce.innerText = `${quest.today_reinforce || 0}/${quest.goal_reinforce || 5}`;
}

function renderSubjectCards(subjects) {
  const container = document.getElementById('subjectCardsContainer');
  if (!container) return;
  container.innerHTML = '';

  subjects.forEach(subj => {
    const isMath = subj.slug === 'matematik';
    const card = document.createElement('div');
    card.className = "theme-card p-5 rounded-3xl border shadow-lg flex flex-col justify-between transition-all duration-300 hover:shadow-xl hover:scale-[1.01]";
    
    card.innerHTML = `
      <div>
        <div class="flex justify-between items-start mb-3">
          <div class="w-12 h-12 rounded-2xl flex items-center justify-center text-2xl shadow-inner ${isMath ? 'bg-amber-500/20 text-amber-400' : 'bg-emerald-500/20 text-emerald-400'}">
            ${subj.icon}
          </div>
          <div class="text-right">
            <span class="text-xs font-semibold px-2.5 py-1 rounded-full border ${subj.accuracy_rate >= 70 ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30' : (subj.total_attempts > 0 ? 'bg-amber-500/10 text-amber-400 border-amber-500/30' : 'bg-gray-500/10 text-gray-400 border-gray-500/30')}">
              ${subj.total_attempts > 0 ? `%${subj.accuracy_rate} Başarı` : 'Henüz Başlanmadı'}
            </span>
          </div>
        </div>

        <h3 class="text-xl font-bold mb-1">${subj.name}</h3>
        <p class="text-xs opacity-75 mb-4">${subj.description}</p>

        <!-- Progress Bar -->
        <div class="space-y-1.5 mb-4">
          <div class="flex justify-between text-xs opacity-80">
            <span>Soru Sayısı: <b>${subj.total_questions}</b></span>
            <span>Çözülen: <b>${subj.total_attempts}</b></span>
          </div>
          <div class="w-full bg-black/20 dark:bg-white/10 h-2.5 rounded-full overflow-hidden">
            <div class="h-full rounded-full transition-all duration-700 ${isMath ? 'bg-amber-500' : 'bg-emerald-500'}" style="width: ${Math.min(subj.accuracy_rate, 100)}%"></div>
          </div>
        </div>

        ${subj.active_wrong_count > 0 ? `
          <div class="mb-4 px-3 py-2 rounded-xl bg-rose-500/10 border border-rose-500/30 flex items-center justify-between text-xs text-rose-400">
            <span>📕 Yanlış Defterinde <b>${subj.active_wrong_count}</b> soru var</span>
            <button onclick="startReinforcementQuiz(${subj.id})" class="font-bold underline hover:opacity-80">Pekiştir →</button>
          </div>
        ` : ''}
      </div>

      <div class="grid grid-cols-2 gap-2 pt-2 border-t border-black/10 dark:border-white/10">
        <button onclick="startSubjectQuiz(${subj.id})" class="w-full py-2.5 px-3 rounded-xl font-bold text-white text-xs sm:text-sm shadow-md transition transform active:scale-95" style="background-color: var(--primary, #722F37);">
          🚀 Soru Çöz
        </button>
        <button onclick="openTopicSelector(${subj.id}, '${subj.name}')" class="theme-btn w-full py-2.5 px-3 rounded-xl font-semibold text-xs sm:text-sm border transition hover:opacity-80">
          🎯 Konu Seç
        </button>
      </div>
    `;
    container.appendChild(card);
  });
}

function renderQuickStats(stats) {
  const streakEl = document.getElementById('streakDisplay');
  const totalSolvedEl = document.getElementById('totalSolvedDisplay');
  const accuracyEl = document.getElementById('accuracyDisplay');
  const headerScore = document.getElementById('headerScoreDisplay');
  const streakBadge = document.getElementById('streakBadge');

  if (streakEl) streakEl.innerText = `${stats.streak_days || 1} Gün`;
  if (streakBadge) streakBadge.innerText = `🔥 ${stats.streak_days || 1} Günlük Seri`;
  if (totalSolvedEl) totalSolvedEl.innerText = stats.total_solved || 0;
  if (accuracyEl) accuracyEl.innerText = `%${stats.accuracy_rate || 0}`;
  if (headerScore) headerScore.innerText = stats.total_correct || 0;

  // Pekiştirme kartı bildirimini güncelle
  const reinBadge = document.getElementById('reinforcementBadge');
  if (reinBadge) {
    reinBadge.innerText = `${stats.total_wrong || 0} Yanlış Soru`;
  }
}

// ---------------- QUIZ ENGINE ----------------
async function startSubjectQuiz(subjectId) {
  appState.infiniteParams = { subject_id: subjectId, topic_id: null, difficulty: 'all', mode: 'standard' };
  appState.seenQuestionIds = [];
  const res = await api.startQuiz({
    subject_id: subjectId,
    count: 10,
    mode: 'standard'
  });

  if (res.success && res.questions && res.questions.length > 0) {
    appState.seenQuestionIds.push(...res.questions.map(q => q.id));
    setupQuizSession(res);
  } else {
    alert("Bu derste henüz soru bulunamadı!");
  }
}

async function startBasicMathQuiz(topicId = null) {
  closeTopicModal();
  appState.infiniteParams = { subject_id: 1, topic_id: topicId, difficulty: 'Temel', mode: 'temel_sinirsiz' };
  appState.seenQuestionIds = [];
  const res = await api.startQuiz({
    subject_id: 1,
    topic_id: topicId,
    difficulty: 'Temel',
    count: 10,
    mode: 'temel_sinirsiz'
  });

  if (res.success && res.questions && res.questions.length > 0) {
    setupQuizSession(res);
  } else {
    alert("Temel Matematik soruları hazırlanırken bir hata oluştu.");
  }
}

async function continueInfiniteQuiz() {
  if (!appState.infiniteParams) {
    switchView('dashboard');
    return;
  }
  const p = appState.infiniteParams;
  const res = await api.startQuiz({
    subject_id: p.subject_id,
    topic_id: p.topic_id,
    difficulty: p.difficulty,
    mode: p.mode,
    count: 10,
    exclude_ids: appState.seenQuestionIds
  });

  if (res.success && res.questions && res.questions.length > 0) {
    appState.seenQuestionIds.push(...res.questions.map(q => q.id));
    setupQuizSession(res);
  } else {
    alert("Yeni sorular yüklenirken bir hata oluştu!");
  }
}

async function startReinforcementQuiz(subjectId = null) {
  appState.infiniteParams = null;
  const res = await api.startQuiz({
    subject_id: subjectId,
    count: 10,
    mode: 'reinforcement'
  });

  if (res.success && res.questions && res.questions.length > 0) {
    setupQuizSession(res);
  } else {
    alert("Tebrikler! Şu an pekiştirilmesi gereken yanlış soru bulunmuyor 🎉");
  }
}

function setupQuizSession(quizData) {
  appState.activeQuiz = quizData;
  appState.quizIndex = 0;
  appState.isAnswerSubmitted = false;

  const isDeneme = (appState.activeQuiz.mode === 'tyt_mini_deneme');
  clearInterval(appState.quizTimerInterval);

  if (isDeneme) {
    appState.quizTimer = 420; // 7 dakika = 420 saniye
    const timerEl = document.getElementById('quizTimerDisplay');
    if (timerEl) {
      timerEl.innerText = "07:00";
      timerEl.className = "text-emerald-400 font-bold font-mono";
    }
    appState.quizTimerInterval = setInterval(() => {
      appState.quizTimer--;
      if (appState.quizTimer <= 0) {
        clearInterval(appState.quizTimerInterval);
        alert("⏱️ 7 Dakikalık Süreniz Doldu! Deneme tamamlanıyor...");
        finishQuizSession();
        return;
      }
      const min = String(Math.floor(appState.quizTimer / 60)).padStart(2, '0');
      const sec = String(appState.quizTimer % 60).padStart(2, '0');
      const timerEl = document.getElementById('quizTimerDisplay');
      if (timerEl) {
        timerEl.innerText = `${min}:${sec}`;
        if (appState.quizTimer <= 60) {
          timerEl.className = "text-rose-500 font-black font-mono animate-pulse";
        } else if (appState.quizTimer <= 120) {
          timerEl.className = "text-amber-400 font-bold font-mono";
        } else {
          timerEl.className = "text-emerald-400 font-bold font-mono";
        }
      }
    }, 1000);
  } else {
    appState.quizTimer = 0;
    appState.quizTimerInterval = setInterval(() => {
      appState.quizTimer++;
      const min = String(Math.floor(appState.quizTimer / 60)).padStart(2, '0');
      const sec = String(appState.quizTimer % 60).padStart(2, '0');
      const timerEl = document.getElementById('quizTimerDisplay');
      if (timerEl) {
        timerEl.innerText = `${min}:${sec}`;
        timerEl.className = "font-bold font-mono opacity-80";
      }
    }, 1000);
  }

  switchView('quiz');
  renderCurrentQuestion();
}

function renderCurrentQuestion() {
  if (!appState.activeQuiz || !appState.activeQuiz.questions) return;
  const q = appState.activeQuiz.questions[appState.quizIndex];
  if (!q) {
    finishQuizSession();
    return;
  }

  appState.isAnswerSubmitted = false;
  appState.questionStartTime = Date.now();

  const isDeneme = (appState.activeQuiz.mode === 'tyt_mini_deneme');

  // Question header tags
  const topicTag = document.getElementById('quizTopicTag');
  const diffTag = document.getElementById('quizDifficultyTag');
  const countTag = document.getElementById('quizProgressTag');
  const progressBar = document.getElementById('quizProgressBar');

  if (topicTag) {
    if (isDeneme) {
      topicTag.innerText = `🎯 TYT: ${q.topic_name || 'Biyoloji'}`;
      topicTag.className = "text-[11px] font-black px-3 py-1 rounded-full uppercase tracking-wider shadow-sm border bg-emerald-500/20 text-emerald-400 border-emerald-500/30";
    } else {
      topicTag.innerText = q.topic_name || (q.subject_id === 1 ? 'Matematik' : 'Biyoloji');
      topicTag.className = "text-[11px] font-bold px-3 py-1 rounded-full uppercase tracking-wider shadow-sm border bg-black/20 dark:bg-white/10";
    }
  }
  if (diffTag) {
    const diff = q.difficulty || 'Orta';
    if (diff === 'Temel') diffTag.innerText = '🌱 Temel';
    else if (diff === 'Kolay') diffTag.innerText = '🟢 Kolay';
    else if (diff === 'Zor') diffTag.innerText = '🔴 Zor';
    else if (diff.includes('ÖSYM') || diff.toLowerCase().includes('osym')) diffTag.innerText = '⭐ ÖSYM Tarzı';
    else diffTag.innerText = '🟡 Orta';
  }
  if (countTag) countTag.innerText = `${appState.quizIndex + 1} / ${appState.activeQuiz.questions.length}`;
  if (progressBar) {
    const pct = ((appState.quizIndex + 1) / appState.activeQuiz.questions.length) * 100;
    progressBar.style.width = `${pct}%`;
  }

  // Question Text
  const qText = document.getElementById('quizQuestionText');
  if (qText) qText.innerText = q.question_text;

  // Question Image (with Theme Toggle)
  const imgWrapper = document.getElementById('quizImageWrapper');
  const qImg = document.getElementById('questionImage');
  if (q.question_image) {
    imgWrapper.classList.remove('hidden');
    qImg.src = q.question_image;
    applyThemeStyles();
  } else {
    imgWrapper.classList.add('hidden');
    qImg.src = '';
  }

  // Options
  const optContainer = document.getElementById('quizOptionsContainer');
  optContainer.innerHTML = '';
  const labels = ['A', 'B', 'C', 'D', 'E'];

  q.options.forEach((opt, idx) => {
    const btn = document.createElement('button');
    btn.className = "theme-btn w-full p-4 rounded-2xl border flex items-center transition-all duration-200 text-left text-sm sm:text-base font-medium shadow-sm hover:scale-[1.01] active:scale-95 group";
    btn.dataset.option = opt;

    btn.innerHTML = `
      <span class="w-8 h-8 rounded-full flex-shrink-0 flex items-center justify-center font-bold text-xs sm:text-sm mr-3.5 transition shadow-sm" style="background-color: var(--card-bg); border: 1px solid var(--border-color);">
        ${labels[idx]}
      </span>
      <span class="flex-1 leading-snug">${opt}</span>
    `;

    btn.addEventListener('click', () => handleOptionClick(opt, btn, q));
    optContainer.appendChild(btn);
  });

  // Hide feedback area & next button
  document.getElementById('quizFeedbackArea').classList.add('hidden');
  document.getElementById('quizNextBtn').classList.add('hidden');
}

async function handleOptionClick(selectedOpt, clickedBtn, question) {
  if (appState.isAnswerSubmitted) return;
  appState.isAnswerSubmitted = true;

  const timeSpent = Math.round((Date.now() - appState.questionStartTime) / 1000);

  const res = await api.submitAnswer({
    quiz_id: appState.activeQuiz.quiz_id,
    question_id: question.id,
    selected_option: selectedOpt,
    time_spent: timeSpent
  });

  const isCorrect = res.is_correct;
  const correctOpt = res.correct_option;

  // Audio & Confetti
  if (appState.soundEnabled) {
    if (isCorrect) SoundFX.playSuccess();
    else SoundFX.playWrong();
  }
  if (isCorrect) triggerConfetti();

  // Option Buttons Styling
  document.querySelectorAll('#quizOptionsContainer button').forEach(btn => {
    btn.disabled = true;
    const optVal = btn.dataset.option.trim();
    if (optVal === correctOpt.trim()) {
      btn.style.borderColor = '#16a34a';
      btn.style.backgroundColor = 'rgba(22, 163, 74, 0.2)';
      btn.style.color = '#86efac';
      btn.querySelector('span').style.backgroundColor = '#16a34a';
      btn.querySelector('span').style.color = '#ffffff';
    } else if (btn === clickedBtn && !isCorrect) {
      btn.style.borderColor = '#e11d48';
      btn.style.backgroundColor = 'rgba(225, 29, 72, 0.2)';
      btn.style.color = '#fda4af';
      btn.querySelector('span').style.backgroundColor = '#e11d48';
      btn.querySelector('span').style.color = '#ffffff';
    } else {
      btn.style.opacity = '0.35';
    }
  });

  // Feedback Box
  const fbArea = document.getElementById('quizFeedbackArea');
  const fbTitle = document.getElementById('quizFeedbackTitle');
  const fbMsg = document.getElementById('quizFeedbackMessage');
  const fbIcon = document.getElementById('quizFeedbackIcon');

  fbArea.classList.remove('hidden');
  fbArea.classList.add('pop-in');

  if (isCorrect) {
    fbArea.className = "p-4 rounded-2xl border bg-emerald-950/40 text-emerald-200 border-emerald-600/60 mb-4 text-left shadow-lg";
    fbIcon.innerText = "🎉";
    fbTitle.innerText = "Harika! Doğru Yaptın";
    fbMsg.innerHTML = `<p class="text-xs sm:text-sm mt-1 leading-relaxed">${res.explanation || 'Tebrikler, soru tam hedeften!'}</p>`;
  } else {
    fbArea.className = "p-4 rounded-2xl border bg-rose-950/40 text-rose-200 border-rose-600/60 mb-4 text-left shadow-lg";
    fbIcon.innerText = "❤️";
    fbTitle.innerText = "Canın Sağ Olsun Bitanem";
    fbMsg.innerHTML = `
      <div class="text-xs sm:text-sm mt-1 leading-relaxed space-y-2">
        <p>Doğru cevap: <b class="text-emerald-400">${correctOpt}</b></p>
        <div class="p-3 rounded-xl bg-black/30 border border-white/10 mt-2">
          <p class="font-bold text-xs uppercase tracking-wider text-rose-300 mb-1">💡 Sıfırdan Adım Adım Çözüm:</p>
          <p class="whitespace-pre-line text-xs sm:text-sm opacity-90">${res.explanation || 'Bu soru yanlış defterine eklendi. Pekiştirme bölümünde tekrar pekiştireceğiz!'}</p>
        </div>
      </div>
    `;
  }

  // Next Button
  const nextBtn = document.getElementById('quizNextBtn');
  nextBtn.classList.remove('hidden');
  nextBtn.classList.add('fade-in');
  nextBtn.onclick = () => {
    appState.quizIndex++;
    renderCurrentQuestion();
  };
}

async function finishQuizSession() {
  clearInterval(appState.quizTimerInterval);
  const quizId = appState.activeQuiz.quiz_id;
  const res = await api.finishQuiz(quizId);

  if (res.success && res.quiz) {
    renderQuizSummary(res);
  }
}

function renderQuizSummary(summaryData) {
  const quiz = summaryData.quiz;

  if (quiz && quiz.mode === 'tyt_mini_deneme') {
    renderDenemeResultModal(summaryData);
    return;
  }

  const rate = summaryData.accuracy_rate;
  const attempts = summaryData.attempts || [];

  const optContainer = document.getElementById('quizOptionsContainer');
  const qText = document.getElementById('quizQuestionText');
  const imgWrapper = document.getElementById('quizImageWrapper');
  const fbArea = document.getElementById('quizFeedbackArea');
  const nextBtn = document.getElementById('quizNextBtn');

  if (imgWrapper) imgWrapper.classList.add('hidden');
  if (fbArea) fbArea.classList.add('hidden');
  if (nextBtn) nextBtn.classList.add('hidden');

  qText.innerText = "Tebrikler! Testi Tamamladın 🌸";

  let encouragement = "";
  if (rate >= 80) encouragement = "🔥 Muazzam bir başarı! Konuları süper kavramışsın aşkım.";
  else if (rate >= 60) encouragement = "💪 Gayet güzel bir sonuç! Yanlışları analiz edip çok daha iyi olacağız.";
  else encouragement = "✨ Moral bozmak kesinlikle yok! Yanlış soru defterinde bu soruları adım adım öğreneceğiz ❤️";

  optContainer.innerHTML = `
    <div class="theme-card p-6 rounded-3xl border shadow-xl flex flex-col gap-5 text-center pop-in">
      <div class="text-5xl">🏆</div>
      <div>
        <h3 class="text-2xl font-bold mb-1">%${rate} Başarı Oranı</h3>
        <p class="text-sm opacity-80 italic">${encouragement}</p>
      </div>

      <div class="grid grid-cols-3 gap-3 py-3 border-y border-black/10 dark:border-white/10">
        <div class="p-2.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20">
          <div class="text-xs text-emerald-400 font-medium">Doğru</div>
          <div class="text-xl font-bold text-emerald-400">${quiz.correct_count}</div>
        </div>
        <div class="p-2.5 rounded-xl bg-rose-500/10 border border-rose-500/20">
          <div class="text-xs text-rose-400 font-medium">Yanlış</div>
          <div class="text-xl font-bold text-rose-400">${quiz.wrong_count}</div>
        </div>
        <div class="p-2.5 rounded-xl bg-sky-500/10 border border-sky-500/20">
          <div class="text-xs text-sky-400 font-medium">Süre</div>
          <div class="text-xl font-bold text-sky-400">${Math.floor(quiz.time_spent_seconds / 60)}d ${quiz.time_spent_seconds % 60}s</div>
        </div>
      </div>

      <!-- Action Buttons -->
      <div class="flex flex-col gap-2.5 pt-2">
        ${appState.infiniteParams ? `
          <button onclick="continueInfiniteQuiz()" class="w-full py-3.5 rounded-xl font-bold text-white shadow-md transition transform active:scale-95 bg-sky-600 hover:bg-sky-500">
            ♾️ Yeni 10 Soruyla Devam Et (Yenilenen Mod)
          </button>
        ` : ''}
        <button onclick="switchView('wrong_notebook')" class="w-full py-3.5 rounded-xl font-bold text-white shadow-md transition transform active:scale-95" style="background-color: var(--primary, #722F37);">
          📕 Yanlış Sorularımı İncele
        </button>
        <button onclick="switchView('dashboard')" class="theme-btn w-full py-3 rounded-xl font-semibold border transition hover:opacity-80">
          🏠 Ana Sayfaya Dön
        </button>
      </div>
    </div>
  `;
}

// ---------------- TYT MINI DENEME ----------------
async function startTytMiniDeneme() {
  const modal = document.getElementById('denemeResultModal');
  if (modal) modal.classList.add('hidden');

  const res = await api.startMiniDeneme();
  if (res.success && res.questions && res.questions.length > 0) {
    setupQuizSession(res);
  } else {
    alert("Mini deneme soruları hazırlanırken bir hata oluştu. Lütfen tekrar deneyin.");
  }
}

function renderDenemeResultModal(data) {
  const modal = document.getElementById('denemeResultModal');
  if (!modal) return;

  const quiz = data.quiz;
  const net = data.net_score ?? 0;
  const cor = quiz.correct_count;
  const wrg = quiz.wrong_count;
  const feedback = data.custom_feedback || "Harikasın sevgilim! Birlikte başaracağız! 🌸";
  const breakdown = data.unit_breakdown || [];

  document.getElementById('denemeResultCorrect').innerText = cor;
  document.getElementById('denemeResultWrong').innerText = wrg;
  document.getElementById('denemeResultNet').innerText = Number(net).toFixed(2);
  document.getElementById('denemeResultFeedback').innerText = `"${feedback}"`;

  const unitList = document.getElementById('denemeUnitList');
  if (unitList) {
    unitList.innerHTML = '';
    breakdown.forEach((item, idx) => {
      const isCor = item.is_correct;
      const topicName = item.topic_name || `Ünite ${idx + 1}`;
      const row = document.createElement('div');
      row.className = `p-2.5 rounded-xl border flex items-center justify-between text-xs ${isCor ? 'bg-emerald-500/10 border-emerald-500/20' : 'bg-rose-500/10 border-rose-500/20'}`;
      row.innerHTML = `
        <div class="flex items-center gap-2">
          <span>${isCor ? '✅' : '❌'}</span>
          <span class="font-bold">${topicName}</span>
        </div>
        <div>
          ${!isCor ? `
            <button onclick="closeDenemeResultModal(); openSummaryModal(null, '${topicName.replace(/'/g, "\\'")}', 2)" class="px-2 py-1 rounded-lg bg-rose-500/20 text-rose-300 font-bold hover:bg-rose-500/30 transition text-[11px]">
              📖 Hap Özet Oku
            </button>
          ` : '<span class="text-emerald-400 font-bold text-[11px]">Tam Net!</span>'}
        </div>
      `;
      unitList.appendChild(row);
    });
  }

  modal.classList.remove('hidden');
  if (cor >= 4 && typeof triggerConfetti === 'function') {
    triggerConfetti();
  }
}

function closeDenemeResultModal() {
  const modal = document.getElementById('denemeResultModal');
  if (modal) modal.classList.add('hidden');
  switchView('dashboard');
}

// ---------------- WRONG QUESTION NOTEBOOK ----------------
async function loadWrongNotebookData() {
  const container = document.getElementById('wrongNotebookList');
  if (!container) return;
  container.innerHTML = '<div class="p-8 text-center opacity-60">Yükleniyor...</div>';

  const res = await api.getWrongNotebook();
  if (!res.success || !res.wrong_questions || res.wrong_questions.length === 0) {
    container.innerHTML = `
      <div class="theme-card p-8 rounded-3xl border text-center flex flex-col items-center gap-3">
        <div class="text-4xl">🎉</div>
        <h3 class="text-lg font-bold">Harika! Yanlış Soru Defterin Boş</h3>
        <p class="text-xs sm:text-sm opacity-75 max-w-sm">
          Çözdüğün tüm sorular doğru veya pekiştirilmiş durumda. Test çözmeye devam ettikçe yanlış soruların buraya otomatik eklenecek.
        </p>
        <button onclick="switchView('dashboard')" class="mt-2 px-5 py-2.5 rounded-xl font-bold text-white text-xs shadow" style="background-color: var(--primary);">
          Soru Çözmeye Git 🚀
        </button>
      </div>
    `;
    return;
  }

  container.innerHTML = '';
  res.wrong_questions.forEach((item, idx) => {
    const card = document.createElement('div');
    card.className = "theme-card p-5 rounded-3xl border shadow-md flex flex-col gap-3 transition hover:shadow-lg";

    card.innerHTML = `
      <div class="flex justify-between items-center text-xs">
        <div class="flex items-center gap-1.5">
          <span class="px-2.5 py-1 rounded-full font-bold bg-black/20 dark:bg-white/10">
            ${item.subject_icon || '📚'} ${item.topic_name}
          </span>
          <span class="px-2 py-1 rounded-md opacity-75 border">
            ${item.difficulty || 'Orta'}
          </span>
        </div>
        <span class="text-rose-400 font-semibold text-xs">
          ⚠️ ${item.wrong_count} Kez Yanlış Yapıldı
        </span>
      </div>

      <p class="text-sm sm:text-base font-semibold leading-relaxed whitespace-pre-line">
        ${item.question_text}
      </p>

      ${item.question_image ? `
        <div class="max-h-48 overflow-hidden rounded-xl border flex justify-center p-2 bg-black/10">
          <img src="${item.question_image}" class="max-h-44 object-contain">
        </div>
      ` : ''}

      <div class="p-3.5 rounded-2xl bg-black/20 dark:bg-white/5 border border-black/10 dark:border-white/10 text-xs sm:text-sm">
        <div class="flex justify-between items-center mb-1 text-emerald-400 font-bold">
          <span>✅ Doğru Cevap: ${item.correct_option}</span>
        </div>
        <p class="opacity-90 italic whitespace-pre-line mt-1.5 leading-relaxed text-xs">
          💡 ${item.explanation || 'Adım adım açıklamayı test ekranında inceleyebilirsin.'}
        </p>
      </div>

      <div class="flex justify-end pt-1">
        <button onclick="startSingleQuestionQuiz('${item.question_id}')" class="px-4 py-2 rounded-xl text-xs font-bold text-white shadow transition hover:opacity-90" style="background-color: var(--primary);">
          Bu Soruyu Tekrar Çöz 🔄
        </button>
      </div>
    `;
    container.appendChild(card);
  });
}

async function startSingleQuestionQuiz(questionId) {
  const res = await api.get(`/questions?limit=1`);
  // Basit tek soru quiz başlat
  const quizObj = {
    quiz_id: 0,
    questions: [res.questions[0]]
  };
  setupQuizSession(quizObj);
}

// ---------------- ANALYTICS ----------------
async function loadAnalyticsData() {
  const res = await api.getAnalyticsOverview();
  if (!res.success) return;

  const ov = res.overall;
  const weekly = res.weekly || [];
  const subjects = res.subjects || [];
  const weakTopics = res.weak_topics || [];

  // Summary numbers
  document.getElementById('analyticsTotalSolved').innerText = ov.total_solved;
  document.getElementById('analyticsAccuracy').innerText = `%${ov.accuracy_rate}`;
  document.getElementById('analyticsStreak').innerText = `${ov.streak_days} Gün`;

  // Weekly Bar Chart
  const chartContainer = document.getElementById('analyticsWeeklyChart');
  if (chartContainer) {
    chartContainer.innerHTML = '';
    const maxVal = Math.max(...weekly.map(w => w.count), 5);

    weekly.forEach(item => {
      const heightPercent = Math.max(Math.round((item.count / maxVal) * 100), 10);
      const col = document.createElement('div');
      col.className = "flex-1 flex flex-col items-center gap-1.5";
      col.innerHTML = `
        <span class="text-[10px] font-mono opacity-70">${item.count}</span>
        <div class="w-full bg-emerald-500/10 rounded-t-xl h-28 flex items-end overflow-hidden p-1">
          <div class="w-full rounded-t-lg transition-all duration-700 ${item.count > 0 ? 'bg-emerald-500 shadow-lg' : 'bg-transparent'}" style="height: ${heightPercent}%"></div>
        </div>
        <span class="text-[11px] font-medium opacity-90">${item.day_name}</span>
      `;
      chartContainer.appendChild(col);
    });
  }

  // Subject Comparison Cards
  const subjStatsContainer = document.getElementById('analyticsSubjectStats');
  if (subjStatsContainer) {
    subjStatsContainer.innerHTML = '';
    subjects.forEach(s => {
      const card = document.createElement('div');
      card.className = "p-3.5 rounded-2xl bg-black/10 dark:bg-white/5 border border-black/10 dark:border-white/10 flex flex-col gap-2";
      card.innerHTML = `
        <div class="flex justify-between items-center font-bold text-sm">
          <span>${s.icon} ${s.name}</span>
          <span class="${s.rate >= 75 ? 'text-emerald-400' : (s.rate >= 50 ? 'text-amber-400' : 'text-rose-400')}">
            %${s.rate} (${s.correct}D / ${s.wrong}Y)
          </span>
        </div>
        <div class="w-full bg-black/20 dark:bg-white/10 h-2 rounded-full overflow-hidden">
          <div class="h-full rounded-full transition-all duration-500 ${s.rate >= 75 ? 'bg-emerald-500' : (s.rate >= 50 ? 'bg-amber-500' : 'bg-rose-500')}" style="width: ${s.rate}%"></div>
        </div>
      `;
      subjStatsContainer.appendChild(card);
    });
  }

  // Weak Topics Warning
  const weakContainer = document.getElementById('analyticsWeakTopics');
  if (weakContainer) {
    weakContainer.innerHTML = '';
    if (weakTopics.length === 0) {
      weakContainer.innerHTML = `<p class="text-xs opacity-75 italic text-center py-3">Henüz yeterli veri toplanmadı veya tüm konular başarıyla tamamlandı 🌸</p>`;
    } else {
      weakTopics.forEach(t => {
        const item = document.createElement('div');
        item.className = "p-3 rounded-2xl bg-rose-500/10 border border-rose-500/20 flex justify-between items-center text-xs gap-2";
        item.innerHTML = `
          <div>
            <div class="font-bold text-rose-300">${t.topic}</div>
            <div class="text-[11px] opacity-70">${t.subject} • ${t.correct}/${t.total} doğru</div>
          </div>
          <div class="flex items-center gap-2">
            <div class="text-right">
              <div class="font-bold text-rose-400">%${t.rate}</div>
            </div>
            ${t.topic_id ? `
              <button onclick="startTopicQuiz(${t.subject_id || 1}, ${t.topic_id}, 'all')" class="px-2.5 py-1.5 rounded-xl bg-rose-600 hover:bg-rose-500 text-white font-bold text-[11px] transition">
                Pekiştir 🚀
              </button>
            ` : ''}
          </div>
        `;
        weakContainer.appendChild(item);
      });
    }
  }
}

// ---------------- PDF & QUESTION IMPORTER ----------------
function loadPdfUploadView() {
  const fileInput = document.getElementById('pdfFileInput');
  const previewArea = document.getElementById('pdfPreviewArea');
  if (fileInput) fileInput.value = '';
  if (previewArea) previewArea.classList.add('hidden');
}

async function handlePdfTextParse() {
  const text = document.getElementById('pdfTextInput').value.trim();
  const subjectId = document.getElementById('pdfSubjectSelect').value;
  const topicName = document.getElementById('pdfTopicNameInput').value.trim() || 'PDF Soru Bankası';

  if (!text) {
    alert("Lütfen PDF metnini yapıştırın!");
    return;
  }

  const res = await api.parsePdfText(text, subjectId, topicName);
  if (res.success && res.questions && res.questions.length > 0) {
    renderPdfParsedQuestions(res.questions);
  } else {
    alert("Metinden soru kalıpları çıkarılamadı. Lütfen metnin '1. Soru metni ... A) ... B) ...' formatında olduğundan emin olun.");
  }
}

function renderPdfParsedQuestions(questions) {
  const container = document.getElementById('pdfParsedList');
  const previewArea = document.getElementById('pdfPreviewArea');
  const countBadge = document.getElementById('pdfParsedCount');

  if (!container || !previewArea) return;
  previewArea.classList.remove('hidden');
  countBadge.innerText = `${questions.length} Soru Bulundu`;
  container.innerHTML = '';

  questions.forEach((q, idx) => {
    const card = document.createElement('div');
    card.className = "p-4 rounded-2xl border bg-black/10 dark:bg-white/5 flex flex-col gap-2 text-xs text-left";
    card.innerHTML = `
      <div class="font-bold opacity-80">Soru ${idx + 1}: ${q.question_text.slice(0, 80)}...</div>
      <div class="opacity-70">Şıklar: ${q.options.join(" | ")}</div>
      <div class="text-emerald-400 font-bold">Cevap: ${q.correct_option}</div>
      <button onclick="saveSinglePdfQuestion(${JSON.stringify(q).replace(/"/g, '&quot;')})" class="mt-1 self-start px-3 py-1.5 rounded-lg bg-emerald-600 text-white font-bold hover:bg-emerald-700">
        Bu Soruyu Kaydet ✓
      </button>
    `;
    container.appendChild(card);
  });
}

async function saveSinglePdfQuestion(qData) {
  const res = await api.addManualQuestion({
    subject_id: qData.subject_id,
    topic_name: qData.topic_name,
    question_text: qData.question_text,
    options: qData.options,
    correct_option: qData.correct_option,
    explanation: qData.explanation
  });

  if (res.success) {
    alert("Soru başarıyla soru bankasına eklendi! 🎉");
  }
}

// ---------------- SURPRISE LOVE NOTES MODAL ----------------
async function loadSurpriseNotes() {
  const res = await api.getNotes();
  if (res.success && res.notes) {
    appState.notesList = res.notes;
  }
}

function toggleNoteModal() {
  const modal = document.getElementById('noteModal');
  if (!modal) return;
  modal.classList.toggle('hidden');

  if (!modal.classList.contains('hidden') && appState.notesList.length > 0) {
    const randomNote = appState.notesList[Math.floor(Math.random() * appState.notesList.length)];
    document.getElementById('secretNoteTitle').innerText = randomNote.title;
    document.getElementById('secretNoteText').innerText = `"${randomNote.message}"`;
  }
}

// ---------------- TOPIC & DIFFICULTY SELECTOR ----------------
let currentModalSubjectId = 1;

async function openTopicSelector(subjectId = 1, subjectName = '') {
  currentModalSubjectId = subjectId;
  const modal = document.getElementById('topicModal');
  if (!modal) return;
  modal.classList.remove('hidden');

  updateTopicModalTabs();
  await loadTopicModalList();
}

function closeTopicModal() {
  const modal = document.getElementById('topicModal');
  if (modal) modal.classList.add('hidden');
}

function switchTopicModalSubject(subjId) {
  currentModalSubjectId = subjId;
  updateTopicModalTabs();
  loadTopicModalList();
}

function updateTopicModalTabs() {
  const mathTab = document.getElementById('topicTabMath');
  const bioTab = document.getElementById('topicTabBio');
  const chemTab = document.getElementById('topicTabChem');
  const physTab = document.getElementById('topicTabPhys');
  const title = document.getElementById('topicModalTitle');

  [mathTab, bioTab, chemTab, physTab].forEach(tab => {
    if (!tab) return;
    tab.style.backgroundColor = 'transparent';
    tab.style.color = 'inherit';
    tab.classList.add('opacity-70');
  });

  if (currentModalSubjectId === 1) {
    if (mathTab) {
      mathTab.style.backgroundColor = 'var(--primary, #722F37)';
      mathTab.style.color = '#FFFFFF';
      mathTab.classList.remove('opacity-70');
    }
    if (title) title.innerText = "🎯 TYT Matematik Konu & Seviye Seçimi";
  } else if (currentModalSubjectId === 3) {
    if (chemTab) {
      chemTab.style.backgroundColor = '#0284C7';
      chemTab.style.color = '#FFFFFF';
      chemTab.classList.remove('opacity-70');
    }
    if (title) title.innerText = "🎯 TYT Kimya Konu & Seviye Seçimi";
  } else if (currentModalSubjectId === 4) {
    if (physTab) {
      physTab.style.backgroundColor = '#D97706';
      physTab.style.color = '#FFFFFF';
      physTab.classList.remove('opacity-70');
    }
    if (title) title.innerText = "🎯 TYT Fizik Konu & Seviye Seçimi";
  } else {
    if (bioTab) {
      bioTab.style.backgroundColor = 'var(--primary, #065F46)';
      bioTab.style.color = '#FFFFFF';
      bioTab.classList.remove('opacity-70');
    }
    if (title) title.innerText = "🎯 YKS Biyoloji Konu & Ünite Seçimi";
  }
}

async function loadTopicModalList() {
  const container = document.getElementById('topicModalList');
  if (!container) return;
  container.innerHTML = '<div class="p-6 text-center text-xs opacity-60">Konular yükleniyor...</div>';

  const res = await api.getTopics(currentModalSubjectId);
  if (!res.success || !res.topics || res.topics.length === 0) {
    container.innerHTML = '<div class="p-6 text-center text-xs opacity-60">Bu derse ait konu bulunamadı.</div>';
    return;
  }

  container.innerHTML = '';
  res.topics.forEach((t, index) => {
    const card = document.createElement('div');
    card.className = "p-4 rounded-2xl border bg-black/10 dark:bg-white/5 flex flex-col gap-2.5 transition hover:shadow-md";

    const hasStats = t.solved_count > 0;
    const rateColor = (t.accuracy_rate >= 75) ? 'text-emerald-400' : (t.accuracy_rate >= 50 ? 'text-amber-400' : 'text-rose-400');
    const isMath = currentModalSubjectId === 1;
    const topicNumMatch = t.name.match(/^(\d+)\./);
    const topicNum = topicNumMatch ? parseInt(topicNumMatch[1], 10) : (index + 1);
    const groupBadge = isMath
      ? (topicNum <= 12
          ? '<span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-500/15 text-amber-300 border border-amber-500/30">İlk 12 Konu</span>'
          : '<span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-sky-500/15 text-sky-300 border border-sky-500/30">TYT Müfredat</span>')
      : '';

    card.innerHTML = `
      <div class="flex justify-between items-start gap-2">
        <div>
          <div class="flex items-center gap-1.5 flex-wrap">
            <h4 class="font-bold text-sm leading-snug">${t.name}</h4>
            ${groupBadge}
          </div>
          <div class="flex items-center gap-1.5 mt-1 flex-wrap text-[11px] opacity-75">
            <span>Toplam: <b>${t.question_count}</b> soru</span>
            ${hasStats ? `• <span class="${rateColor} font-bold">%${t.accuracy_rate} Başarı</span>` : '• <span class="opacity-60">Henüz çözülmedi</span>'}
          </div>
        </div>

        <div class="flex items-center gap-1.5 flex-shrink-0">
          <button onclick="openSummaryModal(${t.id}, '${t.name.replace(/'/g, "\\'")}', ${currentModalSubjectId})" class="px-2.5 py-1.5 rounded-xl font-bold text-xs bg-amber-500/15 text-amber-400 border border-amber-500/30 hover:bg-amber-500/25 transition flex items-center gap-1" title="3 Dakikalık Hap Konu Özeti">
            <span>📖</span>
            <span>Hap Özet</span>
          </button>
          <button onclick="startTopicQuiz(${currentModalSubjectId}, ${t.id}, 'all')" class="px-3 py-1.5 rounded-xl font-bold text-xs text-white shadow transition hover:opacity-90" style="background-color: var(--primary);">
            Karışık Çöz 🚀
          </button>
        </div>
      </div>

      <!-- Zorluk Düzeyi Hızlı Başlat Butonları -->
      <div class="flex items-center gap-1.5 flex-wrap pt-1 border-t border-black/10 dark:border-white/10 text-[11px]">
        <span class="opacity-60 text-[10px] mr-1">Seviye Seç:</span>

        ${isMath ? `
          <button onclick="startBasicMathQuiz(${t.id})" class="px-2.5 py-1 rounded-lg border border-sky-500/40 bg-sky-500/10 font-semibold hover:bg-sky-500/25 transition text-sky-300" title="Her seferinde sıfırdan üretilen basit temel sorular">
            🌱 Temel (♾️)
          </button>
        ` : ''}
        
        <button onclick="startTopicQuiz(${currentModalSubjectId}, ${t.id}, 'Kolay')" class="px-2.5 py-1 rounded-lg border font-semibold hover:bg-emerald-500/20 hover:border-emerald-500 transition text-emerald-400">
          🟢 Kolay (${t.kolay_count || 0})
        </button>

        <button onclick="startTopicQuiz(${currentModalSubjectId}, ${t.id}, 'Orta')" class="px-2.5 py-1 rounded-lg border font-semibold hover:bg-amber-500/20 hover:border-amber-500 transition text-amber-400">
          🟡 Orta (${t.orta_count || 0})
        </button>

        <button onclick="startTopicQuiz(${currentModalSubjectId}, ${t.id}, 'Zor')" class="px-2.5 py-1 rounded-lg border font-semibold hover:bg-rose-500/20 hover:border-rose-500 transition text-rose-400">
          🔴 Zor (${t.zor_count || 0})
        </button>

        <button onclick="startTopicQuiz(${currentModalSubjectId}, ${t.id}, 'ÖSYM Tarzı')" class="px-2.5 py-1 rounded-lg border font-semibold hover:bg-purple-500/20 hover:border-purple-500 transition text-purple-400">
          ⭐ ÖSYM Tarzı (${t.osym_count || 0})
        </button>
      </div>
    `;
    container.appendChild(card);
  });
}

async function startTopicQuiz(subjectId, topicId, difficulty = 'all') {
  closeTopicModal();
  appState.infiniteParams = { subject_id: subjectId, topic_id: topicId, difficulty: difficulty, mode: 'topic' };
  appState.seenQuestionIds = [];

  const res = await api.startQuiz({
    subject_id: subjectId,
    topic_id: topicId,
    difficulty: difficulty,
    count: 10,
    mode: 'topic'
  });

  if (res.success && res.questions && res.questions.length > 0) {
    appState.seenQuestionIds.push(...res.questions.map(q => q.id));
    setupQuizSession(res);
  } else {
    alert(`Bu seviyede (${difficulty}) henüz soru bulunamadı. Lütfen 'Karışık Çöz' veya başka bir seviye seçin.`);
  }
}

// ---------------- HAP BİLGİ & 3 DAKİKADA KONU ÖZETİ ----------------
let currentSummaryTopicId = null;
let currentSummarySubjectId = null;

async function openSummaryModal(topicId = null, topicName = '', subjectId = 2) {
  currentSummaryTopicId = topicId;
  currentSummarySubjectId = subjectId;
  const modal = document.getElementById('summaryModal');
  const titleEl = document.getElementById('summaryModalTitle');
  const iconEl = document.getElementById('summaryModalIcon');
  const contentEl = document.getElementById('summaryModalContent');

  if (!modal || !contentEl) return;
  modal.classList.remove('hidden');
  contentEl.innerHTML = '<div class="p-8 text-center text-xs opacity-70">Özet yükleniyor... 📖</div>';

  const res = await api.getSummary({ topic_id: topicId, topic_name: topicName, subject_id: subjectId });
  if (!res.success || !res.summary) {
    contentEl.innerHTML = `
      <div class="p-6 text-center text-xs opacity-80">
        Bu konuya ait hap özet hazırlanıyor. Çok yakında eklenecek! 🌸
      </div>
    `;
    return;
  }

  const s = res.summary;
  currentSummaryTopicId = s.topic_id;
  if (titleEl) titleEl.innerText = s.title || s.topic_name;
  if (iconEl) iconEl.innerText = s.icon || '🧬';

  let html = '';

  // Sections
  if (s.sections && s.sections.length > 0) {
    s.sections.forEach(sec => {
      html += `
        <div class="p-3.5 rounded-2xl bg-black/10 dark:bg-white/5 border border-black/10 dark:border-white/10 flex flex-col gap-2">
          <h4 class="font-bold text-sm text-amber-400 flex items-center gap-1.5">
            <span>📌</span>
            <span>${sec.heading}</span>
          </h4>
          <ul class="space-y-1.5 text-xs opacity-90 pl-1 leading-relaxed">
            ${sec.points.map(pt => `<li class="flex items-start gap-1.5"><span class="text-amber-500 font-bold">•</span><span>${pt}</span></li>`).join('')}
          </ul>
        </div>
      `;
    });
  }

  // Mnemonics (Akılda Tutma Şifreleri)
  if (s.mnemonics && s.mnemonics.length > 0) {
    html += `
      <div class="p-3.5 rounded-2xl bg-amber-500/10 border border-amber-500/25 flex flex-col gap-2">
        <h4 class="font-bold text-xs uppercase tracking-wider text-amber-400 flex items-center gap-1.5">
          <span>🧠</span>
          <span>Akılda Tutma Şifreleri & Kodlamalar</span>
        </h4>
        <div class="space-y-1.5 text-xs leading-relaxed text-amber-200/90">
          ${s.mnemonics.map(m => `<div class="p-2 rounded-xl bg-black/20">${m}</div>`).join('')}
        </div>
      </div>
    `;
  }

  // OSYM Traps (Tuzaklar)
  if (s.osym_traps && s.osym_traps.length > 0) {
    html += `
      <div class="p-3.5 rounded-2xl bg-rose-500/10 border border-rose-500/25 flex flex-col gap-2">
        <h4 class="font-bold text-xs uppercase tracking-wider text-rose-400 flex items-center gap-1.5">
          <span>⚠️</span>
          <span>ÖSYM'nin En Sevdiği Tuzaklar & Sık Yapılan Hatalar</span>
        </h4>
        <div class="space-y-1.5 text-xs leading-relaxed text-rose-200/90">
          ${s.osym_traps.map(trap => `<div class="p-2 rounded-xl bg-black/20">${trap}</div>`).join('')}
        </div>
      </div>
    `;
  }

  // Motivation Quote
  if (s.motivation_quote) {
    html += `
      <div class="p-3 rounded-2xl bg-gradient-to-r from-rose-500/15 via-purple-500/10 to-transparent border border-rose-500/20 text-center text-xs font-semibold text-rose-300 italic">
        "${s.motivation_quote}"
      </div>
    `;
  }

  contentEl.innerHTML = html;
}

function closeSummaryModal() {
  const modal = document.getElementById('summaryModal');
  if (modal) modal.classList.add('hidden');
}

function startQuizFromSummary() {
  closeSummaryModal();
  if (currentSummaryTopicId) {
    startTopicQuiz(currentSummarySubjectId || 2, currentSummaryTopicId, 'all');
  }
}
