import { useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  Building2,
  CheckCircle2,
  Clock3,
  Download,
  ExternalLink,
  Files,
  FileWarning,
  Globe2,
  RefreshCw,
  SearchCheck,
  ShieldAlert,
  Star,
} from "lucide-react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8001";

async function api(path, options) {
  const response = await fetch(`${API_BASE}${path}`, options);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${response.status}`);
  }
  return response.json();
}

function categoryClass(category) {
  return (category || "pending").toLowerCase();
}

function formatDocumentType(type) {
  return type
    .split("_")
    .map((part) => (part === "bbbee" ? "B-BBEE" : part[0].toUpperCase() + part.slice(1)))
    .join(" ");
}

function formatDate(value) {
  if (!value) return "Not recorded";
  return new Intl.DateTimeFormat("en", { dateStyle: "medium" }).format(
    new Date(`${value}T00:00:00`)
  );
}

function App() {
  const [suppliers, setSuppliers] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [supplier, setSupplier] = useState(null);
  const [report, setReport] = useState(null);
  const [documentStatuses, setDocumentStatuses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [documentsLoading, setDocumentsLoading] = useState(false);
  const [running, setRunning] = useState(false);
  const [exporting, setExporting] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api("/suppliers")
      .then((data) => {
        setSuppliers(data);
        setSelectedId(data[0]?.id || null);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    setError("");
    setDocumentsLoading(true);
    Promise.all([
      api(`/suppliers/${selectedId}`),
      api(`/suppliers/${selectedId}/risk-report/latest`).catch(() => null),
      api(`/suppliers/${selectedId}/documents/status`),
    ])
      .then(([supplierData, reportData, statusData]) => {
        setSupplier(supplierData);
        setReport(reportData);
        setDocumentStatuses(statusData);
      })
      .catch((err) => setError(err.message))
      .finally(() => setDocumentsLoading(false));
  }, [selectedId]);

  const documentFindings = useMemo(() => {
    return (report?.evidence || []).filter(
      (item) => item.source === "document" && item.status && item.status !== "valid"
    );
  }, [report]);

  const runRiskCheck = async () => {
    if (!selectedId) return;
    setRunning(true);
    setError("");
    try {
      const nextReport = await api(`/suppliers/${selectedId}/risk-check`, { method: "POST" });
      setReport(nextReport);
      const refreshed = await api("/suppliers");
      const refreshedStatuses = await api(`/suppliers/${selectedId}/documents/status`);
      setSuppliers(refreshed);
      setDocumentStatuses(refreshedStatuses);
    } catch (err) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  };

  const exportReport = async (format) => {
    if (!selectedId || !report) return;
    setExporting(format);
    setError("");
    try {
      const response = await fetch(
        `${API_BASE}/suppliers/${selectedId}/risk-report/latest/export?format=${format}`
      );
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.detail || `Export failed: ${response.status}`);
      }
      const disposition = response.headers.get("content-disposition") || "";
      const filename =
        disposition.match(/filename="([^"]+)"/)?.[1] ||
        `supplier-risk-report.${format === "markdown" ? "md" : "json"}`;
      const blobUrl = URL.createObjectURL(await response.blob());
      const downloadLink = document.createElement("a");
      downloadLink.href = blobUrl;
      downloadLink.download = filename;
      document.body.appendChild(downloadLink);
      downloadLink.click();
      downloadLink.remove();
      URL.revokeObjectURL(blobUrl);
    } catch (err) {
      setError(err.message);
    } finally {
      setExporting("");
    }
  };

  if (loading) {
    return <main className="loading">Loading Procure Africa Risk Check...</main>;
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><SearchCheck size={24} /></div>
          <div>
            <h1>Procure Africa Risk Check</h1>
            <p>Supplier due diligence demo</p>
          </div>
        </div>

        <div className="supplier-list">
          {suppliers.map((item) => (
            <button
              key={item.id}
              className={`supplier-row ${item.id === selectedId ? "selected" : ""}`}
              onClick={() => setSelectedId(item.id)}
              aria-pressed={item.id === selectedId}
            >
              <span className="supplier-name">{item.company_name}</span>
              <span className="supplier-meta">{item.industry_category}</span>
              <span className={`mini-badge ${categoryClass(item.latest_risk_category)}`}>
                {item.latest_risk_category || "Not checked"}
              </span>
            </button>
          ))}
        </div>
      </aside>

      <main className="workspace">
        <header className="topbar">
          <div>
            <p className="section-label">Buyer dashboard</p>
            <h2>{supplier?.company_name || "Select a supplier"}</h2>
          </div>
          <div className="topbar-actions">
            <button
              className="export-button"
              onClick={() => exportReport("json")}
              disabled={!report || Boolean(exporting)}
            >
              <Download size={17} />
              {exporting === "json" ? "Exporting" : "Export JSON"}
            </button>
            <button
              className="export-button"
              onClick={() => exportReport("markdown")}
              disabled={!report || Boolean(exporting)}
            >
              <Download size={17} />
              {exporting === "markdown" ? "Exporting" : "Export Markdown"}
            </button>
            <button
              className="run-button"
              onClick={runRiskCheck}
              disabled={running || !supplier}
              aria-live="polite"
            >
              {running ? <RefreshCw className="spin" size={18} /> : <ShieldAlert size={18} />}
              {running ? "Running check" : "Run Risk Check"}
            </button>
          </div>
        </header>

        {error && <div className="error-banner">{error}</div>}

        {supplier && (
          <div className="dashboard-grid">
            <section className="panel supplier-card">
              <div className="panel-title">
                <Building2 size={18} />
                Supplier profile
              </div>
              <div className="profile-grid">
                <Metric label="Industry" value={supplier.industry_category} />
                <Metric label="Location" value={supplier.location} />
                <Metric label="Years operating" value={supplier.years_in_operation} />
                <Metric label="Profile complete" value={`${supplier.profile_completeness}%`} />
              </div>
            </section>

            <section className="panel score-panel">
              <div className="risk-score">
                <span>{report?.risk_score ?? "--"}</span>
                <small>/100</small>
              </div>
              <div>
                <p className="section-label">Risk score</p>
                <span className={`risk-badge ${categoryClass(report?.risk_category)}`}>
                  {report?.risk_category || "Pending"}
                </span>
              </div>
            </section>

            <section className="panel documents-panel">
              <div className="panel-heading-row">
                <div>
                  <div className="panel-title">
                    <Files size={18} />
                    Documents
                  </div>
                  <p className="panel-description">
                    Required evidence, extraction state, expiry status, and grounded snippets.
                  </p>
                </div>
                <span className="document-count">{documentStatuses.length}/6 checks</span>
              </div>
              {documentsLoading ? (
                <EmptyState message="Loading document evidence..." />
              ) : (
                <div className="document-status-grid">
                  {documentStatuses.map((item) => (
                    <DocumentStatusCard key={item.document_type} item={item} />
                  ))}
                </div>
              )}
            </section>

            <section className="panel findings-panel">
              <div className="panel-title">
                <AlertTriangle size={18} />
                Key findings
              </div>
              {report ? (
                <ul className="finding-list">
                  {report.key_risk_indicators.length ? (
                    report.key_risk_indicators.map((finding) => <li key={finding}>{finding}</li>)
                  ) : (
                    <li>No material risk indicators were found in the demo data.</li>
                  )}
                </ul>
              ) : (
                <EmptyState message="Run a risk check to generate findings." />
              )}
            </section>

            <section className="panel">
              <div className="panel-title">
                <FileWarning size={18} />
                Document warnings
              </div>
              {report ? (
                <div className="warning-stack">
                  {documentFindings.length ? (
                    documentFindings.map((item, index) => (
                      <div className={`warning-row ${item.status}`} key={`${item.document_type}-${index}`}>
                        <span>{formatDocumentType(item.document_type)}</span>
                        <strong>{item.finding_title || item.status.replace("_", " ")}</strong>
                        <p>{item.explanation || item.message}</p>
                        {item.extracted_text_snippet && (
                          <blockquote className="finding-snippet">{item.extracted_text_snippet}</blockquote>
                        )}
                        <div className="finding-source">
                          <span>Evidence</span>
                          <code>{item.evidence_source || "Not available"}</code>
                        </div>
                        {item.recommended_action && (
                          <div className="finding-action">
                            <strong>Recommended action</strong>
                            <p>{item.recommended_action}</p>
                          </div>
                        )}
                      </div>
                    ))
                  ) : (
                    <EmptyState message="Required documents passed the demo checks." />
                  )}
                </div>
              ) : (
                <EmptyState message="No document assessment has been run yet." />
              )}
            </section>

            <section className="panel">
              <div className="panel-title">
                <Star size={18} />
                Platform activity
              </div>
              <div className="profile-grid compact">
                <Metric label="Rating" value={supplier.platform_activity.supplier_rating.toFixed(1)} />
                <Metric label="Buyer reviews" value={supplier.platform_activity.buyer_reviews_count} />
                <Metric label="RFQs" value={supplier.platform_activity.rfq_participation_count} />
                <Metric label="Response rate" value={`${supplier.platform_activity.response_rate}%`} />
                <Metric label="Awards" value={supplier.platform_activity.awards_count} />
              </div>
            </section>

            <section className="panel">
              <div className="panel-title">
                <Globe2 size={18} />
                Public information
              </div>
              <div className="public-list">
                <Presence label="Website" value={supplier.public_information.website_url} />
                <Presence label="LinkedIn" value={supplier.public_information.linkedin_url} />
                <Metric label="News mentions" value={supplier.public_information.public_news_mentions_count} />
                <FlagPresence flagged={supplier.public_information.adverse_information_flag} />
              </div>
            </section>

            <section className="panel summary-panel">
              <div className="panel-title">
                <CheckCircle2 size={18} />
                AI-style summary
              </div>
              <p>{report?.ai_summary || "Run a risk check to create a grounded summary from structured findings."}</p>
              {report?.recommendation && (
                <div className="recommendation">
                  <strong>Recommendation</strong>
                  <span>{report.recommendation}</span>
                </div>
              )}
            </section>

            <section className="panel evidence-panel">
              <div className="panel-title">
                <Clock3 size={18} />
                Evidence and reasons
              </div>
              {report ? (
                <>
                  <div className="breakdown">
                    {Object.entries(report.score_breakdown).map(([label, value]) => (
                      <Metric key={label} label={label.replace("_", " ")} value={`+${value}`} />
                    ))}
                  </div>
                  <ul className="evidence-list">
                    {report.explanation.map((item) => <li key={item}>{item}</li>)}
                  </ul>
                </>
              ) : (
                <EmptyState message="Score breakdown will appear here after the check." />
              )}
            </section>
          </div>
        )}
      </main>
    </div>
  );
}

function Metric({ label, value }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function DocumentStatusCard({ item }) {
  return (
    <article className={`document-status-card ${item.status}`}>
      <div className="document-card-header">
        <strong>{item.label}</strong>
        <span className={`status-pill ${item.status}`}>{item.status.replaceAll("_", " ")}</span>
      </div>
      <dl className="document-metadata">
        <div>
          <dt>File</dt>
          <dd>{item.filename || "Not provided"}</dd>
        </div>
        <div>
          <dt>Expiry</dt>
          <dd>{formatDate(item.expires_at)}</dd>
        </div>
        <div>
          <dt>Extraction</dt>
          <dd>{item.extraction_status?.replaceAll("_", " ") || "Not available"}</dd>
        </div>
      </dl>
      {item.evidence_snippet ? (
        <blockquote className="evidence-snippet">{item.evidence_snippet}</blockquote>
      ) : (
        <p className="document-no-evidence">No extracted evidence snippet available.</p>
      )}
    </article>
  );
}

function Presence({ label, value }) {
  const present = Boolean(value);
  return (
    <div className="presence">
      <span>{label}</span>
      <strong className={present ? "present" : "missing"}>{present ? "Present" : "Missing"}</strong>
      {value && (
        <a href={value} target="_blank" rel="noreferrer">
          <ExternalLink size={14} />
        </a>
      )}
    </div>
  );
}

function FlagPresence({ flagged }) {
  return (
    <div className="presence">
      <span>Adverse flag</span>
      <strong className={flagged ? "missing" : "present"}>{flagged ? "Flag present" : "Not flagged"}</strong>
    </div>
  );
}

function EmptyState({ message }) {
  return <p className="empty-state">{message}</p>;
}

export default App;
