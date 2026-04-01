/* theme.js - Theme management */

(function() {
  'use strict';

  function initTheme() {
    const toggleBtn = document.getElementById('theme-toggle');

    // Theme already applied by inline script in head, just sync button
    const currentTheme = document.body.classList.contains('dark') ? 'dark' : 'light';
    
    // Update button icons based on current theme
    if (toggleBtn) {
      const icon = toggleBtn.querySelector('i');
      if (icon) {
        if (currentTheme === 'dark') {
          icon.className = 'fas fa-sun';
        } else {
          icon.className = 'fas fa-moon';
        }
      }
    }

    function toggleTheme() {
      const currentTheme = document.body.classList.contains('dark') ? 'dark' : 'light';
      const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
      
      // Save to localStorage FIRST (before any DOM changes)
      try {
        localStorage.setItem('theme', newTheme);
      } catch(e) {
        if (window.Logger) window.Logger.error('Failed to save theme to localStorage:', e);
      }
      
      // Smooth transition
      document.body.style.transition = 'background-color 0.3s ease, color 0.3s ease';
      document.body.classList.remove(currentTheme);
      document.body.classList.add(newTheme);
      
      // Update html element class for consistency
      document.documentElement.classList.remove(currentTheme);
      document.documentElement.classList.add(newTheme);

      // Update button icons with animation
      if (toggleBtn) {
        const icon = toggleBtn.querySelector('i');
        if (icon) {
          toggleBtn.style.transform = 'rotate(360deg)';
          toggleBtn.style.transition = 'transform 0.5s ease';
          if (newTheme === 'dark') {
            icon.className = 'fas fa-sun';
          } else {
            icon.className = 'fas fa-moon';
          }
          setTimeout(() => {
            toggleBtn.style.transform = 'rotate(0deg)';
          }, 500);
        }
      }
      
      // Update html data attribute for CSS variables
      document.documentElement.setAttribute('data-theme', newTheme);

      // Update server session via AJAX
      const csrfTokenMeta = document.querySelector('meta[name="csrf-token"]');
      if (csrfTokenMeta) {
        const csrfToken = csrfTokenMeta.getAttribute('content') || '';
        fetch('/toggle_theme', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': csrfToken
          },
          body: JSON.stringify({ theme: newTheme }),
          credentials: 'same-origin'
        }).catch(error => {
          if (window.Logger) window.Logger.error('Error updating theme on server:', error);
        });
      }
    }

    if (toggleBtn) {
      toggleBtn.addEventListener('click', toggleTheme);
    }
  }

  // Initialize when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initTheme);
  } else {
    initTheme();
  }

})();
