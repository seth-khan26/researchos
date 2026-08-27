"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, FlaskConical, Zap, BarChart2, Layers } from "lucide-react";

const DEPTH_OPTIONS = [
  { value: "quick", label: "Quick", desc: "2-3 dimensions · ~2 min", icon: <Zap size={16} /> },
  { value: "standard", label: "Standard", desc: "4-5 dimensions · ~5 min", icon: <BarChart2 size={16} /> },
  { value: "deep", label: "Deep", desc: "6-8 dimensions · ~12 min", icon: <Layers size={16} /> },
];

const FORMAT_OPTIONS = [
  { value: "report", label: "Research Report" },
  { value: "executive_summary", label: "Executive Summary" },
  { value: "technical_comparison", label: "Technical Comparison" },
  { value: "recommendation", label: "Recommendation" },
];

const SOURCE_OPTIONS = [
  { value: "web", label: "Web" },
  { value: "academic", label: "Academic Papers" },
  { value: "documentation", label: "Documentation" },
];

export default function NewResearchPage() {
  const router = useRouter();
  const [question, setQuestion] = useState("");
  const [context, setContext] = useState("");
  const [depth, setDepth] = useState("standard");
  const [format, setFormat] = useState("report");
  const [sources, setSources] = useState(["web", "academic", "documentation"]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function toggleSource(value: string) {
    setSources((prev) =>
      prev.includes(value) ? prev.filter((s) => s !== value) : [...prev, value]
    );
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (question.trim().length < 10) {
      setError("Please enter a more detailed research question.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const res = await fetch("/api/research", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: question.trim(),
          context: context.trim() || null,
          depth,
          output_format: format,
          sources,
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      router.push(`/research/${data.id}`);
    } catch (err: any) {
      setError(err.message || "Failed to create research");
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-gray-950">
      <header className="border-b border-gray-800 px-6 py-4 flex items-center gap-3">
        <Link href="/" className="btn-ghost p-2">
          <ArrowLeft size={18} />
        </Link>
        <FlaskConical size={20} className="text-brand-500" />
        <span className="font-semibold">New Research</span>
      </header>

      <main className="max-w-2xl mx-auto px-6 py-10">
        <h1 className="text-2xl font-bold text-gray-100 mb-2">What do you want to research?</h1>
        <p className="text-gray-400 mb-8">
          Ask a complex question. The more specific, the better the research.
        </p>

        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Question */}
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">Research Question *</label>
            <textarea
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder='e.g. "Compare Kafka, Pulsar, and Redpanda for a high-throughput event-driven SaaS platform. Evaluate scalability, operational complexity, delivery semantics, and cost."'
              rows={4}
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 text-gray-200 placeholder-gray-500 focus:outline-none focus:border-brand-500 resize-none"
            />
          </div>

          {/* Context */}
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Optional Context
            </label>
            <textarea
              value={context}
              onChange={(e) => setContext(e.target.value)}
              placeholder="What are you trying to accomplish? Any constraints or preferences?"
              rows={2}
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-4 py-3 text-gray-200 placeholder-gray-500 focus:outline-none focus:border-brand-500 resize-none"
            />
          </div>

          {/* Depth */}
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-3">Research Depth</label>
            <div className="grid grid-cols-3 gap-3">
              {DEPTH_OPTIONS.map((opt) => (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => setDepth(opt.value)}
                  className={`p-4 rounded-lg border text-left transition-all ${
                    depth === opt.value
                      ? "border-brand-500 bg-brand-500/10"
                      : "border-gray-700 bg-gray-800/50 hover:border-gray-600"
                  }`}
                >
                  <div className={`mb-2 ${depth === opt.value ? "text-brand-400" : "text-gray-500"}`}>
                    {opt.icon}
                  </div>
                  <p className="text-sm font-medium text-gray-200">{opt.label}</p>
                  <p className="text-xs text-gray-500 mt-0.5">{opt.desc}</p>
                </button>
              ))}
            </div>
          </div>

          {/* Output Format */}
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">Output Format</label>
            <div className="grid grid-cols-2 gap-2">
              {FORMAT_OPTIONS.map((opt) => (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => setFormat(opt.value)}
                  className={`p-3 rounded-lg border text-sm text-left transition-all ${
                    format === opt.value
                      ? "border-brand-500 bg-brand-500/10 text-brand-300"
                      : "border-gray-700 bg-gray-800/50 text-gray-400 hover:border-gray-600"
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          {/* Sources */}
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">Sources</label>
            <div className="flex gap-2 flex-wrap">
              {SOURCE_OPTIONS.map((opt) => (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => toggleSource(opt.value)}
                  className={`px-4 py-2 rounded-lg border text-sm transition-all ${
                    sources.includes(opt.value)
                      ? "border-brand-500 bg-brand-500/10 text-brand-300"
                      : "border-gray-700 bg-gray-800/50 text-gray-500 hover:border-gray-600"
                  }`}
                >
                  {sources.includes(opt.value) && "✓ "}
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          {error && (
            <p className="text-red-400 text-sm bg-red-500/10 border border-red-500/20 rounded-lg px-4 py-3">
              {error}
            </p>
          )}

          <button type="submit" disabled={loading} className="btn-primary w-full py-3 text-base">
            {loading ? "Starting Research..." : "Start Research"}
          </button>
        </form>
      </main>
    </div>
  );
}
