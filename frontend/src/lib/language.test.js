/**
 * A ordem de idioma da tela de login:
 *
 *     cookie -> país de origem (Cloudflare) -> navegador -> padrão do sistema
 *
 * São quatro degraus, e cada um só existe porque o anterior pode não responder
 * — o tipo de regra que passa a impressão de funcionar enquanto o primeiro
 * degrau estiver preenchido. Os casos abaixo cobrem cada degrau ganhando e
 * cada um sendo pulado.
 */
import { initialLanguage, withSystemDefault, countryLanguage } from "./language";

/** A tela inteira: o estado inicial mais o padrão do sistema, que só chega
 *  depois, na resposta do /api/auth/config/. O país vem do `data-cf-country`
 *  que o nginx injeta no <html>; nos testes passamos direto por `country`. */
const resolve = (cookie, languages, systemDefault, country = "") =>
  withSystemDefault(
    initialLanguage({ cookie, languages, country }), systemDefault,
  ).lang;

const withCookie = (value) => `foo=1; secmatrix_ln=${value}; bar=2`;

describe("ordem de prioridade do idioma", () => {
  test("o cookie ganha do navegador e do padrão do sistema", () => {
    expect(resolve(withCookie("pt-br"), ["en-US"], "en")).toBe("pt-br");
    expect(resolve(withCookie("en"), ["pt-BR"], "pt-br")).toBe("en");
  });

  test("sem cookie, o país de origem (Cloudflare) ganha do navegador", () => {
    // Aparelho em inglês, acesso do Brasil: lê em português.
    expect(resolve("", ["en-US"], "en", "BR")).toBe("pt-br");
    // Mas o cookie ainda ganha do país.
    expect(resolve(withCookie("en"), ["en-US"], "pt-br", "BR")).toBe("en");
  });

  test("sem cookie, o navegador ganha do padrão do sistema", () => {
    expect(resolve("", ["pt-BR", "en"], "en")).toBe("pt-br");
    expect(resolve("", ["en-GB"], "pt-br")).toBe("en");
    // País sem mapeamento (hoje só BR) não força idioma: cai no navegador.
    expect(resolve("", ["en-GB"], "pt-br", "US")).toBe("en");
  });

  test("sem cookie e sem idioma suportado no navegador, vale o sistema", () => {
    expect(resolve("", ["fr-FR", "de"], "pt-br")).toBe("pt-br");
    expect(resolve("", [], "pt-br")).toBe("pt-br");
  });

  test("ninguém responde: EN, o fallback do catálogo", () => {
    expect(resolve("", ["fr"], "")).toBe("en");
    expect(resolve("", [], "klingon")).toBe("en");
  });
});

describe("degraus que não respondem", () => {
  // Um cookie com lixo não pode travar a resolução no primeiro degrau: quem
  // edita o cookie à mão veria a tela em inglês para sempre.
  test("cookie inválido cai para o degrau seguinte", () => {
    expect(resolve(withCookie("klingon"), ["pt-BR"], "en")).toBe("pt-br");
    expect(resolve("secmatrix_ln=; x=1", ["pt-BR"], "en")).toBe("pt-br");
  });

  test("variantes e separador são normalizados", () => {
    expect(resolve(withCookie("pt_BR"), [], "en")).toBe("pt-br");
    expect(resolve("", ["pt-PT"], "en")).toBe("pt-br");
  });
});

describe("origem do idioma", () => {
  // A origem não é enfeite: é ela que autoriza (ou barra) o terceiro degrau,
  // que chega tarde, depois da tela já desenhada.
  test("é registrada em cada degrau", () => {
    expect(initialLanguage({ cookie: withCookie("en"), languages: ["pt-BR"] }).source)
      .toBe("cookie");
    expect(initialLanguage({ cookie: "", languages: ["en-US"], country: "BR" }).source)
      .toBe("country");
    expect(initialLanguage({ cookie: "", languages: ["pt-BR"] }).source).toBe("browser");
    expect(initialLanguage({ cookie: "", languages: ["fr"] }).source).toBe("fallback");
  });

  test("o padrão do sistema não desfaz uma escolha explícita", () => {
    expect(withSystemDefault({ lang: "en", source: "explicit" }, "pt-br").lang).toBe("en");
    expect(withSystemDefault({ lang: "en", source: "cookie" }, "pt-br").lang).toBe("en");
    expect(withSystemDefault({ lang: "pt-br", source: "country" }, "en").lang).toBe("pt-br");
    expect(withSystemDefault({ lang: "en", source: "browser" }, "pt-br").lang).toBe("en");
    expect(withSystemDefault({ lang: "en", source: "fallback" }, "pt-br").lang).toBe("pt-br");
  });
});

describe("país de origem (Cloudflare)", () => {
  test("só BR mapeia para pt-br hoje; os demais não forçam idioma", () => {
    expect(countryLanguage("BR")).toBe("pt-br");
    expect(countryLanguage("br")).toBe("pt-br");
    expect(countryLanguage("US")).toBeNull();
    expect(countryLanguage("")).toBeNull();
    expect(countryLanguage(undefined)).toBeNull();
    // "XX"/"T1" (desconhecido/Tor) e qualquer ISO não mapeado: sem idioma.
    expect(countryLanguage("XX")).toBeNull();
  });
});
