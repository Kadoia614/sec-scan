import React, { useState, useEffect, useRef, useCallback, useMemo } from "react";
import { Navigate, Outlet, Link, useLocation, useNavigate } from "react-router-dom";
import { createPortal } from "react-dom";
import {
  Shield,
  Building2,
  ClipboardList,
  Settings,
  Users,
  UserPlus,
  Swords,
  Bot,
  Home,
  Palette,
  FileCode2,
  Plug,
  FileSliders,
  Database,
  Moon,
  Sun,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  LogOut,
  List,
  User,
  Menu,
  X,
  ScanLine,
} from "lucide-react";
import { useAuth } from "contexts/AuthContext";
import { useUiSettings } from "contexts/UiSettingsContext";
import { SidebarProvider } from "contexts/SidebarContext";
import { useI18n, LANGUAGE_OPTIONS } from "i18n";
import { cn } from "lib/utils";
import api from "lib/api";
import PentestSidebar from "./PentestSidebar";

// Returns the color with transparency (e.g. '#34d399' + 0.1 -> 'rgba(...)')
// for the active item's background tint. Falls back to the raw value when it's
// not a valid #rrggbb hex.
const colorWithAlpha = (hex, alpha) => {
  const m = /^#([0-9a-f]{6})$/i.exec(hex || "");
  if (!m) return hex;
  const int = parseInt(m[1], 16);
  const r = (int >> 16) & 255;
  const g = (int >> 8) & 255;
  const b = int & 255;
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

const typeBadgeColors = {
  blue: "bg-blue-400",
  purple: "bg-purple-400",
  orange: "bg-orange-400",
  cyan: "bg-cyan-400",
  rose: "bg-rose-400",
};

// labelKey é resolvido com t() no render (menuStructure é const de módulo, fora
// do componente, então não pode chamar o hook aqui).
const menuStructure = [
  {
    id: "dashboard",
    path: "/dashboard",
    icon: Home,
    labelKey: "nav.home",
    children: null,
  },
  {
    id: "pentests",
    icon: Swords,
    labelKey: "nav.pentests",
    dynamic: true,
    children: [],
  },
  {
    id: "scans",
    path: "/scans",
    icon: ScanLine,
    labelKey: "nav.scans",
    children: null,
  },
  {
    id: "users",
    icon: Users,
    labelKey: "nav.users",
    requireUserAdmin: true,
    children: [
      { id: "users-list", path: "/users", labelKey: "nav.usersList", icon: Users },
      { id: "users-new", path: "/users/new", labelKey: "nav.usersNew", icon: UserPlus },
    ],
  },
  {
    id: "admin",
    icon: Shield,
    labelKey: "nav.admin",
    adminOnly: true,
    children: [
      { id: "companies", path: "/admin/companies", labelKey: "nav.companies", icon: Building2 },
      { id: "pentest-types", path: "/admin/pentest-types", labelKey: "nav.pentestTypes", icon: ClipboardList },
      { id: "pptx-templates", path: "/admin/pptx-templates", labelKey: "nav.pptxTemplates", icon: FileSliders },
      { id: "report-themes", path: "/admin/report-themes", labelKey: "nav.reportThemes", icon: Palette },
      { id: "chatgpt", path: "/admin/chatgpt", labelKey: "nav.chatgpt", icon: Bot },
      { id: "backup", path: "/admin/backup", labelKey: "nav.backup", icon: Database },
      { id: "settings", path: "/admin/settings", labelKey: "nav.settings", icon: Settings },
    ],
  },
  {
    id: "api-docs",
    path: "/admin/api-docs",
    icon: FileCode2,
    labelKey: "nav.apiDocs",
    requireAnyAdmin: true,
    children: null,
  },
  {
    id: "mcp-docs",
    path: "/admin/mcp-docs",
    icon: Plug,
    labelKey: "nav.mcpDocs",
    children: null,
  },
];

const findActiveMenu = (pathname) => {
  // Check pentests context first
  if (pathname === "/pentests" || pathname.startsWith("/pentests/")) {
    return { menuId: "pentests", subMenuId: null };
  }
  for (const menu of menuStructure) {
    if (menu.path === pathname) {
      return { menuId: menu.id, subMenuId: null };
    }
    if (menu.children) {
      const sortedChildren = [...menu.children].sort(
        (a, b) => (b.path?.length || 0) - (a.path?.length || 0)
      );
      for (const child of sortedChildren) {
        if (child.path && (pathname === child.path || pathname.startsWith(child.path + "/"))) {
          return { menuId: menu.id, subMenuId: child.id };
        }
      }
    }
  }
  return { menuId: "dashboard", subMenuId: null };
};

// Detect if we're inside a pentest context (e.g. /pentests/:id or /pentests/:id/...)
const getPentestId = (pathname) => {
  // Match /pentests/:id with optional trailing path
  const match = pathname.match(/^\/pentests\/([a-f0-9-]{36})(\/|$)/);
  return match ? match[1] : null;
};

export default function AppLayout({ darkMode, setDarkMode }) {
  const { user, loading, logout, appVersion } = useAuth();
  const { logoUrl, logoAlignment, sidebarActiveColor } = useUiSettings();
  const { t, lang, setLanguage } = useI18n();
  const navigate = useNavigate();

  // Troca o idioma da sessão E persiste a preferência no usuário: sem o PATCH,
  // a escolha só vivia no estado do React e sumia no reload. O backend também
  // carimba o cookie de idioma para a escolha sobreviver até a tela de login.
  // A UI muda na hora; o erro de rede não é bloqueante.
  const changeLanguage = (value) => {
    setLanguage(value);
    api.patch("/api/auth/me/", { language: value }).catch(() => {});
  };
  const [sidebarCollapsed, setSidebarCollapsed] = useState(() => {
    const saved = localStorage.getItem("sidebarCollapsed");
    return saved === "true";
  });
  const [expandedMenus, setExpandedMenus] = useState({});
  const [hoveredMenu, setHoveredMenu] = useState(null);
  const [flyoutPosition, setFlyoutPosition] = useState({ top: 0 });
  const [isSmallScreen, setIsSmallScreen] = useState(false);
  const [isMobile, setIsMobile] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [pentestHistory, setPentestHistory] = useState([]);
  const hoverTimeoutRef = useRef(null);
  const location = useLocation();

  const pentestId = useMemo(() => getPentestId(location.pathname), [location.pathname]);
  const isPentestContext = !!pentestId;

  const { menuId: activeMenuId, subMenuId: activeSubMenuId } =
    findActiveMenu(location.pathname);

  // Fetch pentest history for sidebar
  const fetchPentestHistory = useCallback(async () => {
    try {
      const res = await api.get("/api/pentests/history/");
      setPentestHistory(res.data || []);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    if (user) fetchPentestHistory();
  }, [user, fetchPentestHistory]);

  // Refresh history when navigating back from a pentest context
  useEffect(() => {
    if (user && !isPentestContext) fetchPentestHistory();
  }, [location.pathname, user, isPentestContext, fetchPentestHistory]);

  useEffect(() => {
    if (!sidebarCollapsed && activeMenuId) {
      setExpandedMenus({ [activeMenuId]: true });
    }
  }, [activeMenuId, sidebarCollapsed]);

  useEffect(() => {
    const checkScreenSize = () => {
      setIsSmallScreen(window.innerWidth < 1024);
      setIsMobile(window.innerWidth < 768);
    };
    checkScreenSize();
    window.addEventListener("resize", checkScreenSize);
    return () => window.removeEventListener("resize", checkScreenSize);
  }, []);

  // Close mobile menu on route change
  useEffect(() => {
    setMobileMenuOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    localStorage.setItem("sidebarCollapsed", sidebarCollapsed);
  }, [sidebarCollapsed]);

  useEffect(() => {
    if (!sidebarCollapsed) setHoveredMenu(null);
  }, [sidebarCollapsed]);

  // On mobile, sidebar is a drawer so never collapsed; on small desktop, force collapsed
  const effectiveCollapsed = isMobile ? false : (isSmallScreen || sidebarCollapsed);

  const toggleMenu = (menuId) => {
    if (!effectiveCollapsed) {
      setExpandedMenus((prev) => ({ ...prev, [menuId]: !prev[menuId] }));
    }
  };

  const handleMenuHover = (menuId, event) => {
    if (effectiveCollapsed) {
      clearTimeout(hoverTimeoutRef.current);
      setHoveredMenu(menuId);
      if (event && event.currentTarget) {
        const rect = event.currentTarget.getBoundingClientRect();
        setFlyoutPosition({ top: rect.top });
      }
    }
  };

  const handleMenuLeave = () => {
    if (effectiveCollapsed) {
      hoverTimeoutRef.current = setTimeout(() => setHoveredMenu(null), 150);
    }
  };

  const renderPentestsMenu = () => {
    const Icon = Swords;
    const isExpanded = expandedMenus["pentests"];
    const isActive = activeMenuId === "pentests";
    const isHovered = hoveredMenu === "pentests";
    const hasPentests = pentestHistory.length > 0;

    return (
      <div
        key="pentests"
        className="relative"
        onMouseEnter={(e) => handleMenuHover("pentests", e)}
        onMouseLeave={handleMenuLeave}
      >
        <button
          onClick={() => {
            if (hasPentests && !effectiveCollapsed) {
              toggleMenu("pentests");
            } else {
              navigate("/pentests");
            }
          }}
          className={cn(
            "w-full flex items-center transition-all text-sm",
            effectiveCollapsed
              ? "justify-center p-2.5"
              : "justify-between px-4 py-2.5",
            isActive
              ? "font-medium"
              : "text-[#999] hover:text-[#f2f2f2] hover:bg-[#292929]/30"
          )}
          style={isActive ? { color: sidebarActiveColor } : undefined}
        >
          <div className="flex items-center gap-3">
            <Icon size={18} />
            {!effectiveCollapsed && (
              <span className="font-medium text-sm">{t("nav.pentests")}</span>
            )}
          </div>
          {!effectiveCollapsed && hasPentests && (
            <ChevronDown
              size={16}
              className={cn(
                "transition-transform duration-200",
                isExpanded ? "rotate-180" : ""
              )}
            />
          )}
        </button>

        {/* Flyout for collapsed sidebar */}
        {effectiveCollapsed &&
          isHovered &&
          createPortal(
            <div
              className="fixed min-w-[220px] max-w-[280px]"
              style={{
                left: "72px",
                top: `${flyoutPosition.top}px`,
                zIndex: 99999,
              }}
              onMouseEnter={(e) => handleMenuHover("pentests", e)}
              onMouseLeave={handleMenuLeave}
            >
              <div className="absolute left-0 top-3 -ml-1.5 w-3 h-3 bg-[#1f1f1f] border-l border-t border-[#333] rotate-[-45deg]" style={{ zIndex: 99999 }} />
              <div className="bg-[#1f1f1f] border border-[#333] rounded-lg shadow-2xl py-2 ml-1">
                <div className="px-3 py-2 border-b border-[#333]">
                  <span className="font-semibold text-sm text-[#f2f2f2]">{t("nav.pentests")}</span>
                </div>
                <div className="max-h-[300px] overflow-y-auto scrollbar-thin">
                  {pentestHistory.map((p) => (
                    <Link
                      key={p.id}
                      to={`/pentests/${p.id}`}
                      className="flex items-center gap-2 px-4 py-2 text-sm transition-colors text-[#999] hover:bg-[#292929] hover:text-[#f2f2f2]"
                      onClick={() => setHoveredMenu(null)}
                      title={`${p.name} — ${p.company_name}`}
                    >
                      {p.type_color && (
                        <span className={cn("w-2 h-2 rounded-full shrink-0", typeBadgeColors[p.type_color] || "bg-gray-400")} />
                      )}
                      <span className="truncate">{p.name}</span>
                    </Link>
                  ))}
                </div>
                <div className="border-t border-[#333] mt-1 pt-1">
                  <Link
                    to="/pentests"
                    className="flex items-center gap-2 px-4 py-2 text-sm transition-colors text-[#999] hover:bg-[#292929] hover:text-[#f2f2f2]"
                    onClick={() => setHoveredMenu(null)}
                  >
                    <List size={14} />
                    <span>{t("nav.viewAll")}</span>
                  </Link>
                </div>
              </div>
            </div>,
            document.body
          )}

        {/* Expanded submenu */}
        {!effectiveCollapsed && isExpanded && hasPentests && (
          <div className="bg-black/20">
            <div className="max-h-[240px] overflow-y-auto scrollbar-thin space-y-0.5">
              {pentestHistory.map((p) => (
                <Link
                  key={p.id}
                  to={`/pentests/${p.id}`}
                  className={cn(
                    "flex items-center gap-2 w-full pl-8 pr-4 py-1.5 text-sm transition-colors",
                    pentestId === p.id
                      ? "font-medium"
                      : "text-[#999]/70 hover:text-[#f2f2f2] hover:bg-white/5"
                  )}
                  style={pentestId === p.id ? { color: sidebarActiveColor } : undefined}
                  title={`${p.name} — ${p.company_name}`}
                >
                  {p.type_color && (
                    <span className={cn("w-1.5 h-1.5 rounded-full shrink-0", typeBadgeColors[p.type_color] || "bg-gray-400")} />
                  )}
                  <span className="truncate text-[13px]">{p.name}</span>
                </Link>
              ))}
            </div>
            <Link
              to="/pentests"
              className="flex items-center gap-2 w-full pl-8 pr-4 py-1.5 text-[13px] transition-colors text-[#666] hover:text-[#f2f2f2] hover:bg-white/5 border-t border-[#333]/50"
            >
              <List size={12} />
              <span>{t("nav.viewAll")}</span>
            </Link>
          </div>
        )}
      </div>
    );
  };

  const renderMenuItem = (item) => {
    if (item.adminOnly && !user?.is_admin) return null;
    if (item.requireAnyAdmin && !user?.is_admin && !user?.is_company_admin) return null;
    if (item.requireUserAdmin && !user?.is_admin && !user?.is_company_admin) return null;

    // Special rendering for pentests menu
    if (item.dynamic) return renderPentestsMenu();

    const Icon = item.icon;
    const hasChildren = item.children && item.children.length > 0;
    const isExpanded = expandedMenus[item.id];
    const isActive = item.id === activeMenuId;
    const isHovered = hoveredMenu === item.id;

    if (!hasChildren) {
      return (
        <div key={item.id}>
          <Link
            to={item.path}
            className={cn(
              "flex items-center transition-all text-sm relative",
              effectiveCollapsed
                ? "justify-center p-2.5"
                : "justify-start gap-3 px-4 py-2.5",
              isActive
                ? "font-medium"
                : "text-[#999] hover:text-[#f2f2f2] hover:bg-[#292929]/30"
            )}
            style={isActive ? { color: sidebarActiveColor } : undefined}
          >
            <Icon size={18} />
            {!effectiveCollapsed && (
              <span className="font-medium text-sm">{t(item.labelKey)}</span>
            )}
          </Link>
        </div>
      );
    }

    return (
      <div
        key={item.id}
        className="relative"
        onMouseEnter={(e) => handleMenuHover(item.id, e)}
        onMouseLeave={handleMenuLeave}
      >
        <button
          onClick={() => toggleMenu(item.id)}
          className={cn(
            "w-full flex items-center transition-all text-sm",
            effectiveCollapsed
              ? "justify-center p-2.5"
              : "justify-between px-4 py-2.5",
            isActive
              ? "font-medium"
              : "text-[#999] hover:text-[#f2f2f2] hover:bg-[#292929]/30"
          )}
          style={isActive ? { color: sidebarActiveColor } : undefined}
        >
          <div className="flex items-center gap-3">
            <Icon size={18} />
            {!effectiveCollapsed && (
              <span className="font-medium text-sm">{t(item.labelKey)}</span>
            )}
          </div>
          {!effectiveCollapsed && (
            <ChevronDown
              size={16}
              className={cn(
                "transition-transform duration-200",
                isExpanded ? "rotate-180" : ""
              )}
            />
          )}
        </button>

        {effectiveCollapsed &&
          isHovered &&
          createPortal(
            <div
              className="fixed min-w-[180px]"
              style={{
                left: "72px",
                top: `${flyoutPosition.top}px`,
                zIndex: 99999,
              }}
              onMouseEnter={(e) => handleMenuHover(item.id, e)}
              onMouseLeave={handleMenuLeave}
            >
              <div className="absolute left-0 top-3 -ml-1.5 w-3 h-3 bg-[#1f1f1f] border-l border-t border-[#333] rotate-[-45deg]" style={{ zIndex: 99999 }} />
              <div className="bg-[#1f1f1f] border border-[#333] rounded-lg shadow-2xl py-2 ml-1">
                <div className="px-3 py-2 border-b border-[#333]">
                  <span className="font-semibold text-sm text-[#f2f2f2]">{t(item.labelKey)}</span>
                </div>
                {item.children.map((child) => {
                  const isChildActive = child.id === activeSubMenuId;
                  return (
                    <Link
                      key={child.id}
                      to={child.path}
                      className={cn(
                        "block px-4 py-2 text-sm transition-colors",
                        isChildActive
                          ? "font-medium"
                          : "text-[#999] hover:bg-[#292929] hover:text-[#f2f2f2]"
                      )}
                      style={
                        isChildActive
                          ? {
                              color: sidebarActiveColor,
                              backgroundColor: colorWithAlpha(sidebarActiveColor, 0.1),
                            }
                          : undefined
                      }
                      onClick={() => setHoveredMenu(null)}
                    >
                      {t(child.labelKey)}
                    </Link>
                  );
                })}
              </div>
            </div>,
            document.body
          )}

        {!effectiveCollapsed && isExpanded && (
          <div className="space-y-0.5 bg-black/20">
            {item.children.map((child) => {
              const isChildActive = child.id === activeSubMenuId;
              return (
                <Link
                  key={child.id}
                  to={child.path}
                  className={cn(
                    "block w-full pl-11 pr-4 py-2 text-sm transition-colors",
                    isChildActive
                      ? "font-medium"
                      : "text-[#999]/70 hover:text-[#f2f2f2] hover:bg-white/5"
                  )}
                  style={isChildActive ? { color: sidebarActiveColor } : undefined}
                >
                  {t(child.labelKey)}
                </Link>
              );
            })}
          </div>
        )}
      </div>
    );
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
      </div>
    );
  }

  if (!user) {
    // Remember where the user was heading (e.g. a direct link opened with an
    // expired session) so the login page can send them back there afterwards.
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  return (
    <SidebarProvider>
    <div className="flex flex-col h-screen overflow-hidden bg-background">
      {/* Top Header — always dark */}
      <header className="flex items-center justify-between bg-[#1f1f1f] border-b border-[#333] z-50">
        {/* Mobile hamburger + logo */}
        <div className="flex items-center">
          {isMobile && (
            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="p-3 text-[#999] hover:text-[#f2f2f2] transition-colors"
              aria-label={t("nav.menu")}
            >
              {mobileMenuOpen ? <X size={22} /> : <Menu size={22} />}
            </button>
          )}
          <div className={cn(
            "flex items-center px-4 py-3 transition-all duration-300",
            !isMobile && "border-r border-[#333]",
            effectiveCollapsed || isMobile
              ? "justify-center"
              : logoAlignment === "left"
              ? "justify-start"
              : logoAlignment === "right"
              ? "justify-end"
              : "justify-center",
            isMobile ? "w-auto" : isPentestContext ? "w-72" : effectiveCollapsed ? "w-16" : "w-52"
          )}>
            <img
              src={logoUrl}
              alt="Logo"
              className="h-7 w-auto drop-shadow-[0_0_10px_rgba(255,255,255,0.4)]"
            />
          </div>
        </div>

        <div className="flex items-center gap-2 sm:gap-4 flex-1 justify-end px-3 sm:px-6 py-3">
          {isPentestContext ? (
            <button
              onClick={() => navigate("/dashboard")}
              className="flex items-center gap-2 px-2 sm:px-3 py-1.5 rounded-lg text-sm text-[#999] hover:text-[#f2f2f2] hover:bg-[#292929] transition-colors"
            >
              <Home size={16} />
              <span className="hidden sm:inline">{t("nav.home")}</span>
            </button>
          ) : (
            <Link
              to="/profile"
              className="flex items-center gap-2 px-2 sm:px-3 py-1.5 rounded-lg text-sm text-[#999] hover:text-[#f2f2f2] hover:bg-[#292929] transition-colors"
            >
              <User size={16} />
              <span className="hidden sm:inline font-medium text-[#f2f2f2]">
                {user?.first_name || user?.email}
              </span>
            </Link>
          )}

          <div className="h-6 w-px bg-[#333] hidden sm:block" />

          {/* Idioma da sessão — inicia no idioma do usuário/empresa */}
          <select
            value={lang}
            onChange={(e) => changeLanguage(e.target.value)}
            aria-label={t("common.language")}
            className="h-8 bg-transparent text-sm text-[#999] hover:text-[#f2f2f2] focus:outline-none cursor-pointer"
          >
            {LANGUAGE_OPTIONS.map((l) => (
              <option key={l.value} value={l.value} className="bg-[#1f1f1f] text-[#f2f2f2]">
                {l.label}
              </option>
            ))}
          </select>

          <div className="h-6 w-px bg-[#333] hidden sm:block" />

          {/* Dark Mode Toggle */}
          <button
            onClick={() => setDarkMode(!darkMode)}
            className="p-2 rounded-full text-[#999] hover:text-[#f2f2f2] hover:bg-[#292929] transition-colors"
          >
            {darkMode ? <Sun size={18} /> : <Moon size={18} />}
          </button>

          <div className="h-6 w-px bg-[#333] hidden sm:block" />

          {/* Logout */}
          <button
            onClick={logout}
            className="flex items-center gap-2 px-2 sm:px-3 py-1.5 rounded-lg text-sm text-[#999] hover:text-[#f2f2f2] hover:bg-[#292929] transition-colors"
          >
            <LogOut size={16} />
            <span className="hidden sm:inline">{t("nav.logout")}</span>
          </button>
        </div>
      </header>

      {/* Mobile sidebar overlay backdrop */}
      {isMobile && (
        <div
          className={cn("mobile-sidebar-backdrop", mobileMenuOpen && "open")}
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      {/* Main container - Sidebar + Content */}
      <div className="flex flex-1 overflow-hidden">
        {/* Sidebar — always dark */}
        {isPentestContext ? (
          isMobile ? (
            <aside
              className={cn(
                "mobile-sidebar-drawer w-72 bg-[#1f1f1f] border-r border-[#333]",
                mobileMenuOpen && "open"
              )}
            >
              <PentestSidebar pentestId={pentestId} />
            </aside>
          ) : (
            <aside className="relative bg-[#1f1f1f] border-r border-[#333] flex-shrink-0 w-72">
              <PentestSidebar pentestId={pentestId} />
            </aside>
          )
        ) : isMobile ? (
          <aside
            className={cn(
              "mobile-sidebar-drawer w-64 bg-[#1f1f1f] border-r border-[#333]",
              mobileMenuOpen && "open"
            )}
          >
            <div className="flex flex-col h-full">
              <nav className="flex-1 space-y-0.5 overflow-y-auto scrollbar-thin pt-2 px-0">
                {menuStructure.map(renderMenuItem)}
              </nav>
              <div className="border-t border-[#333] p-3">
                <div className="text-xs text-[#999]">
                  <div className="text-[11px] font-medium text-[#999]">SecMatrix {appVersion || "v1.0.0"}</div>
                  <div className="text-[10px] text-[#666]">&copy; M4v3r1ck 2026</div>
                </div>
              </div>
            </div>
          </aside>
        ) : (
          <aside
            className={cn(
              "relative bg-[#1f1f1f] border-r border-[#333] transition-all duration-300 ease-in-out flex-shrink-0",
              effectiveCollapsed ? "w-16" : "w-52"
            )}
          >
            <div className="flex flex-col h-full">
              <nav
                className={cn(
                  "flex-1 space-y-0.5 overflow-y-auto scrollbar-thin pt-2",
                  effectiveCollapsed ? "px-2" : "px-0"
                )}
              >
                {menuStructure.map(renderMenuItem)}
              </nav>

              {/* Footer with collapse toggle */}
              <div
                className={cn(
                  "border-t border-[#333] transition-all duration-300 flex items-end relative",
                  isSmallScreen ? "hidden" : "flex",
                  effectiveCollapsed
                    ? "p-2 justify-center min-h-[60px]"
                    : "p-3 justify-between min-h-[70px]"
                )}
              >
                {!effectiveCollapsed && (
                  <div className="text-xs text-[#999]">
                    <div className="text-[11px] font-medium text-[#999]">SecMatrix {appVersion || "v1.0.0"}</div>
                    <div className="text-[10px] text-[#666]">
                      &copy; M4v3r1ck 2026
                    </div>
                  </div>
                )}

                <button
                  onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
                  className={cn(
                    "flex items-center justify-center transition-all duration-200",
                    effectiveCollapsed
                      ? "w-10 h-10 rounded-full bg-blue-500/10 hover:bg-blue-500/20 text-blue-400 border border-blue-500/30 hover:border-blue-500/50 shadow-sm"
                      : "absolute right-0 bottom-[10px] w-[35px] h-[45px] rounded-l-lg bg-[#292929]/50 hover:bg-[#292929] text-[#999] hover:text-[#f2f2f2]"
                  )}
                >
                  {effectiveCollapsed ? (
                    <ChevronRight size={18} />
                  ) : (
                    <ChevronLeft size={20} />
                  )}
                </button>
              </div>
            </div>
          </aside>
        )}

        {/* Page Content */}
        <main className="flex-1 overflow-y-auto p-3 sm:p-6 bg-background relative">
          <Outlet />
        </main>
      </div>
    </div>
    </SidebarProvider>
  );
}
