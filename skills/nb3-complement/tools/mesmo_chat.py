"""O pedido de correção para a MESMA conversa que fez a imagem: diz só o que está errado, o que fazer e o que não muda.

O usuário copia este texto na conversa em que a imagem saiu, sem anexar nada de novo. Uma conversa nova só entra quando o Gemini devolve a
mesma imagem. O modelo são os pedidos que funcionaram no site em 23, 24 e 25/12/2026.

O mesmo arquivo em todas as skills nb3 que geram no Gemini. Cada ferramenta diz aqui de que imagem fala (Folha) e, em REFAZ, o que cada erro
do check dela quer dizer.
"""

ORDINAL = ("FIRST", "SECOND", "THIRD", "FOURTH", "FIFTH", "SIXTH", "SEVENTH", "EIGHTH", "NINTH", "TENTH", "ELEVENTH", "TWELFTH")
FUNDO = "Background stays 100% flat pure magenta (#FF00FF)."
SITE = {"4:3": 1152, "16:9": 1344, "1:1": 1024, "3:4": 864, "9:16": 756, "3:2": 1248, "2:3": 832, "4:5": 896, "5:4": 1152, "21:9": 1536}


def junta(words):
    words = list(words)
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def alta(s):
    return s[0].upper() + s[1:]


class Folha:
    """Uma imagem do site: a grade dela, o formato e o nome de cada figura. fileiras: quantas figuras em cada fileira, de cima para baixo. igual: onde está o
    desenho certo, para o pedido sem modelo (numa folha nova a Imagem 1 é só o acabamento)."""

    def __init__(self, grid, aspect, fileiras, coisa="figure", o_que="image", largura=None, fundo=FUNDO, igual="exactly as in Image 1"):
        self.grid, self.aspect, self.fileiras = tuple(grid) if grid else None, aspect, list(fileiras)
        self.coisa, self.o_que, self.fundo, self.igual = coisa, o_que, fundo, igual
        self.largura = largura or SITE.get(aspect)

    @property
    def n(self):
        return sum(self.fileiras)

    def nome(self, i):
        """A figura i (de 0), pelo lugar dela na imagem."""
        for r, per in enumerate(self.fileiras):
            if i < per:
                if len(self.fileiras) == 1:
                    return f"the {ORDINAL[i]} {self.coisa} from the left"
                row = {0: "TOP", len(self.fileiras) - 1: "BOTTOM"}.get(r, "MIDDLE" if len(self.fileiras) == 3 else ORDINAL[r])
                return f"the {ORDINAL[i]} {self.coisa} of the {row} row"
            i -= per
        raise SystemExit("não há essa figura na imagem")

    def nomes(self, ks):
        ks = sorted(set(ks))
        return (f"every {self.coisa}" if self.n > 1 else f"the {self.coisa}") if len(ks) == self.n else junta(self.nome(k) for k in ks)

    def bloco(self):
        """A linha da grade, ou vazio quando a imagem não tem uma."""
        if not self.grid:
            return ""
        gw, gh = self.grid
        size = f"{self.largura / gw:.2f}".rstrip("0").rstrip(".")
        return f"Same grid of {gw}x{gh} square blocks, each block {size} x {size} image pixels.\nZERO smaller pixels."


def edita(folha, only, wrong, do, resto=True, anexo=""):
    """Muda só um pedaço. only: o que muda, numa frase; wrong e do: as linhas do que está errado e do que fazer; resto: há figuras que não
    mudam; anexo: uma linha sobre a imagem que vai junto."""
    text = f"(Same conversation where you generated this image.)\n\nEdit your last image. Change ONLY {only}.\nEverything else stays identical, block by block."
    if folha.bloco():
        text += " " + folha.bloco()
    text += (f"\n{anexo}" if anexo else "") + "\n\nWhat is wrong now:\n" + "\n".join("- " + alta(x) for x in wrong) + "\n\nWhat to do:\n" + "\n".join("- " + alta(x) for x in do)
    if resto and folha.n > 1:
        text += f"\n- The other {folha.coisa}s do not change at all."
    return text + "\n- " + folha.fundo


def detalhes(folha, erros, fixo="Head, face, body, arms, hands, legs, feet and poses do not change."):
    """Um pedido só para todos os pedaços errados da imagem. erros: [(quadros de 0, oque em inglês, a figura em que ele está certo ou None, fazer, errado)];
    fazer e errado: o texto do usuário."""
    wrong, do = [], []
    for quadros, oque, modelo, fazer, errado in erros:
        ks, um = sorted(set(quadros)), alta(oque) + ": " if len(erros) > 1 else ""
        if len(ks) == folha.n or len(erros) > 1:
            wrong.append(f"{um}{folha.nomes(ks)}: {errado or f'{oque} is drawn wrong'}.")
        else:
            wrong += [f"{folha.nomes([k])}: {errado or f'{oque} is missing or drawn differently'}." for k in ks]
        if fazer:
            do.append(um + fazer.rstrip(".") + ".")
        if modelo is not None:
            do.append(f"draw {oque} exactly as on {folha.nome(modelo)}: same shape, same size, same colors, same outline.")
        elif not fazer:
            do.append(f"draw {oque} {folha.igual}: same shape, same size, same colors, same outline." if "Image" in folha.igual else f"draw {oque} {folha.igual}, in the same place.")
    do.append("what passes in front of " + ("them" if len(erros) > 1 else "it") + " stays in front.")
    if fixo:
        do.append(fixo)
    todos = {k for e in erros for k in e[0]}
    if len(erros) > 1:
        only = f"these {len(erros)} details on {folha.nomes(todos)}: " + junta(e[1] for e in erros)
    else:
        only = f"{erros[0][1]} on {folha.nomes(todos)}"
    return edita(folha, only, wrong, do, len(todos) < folha.n)


