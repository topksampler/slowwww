// slowwww site. Fill these in before the site goes live; every WhatsApp link,
// the number on the page and the QR code are built from them.
var SLOW = {
  whatsapp: '',         // digits only, with country code, e.g. '919876543210'
  whatsappShown: '',    // how the number is printed on the page, e.g. '98765 43210'
  firstMessage: 'slow'  // what WhatsApp puts in the box when the link opens
};

// The example covers in the hero. Every one is an example, and the page says so.
var COVERS = {
  cholas: {
    kind: 'From a three-hour podcast · one shot',
    title: 'The Cholas, and what they built',
    toc: [['A river and a dynasty', 2], ['Rajaraja’s temple at Thanjavur', 8], ['Ships to Southeast Asia', 15], ['How the bronzes were cast', 21], ['What is left today', 28]],
    time: 'About 1 h 10 min. A pen helps.'
  },
  bread: {
    kind: 'From twelve saved videos · a short book',
    title: 'Bread, slowly',
    toc: [['What a starter is', 2], ['Flour, water, salt, time', 6], ['Folding instead of kneading', 11], ['Reading the dough', 16], ['Baking with steam', 21]],
    time: 'About 50 min. Read it while the dough rests.'
  },
  rains: {
    kind: 'From a voice note · magazine',
    title: 'Why the rains arrive in June',
    toc: [['Land warms faster than sea', 2], ['The winds turn around', 5], ['Kerala, around the first of June', 8], ['Short: the smell of first rain', 11], ['Your card', 13]],
    time: 'About 25 min. Best with a window open.'
  },
  ragas: {
    kind: 'From “I want to understand ragas” · part 1 of 3',
    title: 'Ragas, for people who just listen',
    toc: [['Seven notes, and the ones between', 2], ['Going up, coming down', 7], ['Seventy-two parent scales', 11], ['Listening to Mohanam', 15]],
    time: 'About 30 min. Keep a recording nearby.'
  },
  sleep: {
    kind: 'From every article you saved on sleep · magazine',
    title: 'What sleep is for',
    toc: [['The clock and the pressure', 2], ['What deep sleep does', 6], ['Dreams, and REM', 10], ['Short: why coffee lingers', 14], ['Your card', 17]],
    time: 'About 35 min. Not in bed, maybe.'
  }
};

(function () {
  'use strict';

  // The masthead date, in the reader's own clock.
  var today = new Date().toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
  document.querySelectorAll('[data-today]').forEach(function (el) { el.textContent = today; });

  // "This page: about N minutes", counted from the page itself.
  var words = ['one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'];
  var main = document.getElementById('main');
  document.querySelectorAll('[data-readtime]').forEach(function (el) {
    if (!main) return;
    // Count the words a reader reads, not the text inside the drawn examples.
    var copy = main.cloneNode(true);
    copy.querySelectorAll('[role="img"], [aria-hidden="true"]').forEach(function (el) { el.remove(); });
    var n = (copy.textContent || '').split(/\s+/).filter(Boolean).length;
    var m = Math.max(1, Math.round(n / 230));
    el.textContent = 'This page: about ' + (words[m - 1] || m) + (m === 1 ? ' minute' : ' minutes');
  });

  // WhatsApp: links, number and QR code. Until a number is set, links point at the start section.
  if (SLOW.whatsapp) {
    var url = 'https://wa.me/' + SLOW.whatsapp + '?text=' + encodeURIComponent(SLOW.firstMessage);
    document.querySelectorAll('[data-wa]').forEach(function (a) {
      a.href = url;
      a.target = '_blank';
      a.rel = 'noopener';
    });
    document.querySelectorAll('[data-wa-number]').forEach(function (el) {
      el.textContent = SLOW.whatsappShown || SLOW.whatsapp.replace(/^91/, '');
      el.classList.remove('ph');
    });
    var boxes = document.querySelectorAll('[data-wa-qr]');
    if (boxes.length) {
      var s = document.createElement('script');
      s.src = 'https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js';
      s.onload = function () {
        boxes.forEach(function (box) {
          box.textContent = '';
          box.classList.add('is-live');
          new window.QRCode(box, { text: url, width: 300, height: 300, colorDark: '#1C1B19', colorLight: '#FDFCF9', correctLevel: window.QRCode.CorrectLevel.M });
        });
      };
      document.head.appendChild(s);
    }
  }

  // The hero cover: your name on the masthead, and a few example issues to circle.
  var cover = document.querySelector('[data-cover]');
  if (!cover) return;
  var nameInput = document.querySelector('[data-name-input]');
  var topics = Array.prototype.slice.call(document.querySelectorAll('[data-topic]'));
  var current = 'cholas';
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var readerName = function () {
    var v = nameInput ? nameInput.value.replace(/\s+/g, ' ').trim() : '';
    return v || 'you';
  };

  var describe = function () {
    var c = COVERS[current];
    var mins = c.time.split('.')[0];
    cover.setAttribute('aria-label', 'An example first issue, for ' + readerName() + ': ' + c.title + '. ' + c.kind.replace(' · ', ', ') + '. ' + mins + '.');
  };

  var fill = function () {
    var c = COVERS[current];
    cover.querySelector('[data-c="kind"]').textContent = c.kind;
    cover.querySelector('[data-c="title"]').textContent = c.title;
    cover.querySelector('[data-c="time"]').textContent = c.time;
    var toc = cover.querySelector('[data-c="toc"]');
    toc.textContent = '';
    c.toc.forEach(function (row, i) {
      var li = document.createElement('li');
      [['n', (i < 9 ? '0' : '') + (i + 1)], ['t', row[0]], ['d', ''], ['p', String(row[1])]].forEach(function (part) {
        var span = document.createElement('span');
        span.className = part[0];
        span.textContent = part[1];
        li.appendChild(span);
      });
      toc.appendChild(li);
    });
    describe();
  };

  var timer;
  topics.forEach(function (b) {
    b.addEventListener('click', function () {
      var next = b.getAttribute('data-topic');
      if (!COVERS[next] || next === current) return;
      current = next;
      topics.forEach(function (t) { t.setAttribute('aria-pressed', String(t === b)); });
      if (reduce) { fill(); return; }
      clearTimeout(timer);
      cover.classList.add('is-turning');
      timer = setTimeout(function () { fill(); cover.classList.remove('is-turning'); }, 450);
    });
  });

  if (nameInput) {
    nameInput.addEventListener('input', function () {
      var n = readerName();
      document.querySelectorAll('[data-name]').forEach(function (el) { el.textContent = n; });
      describe();
    });
  }
})();
