import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '@/app/providers/AuthContext';

export default function ProtectedLayout() {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-6 text-slate-400">Loading...</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <Outlet />;
}