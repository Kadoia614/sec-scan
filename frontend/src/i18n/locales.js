// Catálogos de tradução, agregados a partir de ./catalogs/*.js.
//
// EN é o padrão e o fallback: toda chave existe em EN (ver i18n/index.js e
// lib/language.js). Cada arquivo em ./catalogs exporta por default um objeto
// { en: { "dominio.chave": "…" }, "pt-br": { … } } com chaves planas.
//
// O require.context descobre os arquivos automaticamente: para adicionar um
// domínio novo basta criar um arquivo em ./catalogs — sem editar este arquivo.
// Isso mantém os domínios isolados (um arquivo por área) e evita conflitos de
// merge quando várias áreas são traduzidas em paralelo.
const context = require.context("./catalogs", false, /\.js$/);

function buildLocales() {
  const out = { en: {}, "pt-br": {} };
  context.keys().forEach((key) => {
    const mod = context(key);
    const part = (mod && mod.default) || mod || {};
    Object.assign(out.en, part.en || {});
    Object.assign(out["pt-br"], part["pt-br"] || {});
  });
  return out;
}

export const LOCALES = buildLocales();
