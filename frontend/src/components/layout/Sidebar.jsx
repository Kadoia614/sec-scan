import React, { useState } from "react";
import { NavLink, useLocation } from "react-router-dom";
import {
  LayoutDashboard,
  Building2,
  ChevronDown,
  ChevronRight,
  Shield,
  LogOut,
  Menu,
  X,
} from "lucide-react";
import { useAuth } from "contexts/AuthContext";

function NavItem({ to, icon: Icon, label, onClick }) {
  return (
    <NavLink
      to={to}
      onClick={onClick}
      className={({ isActive }) =>
        `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
          isActive
            ? "bg-primary/10 text-primary"
            : "text-muted-foreground hover:bg-muted hover:text-foreground"
        }`
      }
    >
      <Icon className="h-4 w-4 shrink-0" />
      <span>{label}</span>
    </NavLink>
  );
}

function NavGroup({ icon: Icon, label, children, defaultOpen = false }) {
  const location = useLocation();
  const isChildActive = React.Children.toArray(children).some(
    (child) => child.props?.to && location.pathname.startsWith(child.props.to)
  );
  const [open, setOpen] = useState(defaultOpen || isChildActive);

  return (
    <div>
      <button
        onClick={() => setOpen(!open)}
        className={`flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium w-full transition-colors ${
          isChildActive
            ? "text-primary"
            : "text-muted-foreground hover:bg-muted hover:text-foreground"
        }`}
      >
        <Icon className="h-4 w-4 shrink-0" />
        <span className="flex-1 text-left">{label}</span>
        {open ? (
          <ChevronDown className="h-3.5 w-3.5" />
        ) : (
          <ChevronRight className="h-3.5 w-3.5" />
        )}
      </button>
      {open && <div className="ml-4 mt-1 space-y-0.5">{children}</div>}
    </div>
  );
}

export default function Sidebar() {
  const { user, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  const closeMobile = () => setMobileOpen(false);

  const sidebarContent = (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="px-4 py-5 border-b border-border">
        <h1 className="text-lg font-bold tracking-tight text-foreground">
          SecMatrix
        </h1>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        <NavItem
          to="/dashboard"
          icon={LayoutDashboard}
          label="Dashboard"
          onClick={closeMobile}
        />

        {user?.is_admin && (
          <NavGroup icon={Shield} label="Admin">
            <NavItem
              to="/admin/companies"
              icon={Building2}
              label="Empresas"
              onClick={closeMobile}
            />
          </NavGroup>
        )}
      </nav>

      {/* User / Logout */}
      <div className="px-3 py-4 border-t border-border">
        <div className="px-3 mb-2">
          <p className="text-sm font-medium text-foreground truncate">
            {user?.first_name || user?.email}
          </p>
          <p className="text-xs text-muted-foreground truncate">
            {user?.email}
          </p>
        </div>
        <button
          onClick={logout}
          className="flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium text-muted-foreground hover:bg-muted hover:text-foreground transition-colors w-full"
        >
          <LogOut className="h-4 w-4" />
          <span>Sair</span>
        </button>
      </div>
    </div>
  );

  return (
    <>
      {/* Mobile toggle */}
      <button
        onClick={() => setMobileOpen(true)}
        className="fixed top-4 left-4 z-50 p-2 rounded-lg bg-white shadow-md border border-border lg:hidden"
      >
        <Menu className="h-5 w-5" />
      </button>

      {/* Mobile overlay */}
      {mobileOpen && (
        <div
          className="fixed inset-0 bg-black/40 z-40 lg:hidden"
          onClick={closeMobile}
        />
      )}

      {/* Mobile sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-64 bg-white border-r border-border transform transition-transform lg:hidden ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <button
          onClick={closeMobile}
          className="absolute top-4 right-4 p-1 rounded hover:bg-muted"
        >
          <X className="h-4 w-4" />
        </button>
        {sidebarContent}
      </aside>

      {/* Desktop sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 bg-white border-r border-border">
        {sidebarContent}
      </aside>
    </>
  );
}
