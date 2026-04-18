'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import toast from 'react-hot-toast';
import axios from 'axios';
import { useAuth } from '@/hooks/useAuth';
import { authHeaders } from '@/lib/api';
import Navbar from '@/components/Navbar';
import SqlBlock from '@/components/SqlBlock';
import PreviewTable from '@/components/PreviewTable';

type Step = 'idle' | 'loading' | 'preview' | 'confirming' | 'done';

interface Connection { id: string; name: string; schema_name: string; }
interface PreviewResponse {
  pending_query_id: string; sql: string; explanation: string;
  is_readonly: boolean; preview_rows: Record<string, unknown>[];
  affected_count: number; safety_status: string;
}

const EXAMPLES = [
  'Show me all users',
  'How many records are in each table?',
  'Show the 5 most recently created records',
];

export default function QueryPage() {
  const { user, loading } = useAuth();
  const router = useRouter();

  const [connections, setConnections]   = useState<Connection[]>([]);
  const [activeConnId, setActiveConnId] = useState<string>('');
  const [input, setInput]               = useState('');
  const [step, setStep]                 = useState<Step>('idle');
  const [preview, setPreview]           = useState<PreviewResponse | null>(null);
  const [resultMsg, setResultMsg]       = useState('');

  useEffect(() => {
    if (!loading && !user) router.push('/login');
  }, [user, loading]);

  useEffect(() => {
    if (user) {
      axios.get('/api/v1/connections', { headers: authHeaders() }).then(res => {
        setConnections(res.data);
        // Restore last used connection from localStorage
        const saved = localStorage.getItem('active_connection_id');
        if (saved && res.data.find((c: Connection) => c.id === saved)) {
          setActiveConnId(saved);
        } else if (res.data.length > 0) {
          setActiveConnId(res.data[0].id);
        }
      });
    }
  }, [user]);

  // Persist active connection choice
  useEffect(() => {
    if (activeConnId) localStorage.setItem('active_connection_id', activeConnId);
  }, [activeConnId]);

  if (loading) return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center">
      <div className="w-5 h-5 border-2 border-indigo-400 border-t-transparent rounded-full animate-spin" />
    </div>
  );
  if (!user) return null;

  const handleGenerate = async () => {
    if (!input.trim()) return;
    if (!activeConnId) {
      toast.error('Select a database connection first');
      router.push('/connections');
      return;
    }
    setStep('loading'); setPreview(null);
    try {
      const res = await axios.post('/api/v1/query/generate',
        { nl_input: input.trim(), connection_id: activeConnId },
        { headers: authHeaders() }
      );
      setPreview(res.data); setStep('preview');
    } catch (err: any) {
      const detail = err?.response?.data?.detail;
      toast.error(typeof detail === 'object' ? detail.message : (detail || 'Failed to generate SQL'));
      setStep('idle');
    }
  };

  const handleConfirm = async () => {
    if (!preview) return;
    setStep('confirming');
    try {
      const res = await axios.post('/api/v1/query/confirm',
        { pending_query_id: preview.pending_query_id },
        { headers: authHeaders() }
      );
      setResultMsg(res.data.message); setStep('done');
      toast.success('Query executed!');
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || 'Execution failed');
      setStep('preview');
    }
  };

  const handleCancel = async () => {
    if (preview) await axios.delete(`/api/v1/query/cancel/${preview.pending_query_id}`, { headers: authHeaders() }).catch(() => {});
    setStep('idle'); setPreview(null); setInput('');
  };

  const activeConn = connections.find(c => c.id === activeConnId);

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="max-w-3xl mx-auto px-4 py-10">
        <div className="mb-6">
          <h1 className="text-2xl font-semibold text-gray-900">Query your database</h1>
          <p className="text-gray-500 text-sm mt-1">Type a question in plain English — we'll convert it to SQL.</p>
        </div>

        {/* Connection selector */}
        {connections.length === 0 ? (
          <div className="bg-amber-50 border border-amber-200 rounded-xl px-4 py-4 mb-6 flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-amber-800">No database connected</p>
              <p className="text-xs text-amber-600 mt-0.5">Add your PostgreSQL connection to start querying</p>
            </div>
            <button onClick={() => router.push('/connections')}
              className="bg-amber-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-amber-700 transition">
              Add connection →
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-3 mb-6 bg-white border border-gray-200 rounded-xl px-4 py-3">
            <span className="text-xs text-gray-400 shrink-0">Active database:</span>
            <select value={activeConnId} onChange={e => setActiveConnId(e.target.value)}
              className="flex-1 text-sm text-gray-800 outline-none bg-transparent">
              {connections.map(c => (
                <option key={c.id} value={c.id}>{c.name} (schema: {c.schema_name})</option>
              ))}
            </select>
            <button onClick={() => router.push('/connections')}
              className="text-xs text-indigo-500 hover:text-indigo-700 shrink-0">Manage</button>
          </div>
        )}

        {/* Input card */}
        <div className="bg-white rounded-2xl border border-gray-200 shadow-sm p-4 mb-6">
          <textarea value={input} onChange={e => setInput(e.target.value)}
            onKeyDown={e => { if (e.key === 'Enter' && e.metaKey) handleGenerate(); }}
            disabled={step === 'loading' || step === 'confirming' || connections.length === 0}
            placeholder={connections.length === 0 ? "Add a database connection first…" : "e.g. Show me all users who signed up this month"}
            rows={3} className="w-full text-sm text-gray-800 placeholder-gray-400 resize-none outline-none" />
          <div className="flex items-center justify-between mt-3 pt-3 border-t border-gray-100">
            <div className="flex gap-2 flex-wrap">
              {EXAMPLES.map(q => (
                <button key={q} onClick={() => setInput(q)}
                  className="text-xs text-indigo-500 hover:text-indigo-700 bg-indigo-50 hover:bg-indigo-100 px-2 py-1 rounded-md transition">
                  {q}
                </button>
              ))}
            </div>
            <button onClick={handleGenerate}
              disabled={!input.trim() || step === 'loading' || step === 'confirming' || !activeConnId}
              className="ml-3 bg-indigo-600 text-white px-4 py-1.5 rounded-lg text-sm font-medium hover:bg-indigo-700 transition disabled:opacity-40 shrink-0">
              {step === 'loading' ? 'Generating…' : 'Generate SQL'}
            </button>
          </div>
        </div>

        {step === 'loading' && (
          <div className="flex items-center gap-3 text-sm text-gray-400 py-8 justify-center">
            <span className="w-4 h-4 border-2 border-indigo-400 border-t-transparent rounded-full animate-spin" />
            Generating SQL for <strong>{activeConn?.name}</strong>…
          </div>
        )}

        {(step === 'preview' || step === 'confirming') && preview && (
          <div className="space-y-4">
            <div className="bg-blue-50 border border-blue-100 rounded-xl px-4 py-3">
              <p className="text-xs font-medium text-blue-600 mb-1">What this query does</p>
              <p className="text-sm text-blue-900">{preview.explanation}</p>
            </div>
            <div className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-green-400" />
              <span className="text-xs text-gray-500">Safety check passed</span>
              <span className={`ml-auto text-xs px-2 py-0.5 rounded-full font-medium ${
                preview.is_readonly ? 'bg-green-100 text-green-700' : 'bg-amber-100 text-amber-700'}`}>
                {preview.is_readonly ? 'Read only' : 'Write operation'}
              </span>
            </div>
            <SqlBlock code={preview.sql} />
            <div>
              <p className="text-xs font-medium text-gray-500 mb-2">
                Preview — {preview.affected_count} row{preview.affected_count !== 1 ? 's' : ''} from <strong>{activeConn?.name}</strong>
              </p>
              <PreviewTable rows={preview.preview_rows} />
            </div>
            {user.role !== 'viewer' ? (
              <div className="flex gap-3 pt-2">
                <button onClick={handleCancel} disabled={step === 'confirming'}
                  className="flex-1 py-2 rounded-xl border border-gray-300 text-sm text-gray-600 hover:bg-gray-50 transition disabled:opacity-40">
                  Cancel
                </button>
                <button onClick={handleConfirm} disabled={step === 'confirming'}
                  className="flex-1 py-2 rounded-xl bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 transition disabled:opacity-40">
                  {step === 'confirming' ? 'Executing…' : '✓ Confirm & Execute'}
                </button>
              </div>
            ) : (
              <div className="bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 text-sm text-gray-500 text-center">
                Viewer access — read-only queries only.
              </div>
            )}
          </div>
        )}

        {step === 'done' && (
          <div className="bg-green-50 border border-green-200 rounded-xl p-6 text-center space-y-3">
            <div className="w-10 h-10 bg-green-100 rounded-full flex items-center justify-center mx-auto">
              <span className="text-green-600 text-lg">✓</span>
            </div>
            <p className="text-sm font-medium text-green-800">{resultMsg}</p>
            <button onClick={() => { setStep('idle'); setPreview(null); setInput(''); setResultMsg(''); }}
              className="text-sm text-indigo-600 hover:underline">Run another query</button>
          </div>
        )}
      </main>
    </div>
  );
}
