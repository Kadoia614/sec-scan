import React from "react";
import { Navigate } from "react-router-dom";
import { Card, CardHeader, CardContent } from "components/ui/card";
import { useAuth } from "contexts/AuthContext";

export default function Dashboard() {
  const { user } = useAuth();

  if (user && !user.is_admin) {
    return <Navigate to="/pentests" replace />;
  }

  return (
    <div className="animate-fade-in">
      <h1 className="text-2xl font-bold tracking-tight mb-6">Home</h1>
      <Card>
        <CardHeader>
          <h2 className="text-lg font-semibold">Bem-vindo ao SecMatrix</h2>
        </CardHeader>
        <CardContent>
          <p className="text-muted-foreground">
            Selecione uma opção no menu lateral para começar.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
