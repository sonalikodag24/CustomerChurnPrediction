import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  BrainCircuit,
  ChartNoAxesCombined,
  FileDown,
  LayoutDashboard,
  LogOut,
  Menu,
  Megaphone,
  PanelLeft,
  Search,
  Settings as SettingsIcon,
  ShieldCheck,
  Target,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const items = [
  ["/", "Dashboard", LayoutDashboard],
  ["/customers", "Customers", Users],
  ["/analytics", "Churn Analytics", ChartNoAxesCombined],
  ["/predictions", "AI Predictions", BrainCircuit],
  ["/retention", "Retention Center", Target],
  ["/campaigns", "Campaigns", Megaphone],
  ["/reports", "Reports", FileDown],
  ["/settings", "Settings", SettingsIcon],
];

export default function AppLayout() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [search, setSearch] = useState("");
  const [logoutConfirmation, setLogoutConfirmation] = useState(false);
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const title = location.pathname.startsWith("/customers/")
    ? "Customer profile"
    : items.find(([path]) => path === location.pathname)?.[1] || "ChurnShield";

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  const searchCustomers = (event) => {
    if (event.key === "Enter" && search.trim()) {
      navigate(`/customers?search=${encodeURIComponent(search.trim())}`);
      setSearch("");
    }
  };

  const requestLogout = () => setLogoutConfirmation(true);
  const confirmLogout = () => {
    setLogoutConfirmation(false);
    logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className={`app-shell ${collapsed ? "sidebar-collapsed" : ""}`}>
      <aside className={`sidebar ${mobileOpen ? "open" : ""}`}>
        <div className="brand">
          <div className="brand-mark"><ShieldCheck size={21} /></div>
          <div className="brand-name"><strong>Churn</strong><span>Shield</span></div>
          <button
            className="icon-button sidebar-collapse"
            type="button"
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            onClick={() => setCollapsed((value) => !value)}
          >
            <PanelLeft size={17} />
          </button>
          <button
            className="icon-button sidebar-close"
            type="button"
            aria-label="Close navigation"
            onClick={() => setMobileOpen(false)}
          >
            <X size={18} />
          </button>
        </div>
        <span className="nav-caption">Workspace</span>
        <nav aria-label="Main navigation">
          {items.map(([path, label, Icon]) => (
            <NavLink
              key={path}
              to={path}
              end={path === "/"}
              onClick={() => setMobileOpen(false)}
              title={collapsed ? label : undefined}
              aria-label={label}
              className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            >
              <Icon size={19} aria-hidden="true" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-workspace">
            <span className="workspace-indicator" />
            <span>My workspace</span>
          </div>
          <button
            className="nav-item logout"
            type="button"
            title={collapsed ? "Logout" : undefined}
            aria-label="Logout"
            onClick={requestLogout}
          >
            <LogOut size={19} aria-hidden="true" /><span>Logout</span>
          </button>
        </div>
      </aside>
      {mobileOpen && (
        <button
          className="sidebar-overlay"
          type="button"
          aria-label="Close navigation"
          onClick={() => setMobileOpen(false)}
        />
      )}
      <div className="main-shell">
        <header className="topbar">
          <button
            className="icon-button menu-button"
            type="button"
            aria-label="Open navigation"
            onClick={() => setMobileOpen(true)}
          >
            <Menu size={20} />
          </button>
          <div className="page-heading">
            <span className="breadcrumb">Workspace <span>/</span> {title}</span>
            <h1>{title}</h1>
          </div>
          <div className="topbar-actions">
            <label className="global-search">
              <Search size={17} aria-hidden="true" />
              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                onKeyDown={searchCustomers}
                aria-label="Search customers by ID"
                placeholder="Search customer ID…"
              />
              <kbd>Enter</kbd>
            </label>
            <div className="profile">
              <div className="avatar" aria-hidden="true">{user?.full_name?.[0] || "U"}</div>
              <div><strong>{user?.full_name || "User"}</strong><span>{user?.role || "Analyst"}</span></div>
            </div>
          </div>
        </header>
        <main className="content"><Outlet context={{ requestLogout }} /></main>
      </div>
      {logoutConfirmation && (
        <div className="modal-backdrop">
          <section className="modal logout-modal" role="alertdialog" aria-modal="true" aria-labelledby="logout-heading">
            <div className="modal-heading"><div><h3 id="logout-heading">Log out?</h3></div></div>
            <p>Are you sure you want to log out?</p>
            <div className="modal-actions">
              <button className="secondary-button" type="button" onClick={() => setLogoutConfirmation(false)}>Cancel</button>
              <button className="primary-button" type="button" onClick={confirmLogout}>Logout</button>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
