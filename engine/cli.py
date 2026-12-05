"""Uso:
  python -m engine.cli validate [--client vyntec]
  python -m engine.cli publish [--client vyntec] [--dry-run] [--now 2026-12-05T19:00]
  python -m engine.cli refresh-token --client vyntec
  python -m engine.cli metrics --client vyntec
"""
import argparse
import datetime as dt
import json
import os
import sys
from urllib.parse import quote
from zoneinfo import ZoneInfo

from . import queue
from .instagram import InstagramClient, InstagramError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLIENTS = os.path.join(ROOT, "clients")


def client_slugs(only=None):
    if only:
        return [only]
    return sorted(d for d in os.listdir(CLIENTS) if os.path.isfile(os.path.join(CLIENTS, d, "client.json")))


def load_config(slug):
    with open(os.path.join(CLIENTS, slug, "client.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg.setdefault("timezone", "America/Sao_Paulo")
    cfg.setdefault("max_atraso_horas", 6)
    cfg.setdefault("graph_version", "v26.0")
    return cfg


def cmd_validate(args):
    bad = 0
    for slug in client_slugs(args.client):
        base = os.path.join(CLIENTS, slug)
        for row in queue.load(os.path.join(base, "posts.csv")):
            problems = queue.validate(row, os.path.join(base, "media"))
            if problems:
                bad += 1
                print(f"[{slug}] post {row['id']}: " + "; ".join(problems))
    print("Tudo certo." if not bad else f"{bad} post(s) com problema.")
    return 1 if bad else 0


def write_status(base, rows, now):
    """Resumo público do estado dos posts, lido pela Central (sem nenhum segredo)."""
    data = {
        "atualizado_em": now.isoformat(timespec="minutes"),
        "posts": [{k: r.get(k, "") for k in ("id", "data", "hora", "status", "post_id", "erro")} for r in rows],
    }
    with open(os.path.join(base, "status.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def cmd_publish(args):
    failed = False
    for slug in client_slugs(args.client):
        cfg = load_config(slug)
        base = os.path.join(CLIENTS, slug)
        csv_path = os.path.join(base, "posts.csv")
        rows = queue.load(csv_path)
        tz = cfg["timezone"]
        now = dt.datetime.fromisoformat(args.now).replace(tzinfo=ZoneInfo(tz)) if args.now else dt.datetime.now(ZoneInfo(tz))
        due, missed = queue.due_rows(rows, now, tz, cfg["max_atraso_horas"])
        for r in missed:
            r["status"], r["erro"] = "Perdido", f"passou mais de {cfg['max_atraso_horas']}h do horário"
            print(f"[{slug}] post {r['id']} perdido (muito atrasado)")
        client = None
        if due and not args.dry_run:
            token = os.environ.get(cfg["token_env"], "")
            if not token:
                print(f"[{slug}] falta a variável {cfg['token_env']} (secret do GitHub)")
                return 1
            client = InstagramClient(cfg["instagram_user_id"], token, cfg["graph_version"], host=cfg.get("api_host"))
        for r in due:
            problems = queue.validate(r, os.path.join(base, "media"))
            if problems:
                r["status"], r["erro"] = "Erro", "; ".join(problems)
                print(f"[{slug}] post {r['id']} bloqueado: {r['erro']}")
                failed = True
                continue
            tipo = queue.tipo_of(r)
            urls = [cfg["image_base_url"] + quote(n) for n in queue.media_names(r)]
            if args.dry_run:
                print(f"[{slug}] (simulação) postaria o post {r['id']} ({tipo}) com {', '.join(urls)}")
                continue
            try:
                if tipo == "carrossel":
                    r["post_id"] = client.post_carousel(urls, r["legenda"])
                elif tipo == "stories":
                    r["post_id"] = client.post_story(urls[0])
                elif tipo == "reels":
                    r["post_id"] = client.post_reel(urls[0], r["legenda"])
                else:
                    r["post_id"] = client.post_image(urls[0], r["legenda"])
                r["status"], r["erro"] = "Postado", ""
                print(f"[{slug}] post {r['id']} publicado ({r['post_id']})")
            except Exception as e:  # inclui falha de rede: nunca deixa o post "preso" nem tenta de novo sozinho
                # Fica como Erro e não tenta de novo sozinho, para nunca postar em duplicidade.
                r["status"], r["erro"] = "Erro", f"{type(e).__name__}: {e}"[:300]
                print(f"[{slug}] post {r['id']} falhou: {r['erro']}")
                failed = True
        if not args.dry_run:
            queue.save(csv_path, rows)
            write_status(base, rows, now)
    return 1 if failed else 0


def cmd_check(args):
    cfg = load_config(args.client)
    token = os.environ.get(cfg["token_env"])
    if not token:
        print(f"Falta o segredo {cfg['token_env']} no GitHub.")
        return 1
    client = InstagramClient(cfg["instagram_user_id"], token, cfg["graph_version"], host=cfg.get("api_host"))
    try:
        print(f"Conexão OK. Conta: @{client.whoami()}")
        return 0
    except InstagramError as e:
        print(f"Falhou: {e}")
        return 1


def cmd_metrics(args):
    """Coleta as métricas do Instagram e grava clients/<cliente>/metricas.json (só leitura, nenhum segredo)."""
    from . import metrics
    cfg = load_config(args.client)
    token = os.environ.get(cfg["token_env"])
    if not token:
        print(f"Falta o segredo {cfg['token_env']} no GitHub.")
        return 1
    client = InstagramClient(cfg["instagram_user_id"], token, cfg["graph_version"], host=cfg.get("api_host"))
    data = metrics.collect(client)
    with open(os.path.join(CLIENTS, args.client, "metricas.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    # histórico diário de seguidores (a API não devolve o passado: a série começa no primeiro dia de coleta)
    hpath = os.path.join(CLIENTS, args.client, "historico.json")
    hist = []
    if os.path.exists(hpath):
        with open(hpath, encoding="utf-8") as f:
            hist = json.load(f)
    hoje = dt.datetime.now(ZoneInfo(cfg["timezone"])).date().isoformat()
    conta = data.get("conta") or {}
    if "followers_count" in conta:
        hist = [h for h in hist if h.get("data") != hoje] + [{"data": hoje, "seguidores": conta["followers_count"], "seguindo": conta.get("follows_count"), "midias": conta.get("media_count")}]
        with open(hpath, "w", encoding="utf-8") as f:
            json.dump(sorted(hist, key=lambda h: h["data"]), f, ensure_ascii=False, indent=1)
    print(f"{len(data['posts'])} posts, {len(data['dias'])} dias de alcance, {len(data['avisos'])} aviso(s).")
    for a in data["avisos"]:
        print("  aviso:", a)
    return 0


def cmd_refresh(args):
    cfg = load_config(args.client)
    token = os.environ[cfg["token_env"]]
    client = InstagramClient(cfg["instagram_user_id"], token, cfg["graph_version"], host=cfg.get("api_host"))
    new = client.refresh_token()
    changed = new != token
    print(f"::add-mask::{new}")
    print("Token renovado (valor mudou)." if changed else "Token renovado (mesmo valor, validade estendida).")
    if changed:
        with open(".novo_token", "w", encoding="utf-8") as f:
            f.write(new)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate"); v.add_argument("--client")
    pu = sub.add_parser("publish"); pu.add_argument("--client"); pu.add_argument("--dry-run", action="store_true"); pu.add_argument("--now")
    r = sub.add_parser("refresh-token"); r.add_argument("--client", required=True)
    c = sub.add_parser("check"); c.add_argument("--client", required=True)
    m = sub.add_parser("metrics"); m.add_argument("--client", required=True)
    args = p.parse_args(argv)
    return {"validate": cmd_validate, "publish": cmd_publish, "refresh-token": cmd_refresh, "check": cmd_check, "metrics": cmd_metrics}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
