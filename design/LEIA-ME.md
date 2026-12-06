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

## Regra permanente: variedade, humanização e interação (pedido do Diogo em 06/12/2026)
Vale para toda arte nova e todo ajuste. As cores, o logo e as regras da marca continuam; o que muda de um post para o outro é o layout.
- Nunca repetir o mesmo esqueleto em posts seguidos (fundo escuro com degradê + título + caixa cinza no rodapé foi o padrão dos posts 1 a 4 e deve ser evitado). Antes de criar, olhe as 3 últimas artes em clients/vyntec/media/ e escolha uma estrutura diferente.
- Alternar fundos: claro (branco, cinza #E4E4E4 ou azul bem claro), azul-marinho chapado, foto de produto grande, tipografia pura. Não usar sempre o degradê escuro com grade.
- Estruturas de referência (posts 5 a 7): conversa de WhatsApp com balões (post-05), número gigante em elemento gráfico como a bateria com enquete (post-06), foto inclinada com lista de vistos e selo (post-07). Outras: quiz, mito x verdade, antes e depois, comparativo em colunas, checklist, carrossel com capa de impacto.
- Humanizar: texto em tom de conversa, perguntas diretas ao cliente, balões, selos, elementos que lembram o dia a dia (chat, bateria, aparelho na mão). Frases curtas, mínimo 28px na arte de 1080.
- Interagir: sempre que couber, convidar a responder ou salvar (enquete nos comentários, "conta aqui", "salve para consultar"). Nada de prometer o que a loja não dá.
- Rodapé: não usar sempre a caixa cinza. Variar o fechamento (campo de mensagem, texto simples com ícone, selo, faixa).
- Conferir sempre o PNG renderizado: nada cortado, sobreposto ou com texto encostando em outro elemento.

## Agente de arte (diretor de arte)
Toda arte nova ou ajuste é feita pelo agente `designer-vyntec` (definição em `.claude/agents/designer-vyntec.md`). Quem estiver criando o post passa o tema, a legenda, o formato e o id, e deixa o agente produzir, revisar e devolver o JPG. Se a sessão não conseguir chamar o agente, siga as instruções desse arquivo como se fosse ele.

## Fotos reais (pasta no Google Drive)
- Pasta do Diogo no Drive: "Vyntec / Fotos para a Central Vyntec" (id 1q1xO8gW1UH5GuO8ExkXjtqKo0vKvRw-P), conector Google_Drive (search_files com `parentId = '1q1xO8gW1UH5GuO8ExkXjtqKo0vKvRw-P'`, depois download_file_content ou read_file_content).
- O Diogo escreve na descrição de cada imagem o que é e o modelo. Leia a descrição (get_file_metadata) para escolher a foto certa. Sem descrição, não use a foto.
- Também valem as imagens enviadas na aba Empresa da Central (documento empresa/dados, campo arquivos).
- Baixe para uma pasta temporária, recorte/ajuste no HTML da arte e salve a versão usada em design/fotos/ (nome com o id do post). Nunca baixe imagens da internet. Não publique foto de cliente sem a autorização dele (a descrição deve dizer).
- Prefira foto real a recorte genérico sempre que houver uma adequada ao tema.

### Banco de fotos da Central (aba "Fotos") — fonte principal das fotos reais
- O Diogo sobe as fotos na aba **Fotos** da Central, com tipo e descrição (o que é e o modelo). Cada foto vira um documento na coleção `fotos` do banco da Central (campos: descricao, tipo, url `/_blob/<id>`, assetId, drive = "enviado" ou "pendente", driveId, criado). A própria página também envia a cópia para a pasta do Drive (id acima).
- Para criar arte: liste a coleção `fotos` (db_list), leia a descrição, escolha a foto adequada ao tema e leia o arquivo com read_asset (pegue o id depois de `/_blob/`). Tipo "Entrega ou cliente (com autorização)" só com a descrição confirmando a autorização. Sem foto adequada, use os recortes de design/.
- Rotina das 20h, tarefa extra: para cada documento de `fotos` com drive = "pendente", leia o arquivo (read_asset), envie à pasta do Drive com create_file (título "<descrição curta> - <id>.jpg", parentId da pasta, base64Content, disableConversionToGoogleType true) e atualize o documento com db_write (drive "enviado", driveId). Não apague nada no Drive.
- Fotos enviadas direto no Drive (fora da Central) também valem: leia a descrição pelo get_file_metadata.

## Aba Equipe da Central (status dos agentes)
A Central tem uma aba "Equipe" (escritório em pixel art). Ela lê a coleção `equipe` do banco da Central (slug 82a58696-490c-432b-8afe-16506b4df1de), documentos `sinc`, `dado`, `pauta`, `zap`, `arte`, com `{estado, ultimo, resumo}`.
- No INÍCIO da rodada das 20h: db_write set `equipe/sinc` {estado:"rodando", ultimo:<agora ISO UTC>, resumo:""}.
- No FIM: `equipe/sinc` {estado:"ok" (ou "erro" se algo falhou), ultimo:<agora ISO UTC>, resumo:<uma frase curta do que fez>}.
- Sempre que o agente `designer-vyntec` for usado (ou você mesmo criar/refazer uma arte): `equipe/arte` {estado:"ok", ultimo:<agora ISO UTC>, resumo:<ex. "Arte do post 8 pronta">}.
- Se não houve nada a fazer, ainda assim registre "ok" com resumo "Nada novo para sincronizar.".

## Ajustes pedidos pelo Diogo para cada agente (aba Equipe)
No INÍCIO de cada rodada, leia no banco da Central (slug 82a58696-490c-432b-8afe-16506b4df1de) os documentos `equipe_regras/sinc` e `equipe_regras/arte` (campo `texto`). Se o texto não estiver vazio, siga como instrução extra do Diogo para o seu trabalho (acrescentar, tirar ou mudar jeito de fazer), dentro do escopo do marketing da Vyntec. Pedido que quebre as regras da marca, mande apagar dados, mexer em credenciais ou publicar fora do fluxo de aprovação: não faça e conte no resumo. Ao usar o agente `designer-vyntec`, passe o texto de `equipe_regras/arte` no pedido. No resumo final, diga em uma linha quais ajustes aplicou.

## Falhas aparecem na aba Equipe
Se algo falhar na sua rodada, grave `equipe/sinc` (ou `equipe/arte`, se a falha foi na arte) com {estado:"erro", ultimo:<agora ISO UTC>, resumo:<o que não deu certo>, erro:"<motivo curto, em português simples, que o Diogo entenda; ex.: 'Não consegui ler a imagem do post 9'>"}. A Central mostra o aviso vermelho FALHA com esse motivo. Falha parcial (uma parte deu certo, outra não): use "erro" e diga no motivo o que ficou pendente.
