import { useEffect, useState } from 'react';

const LINKS = [
  ['home', 'Home'],
  ['restoration', 'Restoration'],
  ['heritage-info', 'Heritage Info'],
  ['virtual-tour', 'Virtual Tour'],
];

export function scrollToSection(id) {
  const el = document.getElementById(id);
  if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

export default function Navbar() {
  const [active, setActive] = useState('home');
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    const sections = LINKS.map(([id]) => document.getElementById(id)).filter(Boolean);
    if (!sections.length) return undefined;
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((e) => e.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio);
        if (visible[0]?.target?.id) setActive(visible[0].target.id);
      },
      { rootMargin: '-25% 0px -55% 0px', threshold: [0.1, 0.35, 0.6] },
    );
    sections.forEach((s) => observer.observe(s));
    return () => observer.disconnect();
  }, []);

  const navigate = (e, id) => {
    e.preventDefault();
    setMenuOpen(false);
    setActive(id);
    scrollToSection(id);
  };

  return (
    <header className="nav">
      <div className="nav__inner">
        <a href="#home" className="nav__brand" onClick={(e) => navigate(e, 'home')}>
          <span className="nav__mark" aria-hidden="true" />
          <span>
            <span className="nav__title">Nepal Heritage Revival</span>
            <span className="nav__nepali" lang="ne">नेपाल सम्पदा पुनर्जागरण</span>
          </span>
        </a>

        <button
          type="button"
          className="nav__toggle"
          aria-expanded={menuOpen}
          aria-controls="primary-nav"
          onClick={() => setMenuOpen((o) => !o)}
        >
          {menuOpen ? 'Close' : 'Menu'}
        </button>

        <nav id="primary-nav" aria-label="Primary" className={menuOpen ? 'nav__links is-open' : 'nav__links'}>
          {LINKS.map(([id, label]) => (
            <a
              key={id}
              href={`#${id}`}
              className={active === id ? 'is-active' : ''}
              onClick={(e) => navigate(e, id)}
            >
              {label}
            </a>
          ))}
        </nav>
      </div>
    </header>
  );
}
