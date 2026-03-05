import React, { useState, useEffect } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { Card, CardContent } from "components/ui/card";
import { Button } from "components/ui/button";
import { Input } from "components/ui/input";
import { Label } from "components/ui/label";
import { useAuth } from "contexts/AuthContext";
import api from "lib/api";

function Toggle({ checked, onChange, label, description }) {
  return (
    <div className="flex items-center justify-between rounded-lg border border-border p-4">
      <div className="space-y-0.5">
        <Label>{label}</Label>
        {description && (
          <p className="text-xs text-muted-foreground">{description}</p>
        )}
      </div>
      <button
        type="button"
        onClick={() => onChange(!checked)}
        className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
          checked ? "bg-emerald-500" : "bg-muted"
        }`}
      >
        <span
          className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
            checked ? "translate-x-6" : "translate-x-1"
          }`}
        />
      </button>
    </div>
  );
}

export default function UserForm() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user: currentUser } = useAuth();
  const isEditing = !!id;

  const [email, setEmail] = useState("");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [password, setPassword] = useState("");
  const [isAdmin, setIsAdmin] = useState(false);
  const [companyId, setCompanyId] = useState("");
  const [isCompanyAdmin, setIsCompanyAdmin] = useState(false);
  const [companies, setCompanies] = useState([]);
  const [loading, setLoading] = useState(false);
  const [fetching, setFetching] = useState(isEditing);
  const [error, setError] = useState("");

  useEffect(() => {
    const promises = [];

    if (currentUser?.is_admin) {
      promises.push(
        api.get("/api/companies/").then((res) => setCompanies(res.data)).catch(() => {})
      );
    }

    if (isEditing) {
      promises.push(
        api
          .get(`/api/users/${id}/`)
          .then((res) => {
            setEmail(res.data.email);
            setFirstName(res.data.first_name || "");
            setLastName(res.data.last_name || "");
            setIsAdmin(res.data.is_admin);
          })
          .catch(() => setError("Erro ao carregar usuário."))
      );
    }

    Promise.all(promises).finally(() => setFetching(false));
  }, [id, isEditing, currentUser]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    try {
      if (isEditing) {
        const data = { first_name: firstName, last_name: lastName };
        if (currentUser?.is_admin) {
          data.is_admin = isAdmin;
        }
        await api.put(`/api/users/${id}/`, data);
      } else {
        const data = {
          email,
          password,
          first_name: firstName,
          last_name: lastName,
          is_admin: isAdmin,
        };
        if (companyId) {
          data.company_id = companyId;
          data.is_company_admin = isCompanyAdmin;
        }
        await api.post("/api/users/", data);
      }
      navigate("/users");
    } catch (err) {
      const detail = err.response?.data;
      if (typeof detail === "object") {
        const messages = Object.values(detail).flat().join(" ");
        setError(messages);
      } else {
        setError("Erro ao salvar usuário.");
      }
    } finally {
      setLoading(false);
    }
  };

  if (fetching) {
    return (
      <div className="flex justify-center py-12">
        <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary" />
      </div>
    );
  }

  return (
    <div className="animate-fade-in">
      <button
        onClick={() => navigate("/users")}
        className="flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground mb-4 transition-colors"
      >
        <ArrowLeft className="h-4 w-4" />
        Voltar para Usuários
      </button>

      <h1 className="text-2xl font-bold tracking-tight mb-1">
        {isEditing ? "Editar Usuário" : "Novo Usuário"}
      </h1>
      <p className="text-sm text-muted-foreground mb-6">
        {isEditing
          ? "Altere os dados do usuário."
          : "Preencha os dados para cadastrar um novo usuário."}
      </p>

      <Card>
        <CardContent className="pt-6">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="user-first-name">Nome</Label>
                <Input
                  id="user-first-name"
                  value={firstName}
                  onChange={(e) => setFirstName(e.target.value)}
                  placeholder="Nome"
                  autoFocus
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="user-last-name">Sobrenome</Label>
                <Input
                  id="user-last-name"
                  value={lastName}
                  onChange={(e) => setLastName(e.target.value)}
                  placeholder="Sobrenome"
                />
              </div>
            </div>

            <div className="space-y-2">
              <Label htmlFor="user-email">E-mail</Label>
              <Input
                id="user-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="usuario@exemplo.com"
                required
                disabled={isEditing}
              />
            </div>

            {!isEditing && (
              <div className="space-y-2">
                <Label htmlFor="user-password">Senha</Label>
                <Input
                  id="user-password"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Mínimo 8 caracteres"
                  required
                  minLength={8}
                />
                <p className="text-xs text-muted-foreground">
                  O usuário será solicitado a alterar a senha no primeiro login.
                </p>
              </div>
            )}

            {currentUser?.is_admin && (
              <Toggle
                checked={isAdmin}
                onChange={setIsAdmin}
                label="Administrador do Sistema"
                description="Concede acesso total ao sistema, incluindo todas as empresas."
              />
            )}

            {!isEditing && companies.length > 0 && (
              <>
                <div className="space-y-2">
                  <Label htmlFor="user-company">Empresa</Label>
                  <select
                    id="user-company"
                    value={companyId}
                    onChange={(e) => setCompanyId(e.target.value)}
                    className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                  >
                    <option value="">Nenhuma empresa</option>
                    {companies.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </div>

                {companyId && (
                  <Toggle
                    checked={isCompanyAdmin}
                    onChange={setIsCompanyAdmin}
                    label="Administrador da Empresa"
                    description="Pode gerenciar os usuários desta empresa."
                  />
                )}
              </>
            )}

            {error && <p className="text-sm text-red-500">{error}</p>}

            <div className="flex justify-end gap-3 pt-2">
              <Button
                type="button"
                variant="outline"
                onClick={() => navigate("/users")}
              >
                Cancelar
              </Button>
              <Button type="submit" loading={loading}>
                {isEditing ? "Salvar" : "Criar"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
