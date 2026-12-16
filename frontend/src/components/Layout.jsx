import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import { useEffect } from 'react';
import PagodaArt from './PagodaArt.jsx';

const NAV = [['/restore', 'Restore'], ['/explore', 'Explore'], ['/tours', 'Virtual tours']];

export default function Layout() {
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  return (
    <div className="shell">
      <div className="site-bg" aria-hidden="true">
        <PagodaArt preserveAspectRatio="xMidYMid slice" />
      </div>
      <a className="skip" href="#main">Skip to content</a>
      <header className="header">
        <div className="header__inner">
          <Link to="/" className="brand" aria-label="Heritage Vision home">
            <svg viewBox="0 0 32 32" width="28" height="28" aria-hidden="true"><path d="M16 4l-3 4h6zM8 13l8-4 8 4zM5 20l11-5 11 5z" fill="#d49b35" /><rect x="9" y="21" width="14" height="6" fill="#f7f1e6" /></svg>
            Heritage Vision
          </Link>
          <nav aria-label="Main">
            {NAV.map(([to, label]) => <NavLink key={to} to={to}>{label}</NavLink>)}
          </nav>
        </div>
      </header>
      <main id="main"><Outlet /></main>
      <footer className="footer">
        <div className="wrap footer__inner">
          <p><strong>Heritage Vision</strong>. Deep vision-based heritage artifact restoration and virtual tour system.</p>
          <p>Himalaya College of Engineering, Tribhuvan University. Bachelor in Computer Engineering project, 2026.</p>
        </div>
      </footer>
    </div>
  );
}
