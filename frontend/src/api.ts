import type {
  Ativo,
  CotacoesUpdateResult,
  DashboardData,
  Movimentacao,
  Provento,
  TipoAtivo,
  TipoMovimentacao,
  TipoProvento,
} from "./types";

const TOKEN_KEY = "invest_dash_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

let onUnauthorized: (() => void) | null = null;
export function registerUnauthorizedHandler(handler: () => void): void {
  onUnauthorized = handler;
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const token = getToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const res = await fetch(path, { ...options, headers });
  if (res.status === 401) {
    clearToken();
    onUnauthorized?.();
    throw new Error("Sessão expirada ou senha inválida.");
  }

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `Erro HTTP ${res.status}` }));
    throw new Error(err.detail || `Erro HTTP ${res.status}`);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const api = {
  login: async (password: string): Promise<string> => {
    const data = await request<{ access_token: string }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ password }),
    });
    setToken(data.access_token);
    return data.access_token;
  },

  checkSession: () => request<{ autenticado: boolean }>("/api/auth/me"),
  getDashboard: () => request<DashboardData>("/api/dashboard"),
  listAtivos: () => request<Ativo[]>("/api/ativos"),

  createAtivo: (payload: {
    ticker: string;
    nome: string;
    tipo: TipoAtivo;
    setor?: string;
    preco_atual?: number;
  }) =>
    request<Ativo>("/api/ativos", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateAtivo: (
    id: number,
    payload: Partial<{
      nome: string;
      tipo: TipoAtivo;
      setor: string;
      preco_atual: number;
      ativo: boolean;
    }>
  ) =>
    request<Ativo>(`/api/ativos/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  deleteAtivo: (id: number) =>
    request<void>(`/api/ativos/${id}`, { method: "DELETE" }),

  atualizarCotacoes: () =>
    request<CotacoesUpdateResult>("/api/ativos/atualizar-cotacoes", {
      method: "POST",
    }),

  listMovimentacoes: (ativoId?: number) =>
    request<Movimentacao[]>(
      ativoId ? `/api/movimentacoes?ativo_id=${ativoId}` : "/api/movimentacoes"
    ),

  createMovimentacao: (payload: {
    ativo_id: number;
    tipo: TipoMovimentacao;
    quantidade: number;
    preco_unitario: number;
    taxas: number;
    data_operacao: string;
    observacao?: string;
  }) =>
    request<Movimentacao>("/api/movimentacoes", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  deleteMovimentacao: (id: number) =>
    request<void>(`/api/movimentacoes/${id}`, { method: "DELETE" }),

  listProventos: (ativoId?: number) =>
    request<Provento[]>(
      ativoId ? `/api/proventos?ativo_id=${ativoId}` : "/api/proventos"
    ),

  createProvento: (payload: {
    ativo_id: number;
    tipo: TipoProvento;
    valor_total: number;
    data_pagamento: string;
    observacao?: string;
  }) =>
    request<Provento>("/api/proventos", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  deleteProvento: (id: number) =>
    request<void>(`/api/proventos/${id}`, { method: "DELETE" }),

  downloadBackup: async () => {
    const token = getToken();
    const res = await fetch("/api/backup/export", {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      throw new Error("Não foi possível exportar o backup.");
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `backup_investimentos_${new Date().toISOString().slice(0, 10)}.json`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },
};
