import { scrollToSection } from './Navbar.jsx';

const FOOTER_LINKS = [
  ['home', 'Home'],
  ['restoration', 'Restoration'],
  ['heritage-info', 'Heritage Info'],
  ['virtual-tour', 'Virtual Tour'],
];

export default function Footer() {
  return (
    <footer className="footer">
      <div className="wrap footer__grid">
        <div>
          <p className="footer__brand">Nepal Heritage Revival</p>
          <p className="footer__desc">
            Digital preservation platform uniting AI-assisted photograph restoration, Nepalese architectural history, and interactive 3D monument tours.
          </p>
        </div>

        <nav className="footer__nav" aria-label="Footer">
          {FOOTER_LINKS.map(([id, label]) => (
            <a
              key={id}
              href={`#${id}`}
              onClick={(e) => {
                e.preventDefault();
                scrollToSection(id);
              }}
            >
              {label}
            </a>
          ))}
        </nav>
      </div>

      <div className="wrap footer__bottom">
        <span>© {new Date().getFullYear()} Nepal Heritage Revival. All rights reserved.</span>
        <span>Academic Project · Himalaya College of Engineering, Tribhuvan University</span>
      </div>
    </footer>
  );
}
