"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Plus, Search, Clock, CheckCircle, Loader2, XCircle, FlaskConical } from "lucide-react";

interface Research {
  id: string;
  title: string;
  question: string;
  status: string;
  depth: string;
  progress: number;
  created_at: string;
  completed_at: string | null;
}

const STATUS_CONFIG: Record<string, { label: string; icon: React.ReactNode; cls: string }> = {
  pending:   { label: "Pending",   icon: <Clock size={12} />,    cls: "badge-pending" },
  running:   { label: "Running",   icon: <Loader2 size={12} className="animate-spin" />, cls: "badge-running" },
  completed: { label: "Completed", icon: <CheckCircle size={12} />, cls: "badge-completed" },
  failed:    { label: "Failed",    icon: <XCircle size={12} />,  cls: "badge-failed" },
};

function timeAgo(dateStr: string): string {
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  return `${Math.floor(hrs / 24)}d ago`;
}

export default function Home() {
  const [researches, setResearches] = useState<Research[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchResearches();
    const interval = setInterval(fetchResearches, 5000);
    return () => clearInterval(interval);
  }, []);

  async function fetchResearches() {
    try {
      const res = await fetch("/api/research");
      if (res.ok) setResearches(await res.json());
    } finally {
      setLoading(false);
    }
  }

  const filtered = researches.filter(
    (r) =>
      r.title.toLowerCase().includes(search.toLowerCase()) ||
      r.question.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="flex h-screen">
      {/* Sidebar */}
      <aside className="w-72 panel flex flex-col">
        <div className="p-4 border-b border-gray-800">
          <div className="flex items-center gap-2 mb-4">
            <FlaskConical size={20} className="text-brand-500" />
            <span className="font-semibold text-gray-100">ResearchOS</span>
          </div>
          <Link href="/research/new" className="btn-primary w-full flex items-center justify-center gap-2">
            <Plus size={16} /> New Research
          </Link>
        </div>

        <div className="p-3">
          <div className="relative">
            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search research..."
              className="w-full bg-gray-800 border border-gray-700 rounded-lg pl-8 pr-3 py-2 text-sm text-gray-300 placeholder-gray-500 focus:outline-none focus:border-brand-500"
            />
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-2 pb-4">
          <p className="px-2 py-1 text-xs font-medium text-gray-500 uppercase tracking-wider">Recent</p>
          {loading ? (
            <div className="flex justify-center py-8">
              <Loader2 size={20} className="animate-spin text-gray-600" />
            </div>
          ) : filtered.length === 0 ? (
            <p className="text-center text-gray-600 text-sm py-8">No research yet</p>
          ) : (
            filtered.map((r) => {
              const cfg = STATUS_CONFIG[r.status] || STATUS_CONFIG.pending;
              return (
                <Link
                  key={r.id}
                  href={`/research/${r.id}`}
                  className="block px-2 py-2.5 rounded-lg hover:bg-gray-800 transition-colors mb-1 group"
                >
                  <p className="text-sm text-gray-200 truncate group-hover:text-white">{r.title}</p>
                  <div className="flex items-center gap-2 mt-1">
                    <span className={cfg.cls}>
                      {cfg.icon} {cfg.label}
                      {r.status === "running" && ` · ${r.progress}%`}
                    </span>
                    <span className="text-xs text-gray-600 capitalize">{r.depth}</span>
                    <span className="text-xs text-gray-600 ml-auto">{timeAgo(r.created_at)}</span>
                  </div>
                </Link>
              );
            })
          )}
        </nav>
      </aside>

      {/* Main */}
      <main className="flex-1 flex items-center justify-center">
        <div className="text-center max-w-lg px-6">
          <FlaskConical size={56} className="text-brand-500 mx-auto mb-6" />
          <h1 className="text-3xl font-bold text-gray-100 mb-3">ResearchOS</h1>
          <p className="text-gray-400 mb-8 leading-relaxed">
            AI-powered research that decomposes complex questions, investigates them in parallel
            with specialized agents, verifies evidence, and produces cited reports.
          </p>
          <Link href="/research/new" className="btn-primary inline-flex items-center gap-2 text-base px-6 py-3">
            <Plus size={18} /> Start New Research
          </Link>
          <div className="grid grid-cols-3 gap-4 mt-12 text-center">
            {[
              { label: "Multi-agent", desc: "7 specialized agents" },
              { label: "Evidence-based", desc: "Every claim cited" },
              { label: "Fact-verified", desc: "Cross-source checking" },
            ].map((f) => (
              <div key={f.label} className="bg-gray-800/50 rounded-lg p-3">
                <p className="text-sm font-medium text-gray-300">{f.label}</p>
                <p className="text-xs text-gray-500 mt-1">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </main>
    </div>
  );
}
