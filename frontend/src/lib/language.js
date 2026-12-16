/**
 * Resolução do idioma antes de haver conta — a ordem da tela de login.
 * Portado da estrutura de idioma do base-project.
 *
 *     cookie  ->  país de origem (Cloudflare)  ->  navegador  ->  padrão do sistema
 *
 * O país vem do header `Cf-Ipcountry` que o nginx injeta no `<html>`
 * (`data-cf-country`) — só dá para saber no servidor/borda, então chega já no
 * 1º render (sem flash). Só entra quando NÃO há cookie, e hoje só BR → pt-br.
 *
 * Depois de resolvido uma vez (por qualquer degrau), o idioma é gravado no
 * cookie (`writeLanguageCookie`, chamado pelo `I18nProvider`): a partir daí o
 * cookie é o 1º degrau e a resolução não precisa recomeçar.
 *
 * Fica FORA do `i18n/index.js` de propósito: aquele arquivo tem JSX (o
 * Provider) e não pode ser carregado por um teste em node. Isto aqui é decisão
 * pura, com os ramos que importam, e decisão pura merece ser testável sem
 * montar React em volta.
 */
export const SUPPORTED = ["en", "pt-br"];

/** Último recurso do CATÁLOGO: chave sem tradução cai para EN.
 *  Não confundir com o padrão do sistema, que é configurável por deploy e
 *  chega pelo /api/auth/config/. */
export const FALLBACK = "en";

/**
 * Cookie de longa duração com o último idioma usado.
 *
 * Quem ESCREVE também é o servidor (`backend/secmatrix/i18n.py`); aqui também
 * se escreve e se lê — o frontend precisa do nome antes de qualquer chamada à
 * API, para escolher o idioma da tela de login sem esperar a rede.
 *
 * **Ao forkar:** renomeie nos DOIS lugares (aqui e no backend). O nome está
 * repetido de propósito (não dá para buscá-lo na API, que ainda não respondeu
 * quando ele é lido), e divergir faz o cookie ser escrito com um nome e
 * procurado com outro — o sintoma é o idioma simplesmente não persistir.
 */
export const LANGUAGE_COOKIE = "secmatrix_ln";

/**
 * Grava a escolha por 1 ano, válida no site inteiro.
 *
 * O backend também escreve o MESMO cookie (`i18n.set_language_cookie`) no login
 * e no PATCH de preferência; aqui o frontend o grava assim que o idioma é
 * resolvido pré-login, para a escolha sobreviver sem depender de uma chamada à
 * API. `samesite=lax`, sem `httponly` (o próprio frontend precisa lê-lo antes
 * de falar com a API) — o valor não é segredo, é o nome de um idioma.
 */
export function writeLanguageCookie(lang) {
  if (typeof document === "undefined") return;
  const value = normalize(lang) || FALLBACK;
  document.cookie = `${LANGUAGE_COOKIE}=${encodeURIComponent(value)}; path=/; max-age=31536000; samesite=lax`;
}

/** Normaliza para um idioma suportado, ou null. */
export function normalize(lang) {
  const value = (lang || "").trim().toLowerCase().replace("_", "-");
  if (SUPPORTED.includes(value)) return value;
  const base = value.split("-")[0];
  if (base === "pt") return "pt-br";
  if (base === "en") return "en";
  return null;
}

export function readLanguageCookie(cookieString) {
  const raw = cookieString !== undefined
    ? cookieString
    : (typeof document === "undefined" ? "" : document.cookie);
  const match = (raw || "").match(new RegExp(`(?:^|; )${LANGUAGE_COOKIE}=([^;]*)`));
  return match ? normalize(decodeURIComponent(match[1])) : null;
}

/**
 * O primeiro idioma do navegador que o sistema fala, ou null.
 *
 * Devolve null — e não o fallback — porque quem chama precisa distinguir "o
 * navegador pediu inglês" de "o navegador não pediu nada que eu fale". Nos
 * dois casos a tela sairia em inglês, mas só no segundo o padrão do sistema
 * ainda tem direito de opinar.
 */
export function browserLanguage(languages) {
  const candidates = languages !== undefined
    ? languages
    : (typeof navigator === "undefined"
      ? []
      : (navigator.languages && navigator.languages.length
        ? navigator.languages
        : [navigator.language]));
  for (const c of candidates || []) {
    const n = normalize(c);
    if (n) return n;
  }
  return null;
}

export function detectBrowserLanguage(languages) {
  return browserLanguage(languages) || FALLBACK;
}

/** Idioma sugerido pelo país de origem (Cloudflare `Cf-Ipcountry`), ou null.
 *  Só BR → pt-br hoje; os demais países não forçam idioma (caem no navegador).
 *  Espelha `i18n._country_language` no backend. */
export const COUNTRY_LANGUAGE = { br: "pt-br" };

export function countryLanguage(country) {
  return COUNTRY_LANGUAGE[(country || "").trim().toLowerCase()] || null;
}

/** País de origem que o nginx injeta no `<html data-cf-country="BR">` (do
 *  header `Cf-Ipcountry`). "" quando não veio ou fora do browser. */
function domCountry() {
  if (typeof document === "undefined") return "";
  return document.documentElement.getAttribute("data-cf-country") || "";
}

/**
 * Idioma de quem ainda não autenticou, e DE ONDE ele veio.
 *
 * O cookie vem primeiro porque é uma escolha explícita de quem usa o sistema.
 * Sem cookie, o país de origem (Cloudflare) decide — quem acessa do Brasil lê
 * em português por padrão, mesmo com o aparelho em inglês. Só então vale o
 * navegador (configuração do aparelho) e, por fim, o padrão do sistema.
 *
 * A origem importa porque o último degrau chega TARDE: o padrão do sistema é
 * configurável por deploy e vem no /api/auth/config/, depois de a tela já ter
 * sido desenhada. Sem saber que a escolha atual foi só o fallback, adotá-lo
 * atropelaria uma preferência real (cookie, país ou navegador).
 */
export function initialLanguage(opts = {}) {
  const fromCookie = readLanguageCookie(opts.cookie);
  if (fromCookie) return { lang: fromCookie, source: "cookie" };
  const fromCountry = countryLanguage(opts.country !== undefined ? opts.country : domCountry());
  if (fromCountry) return { lang: fromCountry, source: "country" };
  const fromBrowser = browserLanguage(opts.languages);
  if (fromBrowser) return { lang: fromBrowser, source: "browser" };
  return { lang: FALLBACK, source: "fallback" };
}

/**
 * Aplica o padrão do sistema sobre um estado já resolvido.
 *
 * Só quando nem o cookie nem o navegador responderam — é o TERCEIRO degrau da
 * ordem, não o primeiro. Aplicá-lo sempre desfaria a escolha de quem trocou o
 * idioma e a de quem tem o navegador configurado.
 */
export function withSystemDefault(state, value) {
  const normalized = normalize(value);
  if (!normalized || state.source !== "fallback") return state;
  return { lang: normalized, source: "system" };
}
