/* ai-features.js - AI suggestion features */

(function() {
  'use strict';

  // AI button disable function
  function disableAIButtons(disabled) {
    const aiButtons = document.querySelectorAll('.ai-btn');
    aiButtons.forEach(btn => {
      btn.disabled = disabled;
    });
  }

  // AI Assistance functionality for append story page
  function initAIFeatures() {
    const newContentTextarea = document.getElementById('new_content');
    const aiSuggestionDivNew = document.getElementById('ai-suggestion-append');
    const suggestionTextDivNew = document.getElementById('suggestion-text-append');
    const applyBtnNew = document.getElementById('apply-suggestion-append');
    const dismissBtnNew = document.getElementById('dismiss-suggestion-append');

    if (newContentTextarea && aiSuggestionDivNew) {
      // AI button event listeners for append story
      document.getElementById('ai-continue-append')?.addEventListener('click', () => {
        requestAISuggestionNew('continue');
      });

      document.getElementById('ai-improve-append')?.addEventListener('click', () => {
        requestAISuggestionNew('improve');
      });

      document.getElementById('ai-expand-append')?.addEventListener('click', () => {
        requestAISuggestionNew('expand');
      });

      // Apply suggestion to textarea
      applyBtnNew?.addEventListener('click', () => {
        const suggestion = suggestionTextDivNew.textContent;
        if (suggestion) {
          const currentText = newContentTextarea.value;
          const cursorPosition = newContentTextarea.selectionStart;
          const textBefore = currentText.substring(0, cursorPosition);
          const textAfter = currentText.substring(cursorPosition);

          // Insert suggestion at cursor position
          newContentTextarea.value = textBefore + suggestion + textAfter;

          // Set cursor position after inserted text
          newContentTextarea.focus();
          newContentTextarea.setSelectionRange(
            cursorPosition + suggestion.length,
            cursorPosition + suggestion.length
          );

          hideAISuggestionNew();
        }
      });

      // Dismiss suggestion
      dismissBtnNew?.addEventListener('click', () => {
        hideAISuggestionNew();
      });

      function requestAISuggestionNew(type) {
        const currentText = newContentTextarea.value.trim();
        const storyId = newContentTextarea.dataset.storyId || '';

        if ((!currentText || currentText.length < 10) && !(type === 'continue' && storyId)) {
          alert('Παρακαλώ γράψτε τουλάχιστον 10 χαρακτήρες για να λάβετε πρόταση AI.');
          return;
        }

        // Check if user is logged in
        if (window.current_user === 'null') {
          alert('Πρέπει να συνδεθείτε για να χρησιμοποιήσετε την AI βοήθεια.');
          return;
        }

        // Disable AI buttons during request
        disableAIButtons(true);

        // Show loading state with better UI
        const loadingMessages = {
          'continue': '✨ Δημιουργία συνέχειας...',
          'improve': '🔧 Βελτίωση κειμένου...',
          'expand': '📖 Επέκταση περιεχομένου...'
        };
        showAISuggestionNew(loadingMessages[type] || '⏳ Αναζήτηση πρότασης AI...', type);

        // Make API request
        const csrfTokenMeta = document.querySelector('meta[name="csrf-token"]');
        const csrfToken = csrfTokenMeta ? (csrfTokenMeta.getAttribute('content') || '') : '';
        fetch('/ai_suggestion', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken
          },
          credentials: 'same-origin',
          body: JSON.stringify({
            text: currentText || 'Continue this story from the latest chapter.',
            type: type,
            story_id: storyId
          })
        })
        .then(async response => {
          const contentType = response.headers.get('content-type') || '';

          if (!response.ok) {
            if (contentType.includes('application/json')) {
              try {
                const errorData = await response.json();
                const errorMsg = errorData.error || `HTTP error! status: ${response.status}`;
                throw new Error(errorMsg);
              } catch (jsonError) {
                throw new Error(`HTTP error! status: ${response.status}`);
              }
            } else {
              throw new Error(`HTTP error! status: ${response.status} - Μη αναμενόμενη απάντηση από τον διακομιστή.`);
            }
          }

          if (!contentType.includes('application/json')) {
            throw new Error('Μη αναμενόμενη απάντηση από τον διακομιστή (όχι JSON).');
          }

          try {
            return await response.json();
          } catch (jsonParseError) {
            throw new Error('Σφάλμα κατά την επεξεργασία της απάντησης από τον διακομιστή.');
          }
        })
        .then(data => {
          if (data.success) {
            showAISuggestionNew(data.suggestion, type);
          } else {
            const errorMsg = data.error || 'Αποτυχία λήψης πρότασης AI';
            if (window.Logger) window.Logger.error('AI Error:', errorMsg);
            alert('Σφάλμα: ' + errorMsg);
            hideAISuggestionNew();
          }
        })
        .catch(error => {
          if (window.Logger) window.Logger.error('Network Error:', error);
          let errorMessage = 'Σφάλμα σύνδεσης με τον διακομιστή.';

          if (error.message.includes('Failed to fetch') || error.message.includes('NetworkError')) {
            errorMessage = 'Σφάλμα δικτύου. Ελέγξτε τη σύνδεσή σας στο διαδίκτυο.';
          } else if (error.message.includes('Unauthorized')) {
            errorMessage = 'Πρέπει να συνδεθείτε για να χρησιμοποιήσετε την AI βοήθεια.';
          } else if (error.message.includes('HTTP error! status: 500')) {
            errorMessage = 'Σφάλμα διακομιστή. Ίσως το GEMINI_API_KEY δεν είναι ρυθμισμένο.';
          } else if (error.message.includes('HTTP error! status: 401')) {
            errorMessage = 'Σφάλμα εξουσιοδότησης. Ελέγξτε το GEMINI_API_KEY.';
          }

          alert(errorMessage + '\n\nΛεπτομέρειες: ' + error.message);
          hideAISuggestionNew();
        })
        .finally(() => {
          disableAIButtons(false);
        });
      }

      function showAISuggestionNew(suggestion, type) {
        let typeText = '';
        let typeIcon = '';
        switch(type) {
          case 'continue':
            typeText = 'Συνέχεια';
            typeIcon = '✨';
            break;
          case 'improve':
            typeText = 'Βελτίωση';
            typeIcon = '🔧';
            break;
          case 'expand':
            typeText = 'Επέκταση';
            typeIcon = '📖';
            break;
          default:
            typeIcon = '💡';
        }

        // Add fade-in animation
        aiSuggestionDivNew.style.opacity = '0';
        aiSuggestionDivNew.style.display = 'block';
        suggestionTextDivNew.textContent = suggestion;
        
        // Trigger fade-in animation
        setTimeout(() => {
          aiSuggestionDivNew.style.transition = 'opacity 0.3s ease-in';
          aiSuggestionDivNew.style.opacity = '1';
        }, 10);

        // Scroll to suggestion if it's not visible
        setTimeout(() => {
          aiSuggestionDivNew.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }, 100);
      }

      function hideAISuggestionNew() {
        // Fade out animation
        aiSuggestionDivNew.style.transition = 'opacity 0.2s ease-out';
        aiSuggestionDivNew.style.opacity = '0';
        setTimeout(() => {
          aiSuggestionDivNew.style.display = 'none';
        }, 200);
      }
    }
  }

  // Initialize when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initAIFeatures);
  } else {
    initAIFeatures();
  }

})();
