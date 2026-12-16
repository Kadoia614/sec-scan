# Administração

[🏠 Início](Home) · [🇺🇸 English](Administration-EN)

Área de administração (super-admin): o catálogo que alimenta os testes
(empresas e tipos de teste), os temas de relatório e as configurações globais.

## Empresas

![Empresas](images/11-companies.png)

Cadastro das **empresas clientes**: nome, CNPJ, idioma do relatório, opção de
**white-label** (logo e nome próprios no PDF) e o **tema** de relatório.

## Tipos de teste

![Tipos de teste](images/12-pentest-types.png)

Cada **tipo de teste** define a cor do selo, se habilita **Blue Team** e quais
**frameworks** de referência ele usa (OWASP Top 10 / API / Mobile, MITRE ATT&CK /
ICS). É o tipo que determina como os apontamentos são organizados no teste.

## Configurações

![Configurações](images/14-settings.png)

Configurações globais: aparência/branding (logo e favicon), listas auxiliares
(ferramentas de detecção), além de temas de relatório e integrações.

> O **Backup/Restore** (exportar/importar toda a base) também fica na área Admin
> e é restrito a super-admins em sessão interativa.

## Como usar

1. Em **Admin → Empresas**, cadastre as empresas clientes.
2. Em **Admin → Tipos de teste**, crie os tipos e associe os frameworks.
3. Ajuste branding e listas em **Admin → Configurações**; defina o tema padrão em
   **Temas de relatório**.