def refaz(folha, erros, diz, iguais=""):
    """A imagem inteira de novo, na mesma conversa, quando o defeito não é de um pedaço só. erros: os nomes do check; diz: {erro: (o que está
    errado, o que fazer)}; iguais: a linha do que não muda."""
    pares = [diz[e] for e in dict.fromkeys(erros) if e in diz]
    if not pares:
        return None
    bad, do = zip(*pares)
    do = list(do)
    if folha.bloco():
        do.append("Keep the pixel size of the first request: " + folha.bloco().replace("\n", " ").replace("Same grid", "ONE grid"))
    if iguais:
        do.append(iguais)
    return (f"(Same conversation where you generated this image.)\n\nYour last image did not follow the request. Make the {folha.o_que} AGAIN as ONE new "
            f"{folha.aspect} image, with the same images attached\nabove in this conversation and with everything else from the first request.\n\nWhat was wrong:\n"
            + "\n".join("- " + alta(x) for x in dict.fromkeys(bad)) + "\n\nWhat to do:\n" + "\n".join("- " + alta(x) for x in dict.fromkeys(do)) + "\n- " + folha.fundo)


def mostra(texto, salvar, guarda, depois, anexos=()):
    """Imprime o pedido para o usuário. guarda: o que foi feito com a imagem de agora; depois: o comando que confere a nova."""
    print("CONVERSA: a MESMA em que esta imagem saiu" + ("; não anexe nada" if not anexos else ""))
    for a in anexos:
        print(f"ANEXE NA CONVERSA: {a}")
    if guarda:
        print(guarda)
    print(f"SALVAR COMO: {salvar}")
    print(f"DEPOIS: {depois}")
    print("SE O GEMINI DEVOLVER A MESMA IMAGEM: só aí uma conversa nova, com o pedido inteiro da geração e as imagens dele")
    print("PROMPT:")
    print(texto)


# ---------------------------------------------------------------- a opção --corrigir do check
MESMA = ("cópia", "cópia da folha")


def opcoes(p):
    """As opções do check para o pedido de correção, depois do sim do usuário."""
    p.add_argument("--corrigir", action="store_true", help="o usuário viu o erro e disse sim: dá o pedido de correção para a mesma conversa e guarda a imagem de agora")
    p.add_argument("--oque", action="append", help="com --corrigir: o pedaço errado, em inglês (ex.: 'the red collar'); repita para cada erro que o usuário quer corrigir")
    p.add_argument("--figuras", action="append", help="com --corrigir: as figuras erradas daquele pedaço, de 1 em diante, da esquerda para a direita (ex.: 2,3), ou todas;"
                   " uma vez para cada --oque, na mesma ordem")
    p.add_argument("--errado", action="append", help="com --corrigir: o que está errado nele, em inglês")
    p.add_argument("--fazer", action="append", help="com --corrigir: o que fazer, em inglês")
    p.add_argument("--modelo", action="append", help="com --corrigir: a figura em que ele está certo, ou nenhum")
    # com mais de um --oque, figuras, errado, fazer e modelo vão na mesma ordem; '-' pula um


def corrige(a, folha, erros, diz, iguais, guarda, salvar, depois, de_novo, fixo=""):
    """O fim do check com --corrigir: imprime o pedido para a mesma conversa. erros: o que o check achou e o usuário não aceitou; diz: {erro: (o que está
    errado, o que fazer)}; guarda: função que tira a imagem de agora do lugar e devolve a linha que conta isso; de_novo: o comando do pedido inteiro
    numa conversa nova, só para quando o Gemini devolve a mesma imagem. Devolve False: a imagem de agora não segue."""
    if any(e in MESMA for e in erros):
        print("O Gemini devolveu a mesma imagem de antes: só neste caso a correção sai numa conversa nova.")
        print(f"  {de_novo}")
        return False
    if a.oque:
        def valor(lista, i):
            v = (lista or [])[i] if i < len(lista or []) else None
            return None if v in (None, "", "-", "nenhum") else v
        for nome, lista in (("figuras", a.figuras), ("errado", a.errado), ("fazer", a.fazer), ("modelo", a.modelo)):
            if lista and len(lista) != len(a.oque):
                raise SystemExit(f"--{nome} vai uma vez para cada --oque, na mesma ordem ('-' pula um)")
        pedacos = []
        for i, oque in enumerate(a.oque):
            figs, modelo = valor(a.figuras, i), valor(a.modelo, i)
            ks = [int(x) - 1 for x in figs.split(",")] if figs and figs != "todas" else list(range(folha.n))
            if any(not 0 <= k < folha.n for k in ks) or (modelo and not 1 <= int(modelo) <= folha.n):
                raise SystemExit(f"--figuras e --modelo vão de 1 a {folha.n}")
            pedacos.append((ks, oque, int(modelo) - 1 if modelo else None, valor(a.fazer, i) or "", valor(a.errado, i) or ""))
        text = detalhes(folha, pedacos, fixo)
    else:
        text = refaz(folha, erros, diz, iguais)
        if not text:
            print("Diga o que corrigir, em inglês, pelo que você viu na imagem: --oque 'the red collar' [--figuras 2,3] [--errado '...'] [--fazer '...'] [--modelo 1]")
            return False
    mostra(text, salvar, guarda(), depois)
    return False
