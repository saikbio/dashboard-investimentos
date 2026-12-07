import type { Alocacao, ProventoMensal } from "../types";
import { formatBRL, formatMonthBR } from "../utils/format";

interface ChartsRowProps {
  alocacao: Alocacao[];
  proventosMensais: ProventoMensal[];
}

export function ChartsRow({ alocacao, proventosMensais }: ChartsRowProps) {
  const acao = alocacao.find((a) => a.tipo === "ACAO") ?? { tipo: "ACAO", valor_total: 0, percentual: 0 };
  const fii = alocacao.find((a) => a.tipo === "FII") ?? { tipo: "FII", valor_total: 0, percentual: 0 };

  const radius = 50;
  const circumference = 2 * Math.PI * radius;
  const acaoDash = (acao.percentual / 100) * circumference;
  const fiiDash = (fii.percentual / 100) * circumference;
  const maxProvento = Math.max(...proventosMensais.map((p) => p.valor_total), 1);

  return (
    <div className="charts-grid">
      <div className="card">
        <h2 className="section-title">Alocação por Classe</h2>
        <div className="alloc-wrapper">
          <svg width="132" height="132" viewBox="0 0 132 132" aria-label="Gráfico de alocação">
            <circle cx="66" cy="66" r={radius} fill="none" stroke="#1f2937" strokeWidth="18" />
            {acao.percentual > 0 && (
              <circle
                cx="66"
                cy="66"
                r={radius}
                fill="none"
                stroke="#3b82f6"
                strokeWidth="18"
                strokeDasharray={`${acaoDash} ${circumference}`}
                transform="rotate(-90 66 66)"
              />
            )}
            {fii.percentual > 0 && (
              <circle
                cx="66"
                cy="66"
                r={radius}
                fill="none"
                stroke="#8b5cf6"
                strokeWidth="18"
                strokeDasharray={`${fiiDash} ${circumference}`}
                strokeDashoffset={-acaoDash}
                transform="rotate(-90 66 66)"
              />
            )}
          </svg>

          <div className="alloc-legend">
            <div className="alloc-item">
              <span><span className="dot" style={{ background: "#3b82f6" }} />Ações</span>
              <span className="tabular">
                <strong>{acao.percentual.toFixed(1).replace(".", ",")}%</strong>{" "}
                <span style={{ color: "var(--muted)" }}>({formatBRL(acao.valor_total)})</span>
              </span>
            </div>
            <div className="alloc-item">
              <span><span className="dot" style={{ background: "#8b5cf6" }} />FIIs</span>
              <span className="tabular">
                <strong>{fii.percentual.toFixed(1).replace(".", ",")}%</strong>{" "}
                <span style={{ color: "var(--muted)" }}>({formatBRL(fii.valor_total)})</span>
              </span>
            </div>
          </div>
        </div>
      </div>

      <div className="card">
        <h2 className="section-title">Proventos Mensais (Últimos 12 meses)</h2>
        {proventosMensais.length === 0 ? (
          <div className="empty-state">Nenhum provento registrado ainda.</div>
        ) : (
          <div className="bars-chart">
            {proventosMensais.map((item) => {
              const heightPct = Math.max((item.valor_total / maxProvento) * 100, 4);
              return (
                <div className="bar-col" key={item.mes} title={`${formatMonthBR(item.mes)}: ${formatBRL(item.valor_total)}`}>
                  <span className="bar-value tabular">{item.valor_total.toFixed(0)}</span>
                  <div className="bar-fill" style={{ height: `${heightPct}%` }} />
                  <span className="bar-label tabular">{formatMonthBR(item.mes)}</span>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
