/* ============================================
   Real-time Spell Checker
   ============================================ */

(function() {
    'use strict';

    // Note: Browser's native spellcheck with lang="el" provides comprehensive Greek dictionary
    // Modern browsers (Chrome, Firefox, Edge) have extensive Greek word databases
    // This includes common words, proper nouns, technical terms, and conjugated forms
    
    // Additional Greek common words for fallback checking (if browser spellcheck is disabled)
    const GREEK_COMMON_WORDS = new Set([
        // Articles
        'ο', 'η', 'το', 'οι', 'τα', 'του', 'της', 'των', 'τον', 'την', 'τους', 'τις',
        // Prepositions
        'και', 'που', 'για', 'από', 'με', 'σε', 'προς', 'πάνω', 'κάτω', 'μέσα', 'έξω',
        // Verbs (common forms)
        'είναι', 'έχει', 'έχουν', 'ήταν', 'θα', 'να', 'έχω', 'έχεις', 'έχουμε', 'έχετε',
        'κάνω', 'κάνει', 'κάνουν', 'λέω', 'λέει', 'λένε', 'βλέπω', 'βλέπει', 'βλέπουν',
        'πάω', 'πάει', 'πάνε', 'έρχομαι', 'έρχεται', 'έρχονται', 'δίνω', 'δίνει', 'δίνουν',
        // Pronouns
        'αυτός', 'αυτή', 'αυτό', 'αυτοί', 'αυτές', 'εγώ', 'εσύ', 'εμείς', 'εσείς',
        'ένας', 'μία', 'ένα', 'μερικοί', 'μερικές', 'κάποιος', 'κάποια', 'κάποιο',
        // Adjectives/Adverbs
        'πολύ', 'πολλά', 'λίγο', 'λίγα', 'όλο', 'όλα', 'όλος', 'όλη', 'όλοι', 'όλες',
        'μεγάλος', 'μεγάλη', 'μεγάλο', 'μικρός', 'μικρή', 'μικρό', 'καλός', 'καλή', 'καλό',
        'κακός', 'κακή', 'κακό', 'νέος', 'νέα', 'νέο', 'παλιός', 'παλιά', 'παλιό',
        // Time/Place
        'σήμερα', 'χθες', 'αύριο', 'τώρα', 'τότε', 'μετά', 'πριν', 'αργότερα', 'νωρίτερα',
        'πάντα', 'ποτέ', 'συχνά', 'σπάνια', 'αργά', 'γρήγορα', 'εδώ', 'εκεί', 'πουθενά',
        'παντού', 'μέσα', 'έξω', 'πάνω', 'κάτω', 'μπροστά', 'πίσω', 'δεξιά', 'αριστερά',
        // Numbers
        'ένα', 'δύο', 'τρία', 'τέσσερα', 'πέντε', 'έξι', 'επτά', 'οκτώ', 'εννέα', 'δέκα',
        'πρώτος', 'πρώτη', 'πρώτο', 'δεύτερος', 'τρίτος', 'τελευταίος', 'τελευταία', 'τελευταίο'
    ]);

    // Common Greek patterns
    const GREEK_PATTERNS = {
        // Common endings
        endings: /[αεηιοωυάέήίόώύϊΐϋΰ]$/,
        // Common prefixes
        prefixes: /^(ανα|αντι|επι|υπο|προ|μετα|συν|δια|περ|κατα|παρα|απο|εκ|εν|συν)$/,
        // Common suffixes
        suffixes: /(ος|ης|ας|ης|α|η|ο|ες|οι|α|ια|ιο|ια|ια)$/
    };

    function initSpellChecker() {
        // Enable native browser spellcheck for all textareas and the title input
        const inputs = document.querySelectorAll('input[name="title"], textarea[name="summary"], textarea[name^="chapter_"]');
        
        inputs.forEach(input => {
            // Enable native spellcheck
            input.setAttribute('spellcheck', 'true');
            
            // Add visual feedback for misspelled words (only for textareas/longer inputs)
            if (input.tagName === 'TEXTAREA' || input.name === 'title') {
                setupSpellCheckFeedback(input);
            }
        });

        // Monitor dynamically added textareas
        const observer = new MutationObserver(function(mutations) {
            mutations.forEach(function(mutation) {
                mutation.addedNodes.forEach(function(node) {
                    if (node.nodeType === 1) {
                        const newTextareas = node.querySelectorAll ? 
                            node.querySelectorAll('textarea[name^="chapter_"]') : [];
                        newTextareas.forEach(textarea => {
                            textarea.setAttribute('spellcheck', 'true');
                            setupSpellCheckFeedback(textarea);
                        });
                    }
                });
            });
        });

        observer.observe(document.body, {
            childList: true,
            subtree: true
        });
    }

    function setupSpellCheckFeedback(textarea) {
        // Skip if already set up
        if (textarea.dataset.spellcheckSetup === 'true') return;
        textarea.dataset.spellcheckSetup = 'true';

        let spellCheckIndicator = null;

        textarea.addEventListener('input', function() {
            // Debounce spell check
            clearTimeout(textarea.spellCheckTimer);
            
            textarea.spellCheckTimer = setTimeout(() => {
                checkSpelling(textarea);
            }, 1000);
        });

        // Check on blur
        textarea.addEventListener('blur', function() {
            checkSpelling(textarea);
        });
    }

    function checkSpelling(textarea) {
        const text = textarea.value;
        if (!text || text.length < 5) { // Lower threshold for titles
            hideSpellCheckIndicator(textarea);
            textarea.style.borderColor = '';
            return;
        }

        // Run our Greek-aware check first
        const words = text.split(/\s+/);
        const errorCount = countPotentialMisspellings(words);
        
        if (errorCount > 0) {
            showSpellCheckIndicator(textarea, 'warnings', errorCount);
            textarea.style.borderColor = '#ef4444'; // Red border
        } else {
            // If our check passes, we still check if native spellcheck is on
            if ('spellcheck' in textarea && textarea.spellcheck) {
                showSpellCheckIndicator(textarea, 'enabled');
            } else {
                showSpellCheckIndicator(textarea, 'ok');
            }
            textarea.style.borderColor = '#22c55e'; // Green border
        }
    }

    function countPotentialMisspellings(words) {
        let count = 0;
        const hasAccentRegex = /[άέήίόώύΐΰ]/;
        
        for (const word of words) {
            const cleanWord = word.toLowerCase().replace(/[.,!?;:()\[\]{}'"]/g, '');
            if (cleanWord.length > 3 && !GREEK_COMMON_WORDS.has(cleanWord)) {
                const hasAccent = hasAccentRegex.test(cleanWord);
                const matchesPattern = GREEK_PATTERNS.endings.test(cleanWord) || 
                                     GREEK_PATTERNS.suffixes.test(cleanWord);
                
                if (!matchesPattern || (!hasAccent && cleanWord.length > 3)) {
                    count++;
                }
            }
        }
        return count;
    }

    function showSpellCheckIndicator(textarea, status, count = 0) {
        hideSpellCheckIndicator(textarea);

        const container = textarea.parentElement;
        if (!container) return;

        const indicator = document.createElement('div');
        indicator.className = 'spellcheck-indicator';
        indicator.style.cssText = `
            position: absolute;
            top: -25px;
            right: 0;
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 0.8em;
            pointer-events: auto;
            z-index: 100;
            display: flex;
            align-items: center;
            gap: 6px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            backdrop-filter: blur(4px);
            transition: all 0.3s ease;
        `;

        if (status === 'enabled') {
            indicator.style.background = 'rgba(34, 197, 94, 0.1)';
            indicator.style.color = '#22c55e';
            indicator.innerHTML = '✓ Ορθογραφία';
        } else if (status === 'ok') {
            indicator.style.background = 'rgba(34, 197, 94, 0.1)';
            indicator.style.color = '#22c55e';
            indicator.innerHTML = '✓ OK';
        } else if (status === 'warnings') {
            indicator.style.background = 'rgba(251, 191, 36, 0.9)';
            indicator.style.color = '#000';
            let html = `<span>⚠ ${count} λάθη</span>`;
            
            // AI Fix Button
            html += `<button type="button" class="ai-fix-btn" title="Πλήρης ορθογραφική διόρθωση μέσω AI" style="background: #a855f7; color: white; border: none; padding: 2px 8px; border-radius: 4px; cursor: pointer; font-weight: bold; margin-left: 5px; font-size: 0.9em; box-shadow: 0 1px 3px rgba(0,0,0,0.2);">
                     ✨ AI Διόρθωση
                     </button>`;
            
            indicator.innerHTML = html;

            // Click listener for AI Fix
            const aiFixBtn = indicator.querySelector('.ai-fix-btn');
            if (aiFixBtn) {
                aiFixBtn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    applyAISpellCheck(textarea, indicator);
                });
            }
        }

        container.style.position = 'relative';
        container.appendChild(indicator);
        
        // Auto-hide after 5 seconds if no suggestions
        if (suggestions.length === 0) {
            setTimeout(() => {
                if (indicator.parentElement) {
                    indicator.style.opacity = '0';
                    setTimeout(() => indicator.remove(), 500);
                }
            }, 3000);
        }
    }

    function hideSpellCheckIndicator(textarea) {
        const indicator = textarea.parentElement?.querySelector('.spellcheck-indicator');
        if (indicator) {
            indicator.remove();
        }
    }

    // Add spellcheck toggle button
    function addSpellCheckToggle() {
        if (document.getElementById('spellcheck-toggle')) return;

        const summarySection = document.querySelector('.ai-assistance-container');
        if (!summarySection) return;

        const toggleContainer = document.createElement('div');
        toggleContainer.className = 'spellcheck-toggle';
        toggleContainer.style.cssText = 'margin-bottom: 10px; display: flex; align-items: center; gap: 8px;';
        
        toggleContainer.innerHTML = `
            <label style="display: flex; align-items: center; gap: 8px; cursor: pointer; font-size: 0.9em; color: var(--color-text-secondary);">
                <input type="checkbox" id="spellcheck-toggle" checked style="cursor: pointer;">
                <span>✏️ Real-time ορθογραφικός έλεγχος (υποστηρίζει όλες τις ελληνικές λέξεις)</span>
            </label>
        `;

        summarySection.insertBefore(toggleContainer, summarySection.firstChild);

        // Toggle handler
        const toggle = document.getElementById('spellcheck-toggle');
        toggle.addEventListener('change', function(e) {
            const inputs = document.querySelectorAll('input[name="title"], textarea[name="summary"], textarea[name^="chapter_"]');
            inputs.forEach(input => {
                input.setAttribute('spellcheck', e.target.checked ? 'true' : 'false');
            });
            
            if (e.target.checked) {
                showNotification('Ορθογραφικός έλεγχος ενεργοποιήθηκε!', 'success');
            } else {
                showNotification('Ορθογραφικός έλεγχος απενεργοποιήθηκε.', 'info');
            }
        });
    }

    function applyAISpellCheck(textarea, indicator) {
        const text = textarea.value;
        const aiBtn = indicator.querySelector('.ai-fix-btn');
        if (!aiBtn) return;

        // Loading state
        const originalText = aiBtn.innerHTML;
        aiBtn.disabled = true;
        aiBtn.innerHTML = '<span class="loading-spinner" style="width: 12px; height: 12px; border-width: 2px; margin-right: 4px;"></span> Σκέφτομαι...';

        const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') || '';

        fetch('/ai_suggestion', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken
            },
            body: JSON.stringify({
                text: text,
                type: 'spellcheck',
                target: textarea.name
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success && data.suggestion) {
                textarea.value = data.suggestion;
                textarea.dispatchEvent(new Event('input'));
                showNotification('✨ Η ορθογραφία διορθώθηκε μέσω AI!', 'success');
                indicator.remove();
            } else {
                throw new Error(data.error || 'Αποτυχία διόρθωσης');
            }
        })
        .catch(error => {
            console.error('AI Spellcheck Error:', error);
            aiBtn.disabled = false;
            aiBtn.innerHTML = '❌ Σφάλμα';
            setTimeout(() => { aiBtn.innerHTML = originalText; }, 2000);
            showNotification('Σφάλμα AI: ' + error.message, 'error');
        });
    }

    function showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 12px 20px;
            background: ${type === 'success' ? '#22c55e' : '#a855f7'};
            color: white;
            border-radius: 8px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.2);
            z-index: 10000;
            animation: slideInRight 0.3s ease-out;
        `;
        notification.textContent = message;
        document.body.appendChild(notification);

        setTimeout(() => {
            notification.style.opacity = '0';
            notification.style.transition = 'opacity 0.3s';
            setTimeout(() => notification.remove(), 300);
        }, 3000);
    }

    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function() {
            initSpellChecker();
            addSpellCheckToggle();
        });
    } else {
        initSpellChecker();
        addSpellCheckToggle();
    }

})();
