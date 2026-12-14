/* ACH3H ARCADE · data-driven game portal.
 * All game data lives in ../games.json — add a game by appending an entry + its images. */
(() => {
  'use strict';
  const $ = (s, el = document) => el.querySelector(s);
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  // ---------- hosting / entry resolution ----------
  const HOST = location.hostname;
  const IS_PAGES = /(^|\.)github\.io$/i.test(HOST);           // GitHub Pages: games are separate repos
  const IS_FILE = location.protocol === 'file:';
  const SECURE = window.isSecureContext === true;
  const HOST_MODE = IS_PAGES ? 'pages' : IS_FILE ? 'file' : 'self';
  let SITE_URL = 'https://achlab.top';

  const siteEntry = (g) => `${SITE_URL}${g.path}`;

  /** Decide where "立即试玩" goes for a game on the current host. */
  function resolveEntry(g) {
    if (HOST_MODE !== 'self') {
      // no GitHub Pages build for this game (fallback: null) → main site achlab.top is the entry
      return { href: g.fallback || siteEntry(g), external: true, insecure: false, mode: g.fallback ? 'pages' : 'site', site: siteEntry(g) };
    }
    if (g.requiresSecureContext && !SECURE) {
      // Godot 4 over plain HTTP: prefer official HTTPS (achlab.top), keep GitHub Pages as backup.
      return { href: siteEntry(g), external: true, insecure: true, alt: g.path, pages: g.fallback, mode: 'https-fallback' };
    }
    return { href: g.path, external: false, insecure: false, mode: 'same-origin' };
  }

  // absolute URL so a url() inside a custom property can't be resolved against css/ instead of the page
  const cssUrl = (src) => `url("${new URL(src, location.href).href}")`;
  const linkAttrs = (e) => (e.external ? ' target="_blank" rel="noopener"' : '');

  function secureWarnHTML(g, e) {
    if (!e.insecure) return '';
    return `<div class="secure-warn" role="note" data-secure-warn="${esc(g.id)}">
      <span class="ico" aria-hidden="true">⚠️</span>
      <div><strong>需要 HTTPS：</strong>${esc(g.secureNote || '该游戏需要 HTTPS 安全上下文。')}
        请改用 <a href="${esc(SITE_URL)}/" target="_blank" rel="noopener">https://achlab.top/</a> 访问，已自动切换到 HTTPS 入口。
        <div class="links">
          <a href="${esc(e.href)}" target="_blank" rel="noopener" data-role="https-fallback">🔒 HTTPS 入口直达 ↗</a>
          ${g.fallback ? `<a href="${esc(g.fallback)}" target="_blank" rel="noopener" data-role="pages-fallback">GitHub Pages 备用 ↗</a>` : ''}
          <a href="${esc(e.alt)}" data-role="same-origin">仍然打开 ${esc(e.alt)}</a>
        </div>
      </div>
    </div>`;
  }

  // ---------- state ----------
  let GAMES = [];
  let lb = { list: [], i: 0, opener: null };
  let detailOpener = null;

  // ---------- render grid ----------
  const isPortrait = (g) => g.orientation === 'portrait';
  // portrait game whose cover is a landscape key-art / logo (e.g. 圈速狂飙 Logo A 16:9) — screenshots stay portrait
  const hasLandscapeCover = (g) => isPortrait(g) && g.coverOrientation === 'landscape';
  // a tentative (placeholder) English name is never shown in the UI
  const enName = (g) => (g.titleEnTentative ? '' : g.titleEn || '');

  /** Cover art: landscape = one cropped image; portrait = blurred backdrop + a row of uncropped phone screens. */
  function coverHTML(g) {
    if (!isPortrait(g)) {
      return `<img src="${esc(g.cover)}" alt="《${esc(g.title)}》实机画面" width="640" height="360" decoding="async">`;
    }
    if (hasLandscapeCover(g)) {
      // blurred copy fills any spare area when the cover box isn't exactly 16:9 (full-row card); art itself is never cropped
      return `<img class="cover-blur" src="${esc(g.coverThumb || g.cover)}" alt="" aria-hidden="true" decoding="async">
        <img class="cover-art" src="${esc(g.cover)}" alt="《${esc(g.title)}》封面" width="1280" height="720" decoding="async">`;
    }
    // cover screenshot first, then the rest; thumbs (390×844) are plenty for card-sized phones
    const ci = Math.max(0, g.screenshots.findIndex((s) => s.src === g.cover));
    const phones = [g.screenshots[ci], ...g.screenshots.filter((_, k) => k !== ci)].slice(0, 4).map((s) => s.thumb || s.src);
    return `<img class="cover-blur" src="${esc(g.screenshots[0].thumb || g.cover)}" alt="" aria-hidden="true" decoding="async">
        <span class="phones">${phones.map((src, i) =>
          `<img class="phone" src="${esc(src)}" alt="《${esc(g.title)}》竖屏实机画面 ${i + 1}" width="390" height="844" decoding="async">`).join('')}</span>`;
  }

  function cardHTML(g, i, all) {
    const e = resolveEntry(g);
    // odd number of games → the last card spans the full row on 2-column layouts (no lonely half-empty row)
    const span = all.length % 2 === 1 && i === all.length - 1;
    const cls = ['card', isPortrait(g) ? 'card--portrait' : '', hasLandscapeCover(g) ? 'cover--landscape' : '', span ? 'card--span' : ''].filter(Boolean).join(' ');
    const thumbs = g.screenshots.map((s, i) =>
      `<button type="button" data-lightbox="${esc(g.id)}" data-index="${i}" aria-label="放大查看：${esc(s.caption)}">
        <img src="${esc(s.thumb || s.src)}" alt="${esc(s.caption)}" loading="lazy" decoding="async" width="160" height="100"></button>`).join('');
    // optional secondary colour (e.g. Sky Dash: red jet + sky blue) for the cover badge / logo glow
    const accents = `--accent:${esc(g.accent)}${g.accent2 ? `;--accent2:${esc(g.accent2)}` : ''}`;
    return `<article class="${cls}" style="${accents}" data-game="${esc(g.id)}">
      <button type="button" class="card-cover" data-detail="${esc(g.id)}" aria-label="查看《${esc(g.title)}》详情">
        ${coverHTML(g)}
        <span class="shots-count">📷 ${g.screenshots.length}</span>
        <span class="cover-badges">${g.logoText ? `<span class="logo-text">${esc(g.logoText)}</span>` : '<span></span>'}<span class="ver">${esc(g.version)}</span></span>
      </button>
      <div class="card-body">
        <h3 class="card-title">${esc(g.title)}<small>${[enName(g), g.engine].filter(Boolean).map(esc).join(' · ')}</small></h3>
        <p class="card-summary">${esc(g.summary)}</p>
        <ul class="tags">${g.tags.slice(0, 5).map((t) => `<li>${esc(t)}</li>`).join('')}</ul>
        <div class="thumbs">${thumbs}</div>
        ${secureWarnHTML(g, e)}
        <div class="card-actions">
          <a class="btn btn-play" style="--accent:${esc(g.accent)}" href="${esc(e.href)}"${linkAttrs(e)} data-play="${esc(g.id)}" data-mode="${e.mode}">
            ▶ 立即试玩${e.insecure ? ' · HTTPS' : ''}</a>
          <button type="button" class="btn" data-detail="${esc(g.id)}">详情</button>
        </div>
      </div>
    </article>`;
  }

  function renderGrid() {
    $('#gameGrid').innerHTML = GAMES.map((g, i, all) => cardHTML(g, i, all)).join('');
    $('#gameCount').textContent = `· ${GAMES.length}`;
  }

  function renderMeta(portal) {
    if (portal?.title) { $('#portalTitle').textContent = portal.title; }
    if (portal?.subtitle) { $('#portalSubtitle').textContent = portal.subtitle; }
    const shots = GAMES.reduce((n, g) => n + g.screenshots.length, 0);
    $('#heroMeta').innerHTML = [
      `<span class="pill">🎮 <b>${GAMES.length}</b> 款可玩</span>`,
      `<span class="pill">📷 <b>${shots}</b> 张实机截图</span>`,
      `<span class="pill">🖥️ 桌面 · 📱 手机</span>`,
    ].join('');
    const label = HOST_MODE === 'pages' ? 'GitHub Pages 镜像 · 主站 achlab.top'
      : HOST_MODE === 'file' ? '本地文件 · 游戏走 GitHub Pages'
      : `${SECURE ? 'HTTPS' : 'HTTP'} · ${HOST} · 同域入口`;
    $('#hostChip').textContent = label;
  }

  // ---------- detail ----------
  function controlsTable(rows) {
    return `<table class="ctl-table"><tbody>${rows.map(([k, v]) =>
      `<tr><td>${k.split(' / ').map((x) => `<kbd>${esc(x)}</kbd>`).join(' / ')}</td><td>${esc(v)}</td></tr>`).join('')}</tbody></table>`;
  }

  function openDetail(id, opener) {
    const g = GAMES.find((x) => x.id === id);
    if (!g) return;
    const e = resolveEntry(g);
    detailOpener = opener || document.activeElement;
    const strip = g.screenshots.map((s, i) =>
      `<button type="button" data-select="${i}" aria-label="${esc(s.caption)}" aria-current="${i === 0}">
        <img src="${esc(s.thumb || s.src)}" alt="${esc(s.caption)}" decoding="async"></button>`).join('');
    $('#detailBody').innerHTML = `
      <div class="detail-hero">
        <button type="button" class="detail-main" data-lightbox="${esc(g.id)}" data-index="0" aria-label="放大查看">
          <img id="detailMainImg" src="${esc(g.screenshots[0].src)}" alt="${esc(g.screenshots[0].caption)}" decoding="async">
        </button>
      </div>
      <div class="detail-strip">${strip}</div>
      <div class="detail-content">
        <div>
          ${hasLandscapeCover(g) ? `<img class="detail-cover" src="${esc(g.coverThumb || g.cover)}" alt="《${esc(g.title)}》封面" width="640" height="360" decoding="async">` : ''}
          <h2 id="detailTitle">${esc(g.title)}${enName(g) ? `<small>${esc(enName(g))}</small>` : ''}</h2>
          <div class="meta-row">
            <span class="pill">版本 <b>${esc(g.version)}</b></span>
            <span class="pill">${esc(g.engine)}</span>
            <span class="pill">${g.platforms.map(esc).join(' · ')}</span>
          </div>
          <p>${esc(g.summary)}</p>
          <ul class="highlights">${g.highlights.map((h) => `<li>${esc(h)}</li>`).join('')}</ul>
          <ul class="tags">${g.tags.map((t) => `<li>${esc(t)}</li>`).join('')}</ul>
        </div>
        <div>
          <div class="controls">
            <div><h4 class="h3">⌨️ 键鼠操作</h4>${controlsTable(g.controls.desktop)}</div>
            <div><h4 class="h3">📱 触屏操作</h4>${controlsTable(g.controls.touch)}</div>
          </div>
          <div class="detail-actions" style="margin-top:18px">
            ${secureWarnHTML(g, e)}
            <a class="btn btn-play" style="--accent:${esc(g.accent)}" href="${esc(e.href)}"${linkAttrs(e)} data-play="${esc(g.id)}" data-mode="${e.mode}">▶ 立即试玩${e.insecure ? ' · HTTPS' : ''}</a>
            <div class="row">
              ${HOST_MODE !== 'self' && e.href !== siteEntry(g) ? `<a class="btn btn-sm" href="${esc(siteEntry(g))}" target="_blank" rel="noopener">主站试玩 ↗</a>` : ''}
              ${g.fallback && e.href !== g.fallback ? `<a class="btn btn-sm" href="${esc(g.fallback)}" target="_blank" rel="noopener">备用入口 ↗</a>` : ''}
              ${HOST_MODE === 'self' && e.href !== g.path ? `<a class="btn btn-sm" href="${esc(g.path)}">同域入口 ${esc(g.path)}</a>` : ''}
              <a class="btn btn-sm" href="${esc(g.repo)}" target="_blank" rel="noopener">GitHub 源码 ↗</a>
            </div>
          </div>
        </div>
      </div>`;
    const m = $('#detail');
    const panel = $('.modal-panel', m);
    panel.style.setProperty('--accent', g.accent);
    panel.classList.toggle('is-portrait', isPortrait(g));
    $('.detail-hero', panel).style.setProperty('--hero-bg', cssUrl(g.screenshots[0].thumb || g.screenshots[0].src));
    m.hidden = false;
    document.body.classList.add('no-scroll');
    panel.scrollTop = 0;
    panel.focus({ preventScroll: true });
    if (location.hash !== `#${g.id}`) history.replaceState(null, '', `#${g.id}`);
  }

  function selectShot(i) {
    const id = $('#detailBody [data-lightbox]')?.dataset.lightbox;
    const g = GAMES.find((x) => x.id === id);
    if (!g) return;
    const s = g.screenshots[i];
    const img = $('#detailMainImg');
    img.src = s.src; img.alt = s.caption;
    $('.detail-main').dataset.index = i;
    $('.detail-hero').style.setProperty('--hero-bg', cssUrl(s.thumb || s.src));
    document.querySelectorAll('.detail-strip button').forEach((b, k) => b.setAttribute('aria-current', String(k === i)));
  }

  function closeDetail() {
    const m = $('#detail');
    if (m.hidden) return;
    m.hidden = true;
    document.body.classList.remove('no-scroll');
    if (location.hash) history.replaceState(null, '', location.pathname + location.search);
    detailOpener?.focus?.({ preventScroll: true });
  }

  // ---------- lightbox ----------
  function openLightbox(id, i, opener) {
    const g = GAMES.find((x) => x.id === id);
    if (!g) return;
    lb = { list: g.screenshots, i: +i || 0, opener: opener || document.activeElement, title: g.title };
    $('#lightbox').hidden = false;
    document.body.classList.add('no-scroll');
    showLb();
    $('[data-lb-close]').focus({ preventScroll: true });
  }
  function showLb() {
    const s = lb.list[lb.i];
    let img = $('#lbImg');
    if (!img) { img = document.createElement('img'); img.id = 'lbImg'; img.decoding = 'async'; $('#lbSlot').replaceWith(img); }
    img.src = s.src; img.alt = `${lb.title}：${s.caption}`;
    $('#lbCaption').textContent = `${lb.title} · ${s.caption}`;
    $('#lbIndex').textContent = `${lb.i + 1} / ${lb.list.length}`;
    // preload neighbours
    [1, -1].forEach((d) => { const n = lb.list[(lb.i + d + lb.list.length) % lb.list.length]; if (n) new Image().src = n.src; });
  }
  const stepLb = (d) => { lb.i = (lb.i + d + lb.list.length) % lb.list.length; showLb(); };
  function closeLightbox() {
    const el = $('#lightbox');
    if (el.hidden) return;
    el.hidden = true;
    if ($('#detail').hidden) document.body.classList.remove('no-scroll');
    lb.opener?.focus?.({ preventScroll: true });
  }

  // ---------- events ----------
  document.addEventListener('click', (ev) => {
    const t = ev.target.closest('[data-lightbox],[data-detail],[data-select],[data-close],[data-lb-close],[data-lb-prev],[data-lb-next]');
    if (!t) { if (ev.target.id === 'lightbox') closeLightbox(); return; }
    if (t.dataset.lightbox) openLightbox(t.dataset.lightbox, t.dataset.index, t);
    else if (t.dataset.detail) openDetail(t.dataset.detail, t);
    else if (t.dataset.select !== undefined) selectShot(+t.dataset.select);
    else if (t.hasAttribute('data-close')) closeDetail();
    else if (t.hasAttribute('data-lb-close')) closeLightbox();
    else if (t.hasAttribute('data-lb-prev')) stepLb(-1);
    else if (t.hasAttribute('data-lb-next')) stepLb(1);
  });
  document.addEventListener('keydown', (ev) => {
    if (!$('#lightbox').hidden) {
      if (ev.key === 'Escape') closeLightbox();
      else if (ev.key === 'ArrowLeft') stepLb(-1);
      else if (ev.key === 'ArrowRight') stepLb(1);
      return;
    }
    if (!$('#detail').hidden && ev.key === 'Escape') closeDetail();
  });
  // swipe in lightbox
  let sx = null, sy = null;
  const lbEl = $('#lightbox');
  lbEl.addEventListener('touchstart', (e) => { sx = e.touches[0].clientX; sy = e.touches[0].clientY; }, { passive: true });
  lbEl.addEventListener('touchend', (e) => {
    if (sx === null) return;
    const dx = e.changedTouches[0].clientX - sx, dy = e.changedTouches[0].clientY - sy;
    if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy)) stepLb(dx < 0 ? 1 : -1);
    sx = sy = null;
  });
  window.addEventListener('hashchange', () => {
    const id = location.hash.slice(1);
    if (GAMES.some((g) => g.id === id)) openDetail(id); else closeDetail();
  });

  // ---------- boot ----------
  fetch('games.json', { cache: 'no-cache' })
    .then((r) => { if (!r.ok) throw new Error(`games.json HTTP ${r.status}`); return r.json(); })
    .then((data) => {
      GAMES = data.games || [];
      if (data.portal?.siteUrl) SITE_URL = String(data.portal.siteUrl).replace(/\/$/, '');
      renderGrid();
      renderMeta(data.portal);
      const id = location.hash.slice(1);
      if (GAMES.some((g) => g.id === id)) openDetail(id);
      window.PORTAL = { games: GAMES, resolveEntry, hostMode: HOST_MODE, secure: SECURE, siteUrl: SITE_URL, openDetail, openLightbox };
    })
    .catch((err) => {
      $('#gameGrid').innerHTML = `<div class="error-box">游戏列表加载失败：${esc(err.message)}<br><a href="">刷新重试</a></div>`;
      console.warn(err);
    });
})();
