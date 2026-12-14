import { useEffect, useState } from "react";
import {
  ArrowDownToLine,
  ArrowRight,
  ArrowUpRight,
  Building2,
  Check,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  Clock3,
  FileCheck2,
  FileSpreadsheet,
  FileText,
  FolderOpen,
  Globe2,
  House,
  KeyRound,
  Layers3,
  LoaderCircle,
  LogOut,
  Mail,
  MessageCircle,
  MessageSquareText,
  Search,
  Send,
  Settings2,
  ShieldCheck,
  Sparkles,
  Trash2,
  Upload,
  UserRound,
  UsersRound,
  X,
} from "lucide-react";

const navigation = [
  { id: "overview", label: "Overview", icon: House },
  { id: "research", label: "Company research", icon: Search },
  { id: "batch", label: "Batch workspace", icon: Layers3 },
  { id: "history", label: "Research library", icon: FolderOpen },
  { id: "whatsapp", label: "WhatsApp", icon: MessageCircle },
  { id: "profile", label: "Profile & security", icon: UserRound },
];

const pageCopy = {
  overview: {
    eyebrow: "YOUR RESEARCH DESK",
    title: "Good research makes\nbetter first meetings.",
    description:
      "A thoughtful, evidence-led view of the companies you want to know better.",
  },
  research: {
    eyebrow: "COMPANY INTELLIGENCE",
    title: "Know who you’re\nwalking into.",
    description:
      "Build a grounded company brief, with important findings connected to their sources.",
  },
  batch: {
    eyebrow: "BATCH WORKSPACE",
    title: "A shortlist, researched\none company at a time.",
    description:
      "Bring in a CSV of up to five companies. One failed lookup will not stop the rest.",
  },
  history: {
    eyebrow: "YOUR RESEARCH LIBRARY",
    title: "The work you’ve done,\nready when you need it.",
    description:
      "Search, revisit, and manage your saved company reports from one calm workspace.",
  },
  whatsapp: {
    eyebrow: "CONVERSATIONS",
    title: "A good introduction\nis worth preparing.",
    description:
      "Send a WhatsApp follow-up when connected, or explore the clearly labelled simulator.",
  },
  profile: {
    eyebrow: "YOUR ACCOUNT",
    title: "A space that’s\nuniquely yours.",
    description:
      "Keep your details current and your account protected.",
  },
};

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "");

async function api(path, options = {}, token = "") {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });
  if (!response.ok) {
    if (response.status === 401 && token) {
      window.dispatchEvent(new Event("ci-auth-expired"));
    }
    let message = `Request failed (${response.status})`;
    try {
      const body = await response.json();
      message = body.detail || message;
    } catch {
      // Retain the HTTP status when the server does not return JSON.
    }
    throw new Error(message);
  }
  return response.json();
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime())
    ? "—"
    : new Intl.DateTimeFormat("en", {
        day: "numeric",
        month: "short",
        year: "numeric",
      }).format(date);
}

function getClaim(report, field) {
  return report?.claims?.find((claim) => claim.field === field);
}

