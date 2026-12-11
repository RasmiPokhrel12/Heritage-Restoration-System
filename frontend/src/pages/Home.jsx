import { Link } from 'react-router-dom';
import BeforeAfter from '../components/BeforeAfter.jsx';
import PagodaArt from '../components/PagodaArt.jsx';
import SiteCard from '../components/SiteCard.jsx';
import { Loading, ErrorBox } from '../components/State.jsx';
import { api } from '../api/client.js';
import { useAsync, useTitle } from '../hooks/useAsync.js';

const JOURNEY = [
  ['Upload', 'Add a photo of a monument or carving that has cracked, eroded or lost a piece.'],
  ['Repair', 'The system finds the damaged areas and fills them in using the surrounding stonework and timber.'],
  ['Identify', 'It names the monument and brings up its period, style and cultural background.'],
  ['Explore', 'Walk through the restored image in a 3D gallery with the history beside it.'],
];

export default function Home() {
  useTitle();
  const sites = useAsync(() => api.sites(), []);
  return (
    <>
      <section className="hero">
        <div className="wrap hero__grid">
          <div className="hero__copy">
            <h1>Damaged heritage, made whole on screen.</h1>
            <p className="lead">Upload a photo of a Nepalese monument that time or the 2015 earthquake has marked. Heritage Vision repairs the picture, tells you what it is and lets you walk through it in 3D.</p>
            <div className="row">
              <Link to="/restore" className="btn btn--gold">Restore an image</Link>
              <Link to="/tours" className="btn btn--outline">Take a virtual tour</Link>
            </div>
          </div>
          <figure className="hero__figure">
            <BeforeAfter before={<PagodaArt damaged />} after={<PagodaArt />} />
            <figcaption>Drag the handle to compare. An illustration of the kind of repair the system makes.</figcaption>
          </figure>
        </div>
      </section>

      <section className="section">
        <div className="wrap">
          <h2>From a damaged photo to a guided visit</h2>
          <ol className="journey">
            {JOURNEY.map(([title, text], i) => (
              <li key={title}><span className="journey__n">{i + 1}</span><h3>{title}</h3><p>{text}</p></li>
            ))}
          </ol>
        </div>
      </section>

      <section className="section section--tint">
        <div className="wrap">
          <div className="section__head">
            <h2>Sites in the collection</h2>
            <Link to="/explore" className="textlink">See all sites</Link>
          </div>
          {sites.loading && <Loading label="Loading sites" />}
          {sites.error && <ErrorBox error={sites.error} onRetry={sites.reload} />}
          {sites.data && <div className="grid">{sites.data.slice(0, 3).map((s) => <SiteCard key={s.site_id} site={s} />)}</div>}
        </div>
      </section>

      <section className="section">
        <div className="wrap prose">
          <h2>Why restore heritage digitally</h2>
          <p>Humidity, pollution, biological growth and natural disasters wear down heritage objects. The 2015 earthquake caused extensive damage across Nepal, and physical restoration is slow, expensive and sometimes not allowed on fragile pieces.</p>
          <p>A digital restoration does not replace conservation work. It lets students, researchers and visitors see what a monument looked like, wherever they are.</p>
        </div>
      </section>
    </>
  );
}
