import React, { createContext, useContext, useCallback, useRef } from "react";

const SidebarContext = createContext({
  refreshNav: () => {},
  registerRefreshNav: () => {},
});

export function SidebarProvider({ children }) {
  const refreshRef = useRef(() => {});

  const registerRefreshNav = useCallback((fn) => {
    refreshRef.current = fn;
  }, []);

  const refreshNav = useCallback(() => {
    refreshRef.current();
  }, []);

  return (
    <SidebarContext.Provider value={{ refreshNav, registerRefreshNav }}>
      {children}
    </SidebarContext.Provider>
  );
}

export function useSidebar() {
  return useContext(SidebarContext);
}
