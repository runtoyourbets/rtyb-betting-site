/* Best Bets analytics (Chris, Dec 13; scripts/best_bets.py): best_bets_view, best_bets_click, best_bets_card.
 * Bet it or fade it was taken down (Chris, Dec 13 evening: not what he had in mind). Part of assets/access.js. */
(function() {
  'use strict';
  if (!document.querySelector || !window.fetch) return;
  function track(name, extra) { if (window.gtag) window.gtag('event', name, extra || {}); }

  function start() {
    // what readers click on Best Bets articles (Google Analytics)
    document.addEventListener('click', function(e) {
      var a = e.target.closest && e.target.closest('a');
      if (!a) return;
      var bb = a.closest('[data-bb]'), card = a.closest('.bb-card, .bb-feat');
      if (bb) track('best_bets_click', { article: bb.getAttribute('data-bb'), link: (a.textContent || '').trim().slice(0, 60), href: a.getAttribute('href') });
      else if (card) track('best_bets_card', { href: a.getAttribute('href'), sport: card.getAttribute('data-sp') || '' });
      else if (a.hasAttribute('data-bf-art')) track('best_bets_from', { page: location.pathname });
    }, true);
    var self = document.querySelector('[data-bb]');
    if (self) track('best_bets_view', { article: self.getAttribute('data-bb') });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
