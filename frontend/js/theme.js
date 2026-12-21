// Theme & Audio Management for Gülse'nin Soru Bahçesi

const THEMES = {
  bordo: {
    id: 'bordo',
    name: 'Bordo Gece',
    emoji: '🍷',
    bg: '#121212',
    card: '#1E1E1E',
    headerBg: '#722F37',
    headerText: '#FFFFFF',
    subText: '#FECACA',
    scoreBg: 'rgba(114, 47, 55, 0.4)',
    scoreText: '#FECACA',
    menuBg: '#1A1A1A',
    tabInactive: '#9CA3AF',
    textMain: '#E0E0E0',
    badgeBg: '#2D1B22',
    badgeText: '#FCA5A5',
    badgeBorder: 'rgba(114, 47, 55, 0.5)',
    btnBg: '#262626',
    btnBorder: '#3D3D3D',
    btnText: '#E0E0E0',
    btnHoverBg: '#2E2226',
    pillBg: '#382229',
    accent: '#E11D48',
    isDark: true
  },
  yesil: {
    id: 'yesil',
    name: 'Gece Yeşili',
    emoji: '🌿',
    bg: '#090D0B',
    card: '#121A16',
    headerBg: '#065F46',
    headerText: '#FFFFFF',
    subText: '#A7F3D0',
    scoreBg: 'rgba(6, 95, 70, 0.4)',
    scoreText: '#A7F3D0',
    menuBg: '#0E1612',
    tabInactive: '#8A9A93',
    textMain: '#E2E8F0',
    badgeBg: '#142920',
    badgeText: '#6EE7B7',
    badgeBorder: 'rgba(6, 95, 70, 0.5)',
    btnBg: '#18241F',
    btnBorder: '#23382F',
    btnText: '#E2E8F0',
    btnHoverBg: '#1F332A',
    pillBg: '#1C382C',
    accent: '#10B981',
    isDark: true
  },
  mor: {
    id: 'mor',
    name: 'Gece Moru',
    emoji: '💜',
    bg: '#0B0910',
    card: '#15121F',
    headerBg: '#5B21B6',
    headerText: '#FFFFFF',
    subText: '#DDD6FE',
    scoreBg: 'rgba(91, 33, 182, 0.4)',
    scoreText: '#DDD6FE',
    menuBg: '#110E1A',
    tabInactive: '#9CA3AF',
    textMain: '#F3F4F6',
    badgeBg: '#241938',
    badgeText: '#C4B5FD',
    badgeBorder: 'rgba(91, 33, 182, 0.5)',
    btnBg: '#1D182B',
    btnBorder: '#31274A',
    btnText: '#F3F4F6',
    btnHoverBg: '#28203B',
    pillBg: '#322252',
    accent: '#8B5CF6',
    isDark: true
  },
  bebek: {
    id: 'bebek',
    name: 'Bebek Mavisi',
    emoji: '🍼',
    bg: '#F0F9FF',
    card: '#FFFFFF',
    headerBg: '#1E3A8A',
    headerText: '#FFFFFF',
    subText: '#BAE6FD',
    scoreBg: 'rgba(30, 58, 138, 0.15)',
    scoreText: '#1E3A8A',
    menuBg: '#F8FAFC',
    tabInactive: '#64748B',
    textMain: '#0F172A',
    badgeBg: '#E0F2FE',
    badgeText: '#0369A1',
    badgeBorder: '#BAE6FD',
    btnBg: '#F8FAFC',
    btnBorder: '#E2E8F0',
    btnText: '#0F172A',
    btnHoverBg: '#F0F9FF',
    pillBg: '#E0F2FE',
    accent: '#2563EB',
    isDark: false
  },
  papatya: {
    id: 'papatya',
    name: 'Papatya Krem',
    emoji: '🌼',
    bg: '#FFFBEB',
    card: '#FFFFFF',
    headerBg: '#78350F',
    headerText: '#FFFFFF',
    subText: '#FDE68A',
    scoreBg: 'rgba(120, 53, 15, 0.15)',
    scoreText: '#78350F',
    menuBg: '#FEF3C7',
    tabInactive: '#92400E',
    textMain: '#451A03',
    badgeBg: '#FEF3C7',
    badgeText: '#B45309',
    badgeBorder: '#FDE68A',
    btnBg: '#FFFDF5',
    btnBorder: '#FDE68A',
    btnText: '#451A03',
    btnHoverBg: '#FEF3C7',
    pillBg: '#FDE68A',
    accent: '#D97706',
    isDark: false
  },
  nane: {
    id: 'nane',
    name: 'Nane Yeşili',
    emoji: '🍃',
    bg: '#F0FDF4',
    card: '#FFFFFF',
    headerBg: '#047857',
    headerText: '#FFFFFF',
    subText: '#A7F3D0',
    scoreBg: 'rgba(4, 120, 87, 0.15)',
    scoreText: '#047857',
    menuBg: '#ECFDF5',
    tabInactive: '#065F46',
    textMain: '#064E3B',
    badgeBg: '#DCFCE7',
    badgeText: '#047857',
    badgeBorder: '#A7F3D0',
    btnBg: '#F0FDF4',
    btnBorder: '#A7F3D0',
    btnText: '#064E3B',
    btnHoverBg: '#DCFCE7',
    pillBg: '#DCFCE7',
    accent: '#059669',
    isDark: false
  }
};

