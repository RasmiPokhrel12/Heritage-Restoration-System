import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext.jsx';

export default function ProtectedRoute({ children }) {
  const { isAdmin } = useAuth();
  const loc = useLocation();
  return isAdmin ? children : <Navigate to="/admin/login" state={{ from: loc.pathname }} replace />;
}
