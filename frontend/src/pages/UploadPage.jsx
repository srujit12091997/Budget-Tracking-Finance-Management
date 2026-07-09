import { useMemo, useRef, useState } from "react";
import { api } from "../api";
import Badge from "../components/ui/Badge";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import EmptyState from "../components/ui/EmptyState";
import LoadingSkeleton from "../components/ui/LoadingSkeleton";
import PageHeader from "../components/ui/PageHeader";
import Table from "../components/ui/Table";
import { useToast } from "../components/ui/ToastProvider";
import { formatDate } from "../lib/format";

function wait(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function mapErrorsToRows(errors = []) {
  return errors.map((message, idx) => {
    const match = String(message).match(/row\s+(\d+)/i);
    return {
      id: `${idx}-${message.slice(0, 20)}`,
      row: match ? Number(match[1]) : "Unknown",
      issue: message,
    };
  });
}

async function inferCsvDateRange(file) {
  if (!file || !String(file.name).toLowerCase().endsWith(".csv")) return null;
  try {
    const text = await file.text();
    const lines = text.split(/\r?\n/).filter(Boolean).slice(0, 1000);
    if (lines.length < 2) return null;
    const headers = lines[0].split(",").map((value) => value.trim().toLowerCase());
    const dateHeaderIndex = headers.findIndex((value) => value.includes("date"));

    const foundDates = [];
    for (let i = 1; i < lines.length; i += 1) {
      const row = lines[i].split(",");
      const candidates = dateHeaderIndex >= 0 ? [row[dateHeaderIndex]] : row;
      for (const cell of candidates) {
        const value = (cell || "").trim().replace(/^"|"$/g, "");
        if (!value) continue;
        const parsed = new Date(value);
        if (!Number.isNaN(parsed.getTime())) {
          foundDates.push(parsed);
          break;
        }
      }
    }
    if (!foundDates.length) return null;
    foundDates.sort((a, b) => a.getTime() - b.getTime());
    return { start: foundDates[0], end: foundDates[foundDates.length - 1] };
  } catch {
    return null;
  }
}

export default function UploadPage({ userId, onUploaded }) {
  const fileInputRef = useRef(null);
  const { pushToast } = useToast();

  const [file, setFile] = useState(null);
  const [inferredRange, setInferredRange] = useState(null);
  const [job, setJob] = useState(null);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("Waiting for upload.");
  const [progress, setProgress] = useState(0);
  const [dragActive, setDragActive] = useState(false);

  const [seeding, setSeeding] = useState(false);
  const diagnostics = useMemo(() => mapErrorsToRows(job?.errors || []), [job]);
  const accepts = ".csv,.xlsx,.xls,.pdf";

  async function handleLoadSample() {
    if (seeding || busy) return;
    setSeeding(true);
    try {
      const result = await api.loadSampleData();
      pushToast({
        title: "Sample data loaded",
        message: `${result.rows_inserted} demo transactions added.`,
        variant: "success",
      });
      onUploaded?.();
    } catch (err) {
      pushToast({ title: "Could not load sample data", message: err.message, variant: "danger" });
    } finally {
      setSeeding(false);
    }
  }

  async function setSelectedFile(nextFile) {
    setFile(nextFile || null);
    setJob(null);
    setStatus(nextFile ? "File selected. Ready to upload." : "Waiting for upload.");
    setProgress(0);
    if (nextFile) {
      const range = await inferCsvDateRange(nextFile);
      setInferredRange(range);
    } else {
      setInferredRange(null);
    }
  }

  async function handleUpload() {
    if (!file || busy) {
      pushToast({ title: "Select a file first", variant: "warning" });
      return;
    }
    setBusy(true);
    setProgress(12);
    setStatus("Uploading file...");
    setJob(null);
    try {
      const queued = await api.uploadFile(file);
      setJob(queued);
      setProgress(28);
      setStatus(`File accepted. Job ${queued.job_id} queued for parsing.`);
      const startedAt = Date.now();

      while (Date.now() - startedAt < 120000) {
        await wait(1200);
        const current = await api.uploadJob(queued.job_id);
        setJob(current);

        if (current.status === "queued") {
          setProgress((prev) => Math.min(prev + 4, 38));
          setStatus("Queued for processing...");
          continue;
        }
        if (current.status === "running" || current.status === "processing") {
          setProgress((prev) => Math.min(prev + 8, 90));
          setStatus("Parsing and normalizing transactions...");
          continue;
        }
        if (current.status === "completed" || current.status === "completed_with_errors") {
          setProgress(100);
          setStatus(
            `Completed. Parsed ${current.rows_total} rows, inserted ${current.rows_inserted}, rejected ${current.rows_rejected}.`
          );
          pushToast({
            title: "Ingestion complete",
            message: `${current.rows_inserted} rows inserted.`,
            variant: current.rows_rejected ? "warning" : "success",
          });
          onUploaded?.();
          setBusy(false);
          return;
        }
        if (current.status === "failed") {
          setProgress(100);
          setStatus("Upload failed during parsing.");
          pushToast({ title: "Ingestion failed", variant: "danger" });
          setBusy(false);
          return;
        }
      }

      setStatus("Processing is still running. Keep this page open and refresh status shortly.");
    } catch (err) {
      setStatus(`Upload failed: ${err.message}`);
      pushToast({ title: "Upload failed", message: err.message, variant: "danger" });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="page-stack">
      <PageHeader
        title="Upload"
        subtitle="Drop statements or transaction exports and monitor parsing diagnostics in real time."
        actions={
          <div className="header-filter-group">
            <Button variant="secondary" onClick={handleLoadSample} loading={seeding} disabled={busy}>
              {seeding ? "Loading..." : "Load Sample Data"}
            </Button>
            <Button onClick={handleUpload} loading={busy}>
              {busy ? "Processing..." : "Upload & Parse"}
            </Button>
          </div>
        }
      />

      <Card>
        <div
          className={`upload-dropzone ${dragActive ? "is-active" : ""}`}
          onDragOver={(event) => {
            event.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={() => setDragActive(false)}
          onDrop={(event) => {
            event.preventDefault();
            setDragActive(false);
            setSelectedFile(event.dataTransfer.files?.[0] || null);
          }}
          onClick={() => fileInputRef.current?.click()}
          role="button"
          tabIndex={0}
          onKeyDown={(event) => {
            if (event.key === "Enter" || event.key === " ") fileInputRef.current?.click();
          }}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept={accepts}
            className="hidden-input"
            onChange={(event) => setSelectedFile(event.target.files?.[0] || null)}
          />
          <p className="dropzone-title">Drag and drop file here, or click to browse</p>
          <p className="dropzone-subtitle">Supported formats: CSV, XLSX, XLS, PDF</p>
          {file ? <Badge tone="info">{file.name}</Badge> : null}
        </div>

        {file ? (
          <div className="upload-meta-grid">
            <div className="meta-item">
              <span>File Name</span>
              <strong>{file.name}</strong>
            </div>
            <div className="meta-item">
              <span>File Size</span>
              <strong>{Math.max(1, Math.round(file.size / 1024))} KB</strong>
            </div>
            <div className="meta-item">
              <span>File Type</span>
              <strong>{file.type || "Unknown"}</strong>
            </div>
            <div className="meta-item">
              <span>Date Range Detected</span>
              <strong>
                {inferredRange ? `${formatDate(inferredRange.start)} to ${formatDate(inferredRange.end)}` : "Not detected"}
              </strong>
            </div>
          </div>
        ) : (
          <EmptyState title="No transactions yet" description="Upload a file to get started." />
        )}

        <div className="progress-block">
          <div className="progress-label-row">
            <span>Upload Progress</span>
            <strong>{progress}%</strong>
          </div>
          <div className="progress-track">
            <div className="progress-fill" style={{ width: `${progress}%` }} />
          </div>
          <p className="muted-text">{status}</p>
        </div>
      </Card>

      <div className="two-col-grid">
        <Card title="Ingestion Results" subtitle="Current upload job summary">
          {!job ? (
            <LoadingSkeleton rows={4} />
          ) : (
            <div className="upload-meta-grid">
              <div className="meta-item">
                <span>Status</span>
                <Badge tone={job.status.startsWith("completed") ? "success" : job.status === "failed" ? "danger" : "info"}>
                  {job.status}
                </Badge>
              </div>
              <div className="meta-item">
                <span>Rows Parsed</span>
                <strong>{job.rows_total}</strong>
              </div>
              <div className="meta-item">
                <span>Rows Inserted</span>
                <strong>{job.rows_inserted}</strong>
              </div>
              <div className="meta-item">
                <span>Errors Detected</span>
                <strong>{job.rows_rejected}</strong>
              </div>
              <div className="meta-item">
                <span>Format</span>
                <strong>{job.file_format}</strong>
              </div>
              <div className="meta-item">
                <span>Date Range Detected</span>
                <strong>{inferredRange ? `${formatDate(inferredRange.start)} to ${formatDate(inferredRange.end)}` : "Not available in parser output"}</strong>
              </div>
            </div>
          )}
        </Card>

        <Card title="Parsing Status" subtitle="Live parser diagnostics">
          {!job ? (
            <p className="muted-text">No active job yet.</p>
          ) : (
            <div className="status-badge-row">
              <Badge tone="info">{job.file_format}</Badge>
              <Badge tone={job.status === "failed" ? "danger" : "success"}>{job.status}</Badge>
              <Badge tone={job.rows_rejected ? "warning" : "success"}>{job.rows_rejected} rejected</Badge>
            </div>
          )}
        </Card>
      </div>

      <Card title="Ingestion Diagnostics" subtitle="Row-level parser and validation issues">
        <Table
          columns={[
            { key: "row", label: "Row", sortable: true },
            { key: "issue", label: "Issue" },
          ]}
          rows={diagnostics}
          rowKey="id"
          emptyTitle="No diagnostics found"
          emptyDescription="Parser did not return row-level errors for this upload."
        />
      </Card>
    </div>
  );
}
