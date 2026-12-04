// slowwww site. Fill these in before the site goes live; every WhatsApp link,
// the number on the page and the QR code are built from them.
var SLOW = {
  whatsapp: '',         // digits only, with country code, e.g. '919876543210'
  whatsappShown: '',    // how the number is printed on the page, e.g. '98765 43210'
  firstMessage: 'slow'  // what WhatsApp puts in the box when the link opens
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
    var n = (main.innerText || main.textContent || '').split(/\s+/).filter(Boolean).length;
    var m = Math.max(1, Math.round(n / 230));
    el.textContent = 'This page: about ' + (words[m - 1] || m) + (m === 1 ? ' minute' : ' minutes');
  });

  // WhatsApp: links, number and QR code. Until a number is set, links point at the pilot section.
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

  // Issue page: open any page of the issue large, step through with the arrow keys.
  var viewer = document.getElementById('viewer');
  var thumbs = Array.prototype.slice.call(document.querySelectorAll('[data-page]'));
  if (viewer && thumbs.length && typeof viewer.showModal === 'function') {
    var img = viewer.querySelector('img');
    var count = viewer.querySelector('output');
    var at = 0;
    var show = function (i) {
      at = (i + thumbs.length) % thumbs.length;
      img.src = thumbs[at].getAttribute('data-page');
      img.alt = 'Issue No. 1, page ' + (at + 1) + ' of ' + thumbs.length;
      count.textContent = 'PAGE ' + (at + 1) + ' OF ' + thumbs.length;
    };
    thumbs.forEach(function (b, i) {
      b.addEventListener('click', function () { show(i); viewer.showModal(); });
    });
    // Anything else marked data-open="N" (the diagrams) opens the viewer at page N.
    document.querySelectorAll('[data-open]').forEach(function (b) {
      b.addEventListener('click', function () { show(+b.getAttribute('data-open') - 1); viewer.showModal(); });
    });
    viewer.querySelector('[data-prev]').addEventListener('click', function () { show(at - 1); });
    viewer.querySelector('[data-next]').addEventListener('click', function () { show(at + 1); });
    viewer.querySelector('[data-close]').addEventListener('click', function () { viewer.close(); });
    viewer.addEventListener('click', function (e) { if (e.target === viewer || e.target.classList.contains('viewer__in')) viewer.close(); });
    viewer.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowLeft') { e.preventDefault(); show(at - 1); }
      if (e.key === 'ArrowRight') { e.preventDefault(); show(at + 1); }
    });
  }
})();
