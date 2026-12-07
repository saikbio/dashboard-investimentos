import { useState, type FormEvent } from "react";
import { X } from "lucide-react";
import { api } from "../api";
import type { Ativo, Posicao, TipoAtivo, TipoMovimentacao, TipoProvento } from "../types";

export type ModalKind =
  | { type: "ativo" }
  | { type: "movimentacao"; ativoId?: number }
  | { type: "provento"; ativoId?: number }
  | { type: "preco"; posicao: Posicao };

interface ActionModalProps {
  modal: ModalKind;
  ativos: Ativo[];
  onClose: () => void;
  onSaved: (message: string) => Promise<void>;
}

export function ActionModal({ modal, ativos, onClose, onSaved }: ActionModalProps) {
  const hoje = new Date().toISOString().slice(0, 10);

  const [ticker, setTicker] = useState("");
  const [nome, setNome] = useState("");
  const [tipoAtivo, setTipoAtivo] = useState<TipoAtivo>("ACAO");
  const [setor, setSetor] = useState("");
  const [precoAtual, setPrecoAtual] = useState(
    modal.type === "preco" ? String(modal.posicao.preco_atual) : "0"
  );

  const defaultAtivoId =
    modal.type === "movimentacao" || modal.type === "provento"
      ? modal.ativoId ?? ativos[0]?.id ?? 0
      : 0;
  const [ativoId, setAtivoId] = useState<number>(defaultAtivoId);
  const [tipoMov, setTipoMov] = useState<TipoMovimentacao>("COMPRA");
  const [quantidade, setQuantidade] = useState("");
  const [precoUnitario, setPrecoUnitario] = useState("");
  const [taxas, setTaxas] = useState("0");
  const [dataOp, setDataOp] = useState(hoje);

  const [tipoProv, setTipoProv] = useState<TipoProvento>("RENDIMENTO_FII");
  const [valorProv, setValorProv] = useState("");
  const [observacao, setObservacao] = useState("");

  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const titles: Record<ModalKind["type"], string> = {
    ativo: "Cadastrar Ativo (Ação / FII)",
    movimentacao: "Lançar Movimentação",
    provento: "Lançar Provento",
    preco: modal.type === "preco" ? `Atualizar Cotação — ${modal.posicao.ticker}` : "",
  };

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      if (modal.type === "ativo") {
        await api.createAtivo({
          ticker,
          nome,
          tipo: tipoAtivo,
          setor: setor || undefined,
          preco_atual: Number(precoAtual) || 0,
        });
        await onSaved(`Ativo ${ticker.toUpperCase()} cadastrado.`);
      } else if (modal.type === "preco") {
        await api.updateAtivo(modal.posicao.ativo_id, {
          preco_atual: Number(precoAtual),
        });
        await onSaved(`Cotação de ${modal.posicao.ticker} atualizada.`);
      } else if (modal.type === "movimentacao") {
        await api.createMovimentacao({
          ativo_id: ativoId,
          tipo: tipoMov,
          quantidade: Number(quantidade),
          preco_unitario: Number(precoUnitario),
          taxas: Number(taxas) || 0,
          data_operacao: dataOp,
          observacao: observacao || undefined,
        });
        await onSaved("Movimentação registrada.");
      } else if (modal.type === "provento") {
        await api.createProvento({
          ativo_id: ativoId,
          tipo: tipoProv,
          valor_total: Number(valorProv),
          data_pagamento: dataOp,
          observacao: observacao || undefined,
        });
        await onSaved("Provento registrado.");
      }
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao salvar.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>{titles[modal.type]}</h2>
          <button type="button" className="btn btn-danger-ghost" onClick={onClose} aria-label="Fechar">
            <X size={18} />
          </button>
        </div>

        <form className="form-grid" onSubmit={handleSubmit}>
          {modal.type === "ativo" && (
            <>
              <div className="form-row-2">
                <div className="field">
                  <label>Ticker</label>
                  <input value={ticker} onChange={(e) => setTicker(e.target.value)} placeholder="PETR4 / MXRF11" required />
                </div>
                <div className="field">
                  <label>Classe</label>
                  <select value={tipoAtivo} onChange={(e) => setTipoAtivo(e.target.value as TipoAtivo)}>
                    <option value="ACAO">Ação</option>
                    <option value="FII">FII</option>
                  </select>
                </div>
              </div>
              <div className="field">
                <label>Nome</label>
                <input value={nome} onChange={(e) => setNome(e.target.value)} placeholder="Petrobras PN" required />
              </div>
              <div className="form-row-2">
                <div className="field">
                  <label>Setor / Segmento</label>
                  <input value={setor} onChange={(e) => setSetor(e.target.value)} placeholder="Opcional" />
                </div>
                <div className="field">
                  <label>Cotação Atual (R$)</label>
                  <input type="number" step="0.0001" min="0" value={precoAtual} onChange={(e) => setPrecoAtual(e.target.value)} />
                </div>
              </div>
            </>
          )}

          {modal.type === "preco" && (
            <div className="field">
              <label>Nova Cotação Manual (R$)</label>
              <input
                type="number"
                step="0.0001"
                min="0"
                value={precoAtual}
                onChange={(e) => setPrecoAtual(e.target.value)}
                required
                autoFocus
              />
            </div>
          )}

          {(modal.type === "movimentacao" || modal.type === "provento") && (
            <div className="field">
              <label>Ativo</label>
              <select value={ativoId} onChange={(e) => setAtivoId(Number(e.target.value))} required>
                {ativos.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.ticker} — {a.nome}
                  </option>
                ))}
              </select>
            </div>
          )}

          {modal.type === "movimentacao" && (
            <>
              <div className="form-row-2">
                <div className="field">
                  <label>Operação</label>
                  <select value={tipoMov} onChange={(e) => setTipoMov(e.target.value as TipoMovimentacao)}>
                    <option value="COMPRA">Compra</option>
                    <option value="VENDA">Venda</option>
                  </select>
                </div>
                <div className="field">
                  <label>Data</label>
                  <input type="date" value={dataOp} onChange={(e) => setDataOp(e.target.value)} required />
                </div>
              </div>
              <div className="form-row-2">
                <div className="field">
                  <label>Quantidade</label>
                  <input type="number" step="0.00000001" min="0.00000001" value={quantidade} onChange={(e) => setQuantidade(e.target.value)} required />
                </div>
                <div className="field">
                  <label>Preço Unitário (R$)</label>
                  <input type="number" step="0.0001" min="0" value={precoUnitario} onChange={(e) => setPrecoUnitario(e.target.value)} required />
                </div>
              </div>
              <div className="form-row-2">
                <div className="field">
                  <label>Taxas / Corretagem (R$)</label>
                  <input type="number" step="0.01" min="0" value={taxas} onChange={(e) => setTaxas(e.target.value)} />
                </div>
                <div className="field">
                  <label>Observação</label>
                  <input value={observacao} onChange={(e) => setObservacao(e.target.value)} placeholder="Opcional" />
                </div>
              </div>
            </>
          )}

          {modal.type === "provento" && (
            <>
              <div className="form-row-2">
                <div className="field">
                  <label>Tipo de Provento</label>
                  <select value={tipoProv} onChange={(e) => setTipoProv(e.target.value as TipoProvento)}>
                    <option value="RENDIMENTO_FII">Rendimento FII</option>
                    <option value="DIVIDENDO">Dividendo</option>
                    <option value="JCP">JCP</option>
                  </select>
                </div>
                <div className="field">
                  <label>Data do Pagamento</label>
                  <input type="date" value={dataOp} onChange={(e) => setDataOp(e.target.value)} required />
                </div>
              </div>
              <div className="form-row-2">
                <div className="field">
                  <label>Valor Líquido (R$)</label>
                  <input type="number" step="0.01" min="0.01" value={valorProv} onChange={(e) => setValorProv(e.target.value)} required />
                </div>
                <div className="field">
                  <label>Observação</label>
                  <input value={observacao} onChange={(e) => setObservacao(e.target.value)} placeholder="Opcional" />
                </div>
              </div>
            </>
          )}

          {error && <div className="toast error" style={{ marginBottom: 0 }}>{error}</div>}

          <div className="modal-actions">
            <button type="button" className="btn" onClick={onClose}>Cancelar</button>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? "Salvando..." : "Salvar"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
