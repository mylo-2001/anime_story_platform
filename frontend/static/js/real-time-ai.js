/* ============================================
   Real-time AI Suggestions
   ============================================ */

(function() {
    'use strict';

    // Configuration
    const CONFIG = {
        DEBOUNCE_DELAY: 3000, // 3 seconds after user stops typing
        MIN_TEXT_LENGTH: 50,  // Minimum characters for suggestions
        AUTO_IMPROVE_ENABLED: false, // Can be toggled by user
        SUGGESTION_TYPES: ['improve', 'expand'] // Types to suggest
    };

    let debounceTimers = new Map();
    let isProcessing = false;

    function initRealTimeAI() {
        // Only enable on new_story page
        if (!document.querySelector('[name="summary"]') && !document.querySelector('[name^="chapter_"]')) {
            return;
        }

        // Add toggle button for auto-improve
        addAutoImproveToggle();

        // Monitor all textareas (summary and chapters)
        const textareas = document.querySelectorAll('textarea[name="summary"], textarea[name^="chapter_"]');
        
        textareas.forEach(textarea => {
            setupRealTimeMonitoring(textarea);
        });

        // Monitor dynamically added chapters
        const observer = new MutationObserver(function(mutations) {
            mutations.forEach(function(mutation) {
                mutation.addedNodes.forEach(function(node) {
                    if (node.nodeType === 1) { // Element node
                        const newTextareas = node.querySelectorAll ? 
                            node.querySelectorAll('textarea[name^="chapter_"]') : [];
                        newTextareas.forEach(textarea => {
                            setupRealTimeMonitoring(textarea);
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

    function addAutoImproveToggle() {
        // Check if toggle already exists
        if (document.getElementById('auto-improve-toggle')) return;

        const summarySection = document.querySelector('.ai-assistance-container');
        if (!summarySection) return;

        const toggleContainer = document.createElement('div');
        toggleContainer.className = 'auto-improve-toggle';
        toggleContainer.style.cssText = 'margin-bottom: 10px; display: flex; align-items: center; gap: 8px;';
        
        toggleContainer.innerHTML = `
            <label style="display: flex; align-items: center; gap: 8px; cursor: pointer; font-size: 0.9em; color: var(--color-text-secondary);">
                <input type="checkbox" id="auto-improve-toggle" style="cursor: pointer;">
                <span>🤖 Real-time AI βελτίωση (ενεργοποιείται μετά από 3 δευτερόλεπτα αδράνειας)</span>
            </label>
        `;

        summarySection.insertBefore(toggleContainer, summarySection.firstChild);

        // Toggle handler
        document.getElementById('auto-improve-toggle').addEventListener('change', function(e) {
            CONFIG.AUTO_IMPROVE_ENABLED = e.target.checked;
            if (CONFIG.AUTO_IMPROVE_ENABLED) {
                showNotification('Real-time AI βελτίωση ενεργοποιήθηκε!', 'info');
            } else {
                showNotification('Real-time AI βελτίωση απενεργοποιήθηκε.', 'info');
            }
        });
    }

    function setupRealTimeMonitoring(textarea) {
        // Skip if already monitored
        if (textarea.dataset.realtimeMonitored === 'true') return;
        textarea.dataset.realtimeMonitored = 'true';

        let lastValue = textarea.value;
        let suggestionIndicator = null;

        textarea.addEventListener('input', function() {
            const currentValue = textarea.value.trim();
            
            // Clear previous timer
            if (debounceTimers.has(textarea)) {
                clearTimeout(debounceTimers.get(textarea));
            }

            // Remove suggestion indicator if text changed significantly
            if (currentValue !== lastValue && suggestionIndicator) {
                suggestionIndicator.remove();
                suggestionIndicator = null;
            }

            // Only suggest if auto-improve is enabled and text is long enough
            if (!CONFIG.AUTO_IMPROVE_ENABLED || currentValue.length < CONFIG.MIN_TEXT_LENGTH) {
                return;
            }

            // Show typing indicator
            showTypingIndicator(textarea);

            // Set new timer
            const timer = setTimeout(() => {
                if (textarea.value.trim().length >= CONFIG.MIN_TEXT_LENGTH && 
                    textarea.value.trim() === currentValue && 
                    !isProcessing) {
                    suggestImprovement(textarea, currentValue);
                }
            }, CONFIG.DEBOUNCE_DELAY);

            debounceTimers.set(textarea, timer);
            lastValue = currentValue;
        });

        // Clear timer on blur
        textarea.addEventListener('blur', function() {
            if (debounceTimers.has(textarea)) {
                clearTimeout(debounceTimers.get(textarea));
                debounceTimers.delete(textarea);
            }
            hideTypingIndicator(textarea);
        });
    }

    function showTypingIndicator(textarea) {
        // Remove existing indicator
        hideTypingIndicator(textarea);

        const indicator = document.createElement('div');
        indicator.className = 'typing-indicator';
        indicator.style.cssText = `
            position: absolute;
            top: 5px;
            right: 5px;
            background: rgba(168, 85, 247, 0.1);
            color: #a855f7;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 0.75em;
            pointer-events: none;
            z-index: 10;
        `;
        indicator.textContent = '⌨️ Γράφετε...';
        
        const container = textarea.parentElement;
        if (container) {
            container.style.position = 'relative';
            container.appendChild(indicator);
        }
    }

    function hideTypingIndicator(textarea) {
        const indicator = textarea.parentElement?.querySelector('.typing-indicator');
        if (indicator) {
            indicator.remove();
        }
    }

    function suggestImprovement(textarea, text) {
        if (isProcessing) return;
        isProcessing = true;

        const targetName = textarea.getAttribute('name');
        const isSummary = (targetName === 'summary');

        // Show processing indicator
        hideTypingIndicator(textarea);
        const processingIndicator = document.createElement('div');
        processingIndicator.className = 'ai-processing-indicator';
        processingIndicator.style.cssText = `
            position: absolute;
            top: 5px;
            right: 5px;
            background: rgba(168, 85, 247, 0.2);
            color: #a855f7;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 0.75em;
            display: flex;
            align-items: center;
            gap: 6px;
            pointer-events: none;
            z-index: 10;
        `;
        processingIndicator.innerHTML = '<span class="loading-spinner" style="width: 12px; height: 12px; border-width: 2px;"></span> <span>🤖 AI σκέφτεται...</span>';
        
        const container = textarea.parentElement;
        if (container) {
            container.style.position = 'relative';
            container.appendChild(processingIndicator);
        }

        // Get previous chapters if it's a chapter
        const previousChapters = [];
        if (targetName.startsWith('chapter_')) {
            const currentChapterNum = parseInt(targetName.match(/chapter_(\d+)_content/)?.[1] || '0');
            for (let i = 1; i < currentChapterNum; i++) {
                const prevChapterTextarea = document.querySelector(`[name="chapter_${i}_content"]`);
                const prevChapterTitle = document.querySelector(`[name="chapter_${i}_title"]`);
                if (prevChapterTextarea && prevChapterTextarea.value.trim()) {
                    previousChapters.push({
                        number: i,
                        title: prevChapterTitle ? prevChapterTitle.value.trim() : `Κεφάλαιο ${i}`,
                        content: prevChapterTextarea.value.trim()
                    });
                }
            }
        }

        const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') || '';

        fetch('/ai_suggestion', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken
            },
            credentials: 'same-origin',
            body: JSON.stringify({
                text: text,
                type: 'improve', // Always use 'improve' for real-time
                target: targetName,
                previous_chapters: previousChapters
            })
        })
        .then(response => response.json())
        .then(data => {
            processingIndicator.remove();
            isProcessing = false;

            if (data.success && data.suggestion) {
                showSuggestionBanner(textarea, data.suggestion, targetName);
            }
        })
        .catch(error => {
            processingIndicator.remove();
            isProcessing = false;
            if (window.Logger) window.Logger.error('Real-time AI error:', error);
        });
    }

    function showSuggestionBanner(textarea, suggestion, targetName) {
        // Remove existing banner
        const existingBanner = textarea.parentElement?.querySelector('.realtime-suggestion-banner');
        if (existingBanner) {
            existingBanner.remove();
        }

        const banner = document.createElement('div');
        banner.className = 'realtime-suggestion-banner';
        banner.style.cssText = `
            margin-top: 10px;
            padding: 12px;
            background: linear-gradient(135deg, rgba(168, 85, 247, 0.1) 0%, rgba(124, 58, 237, 0.1) 100%);
            border: 2px solid rgba(168, 85, 247, 0.3);
            border-radius: 8px;
            animation: slideDown 0.3s ease-out;
        `;

        banner.innerHTML = `
            <div style="display: flex; justify-content: space-between; align-items: start; gap: 10px; margin-bottom: 8px;">
                <div style="display: flex; align-items: center; gap: 8px; color: #a855f7; font-weight: 600;">
                    <span>✨</span>
                    <span>AI Πρόταση Βελτίωσης</span>
                </div>
                <button class="close-suggestion-btn" style="
                    background: none;
                    border: none;
                    color: var(--color-text-secondary);
                    cursor: pointer;
                    font-size: 1.2em;
                    padding: 0;
                    width: 24px;
                    height: 24px;
                    display: flex;
                    align-items: center;
                    justify-content: center;
                ">×</button>
            </div>
            <div style="color: var(--color-text-primary); margin-bottom: 10px; line-height: 1.5;">
                ${escapeHtml(suggestion.substring(0, 200))}${suggestion.length > 200 ? '...' : ''}
            </div>
            <div style="display: flex; gap: 8px;">
                <button class="apply-realtime-suggestion" style="
                    padding: 6px 16px;
                    background: linear-gradient(135deg, #a855f7 0%, #7c3aed 100%);
                    color: white;
                    border: none;
                    border-radius: 6px;
                    cursor: pointer;
                    font-weight: 600;
                    font-size: 0.9em;
                    transition: transform 0.2s;
                ">✅ Εφαρμογή</button>
                <button class="dismiss-realtime-suggestion" style="
                    padding: 6px 16px;
                    background: rgba(168, 85, 247, 0.1);
                    color: var(--color-text-primary);
                    border: 2px solid rgba(168, 85, 247, 0.3);
                    border-radius: 6px;
                    cursor: pointer;
                    font-weight: 600;
                    font-size: 0.9em;
                ">✖️ Απόρριψη</button>
            </div>
        `;

        const container = textarea.parentElement;
        if (container) {
            container.appendChild(banner);

            // Apply button
            banner.querySelector('.apply-realtime-suggestion').addEventListener('click', () => {
                textarea.value = suggestion;
                banner.remove();
                showNotification('Η πρόταση AI εφαρμόστηκε!', 'success');
            });

            // Dismiss button
            banner.querySelector('.dismiss-realtime-suggestion').addEventListener('click', () => {
                banner.remove();
            });

            // Close button
            banner.querySelector('.close-suggestion-btn').addEventListener('click', () => {
                banner.remove();
            });

            // Auto-dismiss after 30 seconds
            setTimeout(() => {
                if (banner.parentElement) {
                    banner.style.opacity = '0';
                    banner.style.transition = 'opacity 0.5s';
                    setTimeout(() => banner.remove(), 500);
                }
            }, 30000);
        }
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function showNotification(message, type = 'info') {
        // Simple notification (can be enhanced)
        const notification = document.createElement('div');
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 12px 20px;
            background: ${type === 'success' ? '#10b981' : '#a855f7'};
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
        document.addEventListener('DOMContentLoaded', initRealTimeAI);
    } else {
        initRealTimeAI();
    }

    // Export config for external control
    window.RealTimeAI = {
        config: CONFIG,
        enable: () => { CONFIG.AUTO_IMPROVE_ENABLED = true; },
        disable: () => { CONFIG.AUTO_IMPROVE_ENABLED = false; }
    };

})();
