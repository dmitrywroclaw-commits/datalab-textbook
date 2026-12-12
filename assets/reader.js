'use strict';

const root = new URL('../', document.currentScript.src);
const storageKey = 'datalab-textbook:' + root.pathname;
const chapterId = document.body.dataset.chapter;
const resume = document.getElementById('resume-reading');

try {
  if (chapterId) window.localStorage.setItem(storageKey, chapterId);
  const last = window.localStorage.getItem(storageKey);
  if (resume && last) {
    const url = new URL('chapters/' + encodeURIComponent(last) + '.html', root);
    const chapter = Array.from(document.querySelectorAll('.module a')).find((link) => link.href === url.href);
    if (chapter) {
      resume.href = chapter.href;
      resume.textContent = 'Продолжить чтение';
    }
  }
} catch {
  // Reading works with browser storage disabled.
}

if (window.isSecureContext && 'serviceWorker' in navigator) {
  navigator.serviceWorker.register(new URL('sw.js', root)).catch(() => {
    // The textbook remains readable if offline storage is unavailable.
  });
}
