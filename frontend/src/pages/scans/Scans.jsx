import React, { useCallback, useEffect, useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import { AlertTriangle, CheckCircle2, Play, RefreshCw, ShieldCheck, XCircle } from "lucide-react";
import api from "lib/api";
import { Button } from "components/ui/button";
import { Card, CardContent, CardHeader } from "components/ui/card";
import { Input } from "components/ui/input";
import { Label } from "components/ui/label";
import { useI18n } from "i18n";

const PROFILES = ["smart", "quick", "web", "api", "repository", "container", "full"];
const TERMINAL = new Set(["completed", "failed", "cancelled"]);
const severityColor = {
  critical: "bg-red-950 text-red-200", high: "bg-red-900/70 text-red-200",
  medium: "bg-amber-900/70 text-amber-100", low: "bg-blue-900/70 text-blue-100",
  info: "bg-slate-700 text-slate-100", unknown: "bg-slate-700 text-slate-100",
};

function ScanForm({ pentestId, onCreated }) {
  const { t } = useI18n();
  const [form, setForm] = useState({ profile: "smart", url: "", repository: "", image: "",
    authorized: false, activeScan: false, activeConfirmation: "", allowPrivate: false,
    authType: "none", username: "", password: "", token: "", cookie: "", tools: "",
    domain: "", realm: "", loginUrl: "", totp: "", tokenEndpoint: "", authContext: "" });
  const [sourceArchive, setSourceArchive] = useState(null);
  const [imageArchive, setImageArchive] = useState(null);
  const [apiSpec, setApiSpec] = useState(null);
  const [advanced, setAdvanced] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const update = (key, value) => setForm((old) => ({ ...old, [key]: value }));

  const submit = async (event) => {
    event.preventDefault(); setSaving(true); setError("");
    const inputs = { url: form.url || undefined, repository: form.repository || undefined,
      image: form.image || undefined, source_archive: sourceArchive ? true : undefined,
      image_archive: imageArchive ? true : undefined, api_spec: apiSpec ? true : undefined };
    const credentials = {};
    if (form.authType !== "none") {
      credentials.zap = { type: form.authType, username: form.username, password: form.password,
        token: form.token, cookie: form.cookie, domain: form.domain, realm: form.realm,
        login_url: form.loginUrl, totp: form.totp, token_endpoint: form.tokenEndpoint };
      if (["client-certificate", "script"].includes(form.authType)) {
        try { credentials.zap.context = JSON.parse(form.authContext || "{}"); }
        catch (_) { setError(t("scan.invalidAuthContext")); setSaving(false); return; }
      }
    }
    const body = new FormData();
    body.append("inputs", JSON.stringify(inputs)); body.append("profile", form.profile);
    body.append("authorized", String(form.authorized)); body.append("active_scan", String(form.activeScan));
    body.append("active_authorized", String(form.activeScan && form.authorized));
    body.append("active_confirmation", form.activeConfirmation);
    body.append("config", JSON.stringify({ allow_private: form.allowPrivate }));
    body.append("credentials", JSON.stringify(credentials));
    if (pentestId) body.append("pentest", pentestId);
    if (advanced && form.tools.trim()) body.append("tools", form.tools);
    if (sourceArchive) body.append("source_archive", sourceArchive);
    if (imageArchive) body.append("image_archive", imageArchive);
    if (apiSpec) body.append("api_spec_file", apiSpec);
    try {
      const response = await api.post("/api/scans/", body, { headers: { "Content-Type": "multipart/form-data" } });
      setForm((old) => ({ ...old, url: "", repository: "", image: "", activeScan: false,
        activeConfirmation: "", password: "", token: "", cookie: "" }));
      setSourceArchive(null); setImageArchive(null); setApiSpec(null); onCreated(response.data);
    } catch (err) { setError(err.response?.data?.detail || t("scan.createError")); }
    finally { setSaving(false); }
  };

  return <Card>
    <CardHeader><div className="flex items-center justify-between">
      <div><h2 className="text-lg font-semibold">{t("scan.new")}</h2><p className="text-sm text-muted-foreground">{t("scan.newHint")}</p></div>
      <Button type="button" variant="outline" size="sm" onClick={() => setAdvanced(!advanced)}>{advanced ? t("scan.simple") : t("scan.advanced")}</Button>
    </div></CardHeader>
    <CardContent><form onSubmit={submit} className="space-y-5">
      <div className="grid gap-4 md:grid-cols-3">
        <div><Label>{t("scan.url")}</Label><Input value={form.url} onChange={(e) => update("url", e.target.value)} placeholder="https://app.example.com" /></div>
        <div><Label>{t("scan.repository")}</Label><Input value={form.repository} onChange={(e) => update("repository", e.target.value)} placeholder="https://github.com/org/project.git" /></div>
        <div><Label>{t("scan.image")}</Label><Input value={form.image} onChange={(e) => update("image", e.target.value)} placeholder="registry.example.com/app:tag" /></div>
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        <div><Label>{t("scan.sourceArchive")}</Label><Input type="file" accept=".zip" onChange={(e) => setSourceArchive(e.target.files?.[0] || null)} /></div>
        <div><Label>{t("scan.imageArchive")}</Label><Input type="file" accept=".tar,.tar.gz" onChange={(e) => setImageArchive(e.target.files?.[0] || null)} /></div>
        <div><Label>{t("scan.apiSpec")}</Label><Input type="file" accept=".json,.yaml,.yml" onChange={(e) => setApiSpec(e.target.files?.[0] || null)} /></div>
      </div>
      <div className="grid gap-4 md:grid-cols-3">
        <div><Label>{t("scan.profile")}</Label><select className="w-full h-10 rounded-md border bg-background px-3" value={form.profile} onChange={(e) => update("profile", e.target.value)}>{PROFILES.map((p) => <option key={p} value={p}>{p}</option>)}</select></div>
        <div><Label>{t("scan.auth")}</Label><select className="w-full h-10 rounded-md border bg-background px-3" value={form.authType} onChange={(e) => update("authType", e.target.value)}>
          <option value="none">{t("scan.authNone")}</option><option value="bearer">Bearer/API key</option><option value="cookie">Cookie</option>
          <option value="basic">Basic/NTLM</option><option value="browser">Browser/Form/TOTP</option><option value="oauth2">OAuth2</option><option value="client-certificate">Client certificate</option><option value="script">Custom script (admin)</option>
        </select></div>
        {form.authType !== "none" && <div><Label>{t("scan.username")}</Label><Input value={form.username} onChange={(e) => update("username", e.target.value)} autoComplete="off" /></div>}
      </div>
      {form.authType !== "none" && <div className="grid gap-4 md:grid-cols-3">
        <div><Label>{t("scan.password")}</Label><Input type="password" value={form.password} onChange={(e) => update("password", e.target.value)} autoComplete="new-password" /></div>
        <div><Label>Token</Label><Input type="password" value={form.token} onChange={(e) => update("token", e.target.value)} autoComplete="off" /></div>
        <div><Label>Cookie</Label><Input type="password" value={form.cookie} onChange={(e) => update("cookie", e.target.value)} autoComplete="off" /></div>
      </div>}
      {form.authType === "basic" && <div className="grid gap-4 md:grid-cols-2">
        <div><Label>NTLM domain</Label><Input value={form.domain} onChange={(e) => update("domain", e.target.value)} /></div>
        <div><Label>HTTP realm</Label><Input value={form.realm} onChange={(e) => update("realm", e.target.value)} /></div>
      </div>}
      {["browser", "form"].includes(form.authType) && <div className="grid gap-4 md:grid-cols-2">
        <div><Label>Login URL</Label><Input value={form.loginUrl} onChange={(e) => update("loginUrl", e.target.value)} /></div>
        <div><Label>TOTP</Label><Input type="password" value={form.totp} onChange={(e) => update("totp", e.target.value)} autoComplete="off" /></div>
      </div>}
      {form.authType === "oauth2" && <div><Label>OAuth2 token endpoint</Label><Input value={form.tokenEndpoint} onChange={(e) => update("tokenEndpoint", e.target.value)} placeholder="https://identity.example.com/oauth/token" /></div>}
      {["client-certificate", "script"].includes(form.authType) && <div><Label>{t("scan.authContext")}</Label><textarea className="w-full min-h-28 rounded-md border bg-background p-3 font-mono text-sm" value={form.authContext} onChange={(e) => update("authContext", e.target.value)} placeholder='{"authentication":{"method":"script","parameters":{}}}' /></div>}
      {advanced && <div className="grid gap-4 md:grid-cols-2">
        <div><Label>{t("scan.tools")}</Label><Input value={form.tools} onChange={(e) => update("tools", e.target.value)} placeholder="zap,semgrep,gitleaks,trivy-repository" /></div>
        <label className="flex items-center gap-2 pt-7"><input type="checkbox" checked={form.allowPrivate} onChange={(e) => update("allowPrivate", e.target.checked)} />{t("scan.allowPrivate")}</label>
      </div>}
      <div className="rounded-md border p-4 space-y-3">
        <label className="flex items-center gap-2 font-medium"><input type="checkbox" checked={form.activeScan} onChange={(e) => update("activeScan", e.target.checked)} />{t("scan.active")}</label>
        {form.activeScan && <><p className="text-sm text-amber-500 flex gap-2"><AlertTriangle size={18}/>{t("scan.activeWarning")}</p><div><Label>{t("scan.confirmHost")}</Label><Input value={form.activeConfirmation} onChange={(e) => update("activeConfirmation", e.target.value)} /></div></>}
      </div>
      <label className="flex items-start gap-2"><input className="mt-1" type="checkbox" checked={form.authorized} onChange={(e) => update("authorized", e.target.checked)} required /><span className="text-sm">{t("scan.authorization")}</span></label>
      {error && <p className="text-sm text-red-500">{error}</p>}
      <Button type="submit" loading={saving} disabled={!form.authorized}><Play size={16}/>{t("scan.start")}</Button>
    </form></CardContent>
  </Card>;
}

export default function Scans() {
  const { id: pentestId } = useParams(); const { t } = useI18n();
  const [jobs, setJobs] = useState([]); const [selected, setSelected] = useState(null);
  const [findings, setFindings] = useState([]); const [loading, setLoading] = useState(true);
  const selectedId = selected?.id;
  const selectedUpdated = selected?.updated;
  const load = useCallback(async () => {
    try { const res = await api.get("/api/scans/"); const filtered = pentestId ? res.data.filter((j) => j.pentest === pentestId) : res.data; setJobs(filtered); if (selectedId) { const detail = await api.get(`/api/scans/${selectedId}/`); setSelected(detail.data); } }
    finally { setLoading(false); }
  }, [pentestId, selectedId]);
  useEffect(() => { load(); const timer = setInterval(() => { if (jobs.some((j) => !TERMINAL.has(j.status))) load(); }, 3000); return () => clearInterval(timer); }, [load, jobs]);
  useEffect(() => { if (!selectedId) { setFindings([]); return; } api.get(`/api/scans/${selectedId}/findings/`).then((r) => setFindings(r.data)); }, [selectedId, selectedUpdated]);
  const review = async (finding, status) => { await api.post(`/api/scans/${selected.id}/findings/${finding.id}/review/`, { status }); const res = await api.get(`/api/scans/${selected.id}/findings/`); setFindings(res.data); };
  const counts = useMemo(() => selected?.finding_counts || {}, [selected]);
  return <div className="animate-fade-in space-y-6">
    <div><h1 className="text-2xl font-bold flex items-center gap-2"><ShieldCheck/>{t("scan.title")}</h1><p className="text-muted-foreground">{t("scan.subtitle")}</p></div>
    <ScanForm pentestId={pentestId} onCreated={(job) => { setJobs((old) => [job, ...old]); setSelected(job); }} />
    <div className="grid gap-6 lg:grid-cols-[360px_1fr]">
      <Card><CardHeader><div className="flex justify-between"><h2 className="font-semibold">{t("scan.history")}</h2><Button variant="ghost" size="sm" onClick={load}><RefreshCw size={15}/></Button></div></CardHeader><CardContent className="space-y-2">
        {loading ? t("common.loading") : jobs.length === 0 ? t("scan.empty") : jobs.map((job) => <button key={job.id} onClick={() => setSelected(job)} className={`w-full text-left rounded-md border p-3 ${selected?.id === job.id ? "border-primary bg-primary/10" : "hover:bg-muted"}`}>
          <div className="flex justify-between"><span className="font-medium truncate">{job.name || job.inputs?.url || job.inputs?.repository || job.inputs?.image || job.profile}</span><span className="text-xs">{job.status}</span></div>
          <div className="mt-2 h-1.5 rounded bg-muted"><div className="h-full rounded bg-primary" style={{width: `${job.progress}%`}}/></div>
        </button>)}</CardContent></Card>
      <Card><CardHeader><h2 className="font-semibold">{selected ? t("scan.results") : t("scan.select")}</h2></CardHeader><CardContent>
        {selected && <div className="space-y-5">
          <div className="grid grid-cols-3 md:grid-cols-6 gap-2">{["critical","high","medium","low","info","unknown"].map((s) => <div key={s} className={`rounded p-2 text-center ${severityColor[s]}`}><div className="text-lg font-bold">{counts[s] || 0}</div><div className="text-xs">{s}</div></div>)}</div>
          <div className="space-y-2">{selected.tasks?.map((task) => <div key={task.id} className="flex items-center justify-between border rounded p-2 text-sm"><span>{task.tool}</span><span>{task.status}{task.exit_code !== null ? ` (${task.exit_code})` : ""}</span></div>)}</div>
          <div className="space-y-3">{findings.map((finding) => <div key={finding.id} className="border rounded-md p-4">
            <div className="flex flex-wrap gap-2 items-center"><span className={`text-xs rounded px-2 py-1 ${severityColor[finding.severity]}`}>{finding.severity}</span><span className="text-xs text-muted-foreground">{finding.tool} · {finding.rule_id}</span><span className="ml-auto text-xs">{finding.status}</span></div>
            <h3 className="font-semibold mt-2">{finding.title}</h3><p className="text-sm text-muted-foreground mt-1 line-clamp-3">{finding.description}</p>
            {finding.status === "candidate" && <div className="flex gap-2 mt-3"><Button size="sm" onClick={() => review(finding, "accepted")} disabled={!selected.pentest}><CheckCircle2 size={15}/>{t("scan.accept")}</Button><Button size="sm" variant="outline" onClick={() => review(finding, "false_positive")}><XCircle size={15}/>{t("scan.falsePositive")}</Button><Button size="sm" variant="ghost" onClick={() => review(finding, "risk_accepted")}>{t("scan.acceptRisk")}</Button></div>}
          </div>)}</div>
        </div>}
      </CardContent></Card>
    </div>
  </div>;
}
