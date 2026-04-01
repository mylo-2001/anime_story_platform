/* create_universe.js - Create Universe Form Handling */

(function() {
  'use strict';

  function initCreateUniverse() {
    const form = document.querySelector('.create-universe-form form');
    const nameInput = document.getElementById('name');

    if (!form || !nameInput) {
      return;
    }

    // Form validation
    form.addEventListener('submit', function(e) {
      const name = nameInput.value.trim();

      // Clear previous error messages
      const errorDiv = document.getElementById('form-error');
      if (errorDiv) {
        errorDiv.remove();
      }
      
      let errorMessage = '';

      // Validate name length
      if (name.length < 3) {
        errorMessage = 'Το όνομα του σύμπαντος πρέπει να έχει τουλάχιστον 3 χαρακτήρες.';
      } else if (name.length > 100) {
        errorMessage = 'Το όνομα του σύμπαντος δεν μπορεί να υπερβαίνει τους 100 χαρακτήρες.';
      } else {
        // Check for special characters that might cause issues
        const invalidChars = /[<>"/\\|?*\x00-\x1f]/;
        if (invalidChars.test(name)) {
          errorMessage = 'Το όνομα περιέχει μη έγκυρους χαρακτήρες.';
        }
      }

      // Show error if validation failed
      if (errorMessage) {
        e.preventDefault();
        const errorDiv = document.createElement('div');
        errorDiv.id = 'form-error';
        errorDiv.className = 'form-error';
        errorDiv.innerHTML = `<i class="fas fa-exclamation-circle"></i> ${errorMessage}`;
        form.insertBefore(errorDiv, form.firstChild);
        nameInput.focus();
        nameInput.scrollIntoView({ behavior: 'smooth', block: 'center' });
        return false;
      }
    });

    // Auto-resize textareas
    const textareas = document.querySelectorAll('textarea');
    textareas.forEach(textarea => {
      // Set initial height
      textarea.style.height = 'auto';
      textarea.style.height = textarea.scrollHeight + 'px';
      
      // Auto-resize on input
      textarea.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = this.scrollHeight + 'px';
      });
    });

    // Add loading state to submit button
    form.addEventListener('submit', function() {
      const submitBtn = form.querySelector('.submit-btn');
      if (submitBtn && !submitBtn.disabled) {
        const originalText = submitBtn.innerHTML;
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Δημιουργία...';
        
        // Re-enable after 5 seconds as fallback (in case form doesn't submit)
        setTimeout(() => {
          if (submitBtn.disabled) {
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalText;
          }
        }, 5000);
      }
    });
  }

  // Initialize when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initCreateUniverse);
  } else {
    initCreateUniverse();
  }

})();
