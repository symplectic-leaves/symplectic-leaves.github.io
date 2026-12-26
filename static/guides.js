/* Guides: search in the list, ticks of the checklists, the place in the page, and the abstract checker */
(function () {
  var $ = function (q) { return document.querySelector(q); }, $$ = function (q, r) { return Array.prototype.slice.call((r || document).querySelectorAll(q)); };
  var esc = function (t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };

  var find = $('#find');
  if (find) {
    var plain = function (t) { return t.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, ''); };
    find.addEventListener('input', function () {
      var words = plain(find.value).split(/[\s,]+/).filter(Boolean), n = 0;
      $$('.path').forEach(function (p) {
        var any = false;
        $$('li', p).forEach(function (li) { var t = plain(li.dataset.words), ok = words.every(function (w) { return t.indexOf(w) > -1; }); li.hidden = !ok; if (ok) { any = true; n++; } });
        p.hidden = !any;
      });
      $('#found').textContent = !words.length ? '' : n ? $('#found').dataset.many.split('|')[Math.min(n, 2)].replace('#', n) : $('#found').dataset.none;
    });
  }

  var text = $('[data-guide]');
  if (text) {
    var key = 'guide:' + text.dataset.guide, boxes = $$('.task input', text), done = [];
    try { done = JSON.parse(localStorage.getItem(key)) || []; } catch (e) { done = []; }
    boxes.forEach(function (b, i) {
      b.checked = done.indexOf(i) > -1;
      b.addEventListener('change', function () { try { localStorage.setItem(key, JSON.stringify(boxes.map(function (x, k) { return x.checked ? k : -1; }).filter(function (k) { return k > -1; }))); } catch (e) { /* the ticks are not kept */ } });
    });
    var links = $$('aside a'), heads = links.map(function (a) { return document.getElementById(decodeURIComponent(a.hash.slice(1))); });
    if ('IntersectionObserver' in window) {
      var update = function () { var k = -1; heads.forEach(function (h, i) { if (h && h.getBoundingClientRect().top < 160) k = i; }); links.forEach(function (a, i) { a.classList.toggle('here', i === k); }); };
      var io = new IntersectionObserver(update, { rootMargin: '-150px 0px -60% 0px' }); heads.forEach(function (h) { if (h) io.observe(h); });
    }
  }

  /* abstract checker, in the guide on writing the abstract */
  (function () {
    var ta = $('#ac-in');
    if (!ta) return;
    var out = $('#ac-out'), cnt = $('#ac-count');
    var BEFORE = 'In this paper, we study certain properties of interacting particle systems. These systems are important in probability and statistical physics. We consider their long-time behavior and we give some conditions under which they converge. As a key step, we compute a spectral gap in a special case. We also discuss some examples.';
    var WEAK = ['compute', 'computes', 'computed', 'deduce', 'deduces', 'give', 'gives', 'study', 'studies', 'studied', 'discuss', 'discusses', 'consider', 'considers', 'investigate', 'investigates', 'present', 'presents', 'describe', 'describes'];
    var HYPE = ['novel', 'powerful', 'elegant', 'groundbreaking', 'remarkable', 'for the first time', 'first time'];
    var UNDER = ['a tool', 'a key step', 'key step', 'technical lemma', 'a special case of', 'special case of'];
    var SAY = {
      en: {
        words: function (n) { return n + (n === 1 ? ' word' : ' words'); },
        opens: 'Opens with “#”. Start with the result instead: “We prove that…”.',
        study: 'Opens with “#”. Say what you prove, construct or determine.',
        result: 'The first sentence starts with a result.',
        noresult: 'The first sentence does not start with “We + a result verb”. Check that it states the main result.',
        weak: 'Weak verbs: <b>#</b>. Prefer prove, construct, classify, characterize, determine, establish.',
        noweak: 'No weak verbs from the guide’s list.',
        symbols: 'Symbols or formulas found. Describe the objects in words.',
        nosymbols: 'No symbols or formulas.',
        citation: 'Looks like a citation. An abstract usually has none.',
        under: 'Undersells a result: “#”. If it is new, say what it is.',
        hype: 'Oversells: “#”. Let the result speak.',
        vague: '“Some …” or “certain …” hides the result. Name it.',
        list: 'Several paragraphs or a list. An abstract is one paragraph of prose.',
        short: 'Short (# words). Make sure every main contribution appears.',
        long: 'Long (# words). Most abstracts run 80 to 150 words. Check the journal limit.',
        length: 'Length # words, within the usual range.'
      },
      fr: {
        words: function (n) { return n + (n < 2 ? ' mot' : ' mots'); },
        opens: 'Commence par « # ». Partez plutôt du résultat : « We prove that… ».',
        study: 'Commence par « # ». Dites ce que vous démontrez, construisez ou déterminez.',
        result: 'La première phrase commence par un résultat.',
        noresult: 'La première phrase ne commence pas par « We » suivi d’un verbe de résultat. Vérifiez qu’elle énonce le résultat principal.',
        weak: 'Verbes faibles : <b>#</b>. Préférez prove, construct, classify, characterize, determine, establish.',
        noweak: 'Aucun verbe faible de la liste du guide.',
        symbols: 'Le texte contient des symboles ou des formules. Décrivez les objets avec des mots.',
        nosymbols: 'Ni symboles ni formules.',
        citation: 'Cela ressemble à une citation. Un résumé n’en contient en général pas.',
        under: 'Présente un résultat en dessous de sa valeur : « # ». S’il est nouveau, dites ce qu’il est.',
        hype: 'En dit trop : « # ». Laissez parler le résultat.',
        vague: '« Some … » ou « certain … » cache le résultat. Nommez-le.',
        list: 'Plusieurs paragraphes ou une liste. Un résumé est un seul paragraphe de prose.',
        short: 'Court (# mots). Vérifiez que toutes les contributions principales y sont.',
        long: 'Long (# mots). La plupart des résumés font 80 à 150 mots. Vérifiez la limite de la revue.',
        length: 'Longueur de # mots, dans la moyenne.'
      }
    }, say = SAY[document.documentElement.lang] || SAY.en;
    function run() {
      var t = ta.value.trim(), items = [];
      var words = t ? t.split(/\s+/).length : 0;
      cnt.textContent = say.words(words);
      if (!t) { out.innerHTML = ''; return; }
      var low = t.toLowerCase(), first = low.split(/(?<=[.!?])\s+/)[0] || '';
      function add(ok, key, what) { items.push('<li class="' + (ok ? 'ok' : 'warn') + '">' + say[key].replace('#', function () { return esc(what); }) + '</li>'); }
      if (/^(in this (paper|article|note|work)|this (paper|article|note))/.test(low)) add(false, 'opens', t.split(/[,.]/)[0]);
      else if (/^we (study|consider|investigate|discuss|look at)/.test(low)) add(false, 'study', t.split(/\s+/).slice(0, 2).join(' '));
      else if (/^we (prove|show|construct|classify|characteri[sz]e|determine|establish|introduce|extend|obtain)/.test(low)) add(true, 'result');
      else add(false, 'noresult');
      var weak = WEAK.filter(function (w) { return new RegExp('\\b' + w + '\\b', 'i').test(t); });
      if (weak.length) add(false, 'weak', weak.join(', '));
      else add(true, 'noweak');
      if (/[$\\^_=<>∈⊂→∫∑]/.test(t)) add(false, 'symbols');
      else add(true, 'nosymbols');
      if (/\[\d+|\(\d{4}\)|et al\./i.test(t)) add(false, 'citation');
      var under = UNDER.filter(function (w) { return low.indexOf(w) > -1; });
      if (under.length) add(false, 'under', under[0]);
      var hype = HYPE.filter(function (w) { return low.indexOf(w) > -1; });
      if (hype.length) add(false, 'hype', hype[0]);
      if (/\bsome (properties|conditions|results|examples)\b|\bcertain\b/i.test(t)) add(false, 'vague');
      if (/\n\s*\n|^\s*[-•*]\s/m.test(ta.value)) add(false, 'list');
      if (words < 50) add(false, 'short', words);
      else if (words > 200) add(false, 'long', words);
      else add(true, 'length', words);
      out.innerHTML = items.join('');
    }
    ta.addEventListener('input', run);
    $('#ac-demo').addEventListener('click', function () { ta.value = BEFORE; run(); ta.focus(); });
  }());
}());
