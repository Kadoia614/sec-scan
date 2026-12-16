import React from "react";
import { Navigate } from "react-router-dom";
import { Card, CardHeader, CardContent } from "components/ui/card";
import { useAuth } from "contexts/AuthContext";
import { useI18n } from "i18n";

export default function Dashboard() {
  const { user } = useAuth();
  const { t, tf } = useI18n();

  if (user && !user.is_admin) {
    return <Navigate to="/pentests" replace />;
  }

  return (
    <div className="animate-fade-in">
      <h1 className="text-2xl font-bold tracking-tight mb-6">{t("nav.home")}</h1>
      <Card>
        <CardHeader>
          <h2 className="text-lg font-semibold">{tf("dashboard.welcome", { brand: "SecMatrix" })}</h2>
        </CardHeader>
        <CardContent>
          <p className="text-muted-foreground">
            {t("dashboard.subtitle")}
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
