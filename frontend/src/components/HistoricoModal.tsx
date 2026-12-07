import { useEffect, useState } from "react";
import { Download, Trash2, X } from "lucide-react";
import { api } from "../api";
import type { Movimentacao, Provento } from "../types";
import { formatBRL, formatDateBR, formatQty } from "../utils/format";

interface HistoricoModalProps {
  onClose: () => void;
  onChanged: (message: string) => Promise<void>;
}

export function HistoricoModal({ onClose, onChanged }: HistoricoModalProps) {
  const [tab, setTab] = useState<"movimentacoes" | "proventos">("movimentacoes");
  const [movs, setMovs] = useState<Movimentacao[]>([]);
  const [provs, setProvs] = useState<Provento[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function carregar() {
    setLoading(true);
    setError(null);
    try {
      const [m, p] = await Promise.all([api.listMovimentacoes(), api.listProventos()]);
      setMovs(m);
      setProvs(p);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao carregar histórico.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void carregar();
  }, []);

  async function handleDeleteMov(id: number) {
    setError(null);
    try {
      await api.deleteMovimentacao(id);
      await carregar();
      await onChanged("Movimentação removida.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Não foi possível excluir.");
    }
  }

  async function handleDeleteProv(id: number) {
    setError(null);
    try {
      await api.deleteProvento(id);
      await carregar();
      await onChanged("Provento removido.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Não foi possível excluir.");
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal modal-wide" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Extrato & Backup</h2>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <button type="button" className="btn" onClick={() => void api.downloadBackup()}>
              <Download size={15} /> Backup JSON
            </button>
            <button type="button" className="btn btn-danger-ghost" onClick={onClose} aria-label="Fechar">
              <X size={18} />
            </button>
          </div>
        </div>

        <div className="pills" style={{ marginBottom: "1rem" }}>
          <button type="button" className={`pill ${tab === "movimentacoes" ? "active" : ""}`} onClick={() => setTab("movimentacoes")}>
            Movimentações ({movs.length})
          </button>
          <button type="button" className={`pill ${tab === "proventos" ? "active" : ""}`} onClick={() => setTab("proventos")}>
            Proventos ({provs.length})
          </button>
        </div>

        {error && <div className="toast error">{error}</div>}

        {loading ? (
          <div className="empty-state">Carregando...</div>
        ) : tab === "movimentacoes" ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Data</th>
                  <th>Ativo</th>
                  <th>Tipo</th>
                  <th className="num">Qtd</th>
                  <th className="num">Preço</th>
                  <th className="num">Total</th>
                  <th className="num">Ação</th>
                </tr>
              </thead>
              <tbody>
                {movs.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="empty-state">Nenhuma movimentação lançada.</td>
                  </tr>
                ) : (
                  movs.map((m) => (
                    <tr key={m.id}>
                      <td className="tabular">{formatDateBR(m.data_operacao)}</td>
                      <td><strong>{m.ticker}</strong></td>
                      <td className={m.tipo === "COMPRA" ? "positive" : "negative"}>{m.tipo}</td>
                      <td className="num tabular">{formatQty(m.quantidade)}</td>
                      <td className="num tabular">{formatBRL(m.preco_unitario)}</td>
                      <td className="num tabular">{formatBRL(m.valor_total)}</td>
                      <td className="num">
                        <button type="button" className="btn btn-danger-ghost" onClick={() => void handleDeleteMov(m.id)} title="Excluir">
                          <Trash2 size={15} />
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Pagamento</th>
                  <th>Ativo</th>
                  <th>Tipo</th>
                  <th className="num">Valor</th>
                  <th className="num">Ação</th>
                </tr>
              </thead>
              <tbody>
                {provs.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="empty-state">Nenhum provento lançado.</td>
                  </tr>
                ) : (
                  provs.map((p) => (
                    <tr key={p.id}>
                      <td className="tabular">{formatDateBR(p.data_pagamento)}</td>
                      <td><strong>{p.ticker}</strong></td>
                      <td>{p.tipo.replace("_", " ")}</td>
                      <td className="num tabular positive">{formatBRL(p.valor_total)}</td>
                      <td className="num">
                        <button type="button" className="btn btn-danger-ghost" onClick={() => void handleDeleteProv(p.id)} title="Excluir">
                          <Trash2 size={15} />
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
