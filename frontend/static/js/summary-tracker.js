/* ============================================
   Summary Tracker - Save summary to session
   ============================================ */

(function() {
    'use strict';

    // Track summary changes and save to session
    function initSummaryTracker() {
        const summaryTextarea = document.getElementById('content');
        if (!summaryTextarea) return;

        let saveTimeout;
        
        // Save summary to session when user types
        summaryTextarea.addEventListener('input', function() {
            clearTimeout(saveTimeout);
            
            // Debounce: save after 2 seconds of no typing
            saveTimeout = setTimeout(() => {
                const summary = summaryTextarea.value.trim();
                if (summary.length > 0) {
                    // Save to session via AJAX
                    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') || '';
                    
                    fetch('/save_summary_to_session', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': csrfToken
                        },
                        credentials: 'same-origin',
                        body: JSON.stringify({ summary: summary })
                    }).catch(err => {
                        // Silently fail - not critical
                        if (window.Logger) window.Logger.warn('Failed to save summary to session:', err);
                    });
                }
            }, 2000);
        });
    }

    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initSummaryTracker);
    } else {
        initSummaryTracker();
    }

})();
