const brlFormatter = new Intl.NumberFormat("pt-BR", {
  style: "currency",
  currency: "BRL",
});

const qtyFormatter = new Intl.NumberFormat("pt-BR", {
  minimumFractionDigits: 0,
  maximumFractionDigits: 4,
});

export function formatBRL(value: number): string {
  return brlFormatter.format(value);
}

export function formatPct(value: number): string {
  const sign = value > 0 ? "+" : "";
  return `${sign}${value.toFixed(2).replace(".", ",")}%`;
}

export function formatQty(value: number): string {
  return qtyFormatter.format(value);
}

export function formatDateBR(isoDate: string): string {
  const [year, month, day] = isoDate.split("-");
  if (!year || !month || !day) return isoDate;
  return `${day}/${month}/${year}`;
}

export function formatMonthBR(yyyyMm: string): string {
  const [year, month] = yyyyMm.split("-");
  if (!year || !month) return yyyyMm;
  return `${month}/${year.slice(2)}`;
}
