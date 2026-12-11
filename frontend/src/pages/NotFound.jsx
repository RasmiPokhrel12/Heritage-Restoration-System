import { Link } from 'react-router-dom';
export default function NotFound() {
  return <div className="wrap page"><h1>Page not found</h1><p>The page you opened does not exist.</p><Link className="btn btn--primary" to="/">Go to the home page</Link></div>;
}
