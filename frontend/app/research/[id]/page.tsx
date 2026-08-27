"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  ArrowLeft,
  FlaskConical,
  CheckCircle,
  Loader2,
  Clock,
  XCircle,
  Globe,
  FileText,
  ExternalLink,
  ChevronDown,
  ChevronRight,
  Shield,
  Sparkles,
  BookOpen,
} from "lucide-react";

// --- Types ---
interface Research {
  id: string;
  title: string;
  question: string;
  status: string;
  depth: string;
  progress: number;
  created_at: string;
  completed_at: string | null;
  tasks: Task[];
  agent_runs: AgentRun[];
  sources: Source[];
  evidence: Evidence[];
  claims: Claim[];
  report: Report | null;
}

interface Task { id: string; dimension: string; status: string; order: number; }
interface AgentRun { id: string; agent_type: string; status: string; started_at: string | null; completed_at: string | null; error: string | null; metadata_: Record<string, any>; }
interface Source { id: string; url: string; title: string; domain: string; source_type: string; relevance_score: number; }
interface Evidence { id: string; source_id: string; claim: string; excerpt: string; confidence: number; }
interface Claim { id: string; claim: string; verified: boolean; confidence: number; verdict: string; contradiction: string | null; }
interface Report { id: string; content: string; quality_score: number; source_quality: number; evidence_coverage: number; claim_verification: number; citation_coverage: number; }

interface LiveEvent {
  type: string;
  [key: string]: any;
}

// --- Helpers ---
const AGENT_LABELS: Record<string, string> = {
  planner: "Research Planner",
  strategist: "Search Strategist",
  researcher: "Web Researcher",
  extractor: "Evidence Extractor",
  fact_checker: "Fact Checker",
  synthesizer: "Synthesizer",
  citation_checker: "Citation Checker",
};

const AGENT_ICONS: Record<string, React.ReactNode> = {
  planner: <FlaskConical size={14} />,
  strategist: <Globe size={14} />,
  researcher: <Globe size={14} />,
  extractor: <FileText size={14} />,
  fact_checker: <Shield size={14} />,
  synthesizer: <Sparkles size={14} />,
  citation_checker: <BookOpen size={14} />,
};

function StatusBadge({ status, progress }: { status: string; progress?: number }) {
  const cfg = {
    pending:   { cls: "badge-pending",   icon: <Clock size={11} />,    label: "Pending" },
    running:   { cls: "badge-running",   icon: <Loader2 size={11} className="animate-spin" />, label: progress != null ? `${progress}%` : "Running" },
    completed: { cls: "badge-completed", icon: <CheckCircle size={11} />, label: "Completed" },
    failed:    { cls: "badge-failed",    icon: <XCircle size={11} />,   label: "Failed" },
  }[status] || { cls: "badge-pending", icon: <Clock size={11} />, label: status };

  return <span className={cfg.cls}>{cfg.icon} {cfg.label}</span>;
}

function QualityBar({ label, value }: { label: string; value: number }) {
  return (
    <div className="flex items-center gap-3">
      <span className="text-xs text-gray-400 w-36 shrink-0">{label}</span>
      <div className="flex-1 bg-gray-700 rounded-full h-1.5">
        <div
          className="bg-brand-500 h-1.5 rounded-full transition-all"
          style={{ width: `${Math.round(value * 100)}%` }}
        />
      </div>
      <span className="text-xs text-gray-300 w-8 text-right">{Math.round(value * 100)}%</span>
    </div>
  );
}