let currentThemeKey = localStorage.getItem('gulsen_theme') || 'bordo';
let currentImgMode = localStorage.getItem('gulsen_img_mode') || 'original'; // 'original' | 'auto'

function getActiveTheme() {
  return THEMES[currentThemeKey] || THEMES.bordo;
}

function setTheme(themeKey) {
  if (!THEMES[themeKey]) return;
  currentThemeKey = themeKey;
  localStorage.setItem('gulsen_theme', themeKey);
  applyThemeStyles();
}

function getQuestionImgClass(base = "max-h-60 w-auto max-w-full object-contain rounded-xl transition cursor-zoom-in") {
  const t = getActiveTheme();
  if (currentImgMode === 'original') {
    return `${base} question-img-original`;
  }
  return `${base} ${t.isDark ? 'question-img-dark' : 'question-img-light'}`;
}

function applyQuestionImageStyle() {
  const imgEl = document.getElementById('questionImage');
  if (imgEl) {
    imgEl.className = getQuestionImgClass("max-h-60 w-auto max-w-full object-contain rounded-xl transition cursor-zoom-in");
  }
  document.querySelectorAll('.notebook-question-img').forEach(el => {
    el.className = getQuestionImgClass("notebook-question-img max-h-44 w-auto max-w-full object-contain rounded-lg transition cursor-zoom-in");
  });
  const modeBtn = document.getElementById('imgColorModeBtn');
  if (modeBtn) {
    const t = getActiveTheme();
    if (!t.isDark) {
      modeBtn.classList.add('hidden');
    } else {
      modeBtn.classList.remove('hidden');
      modeBtn.innerText = currentImgMode === 'original' ? '🌙 Gece Uyumlu' : '🌓 Orijinal Renk';
    }
  }
}

function applyThemeStyles() {
  const t = getActiveTheme();
  document.documentElement.style.setProperty('--primary', t.headerBg);
  document.documentElement.style.setProperty('--bg-main', t.bg);
  document.documentElement.style.setProperty('--card-bg', t.card);
  document.documentElement.style.setProperty('--text-main', t.textMain);
  document.documentElement.style.setProperty('--border-color', t.btnBorder);

  document.body.style.backgroundColor = t.bg;
  document.body.style.color = t.textMain;
  document.body.classList.toggle('theme-light', !t.isDark);
  document.body.classList.toggle('theme-dark', t.isDark);

  // Mobil tarayıcı durum çubuğu rengi
  const metaTheme = document.getElementById('themeColorMeta') || document.querySelector('meta[name="theme-color"]');
  if (metaTheme) metaTheme.setAttribute('content', t.headerBg);

  // Header Box
  const header = document.getElementById('headerBox');
  if (header) {
    header.style.backgroundColor = t.headerBg;
    header.style.color = t.headerText;
  }

  // Bottom Navigation (Açık ve koyu temalarda okunaklı)
  const nav = document.getElementById('bottomNav');
  if (nav) {
    nav.style.backgroundColor = t.isDark ? 'rgba(18, 18, 20, 0.88)' : 'rgba(255, 255, 255, 0.92)';
    nav.style.borderColor = t.btnBorder;
    nav.style.color = t.textMain;
  }

  // Cards
  document.querySelectorAll('.theme-card').forEach(el => {
    el.style.backgroundColor = t.card;
    el.style.borderColor = t.btnBorder;
    el.style.color = t.textMain;
  });

  // Buttons
  document.querySelectorAll('.theme-btn').forEach(el => {
    el.style.backgroundColor = t.btnBg;
    el.style.borderColor = t.btnBorder;
    el.style.color = t.btnText;
  });

  // Theme selector buttons active state
  document.querySelectorAll('.theme-selector-btn').forEach(btn => {
    const key = btn.dataset.theme;
    if (key === currentThemeKey) {
      btn.classList.add('ring-2', 'ring-white', 'scale-110');
    } else {
      btn.classList.remove('ring-2', 'ring-white', 'scale-110');
    }
  });

  // Update question image styles
  applyQuestionImageStyle();
}

