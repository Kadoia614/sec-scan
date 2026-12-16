/**
 * Formatação de datas conforme o idioma ativo.
 *
 *   EN  -> mm/dd/yyyy      PT -> dd/mm/yyyy     (sempre com zero à esquerda)
 *
 * A ordem dos campos é a única diferença exigida entre os idiomas; a hora,
 * quando exibida, é acrescentada como HH:MM (24h) nos dois idiomas.
 *
 * `lang` é o idioma do i18n ("en" | "pt-br"); qualquer valor diferente de
 * "en" usa a ordem PT. Em componentes React, prefira os atalhos já ligados ao
 * idioma ativo: `const { fmtDate, fmtDateTime } = useI18n()`.
 */

function toDate(value) {
  if (value === null || value === undefined || value === "") return null;
  let v = value;
  // "YYYY-MM-DD" puro é interpretado como UTC pelo JS (pode voltar um dia em
  // fusos negativos). Força meia-noite local, como o código antigo fazia com
  // `+ "T00:00:00"`.
  if (typeof v === "string" && /^\d{4}-\d{2}-\d{2}$/.test(v)) v = v + "T00:00:00";
  const d = v instanceof Date ? v : new Date(v);
  return Number.isNaN(d.getTime()) ? null : d;
}

const pad = (n) => String(n).padStart(2, "0");

/** Data (sem hora): EN mm/dd/yyyy, PT dd/mm/yyyy. "" para valor inválido. */
export function formatDate(value, lang) {
  const d = toDate(value);
  if (!d) return "";
  const dd = pad(d.getDate());
  const mm = pad(d.getMonth() + 1);
  const yyyy = d.getFullYear();
  return lang === "en" ? `${mm}/${dd}/${yyyy}` : `${dd}/${mm}/${yyyy}`;
}

/** Hora HH:MM (24h; com `{ seconds: true }`, HH:MM:SS). Igual nos dois idiomas. */
export function formatTime(value, { seconds = false } = {}) {
  const d = toDate(value);
  if (!d) return "";
  const hhmm = `${pad(d.getHours())}:${pad(d.getMinutes())}`;
  return seconds ? `${hhmm}:${pad(d.getSeconds())}` : hhmm;
}

/** Data + hora: `<data no idioma> HH:MM`. "" para valor inválido. */
export function formatDateTime(value, lang, opts = {}) {
  const d = toDate(value);
  if (!d) return "";
  return `${formatDate(d, lang)} ${formatTime(d, opts)}`;
}
