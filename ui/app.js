(() => {
  const dateLabel = document.getElementById('dateLabel');
  const updatedMeta = document.getElementById('updatedMeta');
  const refreshBtn = document.getElementById('refreshBtn');
  const loadingCard = document.getElementById('loadingCard');
  const aiBriefCard = document.getElementById('aiBriefCard');
  const aiBulletsList = document.getElementById('aiBulletsList');
  const heroSection = document.getElementById('heroSection');
  const heroBento = document.getElementById('heroBento');
  const storyCountPill = document.getElementById('storyCountPill');
  const feedSectionBar = document.getElementById('feedSectionBar');
  const feedSectionTitle = document.getElementById('feedSectionTitle');
  const savedCount = document.getElementById('savedCount');
  const storiesGrid = document.getElementById('storiesGrid');

  // Reader modal
  const readerBackdrop = document.getElementById('readerBackdrop');
  const closeReaderBtn = document.getElementById('closeReaderBtn');
  const readerBadges = document.getElementById('readerBadges');
  const readerImgWrap = document.getElementById('readerImgWrap');
  const readerImg = document.getElementById('readerImg');
  const readerTitle = document.getElementById('readerTitle');
  const readerMeta = document.getElementById('readerMeta');
  const readerBody = document.getElementById('readerBody');
  const readerRelated = document.getElementById('readerRelated');
  const readerRelatedLinks = document.getElementById('readerRelatedLinks');
  const readerSaveBtn = document.getElementById('readerSaveBtn');
  const readerOpenExternalBtn = document.getElementById('readerOpenExternalBtn');

  // Settings drawer
  const settingsToggleBtn = document.getElementById('settingsToggleBtn');
  const settingsDrawer = document.getElementById('settingsDrawer');
  const settingsBackdrop = document.getElementById('settingsBackdrop');
  const closeSettingsBtn = document.getElementById('closeSettingsBtn');
  const startupSwitch = document.getElementById('startupSwitch');
  const geminiKeyInput = document.getElementById('geminiKeyInput');
  const saveKeyBtn = document.getElementById('saveKeyBtn');
  const feedsList = document.getElementById('feedsList');
  const feedNameInput = document.getElementById('feedNameInput');
  const feedUrlInput = document.getElementById('feedUrlInput');
  const feedCatSelect = document.getElementById('feedCatSelect');
  const addFeedBtn = document.getElementById('addFeedBtn');
  const toastEl = document.getElementById('toast');

  const CAT_LABELS = {
    tech: 'Tech & AI',
    latvia: 'Latvia',
    world: 'World',
  };

  const state = {
    brief: null,
    savedArticles: [],
    activeCat: 'all',
    feeds: [],
    currentArticle: null,
    pollTimer: null,
    toastTimer: null,
  };

  function showToast(msg, ms = 2400) {
    toastEl.textContent = msg;
    toastEl.hidden = false;
    clearTimeout(state.toastTimer);
    state.toastTimer = setTimeout(() => { toastEl.hidden = true; }, ms);
  }

  function escapeHtml(s) {
    return (s || '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  async function api(url, opts = {}) {
    const res = await fetch(url, {
      headers: { 'Content-Type': 'application/json' },
      ...opts,
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Request failed');
    return data;
  }

  function openExternal(url) {
    api('/api/open-url', { method: 'POST', body: JSON.stringify({ url }) }).catch(() => {});
  }

  async function loadBrief() {
    try {
      const data = await api('/api/brief');
      savedCount.textContent = String(data.saved_count || 0);

      if (data.loading && !data.brief) {
        loadingCard.hidden = false;
        heroSection.hidden = true;
        schedulePoll();
        return;
      }

      loadingCard.hidden = !data.loading;
      refreshBtn.disabled = Boolean(data.loading);
      if (data.loading) schedulePoll();

      if (data.brief) {
        state.brief = data.brief;
        dateLabel.textContent = data.brief.date_label || 'Daily News Brief';
        updatedMeta.textContent = data.brief.updated_at ? `Updated ${data.brief.updated_at}` : '';
        renderAll();
      }
    } catch (err) {
      console.error(err);
    }
  }

  function schedulePoll() {
    clearTimeout(state.pollTimer);
    state.pollTimer = setTimeout(loadBrief, 1200);
  }

  async function loadSaved() {
    const res = await api('/api/saved');
    state.savedArticles = res.articles || [];
    savedCount.textContent = String(state.savedArticles.length);
  }

  function renderAll() {
    if (!state.brief) return;

    // Optional AI brief
    if (state.activeCat === 'all' && state.brief.ai_bullets && state.brief.ai_bullets.length > 0) {
      aiBriefCard.hidden = false;
      aiBulletsList.innerHTML = '';
      state.brief.ai_bullets.forEach((b) => {
        const li = document.createElement('li');
        li.textContent = b;
        aiBulletsList.appendChild(li);
      });
    } else {
      aiBriefCard.hidden = true;
    }

    // Show Hero Bento on "Top Stories" (all) tab
    const showHero = state.activeCat === 'all' && (state.brief.hero || []).length > 0;
    heroSection.hidden = !showHero;
    if (showHero) {
      storyCountPill.textContent = `${state.brief.total_stories || 0} stories`;
      renderHeroBento(state.brief.hero);
    }

    renderStoriesGrid();
  }

  function renderHeroBento(heroStories) {
    heroBento.innerHTML = '';
    const lead = heroStories[0];
    const side = heroStories.slice(1, 5);

    if (lead) {
      const leadEl = document.createElement('article');
      leadEl.className = 'hero-lead';
      const catLabel = CAT_LABELS[lead.category] || lead.category;
      const multi = lead.source_count > 1 ? `<span class="multi-tag">${lead.source_count} sources</span>` : '';
      const mediaHtml = lead.image
        ? `<div class="hero-lead-media"><img src="${escapeHtml(lead.image)}" alt="" onerror="this.parentElement.style.display='none'"/></div>`
        : `<div class="story-accent-bar ${escapeHtml(lead.category)}"></div>`;

      leadEl.innerHTML = `
        ${mediaHtml}
        <div class="hero-lead-body">
          <div class="meta-row">
            <div class="meta-left">
              <span class="cat-tag ${escapeHtml(lead.category)}">${escapeHtml(catLabel)}</span>
              ${multi}
              <span class="source-name">${escapeHtml(lead.source)}</span>
            </div>
            <span class="time-ago">${escapeHtml(lead.published || '')}</span>
          </div>
          <h3 class="hero-lead-title">${escapeHtml(lead.title)}</h3>
          ${lead.summary ? `<p class="hero-lead-summary">${escapeHtml(lead.summary)}</p>` : ''}
        </div>
      `;
      leadEl.addEventListener('click', () => openReader(lead));
      heroBento.appendChild(leadEl);
    }

    const stackEl = document.createElement('div');
    stackEl.className = 'hero-stack';
    side.forEach((story) => {
      const card = document.createElement('article');
      card.className = 'hero-side-card' + (story.image ? '' : ' no-thumb');
      const catLabel = CAT_LABELS[story.category] || story.category;
      const multi = story.source_count > 1 ? `<span class="multi-tag">${story.source_count} sources</span>` : '';
      const thumbHtml = story.image
        ? `<div class="hero-side-thumb"><img src="${escapeHtml(story.image)}" alt="" onerror="this.parentElement.style.display='none'"/></div>`
        : '';

      card.innerHTML = `
        <div>
          <div class="meta-left">
            <span class="cat-tag ${escapeHtml(story.category)}">${escapeHtml(catLabel)}</span>
            ${multi}
            <span class="source-name">${escapeHtml(story.source)}</span>
            <span class="time-ago">· ${escapeHtml(story.published || '')}</span>
          </div>
          <h3 class="hero-side-title">${escapeHtml(story.title)}</h3>
        </div>
        ${thumbHtml}
      `;
      card.addEventListener('click', () => openReader(story));
      stackEl.appendChild(card);
    });
    heroBento.appendChild(stackEl);
  }

  function renderStoriesGrid() {
    storiesGrid.innerHTML = '';
    feedSectionBar.hidden = false;

    let list = [];
    if (state.activeCat === 'saved') {
      feedSectionTitle.textContent = 'Saved Stories';
      list = state.savedArticles.map((a) => ({ ...a, saved: true, source_count: 1 }));
    } else if (state.brief) {
      const heroUrls = new Set(state.activeCat === 'all' ? (state.brief.hero || []).map((h) => h.url) : []);
      feedSectionTitle.textContent =
        state.activeCat === 'all' ? 'More Stories' : `${CAT_LABELS[state.activeCat] || state.activeCat} News`;
      list = (state.brief.stories || []).filter((s) => {
        if (state.activeCat === 'all') return !heroUrls.has(s.url);
        return s.category === state.activeCat;
      });
    }

    if (list.length === 0) {
      storiesGrid.innerHTML = `<div class="empty-state">${
        state.activeCat === 'saved'
          ? 'No saved stories yet. Click Save on any article to read it later.'
          : 'No stories loaded for this category yet.'
      }</div>`;
      return;
    }

    list.forEach((story) => {
      const card = document.createElement('article');
      card.className = 'story-card';
      const catLabel = CAT_LABELS[story.category] || story.category;
      const multi = story.source_count > 1 ? `<span class="multi-tag">${story.source_count} sources</span>` : '';

      const mediaHtml = story.image
        ? `<div class="story-media"><img src="${escapeHtml(story.image)}" alt="" loading="lazy" onerror="this.parentElement.style.display='none'"/></div>`
        : `<div class="story-accent-bar ${escapeHtml(story.category)}"></div>`;

      card.innerHTML = `
        ${mediaHtml}
        <div class="story-body">
          <div class="meta-row">
            <div class="meta-left">
              <span class="cat-tag ${escapeHtml(story.category)}">${escapeHtml(catLabel)}</span>
              ${multi}
              <span class="source-name">${escapeHtml(story.source)}</span>
            </div>
            <span class="time-ago">${escapeHtml(story.published || '')}</span>
          </div>
          <h3 class="story-title">${escapeHtml(story.title)}</h3>
          ${story.summary ? `<p class="story-summary">${escapeHtml(story.summary)}</p>` : ''}
          <div class="story-footer">
            <span class="read-hint">Read summary →</span>
            <button class="btn btn-dark btn-xs save-btn">${story.saved ? 'Saved' : 'Save'}</button>
          </div>
        </div>
      `;

      card.addEventListener('click', (e) => {
        if (e.target.closest('.save-btn')) return;
        openReader(story);
      });

      card.querySelector('.save-btn').addEventListener('click', async (e) => {
        e.stopPropagation();
        await toggleSaveArticle(story);
      });

      storiesGrid.appendChild(card);
    });
  }

  async function toggleSaveArticle(story) {
    if (story.saved) {
      await api('/api/unsave', { method: 'POST', body: JSON.stringify({ url: story.url }) });
      story.saved = false;
      showToast('Removed from Saved');
    } else {
      await api('/api/save', {
        method: 'POST',
        body: JSON.stringify({
          url: story.url,
          title: story.title,
          summary: story.summary || '',
          image: story.image || '',
          source: story.source || '',
          category: story.category || 'world',
          published: story.published || '',
        }),
      });
      story.saved = true;
      showToast('Saved for later');
    }
    await loadSaved();
    if (state.currentArticle && state.currentArticle.url === story.url) {
      readerSaveBtn.textContent = story.saved ? 'Saved' : 'Save';
    }
    renderStoriesGrid();
  }

  // In-App Article Reader Modal (fetches deeper paragraphs on click!)
  async function openReader(story) {
    state.currentArticle = story;
    const catLabel = CAT_LABELS[story.category] || story.category;
    const multi = story.source_count > 1 ? `<span class="multi-tag">${story.source_count} sources</span>` : '';

    readerBadges.innerHTML = `<span class="cat-tag ${escapeHtml(story.category)}">${escapeHtml(catLabel)}</span>${multi}`;
    readerTitle.textContent = story.title;
    readerMeta.textContent = `${story.source}${story.published ? ' · ' + story.published : ''}`;
    readerSaveBtn.textContent = story.saved ? 'Saved' : 'Save';
    readerOpenExternalBtn.textContent = `Read full article on ${story.source} →`;

    if (story.image) {
      readerImg.src = story.image;
      readerImgWrap.hidden = false;
    } else {
      readerImgWrap.hidden = true;
    }

    // Related sources if clustered
    if (story.related && story.related.length > 0) {
      readerRelatedLinks.innerHTML = '';
      story.related.forEach((rel) => {
        const b = document.createElement('button');
        b.className = 'related-link-btn';
        b.textContent = `${rel.source}: ${rel.title}`;
        b.addEventListener('click', () => openExternal(rel.url));
        readerRelatedLinks.appendChild(b);
      });
      readerRelated.hidden = false;
    } else {
      readerRelated.hidden = true;
    }

    // Show RSS summary immediately + loading indicator while fetching full paragraphs
    readerBody.innerHTML = `
      ${story.summary ? `<p>${escapeHtml(story.summary)}</p>` : ''}
      <div class="reader-loading"><div class="spinner"></div><span>Loading fuller article preview…</span></div>
    `;
    readerBackdrop.hidden = false;

    try {
      const preview = await api(`/api/article?url=${encodeURIComponent(story.url)}`);
      // Make sure user didn't close or switch articles
      if (!state.currentArticle || state.currentArticle.url !== story.url) return;

      if (!story.image && preview.image) {
        readerImg.src = preview.image;
        readerImgWrap.hidden = false;
      }

      if (preview.paragraphs && preview.paragraphs.length > 0) {
        readerBody.innerHTML = preview.paragraphs.map((p) => `<p>${escapeHtml(p)}</p>`).join('');
      } else {
        readerBody.innerHTML = story.summary
          ? `<p>${escapeHtml(story.summary)}</p>`
          : '<p>Full text preview is unavailable for this site — click below to open the original article.</p>';
      }
    } catch {
      if (!state.currentArticle || state.currentArticle.url !== story.url) return;
      readerBody.innerHTML = story.summary
        ? `<p>${escapeHtml(story.summary)}</p>`
        : '<p>Click below to open the full article in your browser.</p>';
    }
  }

  function closeReader() {
    readerBackdrop.hidden = true;
    state.currentArticle = null;
  }

  closeReaderBtn.addEventListener('click', closeReader);
  readerBackdrop.addEventListener('click', (e) => {
    if (e.target === readerBackdrop) closeReader();
  });
  readerSaveBtn.addEventListener('click', () => {
    if (state.currentArticle) toggleSaveArticle(state.currentArticle);
  });
  readerOpenExternalBtn.addEventListener('click', () => {
    if (state.currentArticle) openExternal(state.currentArticle.url);
  });

  // Settings
  async function loadSettings() {
    const data = await api('/api/settings');
    startupSwitch.checked = Boolean(data.startup_enabled);
    geminiKeyInput.placeholder = data.has_gemini_key ? '•••••••• (saved — paste new to replace)' : 'AIza…';
    state.feeds = data.feeds || [];
    renderFeedsDrawer();
  }

  function renderFeedsDrawer() {
    feedsList.innerHTML = '';
    state.feeds.forEach((f) => {
      const row = document.createElement('div');
      row.className = 'feed-row';

      const info = document.createElement('div');
      info.innerHTML = `<div class="feed-row-name">${escapeHtml(f.name)}</div><div class="feed-row-cat">${escapeHtml(CAT_LABELS[f.category] || f.category)}</div>`;

      const actions = document.createElement('div');
      actions.className = 'feed-row-actions';

      const swLabel = document.createElement('label');
      swLabel.className = 'switch';
      const sw = document.createElement('input');
      sw.type = 'checkbox';
      sw.checked = f.enabled !== false;
      sw.addEventListener('change', async () => {
        await api('/api/feeds/toggle', { method: 'POST', body: JSON.stringify({ id: f.id, enabled: sw.checked }) });
        showToast(`${f.name} ${sw.checked ? 'enabled' : 'disabled'}`);
      });
      const slider = document.createElement('span');
      slider.className = 'slider';
      swLabel.appendChild(sw);
      swLabel.appendChild(slider);

      const del = document.createElement('button');
      del.className = 'btn btn-dark btn-xs';
      del.textContent = '✕';
      del.addEventListener('click', async () => {
        await api(`/api/feeds/${f.id}`, { method: 'DELETE' });
        await loadSettings();
        showToast(`Removed ${f.name}`);
      });

      actions.appendChild(swLabel);
      actions.appendChild(del);
      row.appendChild(info);
      row.appendChild(actions);
      feedsList.appendChild(row);
    });
  }

  refreshBtn.addEventListener('click', async () => {
    loadingCard.hidden = false;
    refreshBtn.disabled = true;
    await api('/api/refresh', { method: 'POST' });
    schedulePoll();
  });

  document.querySelectorAll('.tab-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      state.activeCat = btn.dataset.cat;
      document.querySelectorAll('.tab-btn').forEach((b) => b.classList.toggle('active', b === btn));
      if (state.activeCat === 'saved') await loadSaved();
      renderAll();
    });
  });

  function setSettingsOpen(open) {
    settingsDrawer.hidden = !open;
    settingsBackdrop.hidden = !open;
    settingsToggleBtn.classList.toggle('active', open);
    if (open) loadSettings();
  }
  settingsToggleBtn.addEventListener('click', () => setSettingsOpen(settingsDrawer.hidden));
  closeSettingsBtn.addEventListener('click', () => setSettingsOpen(false));
  settingsBackdrop.addEventListener('click', () => setSettingsOpen(false));

  startupSwitch.addEventListener('change', async () => {
    const res = await api('/api/startup', { method: 'POST', body: JSON.stringify({ enabled: startupSwitch.checked }) });
    startupSwitch.checked = Boolean(res.startup_enabled);
    showToast(res.startup_enabled ? 'Will open automatically when PC starts' : 'Removed from Windows Startup');
  });

  saveKeyBtn.addEventListener('click', async () => {
    await api('/api/gemini-key', { method: 'POST', body: JSON.stringify({ api_key: geminiKeyInput.value }) });
    geminiKeyInput.value = '';
    await loadSettings();
    showToast('AI key updated — click Refresh');
  });

  addFeedBtn.addEventListener('click', async () => {
    try {
      await api('/api/feeds/add', {
        method: 'POST',
        body: JSON.stringify({
          name: feedNameInput.value,
          url: feedUrlInput.value,
          category: feedCatSelect.value,
        }),
      });
      feedNameInput.value = '';
      feedUrlInput.value = '';
      await loadSettings();
      showToast('Feed added — click Refresh');
    } catch (e) {
      showToast(e.message);
    }
  });

  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (!readerBackdrop.hidden) closeReader();
      else if (!settingsDrawer.hidden) setSettingsOpen(false);
    }
  });

  loadBrief();
  loadSaved();
})();
