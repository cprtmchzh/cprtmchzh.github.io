/* Render X originals near the viewport; the original links work without JS. */
(function () {
  'use strict';

  const embeds = Array.from(document.querySelectorAll('[data-tweet-url]'));
  if (!embeds.length) return;

  let widgetsPromise;
  function loadWidgets() {
    if (widgetsPromise) return widgetsPromise;
    widgetsPromise = new Promise((resolve, reject) => {
      if (window.twttr?.widgets?.createTweet) {
        resolve(window.twttr.widgets);
        return;
      }
      const script = document.createElement('script');
      const timeout = setTimeout(() => reject(new Error('X widgets timed out')), 15000);
      script.src = 'https://platform.twitter.com/widgets.js';
      script.async = true;
      script.onload = () => {
        clearTimeout(timeout);
        if (window.twttr?.widgets?.createTweet) resolve(window.twttr.widgets);
        else reject(new Error('X widgets unavailable'));
      };
      script.onerror = () => {
        clearTimeout(timeout);
        reject(new Error('X widgets unavailable'));
      };
      document.head.appendChild(script);
    });
    return widgetsPromise;
  }

  async function render(embed) {
    const status = embed.parentElement.querySelector('.scrap-preview-status');
    // Keep IDs as strings: X post IDs exceed JavaScript's safe integer range.
    const id = embed.dataset.tweetUrl.match(/^https:\/\/(?:www\.)?(?:x\.com|twitter\.com)\/(?:[^/]+\/status|i\/web\/status)\/(\d+)(?:[/?#]|$)/)?.[1];
    if (!id) return;
    let timeout;
    try {
      const widgets = await loadWidgets();
      timeout = setTimeout(() => { status.hidden = false; }, 15000);
      const tweet = await widgets.createTweet(id, embed, {
        theme: document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light',
        conversation: 'none',
        lang: 'ko',
        dnt: true
      });
      status.hidden = Boolean(tweet);
    } catch (_) {
      status.hidden = false;
    } finally {
      clearTimeout(timeout);
    }
  }

  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        observer.unobserve(entry.target);
        render(entry.target);
      }
    }, { rootMargin: '300px' });
    embeds.forEach(embed => observer.observe(embed));
  } else {
    embeds.forEach(render);
  }
})();
