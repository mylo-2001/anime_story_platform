/* ============================================
   Global Error Handler
   ============================================ */

(function() {
    'use strict';

    const isProduction = window.location.hostname !== 'localhost' && 
                        window.location.hostname !== '127.0.0.1';

    // Production-safe console logging
    const logger = {
        error: function(...args) {
            if (!isProduction) {
                console.error(...args);
            }
            // In production, could send to error tracking service
        },
        warn: function(...args) {
            if (!isProduction) {
                console.warn(...args);
            }
        },
        log: function(...args) {
            if (!isProduction) {
                console.log(...args);
            }
        }
    };

    // Global error handler
    window.addEventListener('error', function(event) {
        logger.error('Global error:', event.error);
        
        // Show user-friendly message in production
        if (isProduction && event.error) {
            // Could show toast notification
            // toast.error('Κάτι πήγε στραβά. Παρακαλώ ανανεώστε τη σελίδα.');
        }
    });

    // Unhandled promise rejection handler
    window.addEventListener('unhandledrejection', function(event) {
        logger.error('Unhandled promise rejection:', event.reason);
        
        if (isProduction) {
            // Could show user-friendly message
        }
    });

    // Export logger for use in other modules
    window.Logger = logger;

})();
