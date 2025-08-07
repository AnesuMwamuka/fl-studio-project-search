// FL Studio Project Search - Custom JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    const tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    const popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });

    // Search form enhancements
    const searchForm = document.querySelector('#searchForm');
    if (searchForm) {
        const searchInput = searchForm.querySelector('input[name="q"]');
        if (searchInput) {
            // Add keyboard shortcuts
            searchInput.addEventListener('keydown', function(e) {
                if (e.ctrlKey && e.key === 'Enter') {
                    // Ctrl+Enter for advanced search
                    e.preventDefault();
                    window.location.href = '/search/advanced';
                }
            });

            // Add search suggestions (if implemented)
            searchInput.addEventListener('input', debounce(function() {
                const query = this.value.trim();
                if (query.length >= 2) {
                    // Could implement live search suggestions here
                    console.log('Search suggestions for:', query);
                }
            }, 300));
        }
    }

    // File path validation for similarity search
    const samplePathInput = document.querySelector('#samplePath');
    if (samplePathInput) {
        samplePathInput.addEventListener('blur', function() {
            const path = this.value.trim();
            if (path && !isValidFilePath(path)) {
                showValidationFeedback(this, 'Please enter a valid file path');
            } else {
                clearValidationFeedback(this);
            }
        });
    }

    // Progress bar animations
    const progressBars = document.querySelectorAll('.progress-bar');
    progressBars.forEach(function(bar) {
        const width = bar.style.width;
        bar.style.width = '0%';
        setTimeout(function() {
            bar.style.width = width;
        }, 500);
    });

    // Dynamic table sorting (if implemented)
    const sortableHeaders = document.querySelectorAll('.sortable');
    sortableHeaders.forEach(function(header) {
        header.style.cursor = 'pointer';
        header.addEventListener('click', function() {
            console.log('Sort by:', this.dataset.sort);
            // Implement sorting logic here
        });
    });

    // Copy to clipboard functionality
    window.copyToClipboard = function(text) {
        if (navigator.clipboard) {
            navigator.clipboard.writeText(text).then(function() {
                showToast('Copied to clipboard!', 'success');
            }).catch(function() {
                fallbackCopyToClipboard(text);
            });
        } else {
            fallbackCopyToClipboard(text);
        }
    };

    // Audio player controls (if audio previews are implemented)
    const audioPlayers = document.querySelectorAll('.audio-player');
    audioPlayers.forEach(function(player) {
        const playBtn = player.querySelector('.play-btn');
        const audio = player.querySelector('audio');
        
        if (playBtn && audio) {
            playBtn.addEventListener('click', function() {
                if (audio.paused) {
                    audio.play();
                    this.innerHTML = '<i data-feather="pause"></i>';
                } else {
                    audio.pause();
                    this.innerHTML = '<i data-feather="play"></i>';
                }
                feather.replace();
            });

            audio.addEventListener('ended', function() {
                playBtn.innerHTML = '<i data-feather="play"></i>';
                feather.replace();
            });
        }
    });
});

// Utility functions
function debounce(func, wait, immediate) {
    let timeout;
    return function executedFunction() {
        const context = this;
        const args = arguments;
        const later = function() {
            timeout = null;
            if (!immediate) func.apply(context, args);
        };
        const callNow = immediate && !timeout;
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
        if (callNow) func.apply(context, args);
    };
}

function isValidFilePath(path) {
    // Basic file path validation
    const windowsPath = /^[a-zA-Z]:\\(?:[^\\/:*?"<>|\r\n]+\\)*[^\\/:*?"<>|\r\n]*$/;
    const unixPath = /^\/(?:[^\/\0]+\/)*[^\/\0]*$/;
    const relativePath = /^\.\.?\/(?:[^\/\0]+\/)*[^\/\0]*$/;
    
    return windowsPath.test(path) || unixPath.test(path) || relativePath.test(path);
}

function showValidationFeedback(input, message) {
    input.classList.add('is-invalid');
    
    let feedback = input.parentNode.querySelector('.invalid-feedback');
    if (!feedback) {
        feedback = document.createElement('div');
        feedback.className = 'invalid-feedback';
        input.parentNode.appendChild(feedback);
    }
    feedback.textContent = message;
}

function clearValidationFeedback(input) {
    input.classList.remove('is-invalid');
    const feedback = input.parentNode.querySelector('.invalid-feedback');
    if (feedback) {
        feedback.remove();
    }
}

function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type} border-0 position-fixed top-0 end-0 m-3`;
    toast.setAttribute('role', 'alert');
    toast.style.zIndex = '9999';
    
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                <i data-feather="${getToastIcon(type)}" width="16" height="16" class="me-2"></i>
                ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    
    document.body.appendChild(toast);
    
    const bsToast = new bootstrap.Toast(toast);
    bsToast.show();
    
    // Replace feather icons
    feather.replace();
    
    // Remove toast element after it's hidden
    toast.addEventListener('hidden.bs.toast', function() {
        if (document.body.contains(toast)) {
            document.body.removeChild(toast);
        }
    });
}

function getToastIcon(type) {
    const icons = {
        'success': 'check',
        'error': 'x',
        'warning': 'alert-triangle',
        'info': 'info'
    };
    return icons[type] || 'info';
}

function fallbackCopyToClipboard(text) {
    const textArea = document.createElement('textarea');
    textArea.value = text;
    textArea.style.position = 'fixed';
    textArea.style.left = '-999999px';
    textArea.style.top = '-999999px';
    document.body.appendChild(textArea);
    textArea.focus();
    textArea.select();
    
    try {
        document.execCommand('copy');
        showToast('Copied to clipboard!', 'success');
    } catch (err) {
        showToast('Failed to copy to clipboard', 'error');
    }
    
    document.body.removeChild(textArea);
}

// Search enhancement functions
function performAdvancedSearch() {
    // Could implement advanced search modal or page
    console.log('Advanced search requested');
}

function clearSearchHistory() {
    localStorage.removeItem('flp_search_history');
    showToast('Search history cleared', 'info');
}

// Audio similarity search helpers
function validateAudioFile(file) {
    const validTypes = ['audio/wav', 'audio/mp3', 'audio/mpeg', 'audio/flac'];
    const maxSize = 50 * 1024 * 1024; // 50MB
    
    if (!validTypes.includes(file.type)) {
        return { valid: false, message: 'Please select a valid audio file (WAV, MP3, FLAC)' };
    }
    
    if (file.size > maxSize) {
        return { valid: false, message: 'File size must be less than 50MB' };
    }
    
    return { valid: true };
}

// Export functions for global use
window.FLPSearch = {
    copyToClipboard,
    showToast,
    validateAudioFile,
    performAdvancedSearch,
    clearSearchHistory
};
