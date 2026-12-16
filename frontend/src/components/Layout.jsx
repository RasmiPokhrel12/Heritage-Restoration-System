import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import { useEffect } from 'react';
import { useAuth } from '../context/AuthContext.jsx';

const NAV = [['/restore', 'Restore'], ['/explore', 'Explore'], ['/tours', 'Virtual tours'], ['/about', 'How it works'], ['/feedback', 'Feedback']];

export default function Layout() {
  const { isAdmin } = useAuth();
  const { pathname } = useLocation();
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);
  return (
    <>
      <a className="skip" href="#main">Skip to content</a>
      <header className="header">
        <div className="header__inner">
          <Link to="/" className="brand" aria-label="Heritage Vision home">
            <svg viewBox="0 0 32 32" width="28" height="28" aria-hidden="true"><path d="M16 4l-3 4h6zM8 13l8-4 8 4zM5 20l11-5 11 5z" fill="#e3a21a" /><rect x="9" y="21" width="14" height="6" fill="#e6e9e3" /></svg>
            Heritage Vision
          </Link>
          <nav aria-label="Main">
            {NAV.map(([to, label]) => <NavLink key={to} to={to}>{label}</NavLink>)}
          </nav>
          <Link className="header__admin" to={isAdmin ? '/admin' : '/admin/login'}>{isAdmin ? 'Dashboard' : 'Admin'}</Link>
        </div>
      </header>
      <main id="main"><Outlet /></main>
      <footer className="footer">
        <div className="wrap footer__inner">
          <p><strong>Heritage Vision</strong>. Deep vision-based heritage artifact restoration and virtual tour system.</p>
          <p>Himalaya College of Engineering, Tribhuvan University. Bachelor in Computer Engineering project, 2026.</p>
        </div>
      </footer>
    </>
  );
}
