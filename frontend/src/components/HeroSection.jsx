import { HERO_PHOTO } from '../data/heritageProfiles.js';
import { scrollToSection } from './Navbar.jsx';

export default function HeroSection() {
  return (
    <section id="home" className="hero">
      <img
        className="hero__backdrop"
        src={HERO_PHOTO}
        alt="Bhaktapur Durbar Square historic brick palaces and pagoda temples in Nepal"
      />
      <div className="hero__scrim" aria-hidden="true" />

      <div className="wrap hero__content">
        <p className="eyebrow">
          Kathmandu Valley Architectural Preservation · <span lang="ne">काष्ठमण्डप र नेवारी वास्तुकला</span>
        </p>
        <h1>Preserving Nepal&apos;s Past, Reimagining Its Future.</h1>
        <p className="hero__subtitle">
          Where artificial intelligence meets the timeless beauty of Nepal&apos;s cultural heritage.
        </p>
        <div className="hero__actions">
          <button
            type="button"
            className="btn btn--gold"
            onClick={() => scrollToSection('restoration')}
          >
            Explore Restoration
          </button>
        </div>
      </div>

      <p className="hero__caption" aria-hidden="true">
        Bhaktapur Durbar Square, Kathmandu Valley
      </p>
    </section>
  );
}
