(() => {
  'use strict';

  const STORAGE_KEY = 'roshi_live_chat_site_locale';
  const SUPPORTED = ['en', 'es', 'zh', 'hi', 'ar', 'pt', 'fr', 'ja', 'de', 'ko'];
  const LOCALE_LABELS = {
    en: 'English',
    es: 'Español',
    zh: '中文',
    hi: 'हिन्दी',
    ar: 'العربية',
    pt: 'Português',
    fr: 'Français',
    ja: '日本語',
    de: 'Deutsch',
    ko: '한국어',
  };

  const DICT = {
    en: {
      'skip': 'Skip to main content',
      'nav.aria': 'Primary navigation',
      'nav.brand': "Roshi's Live Chat MCP",
      'nav.menu': 'Menu',
      'nav.overview': 'Overview',
      'nav.modes': 'Room Modes & AEC',
      'nav.video': 'Video & Voice Brain',
      'nav.tools': 'Tools & CLI',
      'nav.setup': 'Install & Setup',
      'nav.github': 'GitHub ↗',
      'nav.lang_label': 'Language',
      'idx.h1': "Roshi's Live Chat MCP",
      'idx.install': 'Quick Install',
      'modes.h1': 'Controllable Room Modes & Hardware AEC',
      'video.h1': '3-Tier AI Talking-Head Video & Dual Voice Brain',
      'tools.h1': '20 MCP Tools & Standalone CLI',
      'setup.h1': 'Install & Setup',
      'footer.local': "Roshi's Live Chat MCP · MIT License · 100% Local-First",
      'status.switched': 'Language switched to English.',
    },
    es: {
      'skip': 'Saltar al contenido principal',
      'nav.aria': 'Navegación principal',
      'nav.brand': 'Chat en Vivo MCP de Roshi',
      'nav.menu': 'Menú',
      'nav.overview': 'Resumen',
      'nav.modes': 'Modos de sala y AEC',
      'nav.video': 'Video y Cerebro Vocal',
      'nav.tools': 'Herramientas y CLI',
      'nav.setup': 'Instalación y configuración',
      'nav.github': 'GitHub ↗',
      'nav.lang_label': 'Idioma',
      'idx.h1': 'Chat en Vivo MCP de Roshi',
      'idx.install': 'Instalación rápida',
      'modes.h1': 'Modos de sala controlables y AEC por hardware',
      'video.h1': 'Video parlante IA de 3 niveles y Cerebro Vocal dual',
      'tools.h1': '20 herramientas MCP y CLI independiente',
      'setup.h1': 'Instalación y configuración',
      'footer.local': 'Chat en Vivo MCP de Roshi · Licencia MIT · 100 % local',
      'status.switched': 'Idioma cambiado a Español.',
    },
    zh: {
      'skip': '跳到主要内容',
      'nav.aria': '主导航',
      'nav.brand': 'Roshi 实时对话 MCP',
      'nav.menu': '菜单',
      'nav.overview': '概览',
      'nav.modes': '房间模式与回声消除',
      'nav.video': '视频与语音大脑',
      'nav.tools': '工具与 CLI',
      'nav.setup': '安装与配置',
      'nav.github': 'GitHub ↗',
      'nav.lang_label': '语言',
      'idx.h1': 'Roshi 实时对话 MCP',
      'idx.install': '快速安装',
      'modes.h1': '可控房间模式与硬件 AEC 回声消除',
      'video.h1': '3 级 AI 口型视频与双语音大脑',
      'tools.h1': '20 个 MCP 工具与独立 CLI',
      'setup.h1': '安装与配置',
      'footer.local': 'Roshi 实时对话 MCP · MIT 许可证 · 100% 本地优先',
      'status.switched': '语言已切换为中文。',
    },
    hi: {
      'skip': 'मुख्य सामग्री पर जाएँ',
      'nav.aria': 'मुख्य नेविगेशन',
      'nav.brand': 'रोशी लाइव चैट MCP',
      'nav.menu': 'मेनू',
      'nav.overview': 'अवलोकन',
      'nav.modes': 'रूम मोड और AEC',
      'nav.video': 'वीडियो और वॉयस ब्रेन',
      'nav.tools': 'टूल और CLI',
      'nav.setup': 'इंस्टॉल और सेटअप',
      'nav.github': 'GitHub ↗',
      'nav.lang_label': 'भाषा',
      'idx.h1': 'रोशी लाइव चैट MCP',
      'idx.install': 'त्वरित इंस्टॉल',
      'modes.h1': 'नियंत्रणीय रूम मोड और हार्डवेयर AEC',
      'video.h1': '3-स्तरीय AI टॉकिंग-हेड वीडियो और ड्यूल वॉयस ब्रेन',
      'tools.h1': '20 MCP टूल और स्टैंडअलोन CLI',
      'setup.h1': 'इंस्टॉल और सेटअप',
      'footer.local': 'रोशी लाइव चैट MCP · MIT लाइसेंस · 100% स्थानीय',
      'status.switched': 'भाषा हिन्दी में बदल दी गई है।',
    },
    ar: {
      'skip': 'الانتقال إلى المحتوى الرئيسي',
      'nav.aria': 'التنقل الرئيسي',
      'nav.brand': 'دردشة روشي المباشرة MCP',
      'nav.menu': 'القائمة',
      'nav.overview': 'نظرة عامة',
      'nav.modes': 'أوضاع الغرف و AEC',
      'nav.video': 'الفيديو والعقل الصوتي',
      'nav.tools': 'الأدوات و CLI',
      'nav.setup': 'التثبيت والإعداد',
      'nav.github': 'GitHub ↗',
      'nav.lang_label': 'اللغة',
      'idx.h1': 'دردشة روشي المباشرة MCP',
      'idx.install': 'التثبيت السريع',
      'modes.h1': 'أوضاع الغرف القابلة للتحكم وعزل الصدى العتادي',
      'video.h1': 'فيديو الوجه الناطق من 3 مستويات والعقل الصوتي المزدوج',
      'tools.h1': '20 أداة MCP وواجهة سطر أوامر مستقلة',
      'setup.h1': 'التثبيت والإعداد',
      'footer.local': 'دردشة روشي المباشرة MCP · رخصة MIT · محلي 100%',
      'status.switched': 'تم تغيير اللغة إلى العربية.',
    },
    pt: {
      'skip': 'Pular para o conteúdo principal',
      'nav.aria': 'Navegação principal',
      'nav.brand': 'Live Chat MCP do Roshi',
      'nav.menu': 'Menu',
      'nav.overview': 'Visão geral',
      'nav.modes': 'Modos de sala e AEC',
      'nav.video': 'Vídeo e Cérebro Vocal',
      'nav.tools': 'Ferramentas e CLI',
      'nav.setup': 'Instalação e configuração',
      'nav.github': 'GitHub ↗',
      'nav.lang_label': 'Idioma',
      'idx.h1': 'Live Chat MCP do Roshi',
      'idx.install': 'Instalação rápida',
      'modes.h1': 'Modos de sala controláveis e AEC por hardware',
      'video.h1': 'Vídeo IA de 3 níveis e Cérebro Vocal duplo',
      'tools.h1': '20 ferramentas MCP e CLI independente',
      'setup.h1': 'Instalação e configuração',
      'footer.local': 'Live Chat MCP do Roshi · Licença MIT · 100% local',
      'status.switched': 'Idioma alterado para Português.',
    },
    fr: {
      'skip': 'Aller au contenu principal',
      'nav.aria': 'Navigation principale',
      'nav.brand': 'Live Chat MCP de Roshi',
      'nav.menu': 'Menu',
      'nav.overview': 'Aperçu',
      'nav.modes': 'Modes de salle & AEC',
      'nav.video': 'Vidéo & Cerveau Vocal',
      'nav.tools': 'Outils & CLI',
      'nav.setup': 'Installation & Configuration',
      'nav.github': 'GitHub ↗',
      'nav.lang_label': 'Langue',
      'idx.h1': 'Live Chat MCP de Roshi',
      'idx.install': 'Installation rapide',
      'modes.h1': 'Modes de salle contrôlables et AEC matériel',
      'video.h1': 'Vidéo parlante IA 3 niveaux et double Cerveau Vocal',
      'tools.h1': '20 outils MCP et CLI autonome',
      'setup.h1': 'Installation & Configuration',
      'footer.local': 'Live Chat MCP de Roshi · Licence MIT · 100 % local',
      'status.switched': 'Langue passée en Français.',
    },
    ja: {
      'skip': 'メインコンテンツへスキップ',
      'nav.aria': 'メインナビゲーション',
      'nav.brand': 'Roshi ライブチャット MCP',
      'nav.menu': 'メニュー',
      'nav.overview': '概要',
      'nav.modes': 'ルームモード & AEC',
      'nav.video': '映像 & 音声ブレイン',
      'nav.tools': 'ツール & CLI',
      'nav.setup': 'インストール & 設定',
      'nav.github': 'GitHub ↗',
      'nav.lang_label': '言語',
      'idx.h1': 'Roshi ライブチャット MCP',
      'idx.install': 'クイックインストール',
      'modes.h1': '制御可能なルームモード & ハードウェア AEC',
      'video.h1': '3層 AI リップシンク映像 & デュアル音声ブレイン',
      'tools.h1': '20 の MCP ツール & スタンドアロン CLI',
      'setup.h1': 'インストール & 設定',
      'footer.local': 'Roshi ライブチャット MCP · MIT ライセンス · 100% ローカル',
      'status.switched': '言語を日本語に切り替えました。',
    },
    de: {
      'skip': 'Zum Hauptinhalt springen',
      'nav.aria': 'Hauptnavigation',
      'nav.brand': 'Roshis Live Chat MCP',
      'nav.menu': 'Menü',
      'nav.overview': 'Überblick',
      'nav.modes': 'Raummodi & AEC',
      'nav.video': 'Video & Voice Brain',
      'nav.tools': 'Tools & CLI',
      'nav.setup': 'Installation & Setup',
      'nav.github': 'GitHub ↗',
      'nav.lang_label': 'Sprache',
      'idx.h1': 'Roshis Live Chat MCP',
      'idx.install': 'Schnellinstallation',
      'modes.h1': 'Steuerbare Raummodi & Hardware-AEC',
      'video.h1': '3-stufiges KI-Lip-Sync-Video & duales Voice Brain',
      'tools.h1': '20 MCP-Tools & eigenständige CLI',
      'setup.h1': 'Installation & Setup',
      'footer.local': 'Roshis Live Chat MCP · MIT-Lizenz · 100 % lokal',
      'status.switched': 'Sprache auf Deutsch umgestellt.',
    },
    ko: {
      'skip': '본문으로 건너뛰기',
      'nav.aria': '기본 탐색',
      'nav.brand': 'Roshi 라이브 챗 MCP',
      'nav.menu': '메뉴',
      'nav.overview': '개요',
      'nav.modes': '방 모드 및 AEC',
      'nav.video': '비디오 및 보이스 브레인',
      'nav.tools': '도구 및 CLI',
      'nav.setup': '설치 및 설정',
      'nav.github': 'GitHub ↗',
      'nav.lang_label': '언어',
      'idx.h1': 'Roshi 라이브 챗 MCP',
      'idx.install': '빠른 설치',
      'modes.h1': '제어 가능한 방 모드 및 하드웨어 AEC',
      'video.h1': '3단계 AI 립싱크 비디오 및 듀얼 보이스 브레인',
      'tools.h1': '20개 MCP 도구 및 독립 CLI',
      'setup.h1': '설치 및 설정',
      'footer.local': 'Roshi 라이브 챗 MCP · MIT 라이선스 · 100% 로컬',
      'status.switched': '언어가 한국어로 전환되었습니다.',
    },
  };

  function normalizeLocaleTag(tag) {
    if (!tag || typeof tag !== 'string') return '';
    const cleaned = tag.trim().replace(/_/g, '-');
    if (!cleaned) return '';
    try {
      if (typeof Intl !== 'undefined' && typeof Intl.Locale === 'function') {
        const loc = new Intl.Locale(cleaned);
        const maxLoc = typeof loc.maximize === 'function' ? loc.maximize() : loc;
        const base = (maxLoc.language || loc.language || '').toLowerCase();
        if (SUPPORTED.includes(base)) return base;
      }
    } catch (_) {}
    const prefix = cleaned.toLowerCase().split('-')[0];
    return SUPPORTED.includes(prefix) ? prefix : '';
  }

  function resolvePreferredLocale() {
    try {
      const qs = new URLSearchParams(window.location.search || '');
      const q = normalizeLocaleTag(qs.get('lang') || '');
      if (q) {
        try { window.localStorage.setItem(STORAGE_KEY, q); } catch (_) {}
        return q;
      }
    } catch (_) {}
    try {
      const saved = normalizeLocaleTag(window.localStorage.getItem(STORAGE_KEY) || '');
      if (saved) return saved;
    } catch (_) {}
    const list = [];
    if (Array.isArray(navigator.languages)) list.push(...navigator.languages);
    if (navigator.language) list.push(navigator.language);
    for (const c of list) {
      const m = normalizeLocaleTag(c);
      if (m) return m;
    }
    return 'en';
  }

  function applyLocale(locale, opts = {}) {
    const loc = SUPPORTED.includes(locale) ? locale : 'en';
    const messages = DICT[loc] || DICT.en;
    document.documentElement.lang = loc;
    document.documentElement.dir = loc === 'ar' ? 'rtl' : 'ltr';
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const key = el.getAttribute('data-i18n');
      if (key && messages[key]) el.textContent = messages[key];
    });
    document.querySelectorAll('[data-i18n-aria]').forEach((el) => {
      const key = el.getAttribute('data-i18n-aria');
      if (key && messages[key]) el.setAttribute('aria-label', messages[key]);
    });
    const sel = document.getElementById('siteLocaleSelect');
    if (sel && sel.value !== loc) sel.value = loc;
    if (opts.persist !== false) {
      try { window.localStorage.setItem(STORAGE_KEY, loc); } catch (_) {}
    }
    if (opts.announce) {
      const live = document.getElementById('siteLiveStatus');
      if (live) live.textContent = messages['status.switched'] || '';
    }
    return loc;
  }

  function markCurrentNav() {
    const page = (window.location.pathname.split('/').pop() || 'index.html').toLowerCase();
    document.querySelectorAll('#siteNavLinks a').forEach((link) => {
      const href = (link.getAttribute('href') || '').split('?')[0].split('#')[0].toLowerCase();
      if (href && href === page) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
  }

  function initNavToggle() {
    const btn = document.getElementById('navToggleBtn');
    const links = document.getElementById('siteNavLinks');
    if (!btn || !links) return;
    btn.addEventListener('click', () => {
      const next = btn.getAttribute('aria-expanded') !== 'true';
      btn.setAttribute('aria-expanded', next ? 'true' : 'false');
      links.classList.toggle('is-open', next);
    });
    document.addEventListener('keydown', (ev) => {
      if (ev.key === 'Escape' && links.classList.contains('is-open')) {
        btn.setAttribute('aria-expanded', 'false');
        links.classList.remove('is-open');
        btn.focus();
      }
    });
  }

  function initLocaleSelect() {
    const sel = document.getElementById('siteLocaleSelect');
    if (!sel) return;
    if (!sel.options.length) {
      for (const code of SUPPORTED) {
        const opt = document.createElement('option');
        opt.value = code;
        opt.textContent = LOCALE_LABELS[code] || code;
        sel.appendChild(opt);
      }
    }
    sel.addEventListener('change', (ev) => {
      applyLocale(ev.target.value, { persist: true, announce: true });
    });
  }

  window.__ROSHI_SITE_I18N__ = { SUPPORTED, DICT, normalizeLocaleTag, resolvePreferredLocale, applyLocale };

  function boot() {
    initLocaleSelect();
    initNavToggle();
    markCurrentNav();
    applyLocale(resolvePreferredLocale(), { persist: false, announce: false });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
