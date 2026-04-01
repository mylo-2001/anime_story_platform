/* ============================================
   Accessibility Enhancements
   ============================================ */

(function() {
    'use strict';

    // Keyboard navigation for dropdowns
    function initKeyboardNavigation() {
        const dropdowns = document.querySelectorAll('.nav-group');
        
        dropdowns.forEach(group => {
            const trigger = group.querySelector('.group-label');
            const dropdown = group.querySelector('.dropdown');
            
            if (!trigger || !dropdown) return;

            trigger.addEventListener('keydown', function(e) {
                if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    trigger.click();
                } else if (e.key === 'ArrowDown') {
                    e.preventDefault();
                    const firstLink = dropdown.querySelector('a');
                    if (firstLink) {
                        dropdown.classList.add('show');
                        firstLink.focus();
                    }
                }
            });

            const links = dropdown.querySelectorAll('a');
            links.forEach((link, index) => {
                link.addEventListener('keydown', function(e) {
                    if (e.key === 'ArrowDown') {
                        e.preventDefault();
                        const next = links[index + 1] || links[0];
                        next.focus();
                    } else if (e.key === 'ArrowUp') {
                        e.preventDefault();
                        const prev = links[index - 1] || links[links.length - 1];
                        prev.focus();
                    } else if (e.key === 'Escape') {
                        e.preventDefault();
                        dropdown.classList.remove('show');
                        trigger.focus();
                    }
                });
            });
        });
    }

    // ARIA live region for dynamic content
    function createLiveRegion() {
        let liveRegion = document.getElementById('aria-live-region');
        if (!liveRegion) {
            liveRegion = document.createElement('div');
            liveRegion.id = 'aria-live-region';
            liveRegion.setAttribute('role', 'status');
            liveRegion.setAttribute('aria-live', 'polite');
            liveRegion.setAttribute('aria-atomic', 'true');
            liveRegion.className = 'sr-only';
            document.body.appendChild(liveRegion);
        }
        return liveRegion;
    }

    // Announce messages to screen readers
    function announce(message, priority = 'polite') {
        const liveRegion = createLiveRegion();
        liveRegion.setAttribute('aria-live', priority);
        liveRegion.textContent = message;
        
        // Clear after announcement
        setTimeout(() => {
            liveRegion.textContent = '';
        }, 1000);
    }

    // Form error announcements
    function initFormAnnouncements() {
        // Exclude login, register, and comment forms - they have server-side validation
        const forms = document.querySelectorAll('form:not(.login-form):not(.register-form):not(.comment-form):not(.rating-form):not(.poll-form):not(.like-form):not(.continue-story-form):not(.search-form):not(.story-form):not(.universe-form):not(.profile-form):not(.add-member-form)');
        
        forms.forEach(form => {
            form.addEventListener('invalid', function(e) {
                e.preventDefault();
                const firstInvalid = form.querySelector(':invalid');
                if (firstInvalid) {
                    const label = form.querySelector(`label[for="${firstInvalid.id}"]`);
                    const errorMsg = firstInvalid.closest('.form-group')?.querySelector('.form-error-message span');
                    const message = errorMsg?.textContent || 
                                   (label ? `${label.textContent} έχει σφάλμα` : 'Υπάρχει σφάλμα στη φόρμα');
                    announce(message, 'assertive');
                }
            }, true);
        });
    }

    // Focus management for modals/dialogs
    function trapFocus(element) {
        const focusableElements = element.querySelectorAll(
            'a[href], button:not([disabled]), textarea:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])'
        );
        
        const firstElement = focusableElements[0];
        const lastElement = focusableElements[focusableElements.length - 1];

        element.addEventListener('keydown', function(e) {
            if (e.key === 'Tab') {
                if (e.shiftKey) {
                    if (document.activeElement === firstElement) {
                        e.preventDefault();
                        lastElement.focus();
                    }
                } else {
                    if (document.activeElement === lastElement) {
                        e.preventDefault();
                        firstElement.focus();
                    }
                }
            } else if (e.key === 'Escape') {
                element.dispatchEvent(new CustomEvent('close'));
            }
        });
    }

    // Add ARIA labels to icon-only buttons
    function enhanceIconButtons() {
        const iconButtons = document.querySelectorAll('button:not([aria-label]):not([aria-labelledby])');
        
        iconButtons.forEach(button => {
            const icon = button.querySelector('i');
            if (icon && !button.textContent.trim()) {
                const iconClass = icon.className;
                let label = '';
                
                if (iconClass.includes('fa-trash')) label = 'Διαγραφή';
                else if (iconClass.includes('fa-edit')) label = 'Επεξεργασία';
                else if (iconClass.includes('fa-heart')) label = 'Αγαπημένο';
                else if (iconClass.includes('fa-star')) label = 'Αξιολόγηση';
                else if (iconClass.includes('fa-comment')) label = 'Σχόλιο';
                else if (iconClass.includes('fa-share')) label = 'Κοινοποίηση';
                else if (iconClass.includes('fa-check')) label = 'Επιβεβαίωση';
                else if (iconClass.includes('fa-times')) label = 'Ακύρωση';
                else label = 'Κουμπί';
                
                button.setAttribute('aria-label', label);
            }
        });
    }

    // Initialize
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function() {
            initKeyboardNavigation();
            initFormAnnouncements();
            enhanceIconButtons();
        });
    } else {
        initKeyboardNavigation();
        initFormAnnouncements();
        enhanceIconButtons();
    }

    // Export functions
    window.Accessibility = {
        announce: announce,
        trapFocus: trapFocus
    };

})();
