const menuButton = document.querySelector('.menu-button');
const navLinks = document.querySelector('.nav-links');

if (menuButton && navLinks) {
    menuButton.addEventListener('click', () => {
        const isOpen = navLinks.classList.toggle('is-open');
        menuButton.setAttribute('aria-expanded', String(isOpen));
    });

    navLinks.querySelectorAll('a').forEach((link) => {
        link.addEventListener('click', () => {
            navLinks.classList.remove('is-open');
            menuButton.setAttribute('aria-expanded', 'false');
        });
    });
}

window.setTimeout(() => {
    document.querySelectorAll('.flash').forEach((message) => message.classList.add('flash-hidden'));
}, 4500);
