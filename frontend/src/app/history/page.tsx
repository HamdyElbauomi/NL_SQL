'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import axios from 'axios';
import { useAuth } from '@/hooks/useAuth';
import { authHeaders } from '@/lib/api';
import Navbar from '@/components/Navbar';
import SqlBlock from '@/components/SqlBlock';
import clsx from 'clsx';

interface HistoryItem {
  id: string;
  nl_input: string;
  generated_sql: string | null;
  explanation: string | null;
  safety_status: string;
  is_readonly: string | null;
  created_at: string | null;
}

export default function HistoryPage() {
  const { user, loading: authLoading } = useAuth();
  const router = useRouter();
  const [history, setHistory]   = useState<HistoryItem[]>([]);
  const [loading, setLoading]   = useState(true);
  const [expanded, setExpanded] = useState<string | null>(null);
  const [error, setError]       = useState('');

  useEffect(() => {
    if (!authLoading && !user) router.push('/login');
  }, [user, authLoading]);

  useEffect(() => {
    if (!authLoading && user) {
      axios.get('/api/v1/query/history?limit=100', { headers: authHeaders() })
        .then(res => setHistory(res.data))
        .catch(err => setError(err?.response?.data?.detail || 'Failed to load history'))
        .finally(() => setLoading(false));
    }
  }, [user, authLoading]);

  const safetyBadge = (status: string) => ({
    blocked: 'bg-red-100 text-red-700',
    warned:  'bg-amber-100 text-amber-700',
    allowed: 'bg-green-100 text-green-700',
  }[status] ?? 'bg-gray-100 text-gray-600');

  if (authLoading || loading) return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <div className="flex items-center justify-center h-64 text-gray-400 text-sm">Loading…</div>
    </div>
  );

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="max-w-3xl mx-auto px-4 py-10">
        <div className="mb-6">
          <h1 className="text-2xl font-semibold text-gray-900">Query history</h1>
          <p className="text-gray-500 text-sm mt-1">
            {user?.role === 'admin' ? 'All users — admin view' : 'Your recent queries'}
          </p>
        </div>

        {error && (
          <div className="bg-red-50 border border-red-200 rounded-xl px-4 py-3 mb-4 text-sm text-red-700">{error}</div>
        )}

        {history.length === 0 && !error ? (
          <div className="text-center py-20 text-gray-400 text-sm">
            No queries yet. Go to the Query page and ask something!
          </div>
        ) : (
          <div className="space-y-3">
            {history.map(item => (
              <div key={item.id} className="bg-white border border-gray-200 rounded-xl overflow-hidden">
                <button
                  onClick={() => setExpanded(expanded === item.id ? null : item.id)}
                  className="w-full text-left px-4 py-3 hover:bg-gray-50 transition">
                  <div className="flex items-start justify-between gap-3">
                    <p className="text-sm text-gray-800 font-medium line-clamp-2 text-left">{item.nl_input}</p>
                    <div className="flex items-center gap-2 shrink-0">
                      <span className={clsx('text-xs px-2 py-0.5 rounded-full font-medium', safetyBadge(item.safety_status))}>
                        {item.safety_status}
                      </span>
                      <span className="text-xs text-gray-400 whitespace-nowrap">
                        {item.created_at ? new Date(item.created_at).toLocaleString() : '—'}
                      </span>
                      <span className="text-gray-300 text-xs">{expanded === item.id ? '▲' : '▼'}</span>
                    </div>
                  </div>
                  {item.explanation && (
                    <p className="text-xs text-gray-400 mt-1 line-clamp-1 text-left">{item.explanation}</p>
                  )}
                </button>

                {expanded === item.id && (
                  <div className="px-4 pb-4 border-t border-gray-100">
                    {item.safety_status === 'blocked' ? (
                      <div className="mt-3 bg-red-50 border border-red-100 rounded-lg px-4 py-3 text-sm text-red-700">
                        Blocked by the safety validator.
                      </div>
                    ) : item.generated_sql ? (
                      <div className="mt-3">
                        <div className="flex items-center gap-2 mb-2">
                          <span className={clsx('text-xs px-2 py-0.5 rounded-full',
                            item.is_readonly === 'true' ? 'bg-green-100 text-green-700' : 'bg-amber-100 text-amber-700')}>
                            {item.is_readonly === 'true' ? 'Read only' : 'Write'}
                          </span>
                        </div>
                        <SqlBlock code={item.generated_sql} />
                      </div>
                    ) : (
                      <p className="mt-3 text-xs text-gray-400">No SQL generated.</p>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}