function App() {
  const [activePage, setActivePage] = useState("overview");
  const [dashboard, setDashboard] = useState({ stats: {}, recent: [] });
  const [apiError, setApiError] = useState("");
  const [token, setToken] = useState(() => sessionStorage.getItem("ci_access_token") || "");
  const [user, setUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(true);

  async function loadDashboard() {
    if (!token) return;
    try {
      const result = await api("/api/dashboard", {}, token);
      setDashboard(result);
      setApiError("");
    } catch (error) {
      setApiError(error.message);
    }
  }

  useEffect(() => {
    let active = true;
    if (!token) {
      setUser(null);
      setAuthLoading(false);
      return () => {
        active = false;
      };
    }

    setAuthLoading(true);
    api("/api/auth/me", {}, token)
      .then((profile) => {
        if (active) setUser(profile);
      })
      .catch(() => {
        if (!active) return;
        sessionStorage.removeItem("ci_access_token");
        setToken("");
        setUser(null);
      })
      .finally(() => {
        if (active) setAuthLoading(false);
      });

    return () => {
      active = false;
    };
  }, [token]);

  useEffect(() => {
    if (user && token) loadDashboard();
  }, [user, token]);

  useEffect(() => {
    function handleExpiredToken() {
      sessionStorage.removeItem("ci_access_token");
      setToken("");
      setUser(null);
      setActivePage("overview");
    }
    window.addEventListener("ci-auth-expired", handleExpiredToken);
    return () => window.removeEventListener("ci-auth-expired", handleExpiredToken);
  }, []);

  function acceptSession(session) {
    sessionStorage.setItem("ci_access_token", session.access_token);
    setToken(session.access_token);
    setUser(session.user);
    setActivePage("overview");
  }

  function signOut() {
    sessionStorage.removeItem("ci_access_token");
    setToken("");
    setUser(null);
    setDashboard({ stats: {}, recent: [] });
    setActivePage("overview");
  }

  if (authLoading) return <LoadingScreen />;
  if (!token || !user) return <AuthPage onAuthenticated={acceptSession} />;

  const page = pageCopy[activePage];
  const activeLabel =
    navigation.find((item) => item.id === activePage)?.label || "Profile & security";

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a
          className="brand"
          href="#overview"
          onClick={(event) => {
            event.preventDefault();
            setActivePage("overview");
          }}
        >
          <span className="brand-mark">
            <Building2 size={21} strokeWidth={1.8} />
          </span>
          <span>
            <span className="brand-name">Company Intelligence</span>
            <span className="brand-subtitle">A considered research desk</span>
          </span>
        </a>

        <div className="nav-caption">WORKSPACE</div>
        <nav className="side-nav" aria-label="Main navigation">
          {navigation.map(({ id, label, icon: Icon }) => (
            <button
              className={`nav-item ${activePage === id ? "active" : ""}`}
              key={id}
              onClick={() => setActivePage(id)}
              type="button"
            >
              <Icon size={18} strokeWidth={1.8} />
              <span>{label}</span>
              {id === "history" && dashboard.stats?.total > 0 && (
                <span className="nav-count">{dashboard.stats.total}</span>
              )}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-note">
            <span className="note-icon">
              <ShieldCheck size={18} />
            </span>
            <div>
              <strong>Evidence before assumption</strong>
              <p>Every finding carries its confidence and source.</p>
            </div>
          </div>
          <div className="sidebar-footer">
            <span className="online-dot" />
            Private workspace
            <span className="footer-version">v1.0</span>
          </div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            <span>Workspace</span>
            <span className="breadcrumb-slash">/</span>
            <strong>{activeLabel}</strong>
          </div>
          <div className="topbar-right">
            <span className="date-stamp">
              <Clock3 size={15} />
              Research that stays useful
            </span>
            <button
              aria-label="Open profile and security"
              className="avatar avatar-button"
              onClick={() => setActivePage("profile")}
              title={user.full_name}
              type="button"
            >
              {user.full_name.slice(0, 1).toUpperCase()}
            </button>
          </div>
        </header>

        <div className="page-content">
          <section className="welcome-hero">
            <div className="hero-copy">
              <span className="eyebrow">
                <span className="eyebrow-line" />
                {page.eyebrow}
              </span>
              <h1>{page.title}</h1>
              <p>{page.description}</p>
              {activePage === "overview" && (
                <button
                  className="button button-primary hero-action"
                  onClick={() => setActivePage("research")}
                  type="button"
                >
                  Start company research <ArrowRight size={16} />
                </button>
              )}
            </div>
            <div className="hero-art" aria-hidden="true">
              <div className="sun-disc" />
              <div className="arch arch-one" />
              <div className="arch arch-two" />
              <div className="art-label">
                <span className="art-sparkle">
                  <Sparkles size={15} />
                </span>
                A little more insight
              </div>
            </div>
          </section>

          {apiError && (
            <div className="notice notice-error" role="alert">
              <CircleHelp size={18} />
              <div>
                <strong>Couldn’t reach the research service</strong>
                <p>{apiError}. Start the FastAPI server on port 8000.</p>
              </div>
            </div>
          )}

          {activePage === "overview" && (
            <Overview
              dashboard={dashboard}
              onOpenHistory={() => setActivePage("history")}
              onOpenResearch={() => setActivePage("research")}
            />
          )}
          {activePage === "research" && (
            <ResearchPage onSaved={loadDashboard} token={token} />
          )}
          {activePage === "batch" && <BatchPage onSaved={loadDashboard} token={token} />}
          {activePage === "history" && (
            <HistoryPage onDeleted={loadDashboard} token={token} />
          )}
          {activePage === "whatsapp" && <WhatsAppPage token={token} />}
          {activePage === "profile" && (
            <ProfilePage
              onProfileUpdated={setUser}
              onSignOut={signOut}
              token={token}
              user={user}
            />
          )}
        </div>
      </main>
    </div>
  );
}

function LoadingScreen() {
  return (
    <main className="auth-loading-screen">
      <div className="auth-loading-mark"><Building2 size={22} /></div>
      <LoaderCircle className="spin" size={18} />
      <span>Opening your research desk</span>
    </main>
  );
}

function AuthPage({ onAuthenticated }) {
  const [mode, setMode] = useState("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [setupStatus, setSetupStatus] = useState(null);

  useEffect(() => {
    api("/api/auth/status")
      .then(setSetupStatus)
      .catch(() =>
        setSetupStatus({
          ready: false,
          database_configured: false,
          jwt_secret_configured: false,
        }),
      );
  }, []);

  async function submit(event) {
    event.preventDefault();
    setError("");
    if (!setupStatus?.ready) return;
    if (mode === "register" && password !== confirmPassword) {
      setError("The passwords don’t match.");
      return;
    }

    setLoading(true);
    try {
      const session = await api(`/api/auth/${mode === "register" ? "register" : "login"}`, {
        method: "POST",
        body: JSON.stringify({
          ...(mode === "register" ? { full_name: fullName.trim() } : {}),
          email: email.trim(),
          password,
        }),
      });
      onAuthenticated(session);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  function changeMode(nextMode) {
    setMode(nextMode);
    setError("");
    setPassword("");
    setConfirmPassword("");
  }

  return (
    <main className="auth-shell">
      <section className="auth-aside">
        <div className="auth-brand">
          <span className="brand-mark"><Building2 size={21} /></span>
          <span className="brand-name">Company Intelligence</span>
        </div>
        <div className="auth-aside-copy">
          <span className="eyebrow"><span className="eyebrow-line" /> A CALMER WAY TO PREPARE</span>
          <h1>Research that<br />respects the facts.</h1>
          <p>
            Thoughtful company briefs, useful context, and every claim held to
            its source.
          </p>
          <div className="auth-assurances">
            <span><ShieldCheck size={16} /> Your own private workspace</span>
            <span><FileCheck2 size={16} /> Evidence-linked research</span>
            <span><KeyRound size={16} /> Secure account access</span>
          </div>
        </div>
        <div className="auth-illustration" aria-hidden="true">
          <div className="auth-sun" />
          <div className="auth-arch auth-arch-one" />
          <div className="auth-arch auth-arch-two" />
          <div className="auth-note-card">
            <span><Check size={13} /></span>
            Evidence, not assumptions
          </div>
        </div>
        <span className="auth-aside-footer">A considered research desk · v1.0</span>
      </section>

      <section className="auth-main">
        <div className="auth-mobile-brand">
          <span className="brand-mark"><Building2 size={19} /></span>
          <span className="brand-name">Company Intelligence</span>
        </div>
        <div className="auth-card">
          <span className="section-kicker">
            {mode === "login" ? "WELCOME BACK" : "YOUR WORKSPACE STARTS HERE"}
          </span>
          <h2>{mode === "login" ? "Sign in to your desk." : "Create your account."}</h2>
          <p className="auth-card-intro">
            {mode === "login"
              ? "Pick up where your company research left off."
              : "A few details, and your research library is ready."}
          </p>

          {setupStatus && !setupStatus.ready && (
            <div className="auth-setup-notice" role="status">
              <Settings2 size={17} />
              <span>
                <strong>Finish the local account setup</strong>
                {!setupStatus.database_configured &&
                  " Set DATABASE_URL to a local SQLite file or PostgreSQL database."}
                {!setupStatus.jwt_secret_configured &&
                  " Set JWT_SECRET_KEY to a random secret with at least 32 characters."}
                {" Then restart the API."}
              </span>
            </div>
          )}

          <div className="auth-mode-tabs" role="tablist" aria-label="Account access">
            <button
              aria-selected={mode === "login"}
              className={mode === "login" ? "selected" : ""}
              onClick={() => changeMode("login")}
              role="tab"
              type="button"
            >
              Sign in
            </button>
            <button
              aria-selected={mode === "register"}
              className={mode === "register" ? "selected" : ""}
              onClick={() => changeMode("register")}
              role="tab"
              type="button"
            >
              Create account
            </button>
          </div>

          <form className="auth-form" onSubmit={submit}>
            {mode === "register" && (
              <label>
                Your name
                <span className="auth-input-wrap">
                  <UserRound size={16} />
                  <input
                    autoComplete="name"
                    maxLength={100}
                    minLength={2}
                    onChange={(event) => setFullName(event.target.value)}
                    placeholder="How should we address you?"
                    required
                    value={fullName}
                  />
                </span>
              </label>
            )}
            <label>
              Email address
              <span className="auth-input-wrap">
                <Mail size={16} />
                <input
                  autoComplete="email"
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="you@example.com"
                  required
                  type="email"
                  value={email}
                />
              </span>
            </label>
            <label>
              Password
              <span className="auth-input-wrap">
                <KeyRound size={16} />
                <input
                  autoComplete={mode === "login" ? "current-password" : "new-password"}
                  maxLength={128}
                  minLength={mode === "register" ? 12 : 1}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder={mode === "register" ? "At least 12 characters" : "Enter your password"}
                  required
                  type="password"
                  value={password}
                />
              </span>
            </label>
            {mode === "register" && (
              <label>
                Confirm password
                <span className="auth-input-wrap">
                  <KeyRound size={16} />
                  <input
                    autoComplete="new-password"
                    maxLength={128}
                    minLength={12}
                    onChange={(event) => setConfirmPassword(event.target.value)}
                    placeholder="Enter your password again"
                    required
                    type="password"
                    value={confirmPassword}
                  />
                </span>
              </label>
            )}
            {mode === "register" && (
              <p className="password-hint">
                Use at least 12 characters. Your password is stored as a one-way hash.
              </p>
            )}
            {error && <InlineError message={error} />}
            <button
              className="button button-primary auth-submit"
              disabled={loading || !setupStatus?.ready}
              type="submit"
            >
              {loading ? (
                <><LoaderCircle className="spin" size={16} /> Please wait</>
              ) : (
                <>{mode === "login" ? "Sign in securely" : "Create my account"} <ArrowRight size={16} /></>
              )}
            </button>
          </form>
          <div className="auth-privacy">
            <ShieldCheck size={15} />
            Your account and research belong to you.
          </div>
          <p className="auth-switch">
            {mode === "login" ? "New to the research desk?" : "Already have an account?"}
            <button
              onClick={() => changeMode(mode === "login" ? "register" : "login")}
              type="button"
            >
              {mode === "login" ? "Create an account" : "Sign in"}
            </button>
          </p>
        </div>
        <span className="auth-main-footer">Private, evidence-led company research</span>
      </section>
    </main>
  );
}

function ProfilePage({ token, user, onProfileUpdated, onSignOut }) {
  const [fullName, setFullName] = useState(user.full_name);
  const [profileStatus, setProfileStatus] = useState("");
  const [profileError, setProfileError] = useState("");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordStatus, setPasswordStatus] = useState("");
  const [passwordError, setPasswordError] = useState("");
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);

  async function saveProfile(event) {
    event.preventDefault();
    setSavingProfile(true);
    setProfileError("");
    setProfileStatus("");
    try {
      const updated = await api("/api/auth/me", {
        method: "PATCH",
        body: JSON.stringify({ full_name: fullName.trim() }),
      }, token);
      onProfileUpdated(updated);
      setProfileStatus("Your profile details have been saved.");
    } catch (requestError) {
      setProfileError(requestError.message);
    } finally {
      setSavingProfile(false);
    }
  }

  async function changePassword(event) {
    event.preventDefault();
    setPasswordError("");
    setPasswordStatus("");
    if (newPassword !== confirmPassword) {
      setPasswordError("The new passwords don’t match.");
      return;
    }
    setSavingPassword(true);
    try {
      await api("/api/auth/change-password", {
        method: "POST",
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      }, token);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setPasswordStatus("Password updated. Your current session remains active.");
    } catch (requestError) {
      setPasswordError(requestError.message);
    } finally {
      setSavingPassword(false);
    }
  }

  return (
    <div className="profile-layout">
      <section className="panel profile-card">
        <div className="panel-heading">
          <div>
            <span className="section-kicker">PERSONAL DETAILS</span>
            <h2>Your profile</h2>
          </div>
          <div className="profile-avatar">
            {user.full_name.slice(0, 1).toUpperCase()}
          </div>
        </div>
        <p className="panel-intro">The details associated with your private research workspace.</p>
        <form className="profile-form" onSubmit={saveProfile}>
          <label>
            Full name
            <input
              autoComplete="name"
              maxLength={100}
              minLength={2}
              onChange={(event) => setFullName(event.target.value)}
              required
              value={fullName}
            />
          </label>
          <label>
            Email address
            <input
              autoComplete="email"
              readOnly
              type="email"
              value={user.email}
            />
            <small>Email changes are not available yet.</small>
          </label>
          <div className="profile-account-meta">
            <span>Member since <strong>{formatDate(user.created_at)}</strong></span>
            <span><ShieldCheck size={14} /> Account protected</span>
          </div>
          {profileError && <InlineError message={profileError} />}
          {profileStatus && <div className="success-message"><CheckCircle2 size={15} />{profileStatus}</div>}
          <button className="button button-primary" disabled={savingProfile} type="submit">
            {savingProfile ? <LoaderCircle className="spin" size={15} /> : <Check size={15} />}
            Save profile
          </button>
        </form>
      </section>

      <section className="panel security-card">
        <div className="panel-heading">
          <div>
            <span className="section-kicker">ACCOUNT SECURITY</span>
            <h2>Change password</h2>
          </div>
          <span className="security-icon"><KeyRound size={18} /></span>
        </div>
        <p className="panel-intro">Choose a fresh password of at least 12 characters.</p>
        <form className="profile-form" onSubmit={changePassword}>
          <label>
            Current password
            <input
              autoComplete="current-password"
              maxLength={128}
              onChange={(event) => setCurrentPassword(event.target.value)}
              required
              type="password"
              value={currentPassword}
            />
          </label>
          <label>
            New password
            <input
              autoComplete="new-password"
              maxLength={128}
              minLength={12}
              onChange={(event) => setNewPassword(event.target.value)}
              required
              type="password"
              value={newPassword}
            />
          </label>
          <label>
            Confirm new password
            <input
              autoComplete="new-password"
              maxLength={128}
              minLength={12}
              onChange={(event) => setConfirmPassword(event.target.value)}
              required
              type="password"
              value={confirmPassword}
            />
          </label>
          {passwordError && <InlineError message={passwordError} />}
          {passwordStatus && <div className="success-message"><CheckCircle2 size={15} />{passwordStatus}</div>}
          <button className="button button-secondary" disabled={savingPassword} type="submit">
            {savingPassword ? <LoaderCircle className="spin" size={15} /> : <KeyRound size={15} />}
            Update password
          </button>
        </form>
        <div className="security-footnote">
          <ShieldCheck size={15} />
          Passwords are hashed before they are stored. JWT access tokens expire automatically.
        </div>
      </section>

      <section className="panel signout-card">
        <div>
          <strong>Finished for now?</strong>
          <p>Signing out clears this browser’s active session.</p>
        </div>
        <button className="button button-light" onClick={onSignOut} type="button">
          <LogOut size={15} /> Sign out
        </button>
      </section>
    </div>
  );
}

function Overview({ dashboard, onOpenHistory, onOpenResearch }) {
  const reports = dashboard.recent || [];
  return (
    <>
      <section className="stat-grid" aria-label="Research statistics">
        <StatCard
          icon={FileCheck2}
          label="Reports prepared"
          value={dashboard.stats?.total ?? "—"}
          note="Saved in your workspace"
          tone="butter"
        />
        <StatCard
          icon={Building2}
          label="Companies explored"
          value={dashboard.stats?.unique_companies ?? "—"}
          note="Unique company profiles"
          tone="sage"
        />
        <StatCard
          icon={ShieldCheck}
          label="Source-first research"
          value="Always"
          note="Confidence shown per claim"
          tone="rose"
        />
      </section>

      <section className="content-grid dashboard-grid">
        <div className="panel recent-panel">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">YOUR LATEST WORK</span>
              <h2>Recent research</h2>
            </div>
            <button
              className="text-button"
              onClick={onOpenHistory}
              type="button"
            >
              View library <ArrowUpRight size={15} />
            </button>
          </div>
          {reports.length === 0 ? (
            <EmptyState
              icon={Search}
              title="Your first company brief starts here"
              description="Search a company to build a source-backed profile, uncover its market, and prepare for a better conversation."
              action={
                <button
                  className="button button-secondary"
                  onClick={onOpenResearch}
                  type="button"
                >
                  Research a company <ArrowRight size={15} />
                </button>
              }
            />
          ) : (
            <div className="report-list">
              {reports.slice(0, 5).map((report) => (
                <div className="report-row" key={report.id}>
                  <span className="company-avatar">
                    {(report.company_name || "C").slice(0, 1).toUpperCase()}
                  </span>
                  <div className="report-row-main">
                    <strong>{report.company_name}</strong>
                    <span>
                      {getClaim(report, "industry")?.value || "Industry not found"}
                    </span>
                  </div>
                  <span className="customer-pill">
                    {report.customer_type || "Unknown"}
                  </span>
                  <span className="report-date">{formatDate(report.created_at)}</span>
                  <ChevronDown className="row-chevron" size={16} />
                </div>
              ))}
            </div>
          )}
        </div>

        <aside className="panel quick-panel">
          <span className="section-kicker">A GOOD PLACE TO BEGIN</span>
          <h2>From a name to a useful conversation.</h2>
          <p>
            A concise profile, relevant context, and questions worth bringing
            into the room.
          </p>
          <div className="quick-steps">
            <div className="quick-step">
              <span>01</span>
              <div>
                <strong>Search the company</strong>
                <small>Start with a public company name</small>
              </div>
            </div>
            <div className="quick-step">
              <span>02</span>
              <div>
                <strong>Review the evidence</strong>
                <small>See where every claim came from</small>
              </div>
            </div>
            <div className="quick-step">
              <span>03</span>
              <div>
                <strong>Prepare your approach</strong>
                <small>Take useful questions with you</small>
              </div>
            </div>
          </div>
        </aside>
      </section>
    </>
  );
}

function StatCard({ icon: Icon, label, value, note, tone }) {
  return (
    <article className="stat-card">
      <div className={`stat-icon ${tone}`}>
        <Icon size={18} strokeWidth={1.8} />
      </div>
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
      <div className="stat-note">{note}</div>
    </article>
  );
}

function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="empty-state">
      <div className="empty-icon">
        <Icon size={21} />
      </div>
      <h3>{title}</h3>
      <p>{description}</p>
      {action}
    </div>
  );
}

function ResearchPage({ onSaved, token }) {
  const [companyName, setCompanyName] = useState("");
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function submitResearch(event) {
    event.preventDefault();
    if (!companyName.trim()) return;
    setLoading(true);
    setError("");
    setReport(null);
    try {
      const result = await api("/api/research", {
        method: "POST",
        body: JSON.stringify({ company_name: companyName.trim() }),
      }, token);
      setReport(result);
      onSaved();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="research-layout">
      <section className="panel research-form-panel">
        <div className="panel-heading">
          <div>
            <span className="section-kicker">BUILD A COMPANY BRIEF</span>
            <h2>Who are you meeting?</h2>
          </div>
          <span className="step-count">01 <span>/ 01</span></span>
        </div>
        <form className="research-form" onSubmit={submitResearch}>
          <label htmlFor="company-name">Company name</label>
          <div className="search-field">
            <Search size={18} />
            <input
              autoComplete="organization"
              id="company-name"
              maxLength={200}
              onChange={(event) => setCompanyName(event.target.value)}
              placeholder="Try a company name, like Patagonia"
              value={companyName}
            />
            <button
              className="button button-primary"
              disabled={!companyName.trim() || loading}
              type="submit"
            >
              {loading ? (
                <>
                  <LoaderCircle className="spin" size={16} /> Researching
                </>
              ) : (
                <>
                  Build brief <ArrowRight size={16} />
                </>
              )}
            </button>
          </div>
          <div className="form-hint">
            <ShieldCheck size={14} />
            Public sources only. Unverified information is labelled clearly.
          </div>
        </form>
        {error && <InlineError message={error} />}
      </section>

      {loading && (
        <div className="research-loading panel">
          <div className="loader-orbit"><Search size={20} /></div>
          <div>
            <strong>Gathering the public picture</strong>
            <p>Searching sources and checking evidence. This may take a little while.</p>
          </div>
        </div>
      )}
      {report && <ResearchReport report={report} token={token} />}
      {!report && !loading && (
        <section className="panel research-prompt">
          <div className="prompt-art">
            <div className="prompt-ring ring-a" />
            <div className="prompt-ring ring-b" />
            <div className="prompt-center"><Globe2 size={23} /></div>
          </div>
          <div>
            <span className="section-kicker">A BETTER KIND OF BRIEF</span>
            <h2>Useful context. No made-up certainty.</h2>
            <p>
              Your report separates verified facts from inference and flags
              what public sources don’t tell us.
            </p>
          </div>
          <div className="prompt-points">
            <span><Check size={15} /> Cited company details</span>
            <span><Check size={15} /> Market and buyer context</span>
            <span><Check size={15} /> Questions for your meeting</span>
          </div>
        </section>
      )}
    </div>
  );
}

function ResearchReport({ report, token }) {
  const companyInitial = (report.company_name || "C").slice(0, 1).toUpperCase();
  return (
    <section className="report-detail">
      <div className="panel report-summary">
        <div className="report-company">
          <div className="report-company-mark">{companyInitial}</div>
          <div>
            <span className="section-kicker">COMPANY BRIEF</span>
            <h2>{report.company_name}</h2>
            <span className="report-meta">
              Researched {formatDate(report.created_at)}
            </span>
          </div>
        </div>
        <div className="report-badges">
          <span className="customer-pill large">{report.customer_type || "Unknown"}</span>
          <span className="report-source-count">
            <ShieldCheck size={15} /> Evidence checked
          </span>
        </div>
        <ExportButtons report={report} token={token} />
      </div>

      <div className="panel">
        <div className="panel-heading">
          <div>
            <span className="section-kicker">WHAT WE COULD CONFIRM</span>
            <h2>Company profile</h2>
          </div>
          <ConfidenceLegend />
        </div>
        <div className="claim-grid">
          {(report.claims || []).map((claim) => (
            <ClaimCard claim={claim} key={claim.field} />
          ))}
        </div>
      </div>

      <div className="report-lower-grid">
        <div className="panel">
          <div className="panel-heading">
            <div>
              <span className="section-kicker">PREPARE FOR THE ROOM</span>
              <h2>Meeting notes</h2>
            </div>
            <MessageSquareText size={19} className="panel-heading-icon" />
          </div>
          <div className="meeting-section">
            <h3>Questions worth asking</h3>
            {(report.meeting_questions || []).map((question, index) => (
              <div className="numbered-line" key={`${index}-${question}`}>
                <span>{String(index + 1).padStart(2, "0")}</span>
                <p>{question}</p>
              </div>
            ))}
          </div>
          <div className="meeting-section objection-section">
            <h3>Possible objections to prepare for</h3>
            {(report.objections || []).map((objection, index) => (
              <div className="numbered-line" key={`${index}-${objection}`}>
                <span>{String(index + 1).padStart(2, "0")}</span>
                <div>
                  <p>{objection}</p>
                  {report.objection_responses?.[index] && (
                    <small className="suggested-response">
                      Suggested response: {report.objection_responses[index]}
                    </small>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="panel related-panel">
          <span className="section-kicker">THE WIDER PICTURE</span>
          <h2>People &amp; peers</h2>
          <ClaimCollection
            icon={UsersRound}
            label="Decision-makers"
            items={report.decision_makers}
          />
          <ClaimCollection
            icon={Building2}
            label="Competitors"
            items={report.competitors}
          />
          <p className="small-note">
            Names and relationships are included only when supported by a public source.
          </p>
        </div>
      </div>
    </section>
  );
}

function ConfidenceLegend() {
  return (
    <div className="confidence-legend">
      <span className="confidence verified"><i /> Verified</span>
      <span className="confidence inferred"><i /> Inferred</span>
      <span className="confidence not-found"><i /> Not found</span>
    </div>
  );
}

function ClaimCard({ claim }) {
  const confidence = (claim.confidence || "Not found").toLowerCase().replace(" ", "-");
  return (
    <article className="claim-card">
      <div className="claim-card-top">
        <span className="claim-label">{claim.field.replaceAll("_", " ")}</span>
        <span className={`confidence ${confidence}`}>
          <i /> {claim.confidence || "Not found"}
        </span>
      </div>
      <strong className={claim.value === "Not found" ? "claim-missing" : ""}>
        {claim.value || "Not found"}
      </strong>
      {claim.evidence && (
        <details className="evidence-details">
          <summary>View supporting evidence</summary>
          <p>{claim.evidence}</p>
          {claim.source_url && (
            <a href={claim.source_url} rel="noreferrer" target="_blank">
              Open source <ArrowUpRight size={13} />
            </a>
          )}
        </details>
      )}
    </article>
  );
}

function ClaimCollection({ icon: Icon, label, items = [] }) {
  const availableItems = items.filter((item) => item.value !== "Not found");
  return (
    <div className="claim-collection">
      <div className="collection-heading">
        <span><Icon size={16} /></span>
        <strong>{label}</strong>
      </div>
      {availableItems.length ? (
        availableItems.map((item, index) => (
          <div className="collection-item" key={`${item.value}-${index}`}>
            <span>{item.value}</span>
            {item.source_url && (
              <a href={item.source_url} rel="noreferrer" target="_blank" aria-label={`Open source for ${item.value}`}>
                <ArrowUpRight size={14} />
              </a>
            )}
          </div>
        ))
      ) : (
        <p className="collection-empty">No verified public details found.</p>
      )}
    </div>
  );
}

function ExportButtons({ report, token }) {
  const [downloading, setDownloading] = useState("");
  const [error, setError] = useState("");

  async function download(format) {
    setDownloading(format);
    setError("");
    try {
      const response = await fetch(
        `${API_BASE_URL}/api/research/${encodeURIComponent(report.id)}/export?format=${format}`,
        { headers: { Authorization: `Bearer ${token}` } },
      );
      if (!response.ok) {
        if (response.status === 401) {
          window.dispatchEvent(new Event("ci-auth-expired"));
        }
        throw new Error(`Could not download ${format.toUpperCase()} report`);
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `${report.company_name.replace(/[^a-z0-9_-]/gi, "_")}.${format}`;
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (downloadError) {
      setError(downloadError.message);
    } finally {
      setDownloading("");
    }
  }

  return (
    <div className="export-area">
      <div className="export-actions">
        {[
          ["pdf", "PDF", FileText],
          ["csv", "CSV", FileSpreadsheet],
          ["json", "JSON", FileCheck2],
        ].map(([format, label, Icon]) => (
          <button
            className="button button-light"
            disabled={Boolean(downloading)}
            key={format}
            onClick={() => download(format)}
            type="button"
          >
            {downloading === format ? (
              <LoaderCircle className="spin" size={15} />
            ) : (
              <Icon size={15} />
            )}
            {label}
          </button>
        ))}
      </div>
      {error && <span className="export-error">{error}</span>}
    </div>
  );
}

function BatchPage({ onSaved, token }) {
  const [file, setFile] = useState(null);
  const [csvText, setCsvText] = useState("");
  const [companies, setCompanies] = useState([]);
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [error, setError] = useState("");

  async function chooseFile(nextFile) {
    setError("");
    setResults(null);
    if (!nextFile) return;
    if (!nextFile.name.toLowerCase().endsWith(".csv")) {
      setError("Please choose a CSV file.");
      return;
    }
    const text = await nextFile.text();
    const lines = text.split(/\r?\n/).filter((line) => line.trim());
    const headings = (lines[0] || "").split(",").map((part) => part.trim().toLowerCase());
    const companyColumn = headings.indexOf("company_name");
    if (companyColumn === -1) {
      setError("Your CSV needs a column named company_name.");
      return;
    }
    const uniqueNames = [
      ...new Map(
        lines.slice(1).map((line) => {
          const value = (line.split(",")[companyColumn] || "").trim();
          return [value.toLowerCase(), value];
        }).filter(([key]) => key),
      ).values(),
    ];
    setFile(nextFile);
    setCsvText(text);
    setCompanies(uniqueNames);
  }

  async function runBatch(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setResults(null);
    try {
      const result = await api("/api/batch", {
        method: "POST",
        body: JSON.stringify({ csv_text: csvText }),
      }, token);
      setResults(result);
      onSaved();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  function downloadTemplate() {
    const blob = new Blob(["company_name\nPatagonia\n"], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "company-list-template.csv";
    anchor.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="content-grid batch-grid">
      <section className="panel batch-panel">
        <div className="panel-heading">
          <div>
            <span className="section-kicker">ADD YOUR COMPANIES</span>
            <h2>Bring in a shortlist</h2>
          </div>
          <span className="limit-badge">UP TO 5 COMPANIES</span>
        </div>
        <p className="panel-intro">
          One company per row. We’ll keep going even if an individual lookup runs into trouble.
        </p>
        <div
          className={`drop-zone ${dragging ? "dragging" : ""} ${file ? "has-file" : ""}`}
          onDragEnter={(event) => {
            event.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDragOver={(event) => event.preventDefault()}
          onDrop={(event) => {
            event.preventDefault();
            setDragging(false);
            chooseFile(event.dataTransfer.files[0]);
          }}
        >
          <input
            accept=".csv,text/csv"
            aria-label="Choose CSV file"
            className="visually-hidden"
            id="csv-input"
            onChange={(event) => chooseFile(event.target.files[0])}
            type="file"
          />
          <label htmlFor="csv-input" className="drop-content">
            <span className="upload-icon"><Upload size={20} /></span>
            <strong>{file ? file.name : "Drop your CSV here, or browse"}</strong>
            <span>{file ? `${companies.length} unique companies found` : "CSV file · company_name column required"}</span>
          </label>
          <button className="template-link" onClick={downloadTemplate} type="button">
            <ArrowDownToLine size={14} /> Get a sample CSV
          </button>
        </div>
        {companies.length > 0 && (
          <div className="company-preview">
            <div className="preview-heading">
              <strong>Companies in this batch</strong>
              <span className={companies.length > 5 ? "count-error" : ""}>
                {companies.length} / 5
              </span>
            </div>
            {companies.map((company, index) => (
              <div className="preview-company" key={`${company}-${index}`}>
                <span>{String(index + 1).padStart(2, "0")}</span>
                <Building2 size={15} />
                <strong>{company}</strong>
                <CheckCircle2 size={15} className="preview-check" />
              </div>
            ))}
          </div>
        )}
        {error && <InlineError message={error} />}
        <button
          className="button button-primary batch-submit"
          disabled={!file || !companies.length || companies.length > 5 || loading}
          onClick={runBatch}
          type="button"
        >
          {loading ? <LoaderCircle className="spin" size={16} /> : <Sparkles size={16} />}
          {loading ? "Researching your list" : "Research this batch"}
          {!loading && <ArrowRight size={16} />}
        </button>
        {results && <BatchResults results={results} />}
      </section>

      <aside className="panel batch-aside">
        <div className="batch-aside-icon"><FileSpreadsheet size={20} /></div>
        <span className="section-kicker">FORMAT GUIDE</span>
        <h2>Keep the file simple.</h2>
        <p>Your CSV should have one column for company names. Extra columns are ignored.</p>
        <div className="code-sample">
          <span>company_name</span>
          <span>Patagonia</span>
          <span>Figma</span>
          <span>Notion</span>
        </div>
        <div className="assurance">
          <ShieldCheck size={17} />
          <span>Five unique companies maximum. Duplicate names are counted once.</span>
        </div>
      </aside>
    </div>
  );
}

function BatchResults({ results }) {
  return (
    <div className="batch-results">
      <h3>Batch complete</h3>
      {results.successful.map((report) => (
        <div className="batch-result success" key={report.id}>
          <CheckCircle2 size={16} />
          <span>{report.company_name}</span>
          <small>Saved</small>
        </div>
      ))}
      {results.failed.map((item, index) => (
        <div className="batch-result failure" key={`${item.company_name}-${index}`}>
          <X size={16} />
          <span>{item.company_name}</span>
          <small>{item.error}</small>
        </div>
      ))}
    </div>
  );
}

function HistoryPage({ onDeleted, token }) {
  const [query, setQuery] = useState("");
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    const timer = window.setTimeout(async () => {
      setLoading(true);
      try {
        const result = await api(`/api/history?query=${encodeURIComponent(query)}`, {}, token);
        if (!cancelled) {
          setReports(result);
          setError("");
        }
      } catch (requestError) {
        if (!cancelled) setError(requestError.message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }, 180);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [query, token]);

  async function removeReport(id) {
    if (!window.confirm("Delete this saved research report?")) return;
    try {
      await api(`/api/history/${encodeURIComponent(id)}`, { method: "DELETE" }, token);
      setReports((items) => items.filter((item) => item.id !== id));
      onDeleted();
    } catch (requestError) {
      setError(requestError.message);
    }
  }

  return (
    <section className="panel library-panel">
      <div className="panel-heading library-heading">
        <div>
          <span className="section-kicker">SAVED REPORTS</span>
          <h2>Your company library</h2>
        </div>
        <span className="library-count">{reports.length} reports</span>
      </div>
      <div className="library-search">
        <Search size={17} />
        <input
          aria-label="Search research library"
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search companies by name"
          value={query}
        />
        <span>Search</span>
      </div>
      {error && <InlineError message={error} />}
      {loading ? (
        <div className="list-loading"><LoaderCircle className="spin" size={18} /> Loading reports…</div>
      ) : reports.length ? (
        <div className="library-list">
          {reports.map((report) => (
            <article className="library-row" key={report.id}>
              <span className="company-avatar">
                {(report.company_name || "C").slice(0, 1).toUpperCase()}
              </span>
              <div className="library-row-main">
                <strong>{report.company_name}</strong>
                <span>
                  {getClaim(report, "industry")?.value || "Industry not found"}
                  <i />
                  {formatDate(report.created_at)}
                </span>
              </div>
              <span className="customer-pill">{report.customer_type || "Unknown"}</span>
              <div className="library-actions">
                <ExportButtons report={report} token={token} />
                <button
                  aria-label={`Delete ${report.company_name} report`}
                  className="icon-button delete-button"
                  onClick={() => removeReport(report.id)}
                  title="Delete report"
                  type="button"
                >
                  <Trash2 size={16} />
                </button>
              </div>
            </article>
          ))}
        </div>
      ) : (
        <EmptyState
          icon={FolderOpen}
          title={query ? "No companies match that search" : "Your library is ready"}
          description={
            query
              ? "Try another company name or clear the search."
              : "Company reports you save will be gathered here for easy reference."
          }
        />
      )}
    </section>
  );
}

function WhatsAppPage({ token }) {
  const [recipient, setRecipient] = useState("");
  const [message, setMessage] = useState("");
  const [configured, setConfigured] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/api/config", {}, token)
      .then((config) => setConfigured(config.whatsapp_configured))
      .catch((requestError) => setError(requestError.message));
  }, [token]);

  async function sendMessage(event) {
    event.preventDefault();
    setLoading(true);
    setResult(null);
    setError("");
    try {
      const response = await api("/api/whatsapp/send", {
        method: "POST",
        body: JSON.stringify({ recipient, message }),
      }, token);
      setResult(response);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="content-grid whatsapp-grid">
      <section className="panel message-panel">
        <div className="panel-heading">
          <div>
            <span className="section-kicker">WHATSAPP CLOUD API</span>
            <h2>Compose a thoughtful follow-up.</h2>
          </div>
          <span className={`connection-pill ${configured ? "connected" : "simulated"}`}>
            <i /> {configured ? "Connected" : "SIMULATOR"}
          </span>
        </div>
        {!configured && (
          <div className="simulator-banner">
            <Sparkles size={17} />
            <span>
              <strong>Simulator mode</strong>
              Messages will not be sent. Add your WhatsApp credentials to enable delivery.
            </span>
          </div>
        )}
        <form className="message-form" onSubmit={sendMessage}>
          <label htmlFor="recipient">Recipient phone number</label>
          <input
            autoComplete="tel"
            id="recipient"
            onChange={(event) => setRecipient(event.target.value)}
            placeholder="+1 555 000 0000"
            value={recipient}
          />
          <div className="message-label-row">
            <label htmlFor="message">Your message</label>
            <span>{message.length} / 4096</span>
          </div>
          <textarea
            id="message"
            maxLength={4096}
            onChange={(event) => setMessage(event.target.value)}
            placeholder="Write a short, personal note…"
            rows={5}
            value={message}
          />
          <button
            className="button button-primary"
            disabled={!recipient.trim() || !message.trim() || loading}
            type="submit"
          >
            {loading ? <LoaderCircle className="spin" size={16} /> : <Send size={16} />}
            {loading ? "Preparing…" : configured ? "Send WhatsApp" : "Try simulator"}
          </button>
        </form>
        {error && <InlineError message={error} />}
        {result && (
          <div className={`send-result ${result.sent ? "sent" : "simulated"}`}>
            {result.sent ? <CheckCircle2 size={18} /> : <Sparkles size={18} />}
            <div>
              <strong>{result.sent ? "Message sent" : "SIMULATED — not sent"}</strong>
              <p>{result.label}</p>
            </div>
          </div>
        )}
      </section>
      <aside className="panel message-aside">
        <div className="message-art"><MessageCircle size={25} /></div>
        <span className="section-kicker">A QUICK NOTE</span>
        <h2>Personal beats polished.</h2>
        <p>
          A useful follow-up reflects what you learned. Keep it human, specific,
          and easy to reply to.
        </p>
        <div className="message-tip">
          <strong>A simple structure</strong>
          <span>Shared context → relevant thought → one clear next step</span>
        </div>
      </aside>
    </div>
  );
}

function InlineError({ message }) {
  return (
    <div className="inline-error" role="alert">
      <CircleHelp size={16} /> {message}
    </div>
  );
}

export default App;
