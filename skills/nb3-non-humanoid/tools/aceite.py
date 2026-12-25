"""O erro achado numa imagem do usuário: a ferramenta avisa e para; quem decide corrigir ou aceitar é ele.

- fecha(): a última linha de um check. Sem erro novo, deixa seguir; com erro, diz o que perguntar e os dois caminhos.
- registra() e aceito(): o que ele aceitou fica em "aceitos" na ficha.json, preso à imagem, para não perguntar de novo.
- troca(): volta a uma imagem de antes, guardada em raw/ como <geração>_tentativa<N>.png. A de agora também fica guardada.

O mesmo arquivo em todas as skills nb3 que conferem imagens do Gemini.
"""

import hashlib
import json
import os
import re

from PIL import Image

FINO = "pixel fino"
TUDO = "tudo"


def chave(*imagens):
    """A impressão digital do que está desenhado: a mesma imagem salva com outro nome continua aceita."""
    h = hashlib.sha1()
    for p in imagens:
        with Image.open(p) as im:
            h.update(im.convert("RGBA").tobytes())
    return h.hexdigest()[:16]


def lista(fp, gid=None):
    """Tudo o que foi aceito na ficha, ou só o de uma geração: [{"geracao", "imagem", "erro", ...}]."""
    if not os.path.exists(fp):
        return []
    todos = json.load(open(fp, encoding="utf-8")).get("aceitos") or []
    return [x for x in todos if gid is None or x["geracao"] == gid]


def aceito(fp, gid, imagem, erro):
    """O registro deste erro nesta imagem, ou None."""
    k = imagem if isinstance(imagem, str) and re.fullmatch(r"[0-9a-f]{16}", imagem) else chave(imagem)
    return next((x for x in lista(fp, gid) if x["imagem"] == k and x["erro"] == erro), None)


