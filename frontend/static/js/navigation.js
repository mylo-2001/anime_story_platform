/* navigation.js - Navigation dropdowns, hamburger menu, keyboard navigation */

(function() {
  'use strict';

  /* ========== Hamburger menu (<=768px) ========== */
  function initHamburgerMenu() {
    const hamburgerBtn = document.getElementById('nav-hamburger-btn');
    const mobilePanel = document.getElementById('nav-mobile-panel');
    const overlay = document.getElementById('nav-mobile-overlay');
    const closeBtn = document.getElementById('nav-mobile-close-btn');
    const sectionToggles = mobilePanel ? mobilePanel.querySelectorAll('.nav-mobile-toggle') : [];
    const mobileNavMedia = window.matchMedia('(max-width: 768px) and (hover: none), (max-width: 768px) and (pointer: coarse)');

    if (!hamburgerBtn || !mobilePanel || !overlay) return;

    function isMobileNavMode() {
      return mobileNavMedia.matches;
    }

    function setSectionState(toggleBtn, shouldOpen) {
      const targetId = toggleBtn.getAttribute('aria-controls');
      const links = targetId ? mobilePanel.querySelector('#' + targetId) : null;
      if (!links) return;
      toggleBtn.setAttribute('aria-expanded', shouldOpen ? 'true' : 'false');
      links.hidden = !shouldOpen;
      links.setAttribute('aria-hidden', shouldOpen ? 'false' : 'true');
    }

    function openMenu() {
      if (!isMobileNavMode()) return;
      hamburgerBtn.setAttribute('aria-expanded', 'true');
      mobilePanel.setAttribute('aria-hidden', 'false');
      overlay.setAttribute('aria-hidden', 'false');
      document.body.style.overflow = 'hidden';
      mobilePanel.querySelector('.nav-mobile-toggle, a')?.focus();
    }

    function closeMenu(returnFocus = true) {
      hamburgerBtn.setAttribute('aria-expanded', 'false');
      mobilePanel.setAttribute('aria-hidden', 'true');
      overlay.setAttribute('aria-hidden', 'true');
      document.body.style.overflow = '';
      if (returnFocus) {
        hamburgerBtn.focus();
      }
    }

    function isOpen() {
      return hamburgerBtn.getAttribute('aria-expanded') === 'true';
    }

    hamburgerBtn.addEventListener('click', function() {
      if (!isMobileNavMode()) return;
      if (isOpen()) {
        closeMenu();
      } else {
        openMenu();
      }
    });

    overlay.addEventListener('click', function() {
      closeMenu();
    });

    if (closeBtn) {
      closeBtn.addEventListener('click', function() {
        closeMenu();
      });
    }

    mobilePanel.addEventListener('keydown', function(e) {
      if (e.key === 'Escape') {
        closeMenu();
      }
    });

    document.addEventListener('keydown', function(e) {
      if (e.key === 'Escape' && isOpen()) {
        closeMenu();
      }
    });

    function syncMobileState() {
      if (!isMobileNavMode() && isOpen()) {
        closeMenu(false);
      }
      if (!isMobileNavMode()) {
        hamburgerBtn.setAttribute('aria-expanded', 'false');
        mobilePanel.setAttribute('aria-hidden', 'true');
        overlay.setAttribute('aria-hidden', 'true');
      }
    }

    if (sectionToggles.length) {
      sectionToggles.forEach(function(toggleBtn, index) {
        const shouldOpenInitially = toggleBtn.getAttribute('aria-expanded') === 'true' || index === 0;
        setSectionState(toggleBtn, shouldOpenInitially);

        toggleBtn.addEventListener('click', function() {
          const isExpanded = this.getAttribute('aria-expanded') === 'true';
          sectionToggles.forEach(function(otherBtn) {
            if (otherBtn !== toggleBtn) {
              setSectionState(otherBtn, false);
            }
          });
          setSectionState(this, !isExpanded);
        });
      });
    }

    if (mobileNavMedia.addEventListener) {
      mobileNavMedia.addEventListener('change', syncMobileState);
    } else if (mobileNavMedia.addListener) {
      mobileNavMedia.addListener(syncMobileState);
    }

    window.addEventListener('resize', syncMobileState);
    syncMobileState();

    mobilePanel.querySelectorAll('a').forEach(function(link) {
      link.addEventListener('click', function() {
        closeMenu();
      });
    });
  }

  function toggleDropdown(label, dropdown, open = false) {
    const isExpanded = label.getAttribute('aria-expanded') === 'true';

    // Close all other dropdowns
    document.querySelectorAll('.nav-desktop .dropdown.show').forEach(openDropdown => {
      if (openDropdown !== dropdown) {
        openDropdown.classList.remove('show');
        const otherLabel = openDropdown.previousElementSibling;
        if (otherLabel) {
          otherLabel.setAttribute('aria-expanded', 'false');
        }
      }
    });

    // Toggle current
    if (isExpanded && !open) {
      dropdown.classList.remove('show');
      label.setAttribute('aria-expanded', 'false');
      label.focus();
    } else {
      dropdown.classList.add('show');
      label.setAttribute('aria-expanded', 'true');
    }
  }

  function initNavigation() {
    // Dropdown navigation toggle
    const groupLabels = document.querySelectorAll('.nav-desktop .group-label');

    groupLabels.forEach(label => {
      const dropdown = label.nextElementSibling;
      const links = dropdown ? dropdown.querySelectorAll('a') : [];
      const navGroup = label.parentElement;
      let isClickedOpen = false;
      let hideTimeout;

      // Click to toggle dropdown
      label.addEventListener('click', (e) => {
        e.preventDefault();
        e.stopPropagation();
        isClickedOpen = !isClickedOpen;
        // Mark as clicked-open for tracking
        if (isClickedOpen) {
          label.setAttribute('data-clicked-open', 'true');
        } else {
          label.removeAttribute('data-clicked-open');
        }
        toggleDropdown(label, dropdown, isClickedOpen);
      });

      // Keyboard activation: Enter or Space
      label.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          isClickedOpen = !isClickedOpen;
          // Mark as clicked-open for tracking
          if (isClickedOpen) {
            label.setAttribute('data-clicked-open', 'true');
          } else {
            label.removeAttribute('data-clicked-open');
          }
          toggleDropdown(label, dropdown, isClickedOpen);
        }
      });
      
      // Reset clicked state when dropdown closes
      const resetClickedState = () => {
        if (!dropdown.classList.contains('show')) {
          isClickedOpen = false;
        }
      };
      
      // Monitor dropdown visibility changes
      const observer = new MutationObserver(resetClickedState);
      if (dropdown) {
        observer.observe(dropdown, { attributes: true, attributeFilter: ['class'] });
      }

      // Arrow down to open and focus first link
      label.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowDown') {
          e.preventDefault();
          if (label.getAttribute('aria-expanded') !== 'true') {
            toggleDropdown(label, dropdown, true);
          }
          if (links.length > 0) {
            links[0].focus();
          }
        }
      });

      // Arrow up to open and focus last link
      label.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowUp') {
          e.preventDefault();
          if (label.getAttribute('aria-expanded') !== 'true') {
            toggleDropdown(label, dropdown, true);
          }
          if (links.length > 0) {
            links[links.length - 1].focus();
          }
        }
      });

      // Hover to show dropdown on mouse enter
      label.addEventListener('mouseenter', () => {
        // Check if clicked-open using data attribute as fallback
        const wasClickedOpen = label.hasAttribute('data-clicked-open') || isClickedOpen;
        if (!wasClickedOpen) {
          clearTimeout(hideTimeout);
          toggleDropdown(label, dropdown, true);
        }
      });

      // Hide dropdown on mouse leave only if not clicked open
      label.addEventListener('mouseleave', () => {
        const wasClickedOpen = label.hasAttribute('data-clicked-open') || isClickedOpen;
        if (!wasClickedOpen) {
          hideTimeout = setTimeout(() => {
            dropdown.classList.remove('show');
            label.setAttribute('aria-expanded', 'false');
          }, 100);
        }
      });

      // Keep dropdown open when mouse enters dropdown area
      dropdown.addEventListener('mouseenter', () => {
        clearTimeout(hideTimeout);
      });

      // Hide dropdown when mouse leaves dropdown area if not clicked open
      dropdown.addEventListener('mouseleave', () => {
        const wasClickedOpen = label.hasAttribute('data-clicked-open') || isClickedOpen;
        if (!wasClickedOpen) {
          hideTimeout = setTimeout(() => {
            dropdown.classList.remove('show');
            label.setAttribute('aria-expanded', 'false');
          }, 100);
        }
      });
    });

    // Close dropdowns when clicking outside
    document.addEventListener('click', (e) => {
      if (!e.target.closest('.nav-group')) {
        document.querySelectorAll('.nav-desktop .dropdown.show').forEach(dropdown => {
          dropdown.classList.remove('show');
          const label = dropdown.previousElementSibling;
          if (label) {
            label.setAttribute('aria-expanded', 'false');
            // Reset clicked state by removing data attribute if it exists
            label.removeAttribute('data-clicked-open');
            label.focus();
          }
        });
      }
    });

    // Enhanced keyboard navigation: Arrow keys within dropdowns
    document.addEventListener('keydown', (e) => {
      const activeElement = document.activeElement;
      const dropdown = activeElement.closest('.dropdown.show');
      if (!dropdown) return;

      const links = dropdown.querySelectorAll('a');
      const currentIndex = Array.from(links).indexOf(activeElement);

      if (e.key === 'Escape') {
        const label = dropdown.previousElementSibling;
        dropdown.classList.remove('show');
        if (label) {
          label.setAttribute('aria-expanded', 'false');
          label.focus();
        }
        return;
      }

      if (e.key === 'ArrowDown' && currentIndex < links.length - 1) {
        e.preventDefault();
        links[currentIndex + 1].focus();
      } else if (e.key === 'ArrowUp' && currentIndex > 0) {
        e.preventDefault();
        links[currentIndex - 1].focus();
      } else if ((e.key === 'Tab' && !e.shiftKey) && currentIndex === links.length - 1) {
        e.preventDefault();
        const label = dropdown.previousElementSibling;
        const currentGroup = dropdown.closest('.nav-group');
        const nextGroup = currentGroup ? currentGroup.nextElementSibling : null;
        dropdown.classList.remove('show');
        if (label) {
          label.setAttribute('aria-expanded', 'false');
        }
        if (nextGroup && nextGroup.classList.contains('nav-group')) {
          const nextLabel = nextGroup.querySelector('.group-label');
          if (nextLabel) {
            nextLabel.focus();
            return;
          }
        }
        const themeToggle = document.querySelector('.theme-toggle');
        if (themeToggle) {
          themeToggle.focus();
        } else {
          label.focus();
        }
      } else if (e.key === 'Tab' && e.shiftKey && currentIndex === 0) {
        e.preventDefault();
        const label = dropdown.previousElementSibling;
        dropdown.classList.remove('show');
        if (label) {
          label.setAttribute('aria-expanded', 'false');
          label.focus();
        }
      }
    });

    // Global Escape to close all dropdowns
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        document.querySelectorAll('.nav-desktop .dropdown.show').forEach(dropdown => {
          dropdown.classList.remove('show');
          const label = dropdown.previousElementSibling;
          if (label) {
            label.setAttribute('aria-expanded', 'false');
            label.focus();
          }
        });
      }
    });

    // Story Types Filtering Functionality (for story.html)
    const storyTypesContainer = document.querySelector('.story-types-container');
    if (storyTypesContainer) {
      const trigger = storyTypesContainer.querySelector('.types-trigger');
      const dropdown = storyTypesContainer.querySelector('.types-dropdown');
      const chevron = trigger ? trigger.querySelector('.fa-chevron-down') : null;
      const badges = dropdown ? dropdown.querySelectorAll('.type-badge.selectable') : [];
      const comments = document.querySelectorAll('.comment');

      if (trigger && dropdown) {
        // Toggle dropdown on trigger click
        trigger.addEventListener('click', (e) => {
          e.stopPropagation();
          dropdown.classList.toggle('show');
          if (chevron) {
            chevron.classList.toggle('fa-rotate-180');
          }
        });

        // Filter on badge click
        badges.forEach(badge => {
          badge.addEventListener('click', (e) => {
            e.stopPropagation();
            const selectedType = badge.dataset.type;

            // Toggle active class
            badges.forEach(b => b.classList.remove('active'));
            badge.classList.add('active');

            // Filter comments
            comments.forEach(comment => {
              if (selectedType === 'all' || comment.dataset.type === selectedType) {
                comment.style.display = 'block';
              } else {
                comment.style.display = 'none';
              }
            });

            // Close dropdown
            dropdown.classList.remove('show');
            if (chevron) {
              chevron.classList.remove('fa-rotate-180');
            }
          });
        });

        // Close dropdown on outside click
        document.addEventListener('click', (e) => {
          if (!storyTypesContainer.contains(e.target)) {
            dropdown.classList.remove('show');
            if (chevron) {
              chevron.classList.remove('fa-rotate-180');
            }
            badges.forEach(b => b.classList.remove('active'));
            comments.forEach(c => c.style.display = 'block');
          }
        });

        // Close on Escape
        document.addEventListener('keydown', (e) => {
          if (e.key === 'Escape' && dropdown.classList.contains('show')) {
            dropdown.classList.remove('show');
            if (chevron) {
              chevron.classList.remove('fa-rotate-180');
            }
          }
        });
      }
    }
  }

  // Initialize when DOM is ready
  function init() {
    initHamburgerMenu();
    initNavigation();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

})();
