(() => {
  'use strict';

  const root = document.documentElement;
  const $ = (selector, scope = document) => scope.querySelector(selector);
  const all = selector => [...document.querySelectorAll(selector)];
  const zh = () => root.lang === 'zh-CN';
  const text = (en, cn) => zh() ? cn : en;
  const papers = all('.paper');
  const filters = all('[data-filter]');
  const select = $('#topic');
  const nav = $('#navigation');
  const navLinks = all('#navigation a');
  const menu = $('.menu');
  const mobile = matchMedia('(max-width: 720px)');
  const shortMotion = matchMedia('(prefers-reduced-motion: reduce)');
  const preview = $('#preview');
  const previewBody = $('#preview-body');
  const zoom = $('.zoom', preview);
  const description = $('meta[name="description"]');
  const englishDescription = description.content;
  const params = () => new URLSearchParams(location.search);
  let currentTopic = params().get('filter');

  function save(key, value) {
    try { localStorage.setItem(key, value); } catch { /* Private browsing. */ }
  }

  function editURL(key, value, hash = location.hash) {
    // File previews cannot change their query string in some browsers.
    if (location.protocol === 'file:') return;
    const url = new URL(location.href);
    if (value) url.searchParams.set(key, value);
    else url.searchParams.delete(key);
    url.hash = hash;
    history.replaceState(null, '', url);
  }

  function setTheme() {
    const dark = root.dataset.theme === 'dark';
    $('.theme').setAttribute('aria-pressed', dark);
    $('meta[name="theme-color"]').content = dark ? '#141820' : '#ffffff';
  }

  $('.theme').addEventListener('click', () => {
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    save('theme', root.dataset.theme);
    setTheme();
  });

  function showPapers(value, announce = false) {
    const topic = filters.some(b => b.dataset.filter === value) ? value : 'all';
    currentTopic = topic;
    let count = 0;
    let hasEqual = false;
    for (const paper of papers) {
      paper.hidden = topic !== 'all' && topic !== paper.dataset.topic;
      if (!paper.hidden) {
        count++;
        if ($('sup', paper)) hasEqual = true;
      }
    }
    $('.equal-note').hidden = !hasEqual;
    for (const button of filters) button.setAttribute('aria-pressed', button.dataset.filter === topic);
    select.value = topic;
    if (announce) {
      $('#filter-status').textContent = text(count + (count === 1 ? ' paper' : ' papers'), '共 ' + count + ' 篇论文');
    }
  }

  function chooseTopic(value) {
    showPapers(value, true);
    editURL('filter', value === 'all' ? null : value, '#publications');
    highlightSection();
  }
  filters.forEach(button => button.addEventListener('click', () => chooseTopic(button.dataset.filter)));
  select.addEventListener('change', () => chooseTopic(select.value));

  function setLanguage() {
    document.title = text('Zeyang Bai', '白泽阳');
    description.content = text(englishDescription, '白泽阳，中国科学院大学人工智能学院硕士生，研究三维重建、序列式三维生成与机器人操作中的世界模型。');
    for (const el of all('[data-label-zh]')) {
      el.dataset.labelEn ??= el.getAttribute('aria-label');
      el.setAttribute('aria-label', text(el.dataset.labelEn, el.dataset.labelZh));
    }
    for (const img of all('[data-alt-zh]')) {
      img.dataset.altEn ??= img.alt;
      img.alt = text(img.dataset.altEn, img.dataset.altZh);
    }
    select.replaceChildren(...filters.map(button =>
      new Option($(text('.en', '.zh'), button).textContent, button.dataset.filter)
    ));
    showPapers(currentTopic);
  }

  $('[data-language-switch]').addEventListener('click', () => {
    // Keep the reader at the same paper if the text reflows.
    const anchor = [$('#publications'), ...papers, $('#experience'), $('#service')].filter(el =>
      !el.hidden && el.getBoundingClientRect().top <= 125
    ).at(-1);
    const top = anchor?.getBoundingClientRect().top;
    root.lang = zh() ? 'en' : 'zh-CN';
    const language = text('en', 'zh');
    save('orbit-language', language);
    editURL('lang', language);
    setLanguage();
    if (anchor) scrollBy({ top: anchor.getBoundingClientRect().top - top, behavior: 'instant' });
    highlightSection();
  });

  function closeMenu() {
    menu.setAttribute('aria-expanded', 'false');
    nav.classList.remove('open');
  }

  menu.addEventListener('click', () => {
    if (nav.classList.contains('open')) return closeMenu();
    menu.setAttribute('aria-expanded', 'true');
    nav.classList.add('open');
    navLinks[0].focus();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && nav.classList.contains('open')) {
      closeMenu();
      menu.focus();
    }
  });
  document.addEventListener('click', event => {
    if (!menu.contains(event.target)) closeMenu();
  });
  document.addEventListener('focusin', event => {
    if (!nav.contains(event.target) && !menu.contains(event.target)) closeMenu();
  });
  mobile.addEventListener('change', closeMenu);

  const sections = navLinks.map(link => $(link.hash));
  function highlightSection() {
    const line = Math.min(180, innerHeight * 0.3);
    let active = sections.findLastIndex(section => section.getBoundingClientRect().top <= line);
    if (scrollY + innerHeight >= root.scrollHeight - 3) {
      active = location.hash === '#experience' && !mobile.matches ? 2 : 3;
    }
    navLinks.forEach((link, index) => {
      if (index === Math.max(active, 0)) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  }
  let scheduled = false;
  function scheduleHighlight() {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => {
      highlightSection();
      scheduled = false;
    });
  }
  addEventListener('scroll', scheduleHighlight, { passive: true });
  addEventListener('resize', scheduleHighlight);

  function restoreLink() {
    const aliases = { arrival: 'about', signal: 'about', trajectory: 'experience',
      'selected-research': 'publications', research: 'publications', 'archive-title': 'publications' };
    const id = location.hash.slice(1);
    if (Object.hasOwn(aliases, id)) {
      const url = new URL(location.href);
      url.hash = aliases[id];
      history.replaceState(null, '', url);
      $(url.hash).scrollIntoView({ behavior: 'instant' });
    }
    // A link to an individual publication wins over an incompatible saved filter.
    const target = id ? document.getElementById(id) : null;
    if (target?.matches('.paper[hidden]')) {
      editURL('filter', null);
      showPapers('all');
      target.scrollIntoView({ behavior: 'instant' });
    }
    highlightSection();
  }
  addEventListener('hashchange', restoreLink);
  addEventListener('popstate', () => {
    const lang = params().get('lang');
    if (location.protocol !== 'file:') currentTopic = params().get('filter');
    if (['en', 'zh'].includes(lang) && lang !== text('en', 'zh')) {
      root.lang = lang === 'zh' ? 'zh-CN' : 'en';
      setLanguage();
    } else showPapers(currentTopic);
    restoreLink();
  });

  function openPreview(title, ...children) {
    $('#preview-heading').textContent = title;
    previewBody.replaceChildren(...children);
    zoom.hidden = !$('.figure-view', previewBody);
    zoom.setAttribute('aria-pressed', 'false');
    preview.showModal();
    preview.scrollTop = 0;
  }

  // Recenter the enlarged figure at the spot the reader tapped. Keyboard
  // users can move from the zoom button to the scrollable area with Tab.
  function toggleZoom(event) {
    const view = $('.figure-view', previewBody);
    const img = $('img', view);
    const tapped = event.target === img;
    const x = tapped ? event.offsetX / img.width : .5;
    const y = tapped ? event.offsetY / img.height : .5;
    const zoomed = view.classList.toggle('zoomed');
    zoom.setAttribute('aria-pressed', zoomed);
    view.tabIndex = zoomed ? 0 : -1;
    if (zoomed) {
      view.scrollLeft = x * img.width - view.clientWidth / 2;
      view.scrollTop = y * img.height - view.clientHeight / 2;
    }
  }
  zoom.addEventListener('click', toggleZoom);

  function enableFigureControls(view, img) {
    // Keep native scrolling and pinch gestures on touchscreens.
    let drag, moved;
    img.draggable = false;
    img.addEventListener('pointerdown', event => {
      moved = false;
      if (event.pointerType !== 'mouse' || event.button !== 0 || !view.classList.contains('zoomed')) return;
      drag = { x: event.clientX, y: event.clientY, left: view.scrollLeft, top: view.scrollTop };
      img.setPointerCapture(event.pointerId);
    });
    img.addEventListener('pointermove', event => {
      if (!drag) return;
      const dx = event.clientX - drag.x;
      const dy = event.clientY - drag.y;
      if (!moved && Math.hypot(dx, dy) < 4) return;
      moved = true;
      view.scrollLeft = drag.left - dx;
      view.scrollTop = drag.top - dy;
    });
    img.addEventListener('lostpointercapture', () => { drag = null; });
    img.addEventListener('click', event => {
      if (!moved) toggleZoom(event);
    });
  }

  $('.close', preview).addEventListener('click', () => preview.close());
  preview.addEventListener('click', event => {
    if (event.target !== preview) return;
    const box = preview.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right ||
        event.clientY < box.top || event.clientY > box.bottom) preview.close();
  });
  preview.addEventListener('close', () => {
    if (!preview.open) previewBody.replaceChildren();
  });

  for (const link of all('.teaser')) {
    link.addEventListener('click', event => {
      if (!preview.showModal || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      const title = link.closest('.paper').dataset.name;
      const thumbnail = $('img', link);
      const alt = thumbnail.alt;
      if (link.classList.contains('video')) {
        const video = document.createElement('video');
        video.muted = video.controls = video.playsInline = true;
        video.loop = !shortMotion.matches;
        video.setAttribute('aria-label', alt);
        video.poster = thumbnail.src;
        video.src = link.href;
        openPreview(title, video);
        video.play().catch(() => { /* Native play control remains available. */ });
      } else {
        const view = document.createElement('div');
        view.className = 'figure-view';
        view.setAttribute('role', 'region');
        view.setAttribute('aria-label', text('Figure', '图片'));
        const width = Number(thumbnail.getAttribute('width'));
        const height = Number(thumbnail.getAttribute('height'));
        view.style.setProperty('--ratio', width / height);
        const img = new Image();
        img.width = width;
        img.height = height;
        img.alt = alt;
        img.src = link.href;
        enableFigureControls(view, img);
        view.append(img);
        openPreview(title, view);
      }
    });
  }

  for (const cite of all('.cite')) {
    if (!preview.showModal) cite.hidden = true;
    cite.addEventListener('click', () => {
      const paper = cite.closest('.paper');
      const bib = $('.bib', paper).content.textContent;
      const pre = document.createElement('pre');
      pre.textContent = bib;
      pre.tabIndex = 0;
      const actions = document.createElement('div');
      actions.className = 'citation-actions';
      const download = document.createElement('a');
      download.href = 'data:application/x-bibtex;charset=utf-8,' + encodeURIComponent(bib + '\n');
      download.download = paper.id + '.bib';
      download.textContent = text('Download .bib', '下载 .bib');
      const copy = document.createElement('button');
      copy.type = 'button';
      copy.setAttribute('aria-live', 'polite');
      copy.textContent = text('Copy BibTeX', '复制 BibTeX');
      copy.addEventListener('click', async () => {
        try {
          await navigator.clipboard.writeText(bib);
          copy.textContent = text('Copied', '已复制');
        } catch {
          const selection = getSelection();
          selection.selectAllChildren(pre);
          let copied = false;
          try { copied = document.execCommand('copy'); } catch { /* Selection is ready to copy. */ }
          copy.textContent = copied ? text('Copied', '已复制') : text('Select and copy', '请手动复制');
        }
      });
      actions.append(download, copy);
      openPreview('BibTeX', pre, actions);
    });
  }

  root.classList.add('js');
  setTheme();
  setLanguage();
  if (['en', 'zh'].includes(params().get('lang'))) save('orbit-language', text('en', 'zh'));
  restoreLink();
})();
