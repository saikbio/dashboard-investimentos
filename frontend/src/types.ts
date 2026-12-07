export type TipoAtivo = "ACAO" | "FII";
export type TipoMovimentacao = "COMPRA" | "VENDA";
export type TipoProvento = "DIVIDENDO" | "JCP" | "RENDIMENTO_FII";

export interface Ativo {
  id: number;
  ticker: string;
  nome: string;
  tipo: TipoAtivo;
  setor: string | null;
  preco_atual: number;
  atualizado_em: string | null;
  ativo: boolean;
}

export interface Posicao {
  ativo_id: number;
  ticker: string;
  nome: string;
  tipo: TipoAtivo;
  setor: string | null;
  quantidade: number;
  preco_medio: number;
  preco_atual: number;
  valor_investido: number;
  saldo_atual: number;
  lucro_nao_realizado: number;
  lucro_nao_realizado_pct: number;
  lucro_realizado: number;
  proventos_recebidos: number;
  yield_on_cost_pct: number;
  percentual_carteira: number;
  atualizado_em: string | null;
}

export interface Alocacao {
  tipo: TipoAtivo;
  valor_total: number;
  percentual: number;
}

export interface ProventoMensal {
  mes: string;
  valor_total: number;
}

export interface ResumoPortfolio {
  patrimonio_total: number;
  valor_investido: number;
  lucro_nao_realizado: number;
  lucro_nao_realizado_pct: number;
  lucro_realizado_total: number;
  proventos_total: number;
  yield_on_cost_pct: number;
}

export interface DashboardData {
  resumo: ResumoPortfolio;
  alocacao: Alocacao[];
  proventos_mensais: ProventoMensal[];
  posicoes: Posicao[];
}

export interface Movimentacao {
  id: number;
  ativo_id: number;
  ticker: string;
  tipo_ativo: TipoAtivo;
  tipo: TipoMovimentacao;
  quantidade: number;
  preco_unitario: number;
  taxas: number;
  valor_total: number;
  data_operacao: string;
  observacao: string | null;
}

export interface Provento {
  id: number;
  ativo_id: number;
  ticker: string;
  tipo_ativo: TipoAtivo;
  tipo: TipoProvento;
  valor_total: number;
  data_pagamento: string;
  observacao: string | null;
}

export interface CotacoesUpdateResult {
  atualizados: { ticker: string; preco_atual: number }[];
  falhas: { ticker: string; motivo: string }[];
}
