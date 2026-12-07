import { useState, type FormEvent } from "react";
import { Lock } from "lucide-react";

interface LoginViewProps {
  onLogin: (password: string) => Promise<void>;
}

export function LoginView({ onLogin }: LoginViewProps) {
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await onLogin(password);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha ao autenticar.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-shell">
      <div className="card login-card">
        <div className="brand" style={{ marginBottom: "1.25rem", textAlign: "center" }}>
          <div style={{ display: "inline-flex", padding: "0.7rem", borderRadius: "999px", background: "rgba(59,130,246,0.14)", marginBottom: "0.65rem" }}>
            <Lock size={22} color="#60a5fa" />
          </div>
          <h1>Dashboard de Investimentos</h1>
          <p>Acesso restrito — Ações & FIIs</p>
        </div>

        <form className="form-grid" onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="admin-password">Senha de acesso</label>
            <input
              id="admin-password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Digite sua senha única"
              required
              autoFocus
            />
          </div>

          {error && <div className="toast error" style={{ marginBottom: 0 }}>{error}</div>}

          <button type="submit" className="btn btn-primary" disabled={loading} style={{ justifyContent: "center" }}>
            {loading ? "Entrando..." : "Entrar"}
          </button>
        </form>
      </div>
    </div>
  );
}
