// The bottom bar's behaviour. Installed once in the PAGE's own JS realm
// (window.parent.eval), not the components iframe's: Streamlit rebuilds the
// iframe and the masthead on reruns, so listeners bound from it go stale or
// die with it. kreeper/nav.py builds the HTML and says when to update.
//
// Page changes happen in place: the link's URL is pushed and Streamlit is told
// the address changed, which reruns the script with the new ?p=. The bar never
// leaves the screen. If that ever fails to start a rerun, the page just loads.
(function(){
  if (window.__kb) window.__kb.destroy();
  var ac = new AbortController(), on = function(t, ev, fn, opt){
    t.addEventListener(ev, fn, Object.assign({signal: ac.signal}, opt || {})); };
  var doc = document, html = doc.documentElement, KEY = 'kreeper_me', EASE = 'cubic-bezier(.22,1,.36,1)', MS = 280;
  var root = null, cfg = {tabs: {}, owners: []}, shown = '', key = 'home', mini = false, expandedAt = 0;
  var still = window.matchMedia('(prefers-reduced-motion: reduce)');
  var $ = function(s, r){ return (r || root || doc).querySelector(s); };
  var $$ = function(s, r){ return [].slice.call((r || root || doc).querySelectorAll(s)); };
  function store(v){ try { if (v === undefined) return localStorage.getItem(KEY); localStorage.setItem(KEY, v); } catch(_) {} return null; }

  // ------------------------------------------------------------ which page
  function keyOf(search){
    var q = new URLSearchParams(search), p = q.get('p');
    if (!p || p === 'home') return 'home';
    return [p, q.get('g'), q.get('t')].join('/');
  }
  function mark(k){
    key = k;
    var tab = cfg.tabs[k] || '', tabs = $$('.kb-tab'), at = -1;
    tabs.forEach(function(t, i){
      var mine = t.getAttribute('data-tab') === tab;
      if (mine) { at = i; t.setAttribute('aria-current', t.tagName === 'A' && t.getAttribute('href').indexOf(hrefOf(k)) === 0 ? 'page' : 'true'); }
      else t.removeAttribute('aria-current');
    });
    var box = $('.kb-tabs'), ind = $('.kb-ind');
    if (at >= 0) box.style.setProperty('--i', at);
    ind.classList.toggle('off', at < 0);
    $('.kb-mini').innerHTML = $('.kb-ic', tabs[Math.max(at, 0)]).outerHTML;
    $$('.kb-row[data-key]').forEach(function(r){
      if (r.getAttribute('data-key') === k) r.setAttribute('aria-current', 'page'); else r.removeAttribute('aria-current'); });
  }
  function hrefOf(k){ var s = k.split('/'); return s.length < 3 ? '?p=home' : '?p=' + s[0] + '&g=' + s[1] + '&t=' + s[2]; }

  // ---------------------------------------------------------- page changes
  var app = function(){ return doc.querySelector('[data-testid="stApp"]'); };
  var state = function(){ var a = app(); return a && a.getAttribute('data-test-script-state'); };
  var scroller = function(){ return doc.querySelector('[data-testid="stMain"]'); };
  var watch = null, timer = 0;
  function go(href, replace){
    var url = location.pathname + href;
    if (HOST && !replace) going.push(plain(href));
    if (!state()) { location[replace || HOST ? 'replace' : 'assign'](url); return; }
    history[replace || HOST ? 'replaceState' : 'pushState']({}, '', url);
    rerun();
  }
  function rerun(){
    window.dispatchEvent(new PopStateEvent('popstate', {state: {}}));
  }

  // Community Cloud runs the app in a frame (at /~/+/) of a page of its own.
  // That page adds a history entry for every address the app reports, a repeat
  // of the one it's on included, and doesn't tell the app about Back. Two
  // entries per page change, half of them moving only the address. So on Cloud
  // the history is the outer page's alone: the app replaces its own address,
  // a page change gets the one entry out there, and Back or Forward out there
  // is followed in here.
  var HOST = (function(){
    try { var p = window.parent; return p !== window && p.document && location.pathname.indexOf('/~/+') === 0 ? p : null; } catch(_) { return null; }
  })(), going = [];
  function plain(search){
    var q = new URLSearchParams(search);
    q.delete('embed'); q.delete('embed_options');
    return q.toString();
  }
  function hostAddress(search){ HOST.history.replaceState(HOST.history.state, '', HOST.location.pathname + search); }
  function follow(){
    if (plain(HOST.location.search) !== plain(location.search)) go(HOST.location.search || '?', true);
  }
  if (HOST) (function(){
    // Chrome runs a window's message listeners in the order they were added, so
    // Cloud's can't be headed off; the entry it goes on to add can.
    var h = HOST.history, real = h.pushState, live = true;
    function push(s, title, url){
      var u = live && url != null && new URL(url, HOST.location.href);
      if (!u || u.pathname !== HOST.location.pathname) return real.apply(h, arguments);
      var q = plain(u.search), there = plain(HOST.location.search) === q, at = going.indexOf(q);
      if (at >= 0) going.splice(0, at + 1);
      if (there) return;
      if (at >= 0) return real.apply(h, arguments);
      // not a page change: the saved team put back, say. A report from before a
      // newer Back is dropped, the app is already on its way elsewhere.
      if (q === plain(location.search)) hostAddress(u.search);
    }
    h.pushState = push;
    on(HOST, 'popstate', follow);
    on(window, 'pagehide', function(e){ if (!e.persisted) ac.abort(); });
    ac.signal.addEventListener('abort', function(){ live = false; if (h.pushState === push) h.pushState = real; });
  })();
  // every address change, ours or the back button's
  function moved(){
    var k = keyOf(location.search);
    if (root && openSheet()) closeAll();
    if (root && cfg.tabs[k]) mark(k);
    var s = scroller(); if (s) s.scrollTop = 0;
    setMini(false);
    if (watch) watch.disconnect(); clearTimeout(timer);
    var ran = false, a = app();
    if (!a) return;
    html.classList.add('kb-going');
    watch = new MutationObserver(function(){
      ran = true;
      if (state() === 'notRunning') { html.classList.remove('kb-going'); watch.disconnect(); }
    });
    watch.observe(a, {attributes: true, attributeFilter: ['data-test-script-state']});
    timer = setTimeout(function(){ if (!ran && state() !== 'running') location.reload(); }, 3000);
  }

  // --------------------------------------------------------------- sheets
  function openSheet(){ return doc.querySelector('.kb-sheet.on'); }
  function closeAll(){
    var was = openSheet();
    $$('.kb-sheet').forEach(function(p){ p.classList.remove('on'); });
    $$('[data-toggle]', doc).forEach(function(t){ t.setAttribute('aria-expanded', 'false'); });
    root.classList.remove('open');
    if (was && was.id === 'kb-sheet-search') {
      var i = $('input', was); i.blur();
      setTimeout(function(){ if (!was.classList.contains('on')) { i.value = ''; find(''); } }, MS);
    }
  }
  function toggle(tg){
    var pop = doc.getElementById(tg.getAttribute('data-toggle')), was = pop && pop.classList.contains('on');
    closeAll();
    if (!pop || was) return;
    if (pop.id === 'kb-sheet-me') $$('[data-me]', pop).forEach(function(a){
      var q = new URLSearchParams(location.search); q.set('me', a.getAttribute('data-me')); a.setAttribute('href', '?' + q); });
    pop.classList.add('on'); root.classList.add('open'); tg.setAttribute('aria-expanded', 'true');
    var sc = $('.kb-scroll', pop); sc.scrollTop = 0; more(sc);
    // a phone keeps the keyboard down so the whole list shows
    if (pop.id === 'kb-sheet-search' && window.matchMedia('(pointer: fine)').matches) $('input', pop).focus({preventScroll: true});
  }
  function more(sc){ sc.classList.toggle('more', sc.scrollHeight - sc.scrollTop - sc.clientHeight > 8); }
  function rowsOf(sheet){ return $$('.kb-row', sheet).filter(function(r){ return r.offsetParent; }); }

  // --------------------------------------------------------------- search
  function find(text){
    var pop = doc.getElementById('kb-sheet-search'), words = text.toLowerCase().trim().split(/\s+/).filter(Boolean), n = 0;
    $$('.kb-g', pop).forEach(function(g){
      var any = 0, people = g.classList.contains('mgrs');
      $$('.kb-row', g).forEach(function(r){
        var have = r.getAttribute('data-find').split(/[^a-z0-9']+/);
        var hit = words.every(function(w){ return have.some(function(h){ return h.indexOf(w) === 0; }); });
        r.hidden = !(hit && (words.length || !people)); if (!r.hidden) any++;
      });
      g.hidden = !any; n += any;
    });
    var none = $('.kb-none', pop); none.hidden = n > 0; none.textContent = n ? '' : 'Nothing called “' + text.trim() + '”.';
    more($('.kb-scroll', pop));
  }
  // a manager's result opens Managers with his card turned over
  function showCard(owner){
    var t0 = Date.now(), iv = setInterval(function(){
      var c = state() === 'notRunning' && doc.querySelector('.mcard[data-mgr="' + owner + '"]');
      if (!c && Date.now() - t0 < 15000) return;
      clearInterval(iv);
      if (c) { c.scrollIntoView({block: 'center'}); c.classList.add('on'); }
    }, 150);
  }

  // ------------------------------------------------------ shrink on scroll
  // The tabs become one round button and the game bar drops into their row.
  // The bar changes layout at once and is then played back from where it was,
  // so only transforms move.
  function setMini(want){
    if (!root || want === mini || (want && openSheet())) return;
    if (want && $('.kb-tabs').contains(doc.activeElement) && doc.activeElement.matches(':focus-visible')) return;
    var now = $('.kb-now'), parts = ['.kb-nbg', '.kb-nl', '.kb-ns'].map(function(s){ return $(s, now); });
    var seen = !now.hidden && parts[0] && !still.matches, a = seen && parts.map(rect);
    mini = want; if (!want) expandedAt = Date.now();
    $('.kb-bar').classList.toggle('mini', want);
    if (!seen) return;
    parts.forEach(function(p){ p.getAnimations().forEach(function(x){ x.cancel(); }); });
    var b = parts.map(rect), opt = {duration: MS, easing: EASE};
    parts[0].animate([{transform: 'translate(' + (a[0].left - b[0].left) + 'px,' + (a[0].top - b[0].top) + 'px) scaleX(' + a[0].width / b[0].width + ')'},
                      {transform: 'none'}], opt);
    parts[1].animate([{transform: 'translate(' + (a[1].left - b[1].left) + 'px,' + (a[1].top - b[1].top) + 'px)'}, {transform: 'none'}], opt);
    parts[2].animate([{transform: 'translate(' + (a[2].right - b[2].right) + 'px,' + (a[2].top - b[2].top) + 'px)'}, {transform: 'none'}], opt);
  }
  function rect(e){ return e.getBoundingClientRect(); }
  var lastY = 0, lastH = 0, run = 0;
  on(doc, 'scroll', function(e){
    var s = e.target;
    if (s.classList && s.classList.contains('kb-scroll')) { more(s); return; }
    if (s !== scroller()) return;
    // the rubber band at either end isn't scrolling, and neither is the page
    // changing height under a rerun
    var max = s.scrollHeight - s.clientHeight, y = Math.max(0, Math.min(s.scrollTop, max)), d = y - lastY;
    lastY = y;
    if (s.scrollHeight !== lastH) { lastH = s.scrollHeight; run = 0; if (y < 40) setMini(false); return; }
    run = d * run < 0 ? d : run + d;
    if (y < 40) setMini(false);
    else if (run > 28) { setMini(true); run = 0; }
    else if (run < -20) { setMini(false); run = 0; }
  }, {capture: true, passive: true});

  // --------------------------------------------------------------- input
  on(doc, 'click', function(e){
    if (!root || !e.target.closest) return;
    var tg = e.target.closest('[data-toggle]');
    // the tabs grow back under the finger that asked for them
    if (e.target.closest('.kb-tab') && Date.now() - expandedAt < 320 && e.detail) { e.preventDefault(); e.stopPropagation(); return; }
    if (tg) { e.preventDefault(); e.stopPropagation(); toggle(tg); return; }
    if (e.target.closest('.kb-mini')) { setMini(false); if (!e.detail) focusTab(); return; }
    if (e.target.classList.contains('kb-scrim')) { closeAll(); return; }
    var a = e.target.closest('a[href]');
    if (!a) return;
    var h = a.getAttribute('href') || '';
    if (h.charAt(0) !== '?') return;
    var u = new URLSearchParams(h.slice(1));
    if (u.get('me')) store(u.get('me'));
    else if (store()) { u.set('me', store()); a.setAttribute('href', '?' + u); }
    if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || (a.target && a.target !== '_self')) return;
    e.preventDefault();
    var inBar = root.contains(a), s = scroller(), same = '?' + u === '?' + new URLSearchParams(location.search);
    closeAll();
    if (a.hasAttribute('data-mgr')) showCard(a.getAttribute('data-mgr'));
    if (same) { if (s) s.scrollTo({top: 0, behavior: still.matches ? 'auto' : 'smooth'}); }
    else go('?' + u);
    if (inBar && !e.detail) focusTab();
  }, {capture: true});
  function focusTab(){ var t = $('.kb-tab[aria-current]') || $('.kb-tab'); setTimeout(function(){ t.focus({preventScroll: true}); }, 30); }

  // Escape closes a sheet and returns to what opened it; Tab or an arrow from
  // an open toggle goes into its sheet, arrows walk the rows, Enter in the
  // search box takes the first hit; Enter and Space work the team chip, a
  // <span> Streamlit lets through.
  on(doc, 'keydown', function(e){
    if (!root || !e.target.closest) return;
    var open = openSheet(), tg = e.target.closest('[data-toggle]'), step = {ArrowDown: 1, ArrowUp: -1}[e.key];
    if (e.key === 'Escape' && open) {
      var back = $('[data-toggle="' + open.id + '"]', doc);
      closeAll(); if (back) back.focus();
    } else if (open && tg && tg.getAttribute('data-toggle') === open.id && !e.shiftKey && (e.key === 'Tab' || step)) {
      var first = $('input', open) || rowsOf(open)[0]; if (first) { e.preventDefault(); first.focus(); }
    } else if (open && step && open.contains(e.target)) {
      var rows = rowsOf(open), i = rows.indexOf(e.target) + step;
      e.preventDefault();
      if (i < 0 && $('input', open)) $('input', open).focus(); else if (rows[i]) rows[i].focus();
    } else if (open && e.key === 'Enter' && e.target.matches('.kb-find input')) {
      e.preventDefault(); if (rowsOf(open)[0]) rowsOf(open)[0].click();
    } else if (tg && tg.tagName !== 'BUTTON' && (e.key === 'Enter' || e.key === ' ')) {
      e.preventDefault(); tg.click();
    }
  }, {capture: true});
  on(doc, 'input', function(e){ if (root && e.target.matches && e.target.matches('.kb-find input')) find(e.target.value); });
  on(window, 'popstate', moved);
  // keep the search sheet above a phone's keyboard
  if (window.visualViewport) on(window.visualViewport, 'resize', function(){
    var gap = innerHeight - visualViewport.height * visualViewport.scale;
    html.style.setProperty('--kb-keys', (gap > 120 ? gap : 0) + 'px');
  });

  window.__kb = {
    // every run: build the bar if it's new or its contents changed, mark the page
    bar: function(c){
      cfg = c;
      if (c.me && c.owners.indexOf(c.me) >= 0) store(c.me);
      if (!root || !root.isConnected || c.html !== shown) {
        var first = !root, old = doc.getElementById('kreeper-bar');
        if (old) old.remove();
        root = doc.createElement('div'); root.id = 'kreeper-bar'; root.innerHTML = c.html; shown = c.html; mini = false;
        if (first) root.className = 'enter';
        doc.body.appendChild(root); find('');
        if (window.__kbNow) window.__kb.now(window.__kbNow);
        if (first && HOST && HOST.location.search) follow();   // Back was pressed while this loaded
      }
      // an old link: show the page's address of today, without a new entry
      if (c.was && keyOf(location.search) === c.was) {
        var now = new URLSearchParams(location.search), to = c.key.split('/');
        now.set('g', to[1]); now.set('t', to[2]);
        history.replaceState({}, '', location.pathname + '?' + now);
        if (HOST) hostAddress('?' + now);
      }
      mark(c.key);
      // a bare URL with a team saved on this device: put the team back. The
      // server can't know it any other way (see _me in app.py).
      var saved = store();
      if (!c.me && saved && c.owners.indexOf(saved) >= 0) {
        var q = new URLSearchParams(location.search); q.set('me', saved); go('?' + q, true);
      }
    },
    now: function(h){
      if (!root) return;
      var n = $('.kb-now');
      if (h && n.__h !== h) { n.innerHTML = h; n.__h = h; }
      n.hidden = !h; html.classList.toggle('kb-has-now', !!h);
    },
    destroy: function(){ ac.abort(); if (watch) watch.disconnect(); clearTimeout(timer); if (root) root.remove(); }
  };
})();
