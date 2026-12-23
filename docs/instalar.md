# Instalação em detalhe

[← Voltar ao início](../README.md)

O caminho curto está na [página inicial](../README.md#instalar). Aqui ficam os outros jeitos e o que fazer quando algo dá errado.

## O que é preciso

| Onde você usa | O que precisa |
| :- | :- |
| claude.ai | a execução de código ligada, em **Settings > Capabilities** |
| Claude Code | Python 3 com `pillow` e `numpy` (`pip install pillow numpy`) |
| As skills que usam o Gemini | uma conta no [Gemini](https://gemini.google.com) |

Os nomes dos botões do claude.ai estão em inglês nesta página. Se o seu está em português, eles aparecem traduzidos. Em algumas contas a página **Plugins** fica dentro de **Customize**.

## Uma skill de cada vez, no claude.ai

Serve para quem quer só uma ou duas. Cada skill vai num ZIP com a pasta dela dentro.

**Sem terminal:** baixe o repositório em **Code > Download ZIP**, descompacte e, dentro de `skills/`, compacte a pasta que você quer, por exemplo `nb3-particle`. Compacte a pasta, e não os arquivos de dentro dela.

**Com terminal,** na pasta do repositório:

```bash
python scripts/build_zips.py                # as 8, em dist/
python scripts/build_zips.py nb3-particle   # só uma
```

Depois, envie o ZIP ao claude.ai em **Plugins > Add > Upload plugin**. Se o seu menu mostra **Customize > Skills**, use **+ > Create skill > Upload a skill**.

> [!IMPORTANT]
> Use um jeito só. Quem instala o plugin e também envia as skills uma a uma fica com elas em dobro. Ao trocar de jeito, apague as antigas antes.

## Pelo terminal, no Claude Code

O mesmo que os comandos `/plugin`, sem abrir uma sessão:

```bash
claude plugin marketplace add k4lmtl/nb3-pixel
claude plugin install nb3-pixel@nb3-pixel
```

## Conferir se deu certo

No Claude Code, digite `/nb3-pixel` e veja as 8 skills na lista. Em qualquer um dos dois, peça:

```text
Rode o doctor da nb3-particle.
```

O resultado esperado é `DOCTOR OK`. Cada linha `FALTA` diz o que instalar.

## Atualizar

- **claude.ai, pelo marketplace:** as mudanças chegam pelo próprio plugin. Para buscar na hora, use **Check for updates**.
- **claude.ai, por ZIP:** apague a versão antiga e envie um ZIP novo.
- **Claude Code,** no terminal, e depois abra uma sessão nova:

```bash
claude plugin marketplace update nb3-pixel
claude plugin update nb3-pixel@nb3-pixel
```

## Remover

- **claude.ai:** abra o plugin na página **Plugins** e escolha **Remove**.
- **Claude Code:** `claude plugin uninstall nb3-pixel@nb3-pixel`

As pastas de arte do seu jogo não são apagadas.

## Quando algo dá errado

| O que aparece | O que fazer |
| :- | :- |
| O Claude Code não consegue clonar o repositório | O repositório é privado. Rode `gh auth login` e `gh auth setup-git`, com uma conta que tenha acesso a ele, e tente de novo. |
| O claude.ai diz que não acha o repositório | Conecte o GitHub e dê ao app do Claude acesso ao `nb3-pixel`, ou use o **Download ZIP**. |
| O claude.ai recusa o ZIP de uma skill | O ZIP precisa ter a pasta da skill dentro, com o mesmo nome, e não os arquivos soltos. |
| `FALTA pillow` ou `FALTA numpy` | No Claude Code: `pip install pillow numpy`. |
| O Claude não usa a skill | Diga o nome dela no pedido: "use a nb3-humanoid". |