// ---------------- SOUND SYNTHESIZER (No external MP3 required!) ----------------
class SoundFX {
  static init() {
    if (!this.ctx) {
      const AudioCtx = window.AudioContext || window.webkitAudioContext;
      if (AudioCtx) this.ctx = new AudioCtx();
    }
    // iOS Safari suspend fix
    if (this.ctx && this.ctx.state === 'suspended') {
      this.ctx.resume().catch(() => {});
    }
  }

  static playSuccess() {
    try {
      this.init();
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();

      osc.type = 'sine';
      osc.frequency.setValueAtTime(523.25, now); // C5
      osc.frequency.setValueAtTime(659.25, now + 0.1); // E5
      osc.frequency.setValueAtTime(783.99, now + 0.2); // G5
      osc.frequency.setValueAtTime(1046.50, now + 0.3); // C6

      gain.gain.setValueAtTime(0.2, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.6);

      osc.connect(gain);
      gain.connect(this.ctx.destination);
      osc.start(now);
      osc.stop(now + 0.6);
    } catch(e) {}
  }

  static playWrong() {
    try {
      this.init();
      if (!this.ctx) return;
      const now = this.ctx.currentTime;
      const osc = this.ctx.createOscillator();
      const gain = this.ctx.createGain();

      osc.type = 'triangle';
      osc.frequency.setValueAtTime(320, now);
      osc.frequency.linearRampToValueAtTime(220, now + 0.25);

      gain.gain.setValueAtTime(0.15, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.35);

      osc.connect(gain);
      gain.connect(this.ctx.destination);
      osc.start(now);
      osc.stop(now + 0.35);
    } catch(e) {}
  }
}

// ---------------- CONFETTI ANIMATION ----------------
function triggerConfetti() {
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const canvas = document.getElementById('confettiCanvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  canvas.width = window.innerWidth;
  canvas.height = window.innerHeight;

  const pieces = [];
  const colors = ['#f43f5e', '#ec4899', '#8b5cf6', '#10b981', '#f59e0b', '#3b82f6'];
  const count = window.innerWidth < 640 ? 40 : 70;

  for (let i = 0; i < count; i++) {
    pieces.push({
      x: canvas.width / 2,
      y: canvas.height * 0.4,
      vx: (Math.random() - 0.5) * 16,
      vy: Math.random() * -12 - 4,
      size: Math.random() * 8 + 5,
      color: colors[Math.floor(Math.random() * colors.length)],
      rotation: Math.random() * 360,
      rSpeed: (Math.random() - 0.5) * 10
    });
  }

  let frames = 0;
  function update() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    let alive = false;
    pieces.forEach(p => {
      p.x += p.vx;
      p.y += p.vy;
      p.vy += 0.4; // gravity
      p.rotation += p.rSpeed;
      if (p.y < canvas.height) alive = true;

      ctx.save();
      ctx.translate(p.x, p.y);
      ctx.rotate((p.rotation * Math.PI) / 180);
      ctx.fillStyle = p.color;
      ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size);
      ctx.restore();
    });

    frames++;
    if (alive && frames < 120) {
      requestAnimationFrame(update);
    } else {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
    }
  }
  requestAnimationFrame(update);
}
