'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import axios from 'axios';
import toast from 'react-hot-toast';
import { useAuth } from '@/hooks/useAuth';
import { authHeaders } from '@/lib/api';
import Navbar from '@/components/Navbar';

interface Connection {
  id: string;
  name: string;
  db_type: string;
  schema_name: string;
  is_active: boolean;
  last_tested_at: string | null;
  created_at: string | null;
}

export default function ConnectionsPage() {
  const { user, loading: authLoading } = useAuth();
  const router = useRouter();

  const [connections, setConnections] = useState<Connection[]>([]);
  const [loading, setLoading]         = useState(true);
  const [showForm, setShowForm]       = useState(false);
  const [testing, setTesting]         = useState<string | null>(null);

  // Form state
  const [name, setName]               = useState('');
  const [url, setUrl]                 = useState('');
  const [schema, setSchema]           = useState('public');
  const [saving, setSaving]           = useState(false);

  useEffect(() => {
    if (!authLoading && !user) router.push('/login');
  }, [user, authLoading]);

  const loadConnections = () => {
    axios.get('/api/v1/connections', { headers: authHeaders() })
      .then(res => setConnections(res.data))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (!authLoading && user) loadConnections();
  }, [user, authLoading]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await axios.post('/api/v1/connections', {
        name, connection_url: url, schema_name: schema,
      }, { headers: authHeaders() });
      toast.success('Connection added!');
      setShowForm(false);
      setName(''); setUrl(''); setSchema('public');
      loadConnections();
    } catch (err: any) {
      const detail = err?.response?.data?.detail;
      toast.error(typeof detail === 'string' ? detail : 'Failed to add connection');
    } finally {
      setSaving(false);
    }
  };

  const handleTest = async (id: string) => {
    setTesting(id);
    try {
      const res = await axios.post(`/api/v1/connections/${id}/test`, {}, { headers: authHeaders() });
      if (res.data.success) {
        toast.success(`Connected! Found ${res.data.tables_found} tables.`);
      } else {
        toast.error(res.data.message);
      }
      loadConnections();
    } catch {
      toast.error('Test failed');
    } finally {
      setTesting(null);
    }
  };

  const handleDelete = async (id: string, connName: string) => {
    if (!confirm(`Delete "${connName}"? This cannot be undone.`)) return;
    try {
      await axios.delete(`/api/v1/connections/${id}`, { headers: authHeaders() });
      toast.success('Connection deleted');
      loadConnections();
    } catch {
      toast.error('Failed to delete');
    }
  };

  const handleUse = (id: string) => {
    localStorage.setItem('active_connection_id', id);
    router.push('/');
    toast.success('Connection selected!');
  };

  if (authLoading || loading) {
    return (
      <div className="min-h-screen bg-gray-50">
        <Navbar />
        <div className="flex items-center justify-center h-64 text-gray-400 text-sm">Loading…</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="max-w-3xl mx-auto px-4 py-10">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-semibold text-gray-900">Database connections</h1>
            <p className="text-gray-500 text-sm mt-1">Connect your PostgreSQL database to query it in plain English.</p>
          </div>
          <button onClick={() => setShowForm(!showForm)}
            className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700 transition">
            + Add connection
          </button>
        </div>

        {/* Add connection form */}
        {showForm && (
          <div className="bg-white border border-gray-200 rounded-2xl p-6 mb-6 shadow-sm">
            <h2 className="text-base font-medium text-gray-900 mb-4">New connection</h2>
            <form onSubmit={handleAdd} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Friendly name</label>
                <input value={name} onChange={e => setName(e.target.value)} required
                  placeholder="e.g. Production DB, My Startup"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500" />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Connection URL</label>
                <input value={url} onChange={e => setUrl(e.target.value)} required
                  placeholder="postgresql://user:password@host:5432/database"
                  type="password"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500" />
                <p className="text-xs text-gray-400 mt-1">Your connection string is encrypted before storage. We never store it in plain text.</p>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Schema name</label>
                <input value={schema} onChange={e => setSchema(e.target.value)}
                  placeholder="public"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500" />
              </div>
              <div className="flex gap-3 pt-2">
                <button type="button" onClick={() => setShowForm(false)}
                  className="flex-1 py-2 border border-gray-300 rounded-lg text-sm text-gray-600 hover:bg-gray-50 transition">
                  Cancel
                </button>
                <button type="submit" disabled={saving}
                  className="flex-1 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 transition disabled:opacity-50">
                  {saving ? 'Connecting…' : 'Save & connect'}
                </button>
              </div>
            </form>
          </div>
        )}

        {/* Connections list */}
        {connections.length === 0 ? (
          <div className="text-center py-20 border-2 border-dashed border-gray-200 rounded-2xl">
            <p className="text-gray-400 text-sm mb-3">No connections yet</p>
            <button onClick={() => setShowForm(true)}
              className="text-indigo-600 text-sm hover:underline">
              Add your first database →
            </button>
          </div>
        ) : (
          <div className="space-y-3">
            {connections.map(conn => (
              <div key={conn.id} className="bg-white border border-gray-200 rounded-xl p-4 flex items-center justify-between gap-4">
                <div className="flex items-center gap-3 min-w-0">
                  <div className="w-9 h-9 bg-indigo-50 rounded-lg flex items-center justify-center shrink-0">
                    <span className="text-indigo-600 text-sm font-bold">PG</span>
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-gray-900 truncate">{conn.name}</p>
                    <p className="text-xs text-gray-400">
                      schema: {conn.schema_name} · {conn.last_tested_at
                        ? `tested ${new Date(conn.last_tested_at).toLocaleDateString()}`
                        : 'never tested'}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <button onClick={() => handleTest(conn.id)} disabled={testing === conn.id}
                    className="text-xs px-3 py-1.5 border border-gray-200 rounded-lg text-gray-600 hover:bg-gray-50 transition disabled:opacity-40">
                    {testing === conn.id ? 'Testing…' : 'Test'}
                  </button>
                  <button onClick={() => handleUse(conn.id)}
                    className="text-xs px-3 py-1.5 bg-indigo-600 text-white rounded-lg font-medium hover:bg-indigo-700 transition">
                    Use this DB
                  </button>
                  <button onClick={() => handleDelete(conn.id, conn.name)}
                    className="text-xs px-2 py-1.5 text-red-400 hover:text-red-600 transition">
                    ✕
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Security note */}
        <div className="mt-8 bg-amber-50 border border-amber-100 rounded-xl px-4 py-3">
          <p className="text-xs font-medium text-amber-700 mb-1">Security</p>
          <p className="text-xs text-amber-600">
            Connection strings are encrypted using AES-256 before storage. We recommend creating a read-only database user for this tool. Never use your root/superuser credentials.
          </p>
        </div>
      </main>
    </div>
  );
}
