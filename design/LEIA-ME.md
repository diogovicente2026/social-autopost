# Artes da Vyntec

Cada post tem um HTML em `design/` (1080x1350). Para gerar a imagem:

    python3 design/render_art.py $PWD/design/post-XX-nome.html /tmp/post.png /tmp/post.jpg

Depois copie o .jpg para `clients/vyntec/media/` com o mesmo nome do arquivo usado em `posts.csv`.
Fotos de produto (recortes com fundo transparente): `design/novo-18promax-costas.png`, `design/antigo-iphone15-costas.png`.
Regras: iPhone de costas, aparelho atual em destaque, estilo futurista escuro; textos curtos; a loja parcela só até 12x (nunca citar 18x); sem boleto.

## Sistema visual novo (a partir de 05/12/2026)
- Artes novas e ajustes usam `design/_marca.css` e o logo em `design/logo/` (`vyntec-logo-branco.png` em fundo escuro, `vyntec-logo-azul.png` em fundo claro). Exemplos: `post-03-lacrado-seminovo.html` e `post-04-pagamento.html`.
- Paleta: azul-marinho #04345C, azul profundo #021A33, preto, cinza claro #E4E4E4, branco e azul vivo #3D9BFF só como destaque pequeno. Nada de roxo, coral, verde ou amarelo.
- Posts 1 e 2 usam o visual antigo (`_base.css`) e ficam como estão (já aprovados); se o Diogo pedir ajuste neles, refaça com `_marca.css`.
- Guia completo: doc do Project `claude/guia-de-marca-e-estrategia-vyntec.md`.

- `render_art.py` aceita um 4o argumento com a altura: `python3 design/render_art.py <html> out.png out.jpg 1920` para Stories (1080x1920). Padrao: 1350 (feed e carrossel).
