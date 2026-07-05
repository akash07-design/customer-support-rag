/**
 * main.js — Landing page interactions
 * - Navbar scroll state
 * - Scroll-reveal animations (IntersectionObserver)
 * - Floating AI icons generation
 */

document.addEventListener("DOMContentLoaded", () => {
  initNavbarScroll();
  initScrollReveal();
  initFloatingIcons();
});

/* ---------------------------------------------------------------- */
/* Navbar background on scroll                                       */
/* ---------------------------------------------------------------- */
function initNavbarScroll() {
  const navbar = document.getElementById("navbar");
  if (!navbar) return;

  const toggle = () => {
    navbar.classList.toggle("scrolled", window.scrollY > 20);
  };
  toggle();
  window.addEventListener("scroll", toggle, { passive: true });
}

/* ---------------------------------------------------------------- */
/* Scroll-triggered fade/slide-in animations                         */
/* ---------------------------------------------------------------- */
function initScrollReveal() {
  const targets = document.querySelectorAll(".reveal, .reveal-stagger");
  if (!("IntersectionObserver" in window) || targets.length === 0) {
    targets.forEach((el) => el.classList.add("is-visible"));
    return;
  }

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.15, rootMargin: "0px 0px -60px 0px" }
  );

  targets.forEach((el) => observer.observe(el));
}

/* ---------------------------------------------------------------- */
/* Floating AI icons scattered across the hero background            */
/* ---------------------------------------------------------------- */
function initFloatingIcons() {
  const container = document.getElementById("floatingIcons");
  if (!container) return;

  const icons = [
    "fa-solid fa-robot",
    "fa-solid fa-brain",
    "fa-solid fa-microchip",
    "fa-solid fa-file-pdf",
    "fa-solid fa-comment-dots",
    "fa-solid fa-magnifying-glass",
  ];

  const positions = [
    { top: "12%", left: "8%" },
    { top: "20%", left: "88%" },
    { top: "62%", left: "5%" },
    { top: "70%", left: "92%" },
    { top: "8%", left: "48%" },
    { top: "78%", left: "45%" },
  ];

  icons.forEach((iconClass, i) => {
    const pos = positions[i % positions.length];
    const el = document.createElement("div");
    el.className = "floating-icon";
    el.style.top = pos.top;
    el.style.left = pos.left;
    el.style.animationDelay = `${i * 0.6}s`;
    el.style.animationDuration = `${6 + (i % 3)}s`;
    el.innerHTML = `<i class="${iconClass}"></i>`;
    container.appendChild(el);
  });
}
