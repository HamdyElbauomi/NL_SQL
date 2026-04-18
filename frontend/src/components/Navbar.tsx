'use client';

import { useAuth } from '@/hooks/useAuth';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import clsx from 'clsx';

const navLinks = [
  { href: '/',             label: 'Query' },
  { href: '/connections',  label: 'Connections' },
  { href: '/history',      label: 'History' },
];
const adminLinks = [{ href: '/admin', label: 'Admin' }];

export default function Navbar() {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const links = user?.role === 'admin' ? [...navLinks, ...adminLinks] : navLinks;

  return (
    <nav className="bg-white border-b border-gray-200 px-6 py-3 flex items-center justify-between">
      <div className="flex items-center gap-6">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 bg-indigo-600 rounded-lg flex items-center justify-center">
            <span className="text-white font-bold text-sm">N</span>
          </div>
          <span className="font-semibold text-gray-900 text-sm">NL-SQL</span>
        </div>
        <div className="flex gap-1">
          {links.map(({ href, label }) => (
            <Link key={href} href={href}
              className={clsx('px-3 py-1.5 rounded-lg text-sm transition',
                pathname === href
                  ? 'bg-indigo-50 text-indigo-700 font-medium'
                  : 'text-gray-500 hover:text-gray-900 hover:bg-gray-50')}>
              {label}
            </Link>
          ))}
        </div>
      </div>
      <div className="flex items-center gap-3">
        <span className="text-xs text-gray-400">{user?.email}</span>
        <span className={clsx('text-xs px-2 py-0.5 rounded-full font-medium',
          user?.role === 'admin'  ? 'bg-purple-100 text-purple-700' :
          user?.role === 'editor' ? 'bg-blue-100 text-blue-700' : 'bg-gray-100 text-gray-600')}>
          {user?.role}
        </span>
        <button onClick={logout} className="text-xs text-gray-400 hover:text-gray-700 transition">Sign out</button>
      </div>
    </nav>
  );
}
