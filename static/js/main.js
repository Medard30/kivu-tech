document.addEventListener('DOMContentLoaded', function() {
    initNavbarScroll();
    initMobileMenu();
    initCardAnimations();
    initVideoAutoScroll();
    initFeedbackWidget();
    initFeedbackStars();
});

function initNavbarScroll() {
    const navbar = document.getElementById('navbar');
    if (!navbar) return;

    function handleScroll() {
        if (window.scrollY > 50) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }
    }

    window.addEventListener('scroll', handleScroll);
    handleScroll();
}

function toggleMobileMenu() {
    const mobileNav = document.getElementById('mobileNav');
    if (mobileNav) {
        mobileNav.classList.toggle('active');
    }
}

function toggleLangDropdown() {
    const dropdown = document.getElementById('langDropdown');
    if (dropdown) {
        dropdown.classList.toggle('active');
    }
}

document.addEventListener('click', function(e) {
    const langDropdown = document.getElementById('langDropdown');
    const langDropdownBtn = e.target.closest('.lang-dropdown-btn');
    if (langDropdown && !langDropdownBtn && !e.target.closest('.lang-dropdown-menu')) {
        langDropdown.classList.remove('active');
    }
    
    const userDropdown = document.getElementById('userDropdown');
    const userDropdownBtn = e.target.closest('.user-dropdown-btn');
    if (userDropdown && !userDropdownBtn && !e.target.closest('.user-dropdown-menu')) {
        userDropdown.classList.remove('active');
    }
});

function toggleUserDropdown() {
    const dropdown = document.getElementById('userDropdown');
    if (dropdown) {
        dropdown.classList.toggle('active');
    }
    const langDropdown = document.getElementById('langDropdown');
    if (langDropdown) {
        langDropdown.classList.remove('active');
    }
}

function initMobileMenu() {
    const navLinks = document.querySelectorAll('.mobile-nav a');
    navLinks.forEach(link => {
        link.addEventListener('click', function() {
            const mobileNav = document.getElementById('mobileNav');
            if (mobileNav) {
                mobileNav.classList.remove('active');
            }
        });
    });
}

function initCardAnimations() {
    const cards = document.querySelectorAll('.card');
    
    if ('IntersectionObserver' in window) {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.style.opacity = '1';
                    entry.target.style.transform = 'translateY(0)';
                }
            });
        }, { threshold: 0.1 });

        cards.forEach((card, index) => {
            card.style.opacity = '0';
            card.style.transform = 'translateY(20px)';
            card.style.transition = `opacity 0.5s ease ${index * 0.1}s, transform 0.5s ease ${index * 0.1}s`;
            observer.observe(card);
        });
    }
}

function initVideoAutoScroll() {
    const videoPlayer = document.getElementById('video-player');
    
    if (videoPlayer && window.location.search.includes('lesson=')) {
        setTimeout(() => {
            videoPlayer.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }, 100);
    }
}

function setLang(lang) {
    fetch('/set-lang/' + lang)
        .then(() => location.reload());
}

function toggleTheme() {
    fetch('/toggle-theme')
        .then(() => location.reload());
}

function copyToClipboard(text) {
    navigator.clipboard.writeText(text || window.location.href).then(function() {
        showToast('Lien copie!');
    });
}

function showToast(message) {
    let toast = document.querySelector('.toast');
    if (!toast) {
        toast = document.createElement('div');
        toast.className = 'toast';
        toast.style.cssText = 'position:fixed;bottom:2rem;left:50%;transform:translateX(-50%);background:hsl(var(--card));border:1px solid hsl(var(--border));padding:0.75rem 1.5rem;border-radius:0.5rem;box-shadow:var(--shadow-lg);z-index:100;opacity:0;transition:opacity 0.3s';
        document.body.appendChild(toast);
    }
    
    toast.textContent = message;
    toast.style.opacity = '1';
    
    setTimeout(() => {
        toast.style.opacity = '0';
    }, 2000);
}

function shareOnTwitter(title) {
    const url = encodeURIComponent(window.location.href);
    const text = encodeURIComponent(title || document.title);
    window.open(`https://twitter.com/intent/tweet?text=${text}&url=${url}`, '_blank');
}

function shareOnFacebook() {
    const url = encodeURIComponent(window.location.href);
    window.open(`https://www.facebook.com/sharer/sharer.php?u=${url}`, '_blank');
}

function shareOnLinkedIn() {
    const url = encodeURIComponent(window.location.href);
    window.open(`https://www.linkedin.com/sharing/share-offsite/?url=${url}`, '_blank');
}

function initFeedbackWidget() {
    const widget = document.getElementById('feedbackWidget');
    if (!widget) return;
    
    let hasScrolledEnough = false;
    
    window.addEventListener('scroll', function() {
        if (window.scrollY > window.innerHeight * 0.5 && !hasScrolledEnough) {
            hasScrolledEnough = true;
            widget.style.display = 'block';
        }
    });
}

function toggleFeedback() {
    const panel = document.getElementById('feedbackPanel');
    if (panel) {
        panel.classList.toggle('active');
    }
}

function initFeedbackStars() {
    const starsContainer = document.getElementById('feedbackStars');
    const ratingInput = document.getElementById('ratingInput');
    
    if (!starsContainer || !ratingInput) return;
    
    const stars = starsContainer.querySelectorAll('.star-btn');
    
    stars.forEach((star, index) => {
        star.addEventListener('click', function() {
            const rating = index + 1;
            ratingInput.value = rating;
            
            stars.forEach((s, i) => {
                if (i <= index) {
                    s.classList.add('active');
                } else {
                    s.classList.remove('active');
                }
            });
        });
    });
}

function filterByLocation(location) {
    const url = new URL(window.location.href);
    if (location) {
        url.searchParams.set('location', location);
    } else {
        url.searchParams.delete('location');
    }
    window.location.href = url.toString();
}

function initFadeAnimations() {
    const fadeElements = document.querySelectorAll('.fade-up');
    if (fadeElements.length === 0) return;
    
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
            }
        });
    }, { threshold: 0.1 });
    
    fadeElements.forEach(el => observer.observe(el));
}

document.addEventListener('DOMContentLoaded', function() {
    initFadeAnimations();
});

function initLottieAnimation() {
    const container = document.getElementById('lottie-hero');
    if (!container || typeof lottie === 'undefined') return;
    
    lottie.loadAnimation({
        container: container,
        renderer: 'svg',
        loop: true,
        autoplay: true,
        path: '/static/images/hero-animation.lottie'
    });
}

document.addEventListener('DOMContentLoaded', function() {
    initLottieAnimation();
});
