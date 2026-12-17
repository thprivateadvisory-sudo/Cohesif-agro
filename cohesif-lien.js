/* Groupe Cohesif : envoie les demandes du site vers l'Espace Groupe Cohesif
   et retient le code d'un apporteur (lien ?ref=CODE) pendant 90 jours. */
(function () {
  'use strict';
  var ESPACE = 'https://espace-groupe-cohesif.muddy-fog-dddb.workers.dev/api/public/lead';
  var KEY = 'cohesif_ref', DAYS = 90;
  try {
    var m = /[?&]ref=([A-Za-z0-9-]{3,20})/.exec(location.search);
    if (m) localStorage.setItem(KEY, JSON.stringify({ c: m[1].toUpperCase(), t: Date.now() }));
  } catch (e) {}
  function ref() {
    try {
      var o = JSON.parse(localStorage.getItem(KEY) || 'null');
      if (o && o.c && Date.now() - o.t < DAYS * 864e5) return o.c;
    } catch (e) {}
    return '';
  }
  function toEspace(u) { return String(u && u.url || u || '').indexOf(ESPACE) === 0; }
  window.cohesifRef = ref;

  // Ajoute le code apporteur et la page d'origine à chaque demande envoyée.
  function add(set, has) {
    var r = ref();
    if (r && !has('ref')) set('ref', r);
    if (!has('page')) set('page', location.href.slice(0, 300));
  }

  // Envois en JavaScript (fetch).
  var nativeFetch = window.fetch;
  if (nativeFetch) {
    window.fetch = function (url, opts) {
      try {
        if (toEspace(url) && opts && opts.body) {
          var b = opts.body;
          if ((typeof FormData !== 'undefined' && b instanceof FormData) || (typeof URLSearchParams !== 'undefined' && b instanceof URLSearchParams)) {
            add(function (k, v) { b.append(k, v); }, function (k) { return b.has(k); });
          } else if (typeof b === 'string') {
            var j = JSON.parse(b);
            if (j && typeof j === 'object') {
              add(function (k, v) { j[k] = v; }, function (k) { return !!j[k]; });
              opts.body = JSON.stringify(j);
            }
          }
        }
      } catch (e) {}
      return nativeFetch.apply(this, arguments);
    };
  }

  // Formulaires envoyés directement : champs cachés ajoutés juste avant l'envoi.
  document.addEventListener('submit', function (e) {
    var f = e.target;
    if (!f || !f.getAttribute || !toEspace(f.getAttribute('action'))) return;
    add(function (k, v) {
      var i = document.createElement('input');
      i.type = 'hidden'; i.name = k; i.value = v;
      f.appendChild(i);
    }, function (k) { return !!f.querySelector('[name="' + k + '"]'); });
  }, true);
})();
