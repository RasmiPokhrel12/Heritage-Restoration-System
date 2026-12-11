import { Link } from 'react-router-dom';
import { media } from '../api/client.js';

export default function SiteCard({ site }) {
  return (
    <Link to={`/explore/${site.site_id}`} className="site-card">
      <div className="site-card__img">
        {site.cover_url ? <img src={media(site.cover_url)} alt="" loading="lazy" /> : <span>No image yet</span>}
      </div>
      <div className="site-card__body">
        <h3>{site.name}</h3>
        <p>{site.location}{site.period ? `, ${site.period}` : ''}</p>
      </div>
    </Link>
  );
}
