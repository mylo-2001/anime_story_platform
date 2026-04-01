/* ============================================
   Form Validation Feedback
   ============================================ */

(function() {
    'use strict';

    function initValidation() {
        // Real-time validation for all forms except login/register/story-form/universe-form/profile-form/comment-form/rating-form/poll-form/like-form/continue-story-form/search-form/add-member-form (they have server-side validation)
        const forms = document.querySelectorAll('form:not(.login-form):not(.register-form):not(.story-form):not(.universe-form):not(.profile-form):not(.comment-form):not(.rating-form):not(.poll-form):not(.like-form):not(.continue-story-form):not(.search-form):not(.add-member-form)');
        
        forms.forEach(form => {
            const inputs = form.querySelectorAll('input, textarea, select');
            
            inputs.forEach(input => {
                // Skip if already has validation
                if (input.dataset.validated) return;
                input.dataset.validated = 'true';

                // Create error message element
                const errorMsg = document.createElement('div');
                errorMsg.className = 'form-error-message';
                errorMsg.setAttribute('role', 'alert');
                errorMsg.setAttribute('aria-live', 'polite');
                
                const errorIcon = document.createElement('i');
                errorIcon.className = 'fas fa-exclamation-circle form-error-icon';
                errorMsg.appendChild(errorIcon);
                
                const errorText = document.createElement('span');
                errorMsg.appendChild(errorText);
                
                // Find parent form-group
                let formGroup = input.closest('.form-group');
                if (!formGroup) {
                    formGroup = document.createElement('div');
                    formGroup.className = 'form-group';
                    input.parentNode.insertBefore(formGroup, input);
                    formGroup.appendChild(input);
                }
                formGroup.appendChild(errorMsg);

                // Validation on blur
                input.addEventListener('blur', function() {
                    validateField(input, errorText, formGroup);
                });

                // Clear error on input
                input.addEventListener('input', function() {
                    if (formGroup.classList.contains('has-error')) {
                        formGroup.classList.remove('has-error');
                    }
                });
            });

            // Form submission validation
            form.addEventListener('submit', function(e) {
                let isValid = true;
                const inputs = form.querySelectorAll('input[required], textarea[required], select[required]');
                
                inputs.forEach(input => {
                    const formGroup = input.closest('.form-group');
                    const errorText = formGroup?.querySelector('.form-error-message span');
                    
                    if (!validateField(input, errorText, formGroup)) {
                        isValid = false;
                    }
                });

                if (!isValid) {
                    e.preventDefault();
                    // Focus first invalid field
                    const firstError = form.querySelector('.has-error input, .has-error textarea, .has-error select');
                    if (firstError) {
                        firstError.focus();
                        firstError.scrollIntoView({ behavior: 'smooth', block: 'center' });
                    }
                }
            });
        });
    }

    function validateField(input, errorText, formGroup) {
        if (!input || !formGroup) return true;

        const value = input.value.trim();
        const type = input.type;
        const required = input.hasAttribute('required');
        let isValid = true;
        let errorMessage = '';

        // Required validation
        if (required && !value) {
            isValid = false;
            errorMessage = 'Αυτό το πεδίο είναι υποχρεωτικό';
        }
        // Email validation
        else if (type === 'email' && value) {
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!emailRegex.test(value)) {
                isValid = false;
                errorMessage = 'Παρακαλώ εισάγετε έγκυρο email';
            }
        }
        // Min length validation
        else if (input.hasAttribute('minlength')) {
            const minLength = parseInt(input.getAttribute('minlength'));
            if (value.length < minLength) {
                isValid = false;
                errorMessage = `Το πεδίο πρέπει να έχει τουλάχιστον ${minLength} χαρακτήρες`;
            }
        }
        // Max length validation
        else if (input.hasAttribute('maxlength')) {
            const maxLength = parseInt(input.getAttribute('maxlength'));
            if (value.length > maxLength) {
                isValid = false;
                errorMessage = `Το πεδίο δεν μπορεί να έχει περισσότερους από ${maxLength} χαρακτήρες`;
            }
        }
        // Pattern validation
        else if (input.hasAttribute('pattern')) {
            const pattern = new RegExp(input.getAttribute('pattern'));
            if (!pattern.test(value)) {
                isValid = false;
                errorMessage = input.getAttribute('data-pattern-message') || 'Η μορφή δεν είναι έγκυρη';
            }
        }

        // Update UI
        if (isValid) {
            formGroup.classList.remove('has-error');
            formGroup.classList.add('has-success');
        } else {
            formGroup.classList.remove('has-success');
            formGroup.classList.add('has-error');
            if (errorText) {
                errorText.textContent = errorMessage;
            }
        }

        return isValid;
    }

    // Character counter for textareas
    function initCharacterCounters() {
        const textareas = document.querySelectorAll('textarea[maxlength]');
        
        textareas.forEach(textarea => {
            const maxLength = parseInt(textarea.getAttribute('maxlength'));
            if (!maxLength) return;

            const counter = document.createElement('div');
            counter.className = 'char-counter';
            counter.setAttribute('aria-live', 'polite');
            
            const formGroup = textarea.closest('.form-group');
            if (formGroup) {
                formGroup.appendChild(counter);
            }

            function updateCounter() {
                const length = textarea.value.length;
                const remaining = maxLength - length;
                counter.textContent = `${length} / ${maxLength}`;
                
                counter.classList.remove('warning', 'error');
                if (remaining < 50) {
                    counter.classList.add('warning');
                }
                if (remaining < 10) {
                    counter.classList.add('error');
                }
            }

            textarea.addEventListener('input', updateCounter);
            updateCounter();
        });
    }

    // Initialize
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function() {
            initValidation();
            initCharacterCounters();
        });
    } else {
        initValidation();
        initCharacterCounters();
    }

})();