def registra(fp, gid, imagem, erros, ficha=None, **mais):
    """Escreve o aceite na ficha.json. ficha: o dicionário já lido pela ferramenta, para ela não gravar por cima depois."""
    k = imagem if isinstance(imagem, str) and re.fullmatch(r"[0-9a-f]{16}", imagem) else chave(imagem)
    d = json.load(open(fp, encoding="utf-8"))
    todos = d.setdefault("aceitos", [])
    for e in erros:
        velho = next((x for x in todos if (x["geracao"], x["imagem"], x["erro"]) == (gid, k, e)), None)
        if velho:
            velho.update(mais)
        else:
            todos.append({"geracao": gid, "imagem": k, "erro": e, **mais})
    json.dump(d, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    if ficha is not None:
        ficha["aceitos"] = todos


def decidido(fp, gid, imagem, erro, a):
    """O usuário já aceitou este erro, antes ou neste mesmo comando? Então não se listam de novo os jeitos de seguir."""
    return bool({erro, TUDO} & set(getattr(a, "aceitar", None) or [])) and getattr(a, "escala", None) != "auto" or bool(aceito(fp, gid, imagem, erro))


def opcao(p):
    p.add_argument("--aceitar", action="append", metavar="ERRO",
                   help="o usuário aceitou este erro como está (o nome que o check deu, ou o que você viu, em poucas palavras); "
                        "repete para mais de um; 'tudo' aceita todos os que o check apontou")


def fecha(fp, gid, imagem, erros, notas, a, refazer, seguir, ficha=None, impede=(), custo="1 geração", rotulo="CHECK", explica=None):
    """O fim de um check. erros param; notas só pedem o olho. refazer: como corrigir, depois do sim; seguir: o comando que segue
    com a imagem aceita, sem --aceitar. impede: os erros que não dá para aceitar. explica: {erro: o que acontece se aceitar}.
    Devolve True se a imagem pode seguir."""
    erros, notas = list(dict.fromkeys(erros)), list(dict.fromkeys(notas))
    pedidos = list(dict.fromkeys(getattr(a, "aceitar", None) or []))
    trava = [e for e in erros if e in impede]
    if pedidos:
        quer = [e for e in pedidos if e != TUDO] + ([e for e in erros + notas if e not in trava] if TUDO in pedidos else [])
        nao = [e for e in quer if e in trava]
        if nao:
            print(f"não dá para aceitar: {', '.join(nao)}. Sem corrigir, esta imagem não monta; diga isso ao usuário")
        quer = [e for e in dict.fromkeys(quer) if e not in trava]
        if FINO in quer and FINO in erros and getattr(a, "escala", None) == "auto":
            if trava:
                raise SystemExit(f"nada foi registrado: {', '.join(trava)} impede de montar esta imagem, então aceitar o resto não adianta. Diga isso ao usuário e"
                                 " pergunte se ele quer corrigir ou deixar esta parte de fora")
            raise SystemExit(f"o usuário aceitou o '{FINO}'? Há mais de um jeito de seguir com ele: diga também a escala que ele escolheu (veja as linhas acima)")
        if quer:
            registra(fp, gid, imagem, quer, ficha)
            if FINO in quer and getattr(a, "escala", None) not in (None, "auto"):
                registra(fp, gid, imagem, [FINO], ficha, escala=a.escala)
            print("aceito pelo usuário, registrado na ficha: " + ", ".join(quer))
    ja = [e for e in erros + notas if aceito(fp, gid, imagem, e)]
    novos, olhar = [e for e in erros if e not in ja], [e for e in notas if e not in ja]
    if ja:
        print("já aceito nesta imagem, não pergunte de novo: " + ", ".join(ja))
    antes = [e for e in novos + olhar if any(x["erro"] == e for x in lista(fp, gid))]
    if antes:
        print("aceito numa imagem anterior desta geração: " + ", ".join(antes) + ". Se é o mesmo erro no mesmo lugar, não pergunte de novo: --aceitar")
    if novos:
        print(f"{rotulo}: ERRO ACHADO ({', '.join(novos)})")
        print("PARE: nada foi corrigido nem montado. Olhe a imagem ampliada, junte os outros erros que vir e pergunte ao usuário, numa mensagem só,"
              " se ele quer corrigir ou aceitar como está. Antes do sim dele, não entregue prompt nem peça outra geração.")
        print(f"  se ele quiser corrigir ({custo}): {refazer}")
        livres = [e for e in novos if e not in impede]
        if livres:
            print(f"  se ele aceitar como está: {seguir}" + "".join(f' --aceitar "{e}"' for e in livres)
                  + ("  com a escala que ele escolher, das linhas acima" if FINO in livres else ""))
        for e in novos:
            if e in impede:
                print(f"  {e}: impede de continuar. Pergunte do mesmo jeito, dizendo que sem corrigir não dá para montar esta parte")
            elif (explica or {}).get(e):
                print(f"  {e}: se ele aceitar, {explica[e]}")
        return False
    print(f"{rotulo} OK" + (f", mas olhe a imagem ({', '.join(olhar)}). Uma diferença que faz parte do movimento não é erro: não aponte. Se for erro de verdade, avise e pergunte ao usuário antes de corrigir;"
                            " se ele aceitar, --aceitar com o que está entre parênteses" if olhar else ""))
    return True


NAO_MONTOU = "EXTRACT: não rodou, porque falta o usuário dizer se quer corrigir ou aceitar"


# ---------------------------------------------------------------- as imagens de antes
def tentativas(raw, gid):
    """Os números das imagens guardadas desta geração."""
    if not os.path.isdir(raw):
        return []
    return sorted(int(m.group(1)) for f in os.listdir(raw) if (m := re.fullmatch(rf"{re.escape(gid)}_tentativa(\d+)\.png", f)))


def _nota(raw, gid, n):
    return os.path.join(raw, f"{gid}_tentativa{n}.json")


def guarda(raw, gid, gen=None):
    """Tira a imagem atual do lugar e a guarda como a próxima tentativa. Devolve o número, ou None se não havia imagem.
    gen: as caixas com que ela foi pedida, para voltarem junto com ela."""
    p = os.path.join(raw, f"{gid}.png")
    if not os.path.exists(p):
        return None
    n = max(tentativas(raw, gid), default=0) + 1
    os.replace(p, os.path.join(raw, f"{gid}_tentativa{n}.png"))
    if gen:
        json.dump(gen, open(_nota(raw, gid, n), "w", encoding="utf-8"), ensure_ascii=False)
    return n


def troca(raw, gid, para, gen=None):
    """A tentativa 'para' volta a ser a imagem atual, e a atual vira tentativa. Devolve (número em que a atual ficou, caixas da que voltou)."""
    tem = tentativas(raw, gid)
    if para is None:
        print(f"guardadas de {gid}: " + (", ".join(map(str, tem)) or "nenhuma") + (". Para voltar: --to <número>" if tem else ""))
        return None
    if para not in tem:
        raise SystemExit(f"não há tentativa {para} de {gid}. Guardadas: {', '.join(map(str, tem)) or 'nenhuma'}")
    ficou = guarda(raw, gid, gen)
    os.replace(os.path.join(raw, f"{gid}_tentativa{para}.png"), os.path.join(raw, f"{gid}.png"))
    antiga = None
    if os.path.exists(_nota(raw, gid, para)):
        antiga = json.load(open(_nota(raw, gid, para), encoding="utf-8"))
        os.remove(_nota(raw, gid, para))
    print(f"{gid}: a imagem {para} voltou" + (f"; a que estava no lugar ficou guardada como {ficou}" if ficou else ""))
    return ficou, antiga


def mostra(fp):
    """Para o status: o que o usuário aceitou."""
    for x in lista(fp):
        print(f"aceito pelo usuário em {x['geracao']}: {x['erro']}" + (f" (--escala {x['escala']})" if x.get("escala") else ""))