// --- Main Page ---
export default function ResearchPage() {
  const params = useParams();
  const id = params.id as string;

  const [research, setResearch] = useState<Research | null>(null);
  const [events, setEvents] = useState<LiveEvent[]>([]);
  const [activeTab, setActiveTab] = useState<"workspace" | "report">("workspace");
  const [selectedEvidence, setSelectedEvidence] = useState<Evidence | null>(null);
  const [expandedAgents, setExpandedAgents] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(true);
  const eventsRef = useRef<HTMLDivElement>(null);

  // Fetch initial state
  useEffect(() => {
    fetchResearch();
  }, [id]);

  // SSE stream
  useEffect(() => {
    const es = new EventSource(`/api/research/${id}/stream`);

    es.addEventListener("message", (e) => {
      try {
        const event: LiveEvent = JSON.parse(e.data);
        if (event.type === "heartbeat") return;
        setEvents((prev) => [...prev.slice(-100), event]);

        // Refresh research data on key events
        if (
          event.type === "research.completed" ||
          event.type === "research.failed" ||
          event.type === "progress.updated" ||
          event.type === "source.discovered" ||
          event.type === "evidence.extracted" ||
          event.type === "fact_check.completed" ||
          event.type === "report.completed"
        ) {
          fetchResearch();
        }
      } catch {}
    });

    es.onerror = () => {
      // Reconnect handled by browser
    };

    return () => es.close();
  }, [id]);

  // Auto-scroll events
  useEffect(() => {
    if (eventsRef.current) {
      eventsRef.current.scrollTop = eventsRef.current.scrollHeight;
    }
  }, [events]);

  // Auto-switch to report tab
  useEffect(() => {
    if (research?.status === "completed" && research.report) {
      setActiveTab("report");
    }
  }, [research?.status]);

  async function fetchResearch() {
    try {
      const res = await fetch(`/api/research/${id}`);
      if (res.ok) setResearch(await res.json());
    } finally {
      setLoading(false);
    }
  }

  function toggleAgent(agentId: string) {
    setExpandedAgents((prev) => {
      const next = new Set(prev);
      next.has(agentId) ? next.delete(agentId) : next.add(agentId);
      return next;
    });
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <Loader2 size={32} className="animate-spin text-brand-500" />
      </div>
    );
  }

  if (!research) {
    return (
      <div className="flex items-center justify-center h-screen flex-col gap-4">
        <p className="text-gray-400">Research not found</p>
        <Link href="/" className="btn-primary">Back to Home</Link>
      </div>
    );
  }

  const sortedAgentRuns = [...(research.agent_runs || [])].sort(
    (a, b) => new Date(a.started_at || 0).getTime() - new Date(b.started_at || 0).getTime()
  );

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Left: Sidebar */}
      <aside className="w-72 panel flex flex-col">
        <div className="p-4 border-b border-gray-800">
          <div className="flex items-center gap-2 mb-3">
            <Link href="/" className="btn-ghost p-1.5 -ml-1.5">
              <ArrowLeft size={16} />
            </Link>
            <FlaskConical size={18} className="text-brand-500" />
            <span className="font-medium text-sm text-gray-300">ResearchOS</span>
          </div>
          <h2 className="text-sm font-semibold text-gray-100 leading-snug">{research.title}</h2>
          <div className="flex items-center gap-2 mt-2">
            <StatusBadge status={research.status} progress={research.progress} />
            <span className="text-xs text-gray-500 capitalize">{research.depth}</span>
          </div>
        </div>

        {/* Progress */}
        {research.status === "running" && (
          <div className="px-4 py-3 border-b border-gray-800">
            <div className="flex justify-between text-xs text-gray-400 mb-1.5">
              <span>Research Progress</span>
              <span>{research.progress}%</span>
            </div>
            <div className="bg-gray-700 rounded-full h-1.5">
              <div
                className="bg-brand-500 h-1.5 rounded-full transition-all"
                style={{ width: `${research.progress}%` }}
              />
            </div>
          </div>
        )}

        {/* Tasks */}
        {research.tasks && research.tasks.length > 0 && (
          <div className="px-4 py-3 border-b border-gray-800">
            <p className="text-xs font-medium text-gray-500 uppercase tracking-wider mb-2">Dimensions</p>
            <div className="space-y-1.5">
              {research.tasks.map((task) => (
                <div key={task.id} className="flex items-center gap-2">
                  {task.status === "completed" ? (
                    <CheckCircle size={12} className="text-green-400 shrink-0" />
                  ) : task.status === "running" ? (
                    <Loader2 size={12} className="text-yellow-400 animate-spin shrink-0" />
                  ) : (
                    <div className="w-3 h-3 rounded-full border border-gray-600 shrink-0" />
                  )}
                  <span className="text-xs text-gray-400 truncate">{task.dimension}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Stats */}
        <div className="px-4 py-3 grid grid-cols-2 gap-3">
          {[
            { label: "Sources", value: research.sources?.length || 0 },
            { label: "Evidence", value: research.evidence?.length || 0 },
            { label: "Claims", value: research.claims?.length || 0 },
            { label: "Verified", value: research.claims?.filter((c) => c.verified).length || 0 },
          ].map((s) => (
            <div key={s.label} className="bg-gray-800/50 rounded-lg p-2.5 text-center">
              <p className="text-lg font-bold text-brand-400">{s.value}</p>
              <p className="text-xs text-gray-500">{s.label}</p>
            </div>
          ))}
        </div>

        {/* Live event log */}
        {events.length > 0 && (
          <div className="flex-1 overflow-hidden border-t border-gray-800">
            <p className="text-xs font-medium text-gray-500 uppercase tracking-wider px-4 py-2">Live Feed</p>
            <div ref={eventsRef} className="overflow-y-auto h-full px-4 pb-4 space-y-1">
              {events.slice(-30).map((ev, i) => (
                <p key={i} className="text-xs text-gray-500 font-mono truncate">
                  <span className="text-gray-600">{ev.type}</span>
                  {ev.dimension && <span className="text-gray-400"> · {ev.dimension}</span>}
                  {ev.title && <span className="text-gray-400"> · {(ev.title as string).slice(0, 40)}</span>}
                  {ev.claim && <span className="text-gray-400"> · {(ev.claim as string).slice(0, 40)}</span>}
                </p>
              ))}
            </div>
          </div>
        )}
      </aside>

      {/* Center: Workspace */}
      <main className="flex-1 flex flex-col overflow-hidden">
        {/* Tab bar */}
        <div className="border-b border-gray-800 px-6 flex items-center gap-1 bg-gray-900">
          {(["workspace", "report"] as const).map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors capitalize ${
                activeTab === tab
                  ? "border-brand-500 text-brand-400"
                  : "border-transparent text-gray-500 hover:text-gray-300"
              }`}
            >
              {tab === "report" ? "Final Report" : "Research Workspace"}
              {tab === "report" && research.report && (
                <span className="ml-2 badge bg-green-500/20 text-green-400 text-xs">Ready</span>
              )}
            </button>
          ))}
        </div>

        <div className="flex-1 overflow-y-auto">
          {activeTab === "workspace" ? (
            <div className="p-6 space-y-4">
              {/* Question */}
              <div className="bg-gray-800/40 border border-gray-700/50 rounded-xl p-4">
                <p className="text-xs text-gray-500 mb-1">Research Question</p>
                <p className="text-gray-200">{research.question}</p>
                {research.status === "completed" && research.report && (
                  <div className="mt-4 space-y-2">
                    <QualityBar label="Overall Quality" value={research.report.quality_score} />
                    <QualityBar label="Source Quality" value={research.report.source_quality} />
                    <QualityBar label="Evidence Coverage" value={research.report.evidence_coverage} />
                    <QualityBar label="Claim Verification" value={research.report.claim_verification} />
                    <QualityBar label="Citation Coverage" value={research.report.citation_coverage} />
                  </div>
                )}
              </div>

              {/* Agent Activity */}
              {sortedAgentRuns.length > 0 && (
                <div>
                  <h3 className="text-sm font-medium text-gray-400 mb-3">Agent Activity</h3>
                  <div className="space-y-2">
                    {sortedAgentRuns.map((run) => {
                      const expanded = expandedAgents.has(run.id);
                      const duration =
                        run.started_at && run.completed_at
                          ? ((new Date(run.completed_at).getTime() - new Date(run.started_at).getTime()) / 1000).toFixed(1)
                          : null;

                      return (
                        <div key={run.id} className="agent-card">
                          <button
                            className="w-full flex items-center gap-3"
                            onClick={() => toggleAgent(run.id)}
                          >
                            <span className={
                              run.status === "running"
                                ? "text-yellow-400"
                                : run.status === "completed"
                                ? "text-green-400"
                                : run.status === "failed"
                                ? "text-red-400"
                                : "text-gray-500"
                            }>
                              {run.status === "running" ? <Loader2 size={14} className="animate-spin" /> :
                               run.status === "completed" ? <CheckCircle size={14} /> :
                               run.status === "failed" ? <XCircle size={14} /> :
                               <Clock size={14} />}
                            </span>
                            <span className="text-gray-300 text-sm flex-1 text-left">
                              {AGENT_LABELS[run.agent_type] || run.agent_type}
                            </span>
                            {duration && (
                              <span className="text-xs text-gray-500">{duration}s</span>
                            )}
                            {expanded ? <ChevronDown size={14} className="text-gray-600" /> : <ChevronRight size={14} className="text-gray-600" />}
                          </button>

                          {expanded && (
                            <div className="mt-3 pl-5 text-xs text-gray-500 space-y-1 border-t border-gray-700/50 pt-2">
                              {run.metadata_?.queries && (
                                <div>
                                  <p className="text-gray-400 font-medium mb-1">Queries:</p>
                                  {(run.metadata_.queries as string[]).map((q, i) => (
                                    <p key={i} className="font-mono truncate">· {q}</p>
                                  ))}
                                </div>
                              )}
                              {run.metadata_?.sources_found != null && (
                                <p>Sources found: {run.metadata_.sources_found} · Fetched: {run.metadata_.sources_fetched}</p>
                              )}
                              {run.error && <p className="text-red-400">Error: {run.error}</p>}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Verified Claims */}
              {research.claims && research.claims.length > 0 && (
                <div>
                  <h3 className="text-sm font-medium text-gray-400 mb-3">Verified Claims</h3>
                  <div className="space-y-2">
                    {research.claims.slice(0, 10).map((claim) => (
                      <div key={claim.id} className="agent-card">
                        <div className="flex items-start gap-2">
                          <span className={
                            claim.verdict === "confirmed" ? "text-green-400" :
                            claim.verdict === "qualified" ? "text-yellow-400" :
                            claim.verdict === "contradicted" ? "text-red-400" : "text-gray-500"
                          }>
                            {claim.verdict === "confirmed" ? "✓" :
                             claim.verdict === "qualified" ? "~" :
                             claim.verdict === "contradicted" ? "✗" : "?"}
                          </span>
                          <div className="flex-1">
                            <p className="text-sm text-gray-300">{claim.claim}</p>
                            {claim.contradiction && (
                              <p className="text-xs text-yellow-500 mt-1">Note: {claim.contradiction}</p>
                            )}
                          </div>
                          <span className="text-xs text-gray-500 shrink-0">
                            {Math.round(claim.confidence * 100)}%
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Running indicator */}
              {research.status === "running" && (
                <div className="flex items-center gap-3 py-4 text-gray-500 text-sm">
                  <Loader2 size={16} className="animate-spin text-brand-500" />
                  Agents are working...
                </div>
              )}
            </div>
          ) : (
            /* Report tab */
            <div className="p-6">
              {research.report ? (
                <div className="report-content max-w-3xl">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {research.report.content}
                  </ReactMarkdown>
                </div>
              ) : (
                <div className="flex items-center justify-center h-64 text-gray-500">
                  {research.status === "running" ? (
                    <div className="text-center">
                      <Loader2 size={32} className="animate-spin text-brand-500 mx-auto mb-3" />
                      <p>Report generating...</p>
                    </div>
                  ) : (
                    <p>No report available</p>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      </main>

      {/* Right: Evidence Panel */}
      <aside className="w-80 panel border-l border-r-0">
        <div className="p-4 border-b border-gray-800">
          <h3 className="text-sm font-semibold text-gray-300">Evidence Explorer</h3>
          <p className="text-xs text-gray-500 mt-1">
            {research.sources?.length || 0} sources · {research.evidence?.length || 0} evidence items
          </p>
        </div>

        {/* Sources */}
        {research.sources && research.sources.length > 0 && (
          <div className="border-b border-gray-800">
            <p className="text-xs font-medium text-gray-500 uppercase tracking-wider px-4 py-2">Sources</p>
            <div className="divide-y divide-gray-800/50">
              {research.sources.slice(0, 15).map((source) => (
                <div key={source.id} className="px-4 py-2.5 hover:bg-gray-800/40 transition-colors">
                  <div className="flex items-start gap-2">
                    <Globe size={12} className="text-gray-500 mt-0.5 shrink-0" />
                    <div className="flex-1 min-w-0">
                      <p className="text-xs text-gray-300 truncate">{source.title || source.domain}</p>
                      <p className="text-xs text-gray-600 truncate">{source.domain}</p>
                    </div>
                    <a
                      href={source.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-gray-600 hover:text-brand-400 transition-colors shrink-0"
                    >
                      <ExternalLink size={11} />
                    </a>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Evidence */}
        {research.evidence && research.evidence.length > 0 && (
          <div>
            <p className="text-xs font-medium text-gray-500 uppercase tracking-wider px-4 py-2">Evidence</p>
            <div className="divide-y divide-gray-800/50">
              {research.evidence.slice(0, 20).map((ev) => (
                <button
                  key={ev.id}
                  onClick={() => setSelectedEvidence(selectedEvidence?.id === ev.id ? null : ev)}
                  className="w-full px-4 py-3 text-left hover:bg-gray-800/40 transition-colors"
                >
                  <p className="text-xs text-gray-300 line-clamp-2">{ev.claim}</p>
                  <div className="flex items-center gap-2 mt-1">
                    <div className="flex-1 bg-gray-700 rounded-full h-1">
                      <div
                        className="bg-brand-500 h-1 rounded-full"
                        style={{ width: `${Math.round(ev.confidence * 100)}%` }}
                      />
                    </div>
                    <span className="text-xs text-gray-500">{Math.round(ev.confidence * 100)}%</span>
                  </div>
                  {selectedEvidence?.id === ev.id && (
                    <p className="text-xs text-gray-500 mt-2 italic">"{ev.excerpt.slice(0, 200)}..."</p>
                  )}
                </button>
              ))}
            </div>
          </div>
        )}

        {!research.sources?.length && !research.evidence?.length && (
          <div className="flex items-center justify-center h-40 text-gray-600 text-sm">
            {research.status === "running" ? "Collecting evidence..." : "No evidence yet"}
          </div>
        )}
      </aside>
    </div>
  );
}
