/* forms.js - Form handling */

(function() {
  'use strict';

  function initForms() {
    // Login form loading state
    const loginForm = document.querySelector('.login-form');
    const loginBtn = document.getElementById('login-btn');

    if (loginForm && loginBtn) {
      loginForm.addEventListener('submit', () => {
        loginBtn.textContent = '⏳ Σύνδεση...';
        loginBtn.disabled = true;
      });
    }

    // Register form loading state
    const registerForm = document.querySelector('.register-form');
    const registerBtn = document.getElementById('register-btn');

    if (registerForm && registerBtn) {
      registerForm.addEventListener('submit', () => {
        registerBtn.textContent = '⏳ Εγγραφή...';
        registerBtn.disabled = true;
      });
    }

    // Generic form validation feedback (exclude login/register/story-form/search-form/comment-form - they have server-side validation)
    const forms = document.querySelectorAll('form:not(.follow-form):not(.remove-follower-form):not(.login-form):not(.register-form):not(.story-form):not(.search-form):not(.comment-form):not(.rating-form):not(.poll-form):not(.like-form):not(.continue-story-form)');
    forms.forEach(form => {
      form.addEventListener('submit', function(e) {
        const submitBtn = form.querySelector('button[type="submit"], input[type="submit"]');
        if (submitBtn && !submitBtn.disabled) {
          // Store original text/HTML
          const originalContent = submitBtn.innerHTML || submitBtn.value;
          submitBtn.disabled = true;
          
          // Update button text if it's a button element
          if (submitBtn.tagName === 'BUTTON') {
            submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Επεξεργασία...';
          }
        }
      });
    });
  }

  // Initialize when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initForms);
  } else {
    initForms();
  }

})();
