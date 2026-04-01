/* user-interactions.js - Follow/Unfollow and user interaction functionality */

(function() {
  'use strict';

  // Follow/Unfollow/Remove functionality
  function handleFollowAction(button, form) {
    const username = form.getAttribute('data-username');
    const action = form.getAttribute('data-action');
    const originalText = button.textContent;

    if (!username || !action) {
      if (window.Logger) window.Logger.error('Missing username or action data attributes');
      if (window.showNotification) {
        window.showNotification('Σφάλμα: Δεν βρέθηκαν τα απαραίτητα δεδομένα', 'error');
      }
      return;
    }

    // Check if user is logged in
    if (window.current_user === 'null' || window.current_user === 'None') {
      if (window.Logger) window.Logger.error('User not logged in');
      if (window.showNotification) {
        window.showNotification('Πρέπει να συνδεθείτε για να ακολουθήσετε χρήστες', 'error');
      }
      return;
    }

    // Show loading state with better visual feedback
    const originalHTML = button.innerHTML;
    button.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Επεξεργασία...';
    button.disabled = true;
    button.style.opacity = '0.7';
    button.style.cursor = 'wait';

    // Determine the correct endpoint based on action
    let endpoint;
    if (action === 'follow') {
      endpoint = '/follow/';
    } else if (action === 'unfollow') {
      // No confirmation needed 
      endpoint = '/unfollow/';
    } else if (action === 'remove') {
      endpoint = '/remove_follower/';
    } else {
      if (window.Logger) window.Logger.error('Unknown action:', action);
      if (window.showNotification) {
        window.showNotification('Σφάλμα: Άγνωστη ενέργεια', 'error');
      }
      button.textContent = originalText;
      button.disabled = false;
      return;
    }

    const url = endpoint + encodeURIComponent(username);

    const csrfTokenMeta = document.querySelector('meta[name="csrf-token"]');
    const headers = {
      'X-Requested-With': 'XMLHttpRequest',
      'X-CSRFToken': csrfTokenMeta ? (csrfTokenMeta.getAttribute('content') || '') : ''
    };

    fetch(url, {
      method: 'POST',
      headers: headers,
      credentials: 'same-origin'
    })
    .then(async response => {
      let data;
      try {
        data = await response.json();
      } catch (e) {
        throw new Error(`Σφάλμα: Η απάντηση του διακομιστή δεν είναι έγκυρη (Status: ${response.status})`);
      }
      
      if (!response.ok) {
        const errorMessage = data && data.error ? data.error : `HTTP error! status: ${response.status}`;
        throw new Error(errorMessage);
      }
      return data;
    })
    .then(data => {
      if (data.success) {
        // Update button text and attributes based on action
        if (data.action === 'followed') {
          button.innerHTML = '<i class="fas fa-user-check"></i> Ακολουθείτε';
          button.classList.remove('follow');
          button.classList.add('unfollow');
          form.setAttribute('data-action', 'unfollow');
          // Update followers count if element exists (on profile page)
          if (data.followers_count !== undefined) {
            const stats = document.querySelectorAll('.stat');
            stats.forEach(stat => {
              const label = stat.querySelector('.stat-label');
              if (label && label.textContent.includes('ΑΚΟΛΟΥΘΟΙ')) {
                const countElement = stat.querySelector('.stat-number');
                if (countElement) {
                  countElement.textContent = data.followers_count;
                }
              }
            });
          }
          // Update following count on your own profile when you follow someone
          const profileUsername = document.querySelector('.profile-username');
          if (profileUsername && window.current_user && profileUsername.textContent.trim() === window.current_user) {
            const stats = document.querySelectorAll('.stat');
            stats.forEach(stat => {
              const label = stat.querySelector('.stat-label');
              if (label && label.textContent.includes('ΑΚΟΛΟΥΘΕΙ')) {
                const countElement = stat.querySelector('.stat-number');
                if (countElement) {
                  const currentCount = parseInt(countElement.textContent) || 0;
                  countElement.textContent = currentCount + 1;
                }
              }
            });
          }
        } else if (data.action === 'unfollowed') {
          // Check if we're on the following page - if so, remove the item
          const followingItem = button.closest('.following-item');
          if (followingItem) {
            // Remove from following list with animation
            followingItem.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
            followingItem.style.opacity = '0';
            followingItem.style.transform = 'translateX(-20px)';
            setTimeout(() => {
              followingItem.remove();
              // Update following count in header
              const followingCountElement = document.querySelector('.following-count .count-number');
              if (followingCountElement) {
                const currentCount = parseInt(followingCountElement.textContent) || 0;
                followingCountElement.textContent = Math.max(0, currentCount - 1);
              }
              // If no more items, show empty state
              const followingList = document.querySelector('.following-list');
              if (followingList && followingList.children.length === 0) {
                window.location.reload(); // Reload to show empty state
              }
            }, 300);
          } else {
            // Not on following page - just update button
            button.innerHTML = '<i class="fas fa-user-plus"></i> Ακολούθησε';
            button.classList.remove('unfollow');
            button.classList.add('follow');
            form.setAttribute('data-action', 'follow');
            // Update following count on your own profile when you unfollow someone
            const profileUsername = document.querySelector('.profile-username');
            if (profileUsername && window.current_user && profileUsername.textContent.trim() === window.current_user) {
              const stats = document.querySelectorAll('.stat');
              stats.forEach(stat => {
                const label = stat.querySelector('.stat-label');
                if (label && label.textContent.includes('ΑΚΟΛΟΥΘΕΙ')) {
                  const countElement = stat.querySelector('.stat-number');
                  if (countElement) {
                    const currentCount = parseInt(countElement.textContent) || 0;
                    countElement.textContent = Math.max(0, currentCount - 1);
                  }
                }
              });
            }
          }
          // Update followers count if element exists (on profile page)
          if (data.followers_count !== undefined) {
            const stats = document.querySelectorAll('.stat');
            stats.forEach(stat => {
              const label = stat.querySelector('.stat-label');
              if (label && label.textContent.includes('ΑΚΟΛΟΥΘΟΙ')) {
                const countElement = stat.querySelector('.stat-number');
                if (countElement) {
                  countElement.textContent = data.followers_count;
                }
              }
            });
          }
        } else if (data.action === 'removed') {
          // Remove the user item from the list
          const userItem = button.closest('.user-item, .follower-item');
          if (userItem) {
            userItem.style.transition = 'opacity 0.3s ease';
            userItem.style.opacity = '0';
            setTimeout(() => {
              userItem.remove();
              // Update followers count
              const followersCountElement = document.querySelector('.followers-count .count-number');
              if (followersCountElement && data.followers_count !== undefined) {
                followersCountElement.textContent = data.followers_count;
              }
            }, 300);
          }
        }

        // Show success notification
        if (window.showNotification) {
          window.showNotification(data.message || 'Επιτυχής ενέργεια', 'success');
        }
      } else {
        // Show error
        if (window.showNotification) {
          window.showNotification(data.error || 'Σφάλμα κατά την εκτέλεση', 'error');
        }
        button.textContent = originalText;
      }
    })
    .catch(error => {
      if (window.Logger) window.Logger.error('Error:', error);
      if (window.showNotification) {
        // Remove "Error: " prefix from thrown error message if present
        const msg = error.message.replace(/^Error:\s*/, '');
        window.showNotification(msg || 'Σφάλμα σύνδεσης με τον διακομιστή', 'error');
      }
      button.innerHTML = originalHTML;
    })
    .finally(() => {
      button.disabled = false;
      button.style.opacity = '1';
      button.style.cursor = 'pointer';
    });
  }

  // Remove follower functionality
  function handleRemoveFollower(form, button, userItem) {
    const formData = new FormData(form);
    const originalHTMLRemove = button.innerHTML;

    // Show loading state with better visual feedback
    button.innerHTML = '<span style="opacity: 0.7;">⏳</span> <span>Επεξεργασία...</span>';
    button.disabled = true;
    button.style.opacity = '0.7';
    button.style.cursor = 'wait';

    fetch(form.action, {
      method: 'POST',
      body: formData,
      headers: {
        'X-Requested-With': 'XMLHttpRequest'
      }
    })
    .then(response => response.json())
    .then(data => {
      if (data.success) {
        // Remove the user item from the list
        if (userItem) {
          userItem.remove();
        }

        // Update followers count if element exists
        const followersCountElement = document.querySelector('.followers-count .count-number');
        if (followersCountElement && data.followers_count !== undefined) {
          followersCountElement.textContent = data.followers_count;
        }

        if (window.showNotification) {
          window.showNotification(data.message, 'success');
        }
      } else {
        if (window.showNotification) {
          window.showNotification(data.error, 'error');
        }
        button.innerHTML = originalHTMLRemove;
      }
    })
    .catch(error => {
      if (window.Logger) window.Logger.error('Error:', error);
      if (window.showNotification) {
        window.showNotification('Σφάλμα σύνδεσης', 'error');
      }
      button.innerHTML = originalHTMLRemove;
    })
    .finally(() => {
      button.disabled = false;
      button.style.opacity = '1';
      button.style.cursor = 'pointer';
    });

    return false; // Prevent form submission
  }

  function initUserInteractions() {
    // Simple event delegation for follow buttons
    document.addEventListener('click', (e) => {
      const button = e.target.closest('button');
      let form = button?.closest('.follow-form');
      if (!form && button?.classList.contains('follow-form')) {
        form = button;
      }
      if (button && form) {
        e.preventDefault();
        e.stopPropagation();
        handleFollowAction(button, form);
      }
    });

    // Prevent follow forms from submitting
    document.addEventListener('submit', (e) => {
      if (e.target.classList.contains('follow-form')) {
        e.preventDefault();
      }
    });

    // Event delegation for remove follower forms
    document.addEventListener('submit', (e) => {
      const form = e.target;

      // Handle remove follower forms
      if (form.classList.contains('remove-follower-form')) {
        const button = form.querySelector('button[type="submit"]');
        const userItem = form.closest('.user-item, .follower-item');
        if (button && userItem) {
          e.preventDefault();
          handleRemoveFollower(form, button, userItem);
        }
      }
    });

  }

  // Initialize when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initUserInteractions);
  } else {
    initUserInteractions();
  }

})();
