# nb3-site

Skill do Claude para criar um personagem em pixel art com animações de andar, correr, ficar parado e pular, gerado no site grátis do Gemini (Nano Banana) e montado numa folha de sprites para o jogo.

- **Vistas:** top-down de 4 direções, isométrica de 8 direções ou de lado (plataforma).
- **Tamanhos:** 32, 48 ou 64 px por quadro.
- **Ponto de partida:** um sprite que o jogo já tem, um desenho ou foto, ou só uma descrição.
- **Estilo do projeto:** lê o `pixel_estilo.json` do jogo (paleta, luz, contorno, imagem âncora), o mesmo arquivo da skill nb3-objetos, para personagens e objetos combinarem. Sem ele, funciona como antes.

## Conteúdo

- `SKILL.md`: as instruções da skill.
- `PROMPTS.md`: como preencher a ficha do personagem e os prompts.
- `cards/`: os bonecos de referência (cartas) de cada formato e vista, e as imagens de acabamento.
- `tools/`: as ferramentas em Python (`walk.py` e módulos de apoio). Precisam de `pillow` e `numpy`.
- `LICENSE`: créditos e licença.

## Uso

Instale a pasta como uma skill do Claude. A skill é usada ao criar ou animar um personagem com o Nano Banana sem pagar, ou ao continuar um começado com ele.
