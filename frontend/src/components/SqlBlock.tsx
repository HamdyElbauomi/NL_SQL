'use client';

import { Light as SyntaxHighlighter } from 'react-syntax-highlighter';
import sql from 'react-syntax-highlighter/dist/esm/languages/hljs/sql';
import { githubGist } from 'react-syntax-highlighter/dist/esm/styles/hljs';

SyntaxHighlighter.registerLanguage('sql', sql);

interface SqlBlockProps {
  code: string;
}

export default function SqlBlock({ code }: SqlBlockProps) {
  return (
    <div className="rounded-lg overflow-hidden border border-gray-200 text-sm">
      <div className="bg-gray-800 px-4 py-2 flex items-center justify-between">
        <span className="text-gray-400 text-xs font-mono">SQL</span>
        <button
          onClick={() => navigator.clipboard.writeText(code)}
          className="text-gray-400 hover:text-white text-xs transition"
        >
          Copy
        </button>
      </div>
      <SyntaxHighlighter
        language="sql"
        style={githubGist}
        customStyle={{ margin: 0, padding: '1rem', fontSize: '13px', background: '#f8fafc' }}
      >
        {code}
      </SyntaxHighlighter>
    </div>
  );
}
