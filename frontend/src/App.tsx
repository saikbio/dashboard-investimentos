import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ArrowLeftRight,
  Coins,
  History,
  LogOut,
  Pencil,
  Trash2,
  RotateCcw,
  Plus,
  RefreshCw,
} from "lucide-react";
import { api, clearToken, getToken, registerUnauthorizedHandler } from "./api";
import { ActionModal, type ModalKind } from "./components/ActionModal";
import { ChartsRow } from "./components/ChartsRow";
import { HistoricoModal } from "./components/HistoricoModal";
import { LoginView } from "./components/LoginView";
import type { Ativo, DashboardData, TipoAtivo } from "./types";
import { formatBRL, formatPct, formatQty } from "./utils/format";

export function App() {
  const [autenticado, setAutenticado] = useState<boolean>(Boolean(getToken()));
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [ativos, setAtivos] = useState<Ativo[]>([]);
  const [filtro, setFiltro] = useState<"TODOS" | TipoAtivo>("TODOS");
  const [loading, setLoading] = useState(false);
  const [updatingQuotes, setUpdatingQuotes] = useState(false);
  const [modal, setModal] = useState<ModalKind | null>(null);
  const [showHistorico, setShowHistorico] = useState(false);
  const [toast, setToast] = useState<{ text: string; isError?: boolean } | null>(null);

  const logout = useCallback(() => {
    clearToken();
    setAutenticado(false);
    setDashboard(null);
  }, []);

  useEffect(() => {
    registerUnauthorizedHandler(logout);
  }, [logout]);

  const carregarDados = useCallback(async () => {
    setLoading(true);
    try {
      const [dash, listaAtivos] = await Promise.all([api.getDashboard(), api.listAtivos()]);
      setDashboard(dash);
      setAtivos(listaAtivos);
    } catch (err) {
      setToast({
        text: err instanceof Error ? err.message : "Erro ao carregar carteira.",
        isError: true,
      });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (autenticado) {
      void carregarDados();
    }
  }, [autenticado, carregarDados]);

  async function handleLogin(password: string) {
    await api.login(password);
    setAutenticado(true);
  }

  async function handleEditarAtivo(ativoId: number) {
    const ativo = ativos.find((item) => item.id === ativoId);
    if (!ativo) return;
    const nome = window.prompt(`Nome do ativo (${ativo.ticker}):`, ativo.nome);
    if (nome === null) return;
    const setor = window.prompt("Setor (deixe vazio para limpar):", ativo.setor ?? "");
    if (setor === null) return;
    const precoTexto = window.prompt("Cotação atual (R$):", String(ativo.preco_atual).replace(".", ","));
    if (precoTexto === null) return;
    const preco = Number(precoTexto.trim().replace(/\./g, "").replace(",", "."));
    if (!nome.trim() || !Number.isFinite(preco) || preco < 0) {
      setToast({ text: "Nome ou cotação inválidos.", isError: true });
      return;
    }
    try {
      await api.updateAtivo(ativoId, { nome: nome.trim(), setor: setor.trim(), preco_atual: preco });
      await carregarDados();
      setToast({ text: `${ativo.ticker} atualizado com sucesso.` });
    } catch (err) {
      setToast({ text: err instanceof Error ? err.message : "Não foi possível editar o ativo.", isError: true });
    }
  }

  async function handleExcluirAtivo(ativoId: number) {
    const ativo = ativos.find((item) => item.id === ativoId);
    if (!ativo || !window.confirm(`Excluir ${ativo.ticker}? Se houver movimentações ou proventos, o ativo será inativado para preservar o histórico.`)) return;
    try {
      await api.deleteAtivo(ativoId);
      setToast({ text: `${ativo.ticker} excluído definitivamente.` });
    } catch (err) {
      const mensagem = err instanceof Error ? err.message : "Não foi possível excluir o ativo.";
      if (mensagem.toLowerCase().includes("movimentações") || mensagem.toLowerCase().includes("proventos")) {
        try {
          await api.updateAtivo(ativoId, { ativo: false });
          setToast({ text: `${ativo.ticker} possui histórico e foi inativado. Os registros foram preservados.` });
        } catch (inativarErr) {
          setToast({ text: inativarErr instanceof Error ? inativarErr.message : "Falha ao inativar o ativo.", isError: true });
        }
      } else {
        setToast({ text: mensagem, isError: true });
      }
    }
    await carregarDados();
  }

  async function handleReativarAtivo(ativoId: number) {
    const ativo = ativos.find((item) => item.id === ativoId);
    if (!ativo) return;
    try {
      await api.updateAtivo(ativoId, { ativo: true });
      await carregarDados();
      setToast({ text: `${ativo.ticker} reativado.` });
    } catch (err) {
      setToast({ text: err instanceof Error ? err.message : "Não foi possível reativar o ativo.", isError: true });
    }
  }

  async function handleAtualizarCotacoes() {
    setUpdatingQuotes(true);
    setToast(null);
    try {
      const res = await api.atualizarCotacoes();
      await carregarDados();
      const resumo = `${res.atualizados.length} cotação(ões) atualizada(s)` +
        (res.falhas.length > 0 ? ` • ${res.falhas.length} falha(s) (use edição manual)` : ".");
      setToast({ text: resumo, isError: res.atualizados.length === 0 && res.falhas.length > 0 });
    } catch (err) {
      setToast({
        text: err instanceof Error ? err.message : "Erro ao atualizar cotações.",
        isError: true,
      });
    } finally {
      setUpdatingQuotes(false);
    }
  }

  const posicoesFiltradas = useMemo(() => {
    if (!dashboard) return [];
    if (filtro === "TODOS") return dashboard.posicoes;
    return dashboard.posicoes.filter((p) => p.tipo === filtro);
  }, [dashboard, filtro]);

  if (!autenticado) {
    return <LoginView onLogin={handleLogin} />;
  }

  const resumo = dashboard?.resumo;
  const lucroClass = (resumo?.lucro_nao_realizado ?? 0) >= 0 ? "positive" : "negative";

  return (
    <div className="container">
      <header className="header">
        <div className="brand">
          <h1>Dashboard de Investimentos</h1>
          <p>Gestão patrimonial pessoal — Ações e FIIs</p>
        </div>

        <div className="actions-bar">
          <button
            type="button"
            className="btn"
            onClick={() => void handleAtualizarCotacoes()}
            disabled={updatingQuotes || ativos.length === 0}
          >
            <RefreshCw size={15} className={updatingQuotes ? "spin" : ""} />
            {updatingQuotes ? "Atualizando..." : "Atualizar Cotações"}
          </button>
          <button type="button" className="btn btn-primary" onClick={() => setModal({ type: "ativo" })}>
            <Plus size={15} /> Ativo
          </button>
          <button
            type="button"
            className="btn"
            disabled={ativos.length === 0}
            onClick={() => setModal({ type: "movimentacao" })}
          >
            <ArrowLeftRight size={15} /> Movimentação
          </button>
          <button
            type="button"
            className="btn"
            disabled={ativos.length === 0}
            onClick={() => setModal({ type: "provento" })}
          >
            <Coins size={15} /> Provento
          </button>
          <button type="button" className="btn" onClick={() => setShowHistorico(true)}>
            <History size={15} /> Extrato
          </button>
          <button type="button" className="btn" onClick={logout} title="Sair">
            <LogOut size={15} />
          </button>
        </div>
      </header>

      {toast && (
        <div className={`toast ${toast.isError ? "error" : ""}`}>
          <span>{toast.text}</span>
          <button type="button" className="btn btn-danger-ghost" onClick={() => setToast(null)}>
            Fechar
          </button>
        </div>
      )}

      {loading && !dashboard ? (
        <div className="card empty-state">Carregando carteira...</div>
      ) : dashboard && resumo ? (
        <>
          <section className="kpi-grid">
            <div className="card">
              <div className="kpi-label">Patrimônio Atual</div>
              <div className="kpi-value tabular">{formatBRL(resumo.patrimonio_total)}</div>
              <div className="kpi-sub tabular">Investido: {formatBRL(resumo.valor_investido)}</div>
            </div>

            <div className="card">
              <div className="kpi-label">Resultado Não Realizado</div>
              <div className={`kpi-value tabular ${lucroClass}`}>
                {formatBRL(resumo.lucro_nao_realizado)}
              </div>
              <div className={`kpi-sub tabular ${lucroClass}`}>
                {formatPct(resumo.lucro_nao_realizado_pct)} sobre custo
              </div>
            </div>

            <div className="card">
              <div className="kpi-label">Proventos Acumulados</div>
              <div className="kpi-value tabular positive">{formatBRL(resumo.proventos_total)}</div>
              <div className="kpi-sub tabular">
                YoC carteira: {resumo.yield_on_cost_pct.toFixed(2).replace(".", ",")}%
              </div>
            </div>

            <div className="card">
              <div className="kpi-label">Lucro Realizado (Vendas)</div>
              <div className={`kpi-value tabular ${resumo.lucro_realizado_total >= 0 ? "positive" : "negative"}`}>
                {formatBRL(resumo.lucro_realizado_total)}
              </div>
              <div className="kpi-sub">{dashboard.posicoes.length} ativo(s) cadastrado(s)</div>
            </div>
          </section>

          <ChartsRow alocacao={dashboard.alocacao} proventosMensais={dashboard.proventos_mensais} />

          <section className="card">
            <div className="table-toolbar">
              <h2 className="section-title" style={{ margin: 0 }}>Posição Consolidada</h2>
              <div className="pills">
                <button type="button" className={`pill ${filtro === "TODOS" ? "active" : ""}`} onClick={() => setFiltro("TODOS")}>
                  Todos
                </button>
                <button type="button" className={`pill ${filtro === "ACAO" ? "active" : ""}`} onClick={() => setFiltro("ACAO")}>
                  Ações
                </button>
                <button type="button" className={`pill ${filtro === "FII" ? "active" : ""}`} onClick={() => setFiltro("FII")}>
                  FIIs
                </button>
              </div>
            </div>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Ativo</th>
                    <th>Classe</th>
                    <th className="num">Qtd</th>
                    <th className="num">Preço Médio</th>
                    <th className="num">Cotação Atual</th>
                    <th className="num">Saldo Atual</th>
                    <th className="num">Resultado</th>
                    <th className="num">Proventos</th>
                    <th className="num">% Cart.</th>
                    <th>Ações</th>
                  </tr>
                </thead>
                <tbody>
                  {posicoesFiltradas.length === 0 ? (
                    <tr>
                      <td colSpan={10} className="empty-state">
                        Nenhum ativo cadastrado. Clique em "+ Ativo" para começar.
                      </td>
                    </tr>
                  ) : (
                    posicoesFiltradas.map((pos) => {
                      const posClass = pos.lucro_nao_realizado >= 0 ? "positive" : "negative";
                      return (
                        <tr key={pos.ativo_id}>
                          <td>
                            <strong>{pos.ticker}</strong>
                            <div style={{ fontSize: "0.75rem", color: "var(--muted)" }}>{pos.nome}</div>
                          </td>
                          <td>
                            <span className={`badge ${pos.tipo === "ACAO" ? "badge-acao" : "badge-fii"}`}>
                              {pos.tipo === "ACAO" ? "Ação" : "FII"}
                            </span>
                          </td>
                          <td className="num tabular">{formatQty(pos.quantidade)}</td>
                          <td className="num tabular">{formatBRL(pos.preco_medio)}</td>
                          <td className="num tabular">
                            <button
                              type="button"
                              className="price-btn tabular"
                              onClick={() => setModal({ type: "preco", posicao: pos })}
                              title="Editar cotação manualmente"
                            >
                              {formatBRL(pos.preco_atual)}
                            </button>
                          </td>
                          <td className="num tabular"><strong>{formatBRL(pos.saldo_atual)}</strong></td>
                          <td className={`num tabular ${posClass}`}>
                            {formatBRL(pos.lucro_nao_realizado)}
                            <div style={{ fontSize: "0.74rem" }}>{formatPct(pos.lucro_nao_realizado_pct)}</div>
                          </td>
                          <td className="num tabular positive">{formatBRL(pos.proventos_recebidos)}</td>
                          <td className="num tabular">{pos.percentual_carteira.toFixed(1).replace(".", ",")}%</td>
                          <td>
                            <div style={{ display: "flex", gap: 6 }}>
                              <button type="button" className="btn" title="Editar ativo" onClick={() => void handleEditarAtivo(pos.ativo_id)}><Pencil size={14} /></button>
                              <button type="button" className="btn btn-danger-ghost" title="Excluir ou inativar ativo" onClick={() => void handleExcluirAtivo(pos.ativo_id)}><Trash2 size={14} /></button>
                            </div>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </section>
          {ativos.some((ativo) => !ativo.ativo) && (
            <section className="card" style={{ marginTop: 16 }}>
              <h2 className="section-title">Ativos inativados (histórico preservado)</h2>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Ticker</th><th>Nome</th><th>Classe</th><th>Ação</th></tr></thead>
                  <tbody>
                    {ativos.filter((ativo) => !ativo.ativo).map((ativo) => (
                      <tr key={ativo.id}>
                        <td><strong>{ativo.ticker}</strong></td>
                        <td>{ativo.nome}</td>
                        <td>{ativo.tipo === "ACAO" ? "Ação" : "FII"}</td>
                        <td><button type="button" className="btn" onClick={() => void handleReativarAtivo(ativo.id)}><RotateCcw size={14} /> Reativar</button></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}
        </>
      ) : null}

      {modal && (
        <ActionModal
          modal={modal}
          ativos={ativos}
          onClose={() => setModal(null)}
          onSaved={async (message) => {
            await carregarDados();
            setToast({ text: message });
          }}
        />
      )}

      {showHistorico && (
        <HistoricoModal
          onClose={() => setShowHistorico(false)}
          onChanged={async (message) => {
            await carregarDados();
            setToast({ text: message });
          }}
        />
      )}
    </div>
  );
}
export default App;
