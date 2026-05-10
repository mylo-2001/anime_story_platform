/* ============================================
   Loading States Management
   ============================================ */

(function() {
    'use strict';

    // Global loading overlay
    let loadingOverlay = null;

    function createLoadingOverlay(message = 'Φόρτωση...') {
        if (loadingOverlay) {
            return loadingOverlay;
        }

        loadingOverlay = document.createElement('div');
        loadingOverlay.className = 'loading-overlay';
        loadingOverlay.setAttribute('role', 'status');
        loadingOverlay.setAttribute('aria-live', 'polite');
        loadingOverlay.setAttribute('aria-label', 'Φόρτωση');
        
        loadingOverlay.innerHTML = `
            <div class="loading-overlay-content">
                <div class="loading-overlay-spinner"></div>
                <div class="loading-overlay-text">${message}</div>
            </div>
        `;

        document.body.appendChild(loadingOverlay);
        return loadingOverlay;
    }

    function removeLoadingOverlay() {
        if (loadingOverlay) {
            loadingOverlay.remove();
            loadingOverlay = null;
        }
    }

    // Button loading state
    function setButtonLoading(button, loading = true) {
        if (!button) return;

        if (loading) {
            button.classList.add('btn-loading');
            button.disabled = true;
            const originalText = button.innerHTML;
            button.dataset.originalText = originalText;
            button.innerHTML = '<span class="loading-spinner"></span>';
        } else {
            button.classList.remove('btn-loading');
            button.disabled = false;
            if (button.dataset.originalText) {
                button.innerHTML = button.dataset.originalText;
                delete button.dataset.originalText;
            }
        }
    }

    // Form loading state
    function setFormLoading(form, loading = true) {
        if (!form) return;

        const submitBtn = form.querySelector('button[type="submit"], input[type="submit"]');
        if (submitBtn) {
            setButtonLoading(submitBtn, loading);
        }

        // Note: We use 'readonly' visual styling instead of 'disabled' because
        // disabled inputs are NOT included in form data submission.
        // This was breaking CSRF token transmission.
        if (loading) {
            form.classList.add('form-loading');
        } else {
            form.classList.remove('form-loading');
        }
    }

    // AJAX loading wrapper
    function ajaxWithLoading(url, options = {}) {
        const showOverlay = options.showOverlay !== false;
        const message = options.loadingMessage || 'Φόρτωση...';

        if (showOverlay) {
            createLoadingOverlay(message);
        }

        return fetch(url, options)
            .then(response => {
                if (showOverlay) {
                    removeLoadingOverlay();
                }
                return response;
            })
            .catch(error => {
                if (showOverlay) {
                    removeLoadingOverlay();
                }
                throw error;
            });
    }

    // Export to global scope
    window.LoadingStates = {
        show: createLoadingOverlay,
        hide: removeLoadingOverlay,
        setButtonLoading: setButtonLoading,
        setFormLoading: setFormLoading,
        ajax: ajaxWithLoading
    };

    // Auto-apply to forms (exclude login/register/story-form/search-form/comment-form - they handle their own loading)
    document.addEventListener('submit', function(e) {
        const form = e.target;
        if (form.tagName === 'FORM' && !form.classList.contains('no-auto-loading') && 
            !form.classList.contains('login-form') && !form.classList.contains('register-form') &&
            !form.classList.contains('story-form') && !form.classList.contains('search-form') &&
            !form.classList.contains('comment-form') && !form.classList.contains('rating-form') &&
            !form.classList.contains('poll-form') && !form.classList.contains('like-form') &&
            !form.classList.contains('continue-story-form')) {
            setFormLoading(form, true);
            
            // Re-enable on error (handled by forms.js)
            setTimeout(() => {
                if (form.querySelector('.btn-loading')) {
                    // Form might have been reset, check if still loading
                }
            }, 100);
        }
    });

})();
