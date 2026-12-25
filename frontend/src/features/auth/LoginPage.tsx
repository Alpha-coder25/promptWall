import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/app/providers/AuthContext';

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('policy@demo.test');
  const [password, setPassword] = useState('custos-demo-password');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      await login(email, password);
      navigate('/dashboard');
    } catch (err: any) {
      setError(err.message || 'Login failed');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 text-slate-100">
      <form onSubmit={submit} className="w-full max-w-sm space-y-4 p-6 rounded-xl bg-slate-900 border border-slate-800">
        <h1 className="text-xl font-semibold">Custos console</h1>
        <input id="email" className="w-full p-2 rounded bg-slate-800" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="email" />
        <input id="password" className="w-full p-2 rounded bg-slate-800" type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="password" />
        {error && <div className="text-red-400 text-sm">{error}</div>}
        <button id="signin" disabled={busy} className="w-full p-2 rounded bg-blue-600 disabled:opacity-50">
          {busy ? 'Signing in...' : 'Sign in'}
        </button>
      </form>
    </div>
  );
}