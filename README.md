# Autopost: postagem automática no Instagram

Robô gratuito que publica no Instagram os posts marcados como **Aprovado** na hora certa. Feito para a Vyntec e preparado para vários clientes: cada cliente é uma pasta em `clients/`.

## Como funciona
1. Você (ou o Claude) coloca a arte em `clients/<cliente>/media/` (JPEG) e uma linha em `clients/<cliente>/posts.csv`.
2. Muda o status do post para `Aprovado`, com data e hora.
3. A cada 30 minutos o GitHub roda o robô. Ele posta o que já passou da hora e grava `Postado` (ou `Erro`) no CSV.

Status: `Rascunho` (não posta), `Aprovado` (vai postar), `Postado`, `Erro` (não tenta de novo sozinho, para nunca duplicar), `Perdido` (passou mais de 6 horas do horário).

## Configuração inicial (uma vez)
1. Crie este repositório como **público** no GitHub (precisa ser público para o Actions e as imagens serem gratuitos).
2. Na Meta (developers.facebook.com), crie um app, adicione o produto Instagram com "API setup with Instagram login", adicione a conta profissional e gere o token de acesso (vale 60 dias). Anote também o ID da conta do Instagram.
3. No GitHub: Settings > Secrets and variables > Actions > New repository secret. Crie `IG_TOKEN_VYNTEC` com o token.
4. Para a renovação automática do token, crie um token do GitHub (fine-grained) só para este repositório com permissão "Secrets: read and write" e salve como o secret `GH_PAT`.
5. Em `clients/vyntec/client.json`, troque `PREENCHER_COM_O_ID_DA_CONTA` pelo ID da conta.
6. Em Actions > "Publicar posts" > Run workflow, rode em modo simulação para conferir.

## Regras de segurança do robô
- Legenda com campo entre colchetes (ex.: `[PREÇO]`) é bloqueada.
- Só imagens JPEG de até 8 MB.
- Post muito atrasado vira `Perdido` em vez de sair fora de hora.
- Falha deixa o workflow vermelho, e o GitHub avisa por e-mail.

## Novo cliente
1. Copie `clients/vyntec` para `clients/<nome>` e ajuste `client.json` e `posts.csv`.
2. Crie o secret do cliente e adicione uma linha no bloco `env` de `.github/workflows/publish.yml`.
3. Atenção: este repositório é público, então os posts e artes dos clientes ficam visíveis. Para clientes, use uma cópia privada do projeto.

## Comandos úteis
```
python -m engine.cli validate
python -m engine.cli publish --dry-run --now 2026-12-05T19:10
python3 -m unittest discover -s tests -t .
```

## Formatos de post (coluna `tipo` do posts.csv)

| tipo | arquivo na coluna `imagem` | legenda |
|---|---|---|
| `feed` (padrão) | 1 JPEG | obrigatória |
| `carrossel` | 2 a 10 JPEG separados por `\|` | obrigatória |
| `stories` | 1 JPEG (ideal 1080x1920) | não é enviada (a API não aceita) |
| `reels` | 1 vídeo .mp4 (até 90 MB, H.264/AAC, 9:16) | obrigatória |

Todos os arquivos ficam em `clients/<cliente>/media/`.
