/* create_universe.js - Create Universe Form Handling */

(function() {
  'use strict';

  function initCreateUniverse() {
    const form = document.querySelector('.create-universe-form form');
    if (!form) return;

    // Auto-resize textareas
    const textareas = document.querySelectorAll('textarea');
    textareas.forEach(textarea => {
      textarea.style.height = 'auto';
      textarea.style.height = textarea.scrollHeight + 'px';

      textarea.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = this.scrollHeight + 'px';
      });
    });

    // Loading state on submit button only (do NOT disable other inputs —
    // it would strip CSRF token from the form data)
    form.addEventListener('submit', function() {
      const submitBtn = form.querySelector('.submit-btn');
      if (submitBtn && !submitBtn.disabled) {
        const originalText = submitBtn.innerHTML;
        submitBtn.dataset.originalText = originalText;
        submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Δημιουργία...';
        // Re-enable after 5 seconds as fallback
        setTimeout(() => {
          if (submitBtn.dataset.originalText) {
            submitBtn.innerHTML = submitBtn.dataset.originalText;
            delete submitBtn.dataset.originalText;
          }
        }, 5000);
      }
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initCreateUniverse);
  } else {
    initCreateUniverse();
  }

})();
