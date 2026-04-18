import axios from 'axios';

// Simple helper — pages call axios directly with authHeaders()
// This file exports shared types only

export interface QueryPreviewResponse {
  pending_query_id: string;
  sql: string;
  explanation: string;
  is_readonly: boolean;
  preview_rows: Record<string, unknown>[];
  affected_count: number;
  safety_status: string;
}

export interface ExecutionResult {
  status: string;
  rows_affected: number;
  message: string;
}

export interface QueryHistoryItem {
  id: string;
  nl_input: string;
  generated_sql: string | null;
  explanation: string | null;
  safety_status: string;
  is_readonly: string | null;
  created_at: string | null;
}

export interface AdminStats {
  total_users: number;
  total_queries_generated: number;
  total_queries_executed: number;
  total_queries_blocked: number;
}

export interface AdminUser {
  id: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string | null;
  last_login: string | null;
}

export function getToken(): string | null {
  return typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;
}

export function authHeaders() {
  return { Authorization: `Bearer ${getToken()}` };
}
