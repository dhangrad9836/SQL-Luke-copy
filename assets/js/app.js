/* MRI Ops SQL Bootcamp — small progressive-enhancement helpers.
   Everything below works without JS: this file only improves the page. */
(function () {
  'use strict';

  var STORE_KEY = 'mri-sql-bootcamp-progress-v1';

  /* ---------- progress storage ---------- */

  function readProgress() {
    try {
      return JSON.parse(localStorage.getItem(STORE_KEY) || '{}');
    } catch (e) {
      return {};
    }
  }

  function writeProgress(map) {
    try {
      localStorage.setItem(STORE_KEY, JSON.stringify(map));
    } catch (e) {
      /* private mode: progress just will not persist */
    }
  }

  function paintProgress() {
    var boxes = document.querySelectorAll('input[data-task-id]');
    var pill = document.querySelector('.progress-pill');
    var done = 0;
    var checkedOnPage = 0;

    var map = readProgress();
    boxes.forEach(function (box) {
      var id = box.getAttribute('data-task-id');
      if (map[id]) {
        box.checked = true;
        checkedOnPage++;
      }
    });

    if (!pill) return;
    var scope = pill.getAttribute('data-scope');
    var total, value;
    if (scope === 'page') {
      total = boxes.length;
      value = checkedOnPage;
    } else {
      // global: count every stored task plus map keys from other pages
      value = Object.keys(map).filter(function (k) { return map[k]; }).length;
      total = parseInt(pill.getAttribute('data-total') || '42', 10);
    }
    var pct = total ? Math.round((value / total) * 100) : 0;
    var ring = pill.querySelector('.ring');
    if (ring) ring.style.setProperty('--p', String(pct));
    var label = pill.querySelector('.js-progress-label');
    if (label) label.textContent = pct + '%';
    pill.setAttribute('title', value + ' of ' + total + ' steps complete');
  }

  function wireCheckboxes() {
    var boxes = document.querySelectorAll('input[data-task-id]');
    boxes.forEach(function (box) {
      var id = box.getAttribute('data-task-id');
      box.addEventListener('change', function () {
        var map = readProgress();
        if (box.checked) map[id] = true;
        else delete map[id];
        writeProgress(map);
        paintProgress();
      });
    });
  }

  /* ---------- copy buttons ---------- */

  function wireCopyButtons() {
    document.querySelectorAll('.code').forEach(function (block) {
      var head = block.querySelector('.code-head');
      var pre = block.querySelector('pre');
      if (!pre) return;
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'copy-btn';
      btn.textContent = 'Copy';
      btn.addEventListener('click', function () {
        var text = pre.innerText;
        var done = function () {
          btn.textContent = 'Copied';
          setTimeout(function () { btn.textContent = 'Copy'; }, 1500);
        };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(done, function () { fallback(text, done); });
        } else {
          fallback(text, done);
        }
      });
      if (head) head.appendChild(btn);
      else block.appendChild(btn);
    });

    function fallback(text, done) {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand('copy'); done(); } catch (e) { /* ignore */ }
      document.body.removeChild(ta);
    }
  }

  /* ---------- active nav + sidebar ---------- */

  function markActive() {
    var here = location.pathname.split('/').pop();
    if (!here) here = 'index.html';

    // Links that point at this whole page (no #fragment).
    document.querySelectorAll('.nav a, .side-link').forEach(function (a) {
      var file = (a.getAttribute('href') || '').split('#')[0].split('/').pop();
      if (file && file === here && !a.hash) a.classList.add('is-active');
    });

    // Links that point at a section of this page.
    var side = document.querySelector('.sidebar');
    if (!side) return;
    var hashLinks = Array.prototype.slice.call(side.querySelectorAll('.side-link')).filter(function (a) {
      return (a.getAttribute('href') || '').indexOf('#') !== -1;
    });
    if (!hashLinks.length) return;

    // Nothing has scrolled into view on load, so mark the first section.
    hashLinks[0].classList.add('is-active');

    if (!('IntersectionObserver' in window)) return;
    hashLinks.forEach(function (a) {
      var href = a.getAttribute('href') || '';
      var id = href.slice(href.indexOf('#') + 1);
      var target = document.getElementById(id);
      if (!target) return;
      var observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          hashLinks.forEach(function (n) { n.classList.remove('is-active'); });
          a.classList.add('is-active');
        });
      }, { rootMargin: '-90px 0px -70% 0px' });
      observer.observe(target);
    });
  }

  /* ---------- mobile menus ---------- */

  function wireMenus() {
    var menuBtn = document.querySelector('.menu-toggle');
    var nav = document.querySelector('.nav');
    if (menuBtn && nav) {
      menuBtn.addEventListener('click', function () {
        var open = nav.classList.toggle('is-open');
        menuBtn.setAttribute('aria-expanded', String(open));
      });
    }

    var sideBtn = document.querySelector('.sidebar-toggle');
    var side = document.querySelector('.sidebar');
    if (sideBtn && side) {
      sideBtn.addEventListener('click', function () {
        var open = side.classList.toggle('is-open');
        sideBtn.setAttribute('aria-expanded', String(open));
        sideBtn.textContent = open ? 'Hide week menu' : 'Show week menu';
      });
    }
  }

  /* ---------- light SQL highlighting ---------- */

  var KEYWORDS = [
    'SELECT', 'FROM', 'WHERE', 'GROUP BY', 'ORDER BY', 'HAVING', 'LIMIT', 'OFFSET',
    'JOIN', 'LEFT', 'RIGHT', 'FULL', 'INNER', 'OUTER', 'CROSS', 'ON', 'USING',
    'AS', 'WITH', 'RECURSIVE', 'UNION', 'INTERSECT', 'EXCEPT', 'ALL', 'DISTINCT',
    'INSERT', 'INTO', 'VALUES', 'UPDATE', 'SET', 'DELETE', 'CREATE', 'TABLE', 'VIEW',
    'SCHEMA', 'DATABASE', 'TEMP', 'TEMPORARY', 'DROP', 'ALTER', 'ADD', 'RENAME',
    'COLUMN', 'CONSTRAINT', 'PRIMARY', 'FOREIGN', 'KEY', 'REFERENCES', 'UNIQUE',
    'NOT NULL', 'NULL', 'DEFAULT', 'CHECK', 'IF', 'EXISTS', 'REPLACE', 'TRUNCATE',
    'CASE', 'WHEN', 'THEN', 'ELSE', 'END', 'AND', 'OR', 'IN', 'BETWEEN', 'LIKE',
    'ILIKE', 'IS', 'TRUE', 'FALSE', 'ASC', 'DESC', 'COPY', 'ATTACH', 'DETACH',
    'USE', 'DESCRIBE', 'SUMMARIZE', 'EXPLAIN', 'ANALYZE', 'OVER', 'PARTITION BY',
    'ROWS', 'RANGE', 'PRECEDING', 'FOLLOWING', 'CURRENT ROW', 'QUALIFY', 'MERGE',
    'CONFLICT', 'DO', 'NOTHING', 'RETURNING', 'BEGIN', 'COMMIT', 'ROLLBACK',
    'INSTALL', 'LOAD', 'PIVOT', 'UNPIVOT', 'UNNEST', 'MATERIALIZED', 'GRANT'
  ];

  function escapeHtml(s) {
    return s.replace(/[&<>]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c];
    });
  }

  function highlightSql(text) {
    var out = '';
    var i = 0;
    var len = text.length;
    while (i < len) {
      var ch = text[i];
      var two = text.substr(i, 2);

      if (two === '--') {
        var endLine = text.indexOf('\n', i);
        if (endLine === -1) endLine = len;
        out += '<span class="tok-com">' + escapeHtml(text.slice(i, endLine)) + '</span>';
        i = endLine;
        continue;
      }
      if (ch === "'") {
        var j = i + 1;
        while (j < len) {
          if (text[j] === "'" && text[j + 1] === "'") { j += 2; continue; }
          if (text[j] === "'") { j++; break; }
          j++;
        }
        out += '<span class="tok-str">' + escapeHtml(text.slice(i, j)) + '</span>';
        i = j;
        continue;
      }
      if (/[A-Za-z_]/.test(ch)) {
        var k = i;
        while (k < len && /[A-Za-z0-9_]/.test(text[k])) k++;
        var word = text.slice(i, k);
        var upper = word.toUpperCase();
        var before = out.replace(/<[^>]*>/g, '');
        var prevChar = before.trimEnd().slice(-1);
        if (KEYWORDS.indexOf(upper) !== -1) {
          out += '<span class="tok-kw">' + escapeHtml(word) + '</span>';
        } else if (prevChar === '' || /[,(.=\s+\-*/<>!]/.test(prevChar)) {
          if (text[k] === '(') out += '<span class="tok-fn">' + escapeHtml(word) + '</span>';
          else out += escapeHtml(word);
        } else {
          out += escapeHtml(word);
        }
        i = k;
        continue;
      }
      if (/[0-9]/.test(ch)) {
        var m = i;
        while (m < len && /[0-9._]/.test(text[m])) m++;
        out += '<span class="tok-num">' + escapeHtml(text.slice(i, m)) + '</span>';
        i = m;
        continue;
      }
      out += escapeHtml(ch);
      i++;
    }
    return out;
  }

  function wireHighlight() {
    document.querySelectorAll('.code--sql pre code').forEach(function (node) {
      if (node.dataset.highlighted) return;
      node.innerHTML = highlightSql(node.textContent);
      node.dataset.highlighted = '1';
    });
  }

  /* ---------- problem set filter ---------- */

  function wireProblemFilter() {
    var buttons = document.querySelectorAll('.filter-btn[data-diff]');
    if (!buttons.length) return;

    var problems = Array.prototype.slice.call(document.querySelectorAll('[data-problem]'));
    var note = document.getElementById('filter-note');

    function apply(diff) {
      var shown = 0;
      problems.forEach(function (p) {
        var keep = diff === 'all' || p.getAttribute('data-diff') === diff;
        p.hidden = !keep;
        if (keep) shown++;
      });
      buttons.forEach(function (b) {
        b.classList.toggle('is-on', b.getAttribute('data-diff') === diff);
      });
      if (note) {
        note.textContent = diff === 'all'
          ? 'Showing all ' + shown + ' tasks.'
          : 'Showing ' + shown + ' ' + diff + ' tasks.';
      }
    }

    buttons.forEach(function (b) {
      b.addEventListener('click', function () {
        apply(b.getAttribute('data-diff'));
      });
    });
  }

  /* ---------- init ---------- */

  function init() {
    wireMenus();
    wireCopyButtons();
    wireHighlight();
    wireCheckboxes();
    wireProblemFilter();
    paintProgress();
    markActive();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
