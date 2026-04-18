'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import axios from 'axios';
import { useAuth } from '@/hooks/useAuth';
import { authHeaders, AdminStats, AdminUser } from '@/lib/api';
import Navbar from '@/components/Navbar';
import clsx from 'clsx';

export default function AdminPage() {
  const { user, loading: authLoading } = useAuth();
  const router = useRouter();
  const [stats, setStats]     = useState<AdminStats | null>(null);
  const [users, setUsers]     = useState<AdminUser[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!authLoading) {
      if (!user) { router.push('/login'); return; }
      if (user.role !== 'admin') { router.push('/'); return; }
    }
  }, [user, authLoading]);

  useEffect(() => {
    if (user?.role === 'admin') {
      Promise.all([
        axios.get('/api/v1/admin/stats', { headers: authHeaders() }),
        axios.get('/api/v1/admin/users', { headers: authHeaders() }),
      ]).then(([s, u]) => { setStats(s.data); setUsers(u.data); })
        .finally(() => setLoading(false));
    }
  }, [user]);

  if (authLoading || loading) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="flex items-center justify-center h-64 text-gray-400 text-sm">Loading…</div>
      </div>
    );
  }

  const roleColor = (role: string) =>
    role === 'admin'  ? 'bg-purple-100 text-purple-700' :
    role === 'editor' ? 'bg-blue-100 text-blue-700' :
                        'bg-gray-100 text-gray-600';

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="max-w-4xl mx-auto px-4 py-10">
        <div className="mb-8">
          <h1 className="text-2xl font-semibold text-gray-900">Admin dashboard</h1>
          <p className="text-gray-500 text-sm mt-1">System overview and user management</p>
        </div>

        {stats && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-10">
            {[
              { label: 'Total users',        value: stats.total_users },
              { label: 'Queries generated',  value: stats.total_queries_generated },
              { label: 'Queries executed',   value: stats.total_queries_executed },
              { label: 'Blocked queries',    value: stats.total_queries_blocked },
            ].map(({ label, value }) => (
              <div key={label} className="bg-white border border-gray-200 rounded-xl p-4">
                <p className="text-xs text-gray-400 mb-1">{label}</p>
                <p className="text-2xl font-semibold text-gray-900">{value}</p>
              </div>
            ))}
          </div>
        )}

        <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
          <div className="px-4 py-3 border-b border-gray-100">
            <h2 className="text-sm font-medium text-gray-700">Users ({users.length})</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-100">
                <tr>
                  {['Email', 'Role', 'Status', 'Created', 'Last login'].map(h => (
                    <th key={h} className="px-4 py-2 text-left text-xs font-medium text-gray-500">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50">
                {users.map((u) => (
                  <tr key={u.id} className="hover:bg-gray-50 transition">
                    <td className="px-4 py-3 text-gray-800">{u.email}</td>
                    <td className="px-4 py-3">
                      <span className={clsx('text-xs px-2 py-0.5 rounded-full font-medium', roleColor(u.role))}>
                        {u.role}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <span className={clsx('text-xs px-2 py-0.5 rounded-full', u.is_active ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700')}>
                        {u.is_active ? 'Active' : 'Disabled'}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-xs text-gray-400">
                      {u.created_at ? new Date(u.created_at).toLocaleDateString() : '—'}
                    </td>
                    <td className="px-4 py-3 text-xs text-gray-400">
                      {u.last_login ? new Date(u.last_login).toLocaleString() : 'Never'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </main>
    </div>
  );
}
