"""Coleta de métricas do Instagram (leitura apenas). Cada chamada é isolada: se uma métrica não existe para
um tipo de post ou falta permissão, o aviso vai para a lista "avisos" e o resto continua."""
import datetime as dt

import requests

from .instagram import InstagramClient, InstagramError

MEDIA_FIELDS = "id,caption,media_type,media_product_type,timestamp,permalink,like_count,comments_count"
POST_METRICS = ["reach", "views", "likes", "comments", "shares", "saved", "total_interactions"]


def _get(client, path, params):
    r = client.http.get(client._url(path), headers=client._headers(), params=params, timeout=60)
    return client._parse(r)


def tipo_de(m):
    prod = (m.get("media_product_type") or "").upper()
    kind = (m.get("media_type") or "").upper()
    if prod == "REELS":
        return "reels"
    if prod == "STORY":
        return "stories"
    if kind == "CAROUSEL_ALBUM":
        return "carrossel"
    return "feed"


def post_insights(client, media_id, avisos):
    out = {}
    try:
        data = _get(client, f"{media_id}/insights", {"metric": ",".join(POST_METRICS)})
        for it in data.get("data", []):
            vals = it.get("values") or []
            out[it["name"]] = vals[0]["value"] if vals else it.get("total_value", {}).get("value", 0)
        return out
    except InstagramError:
        pass
    for met in POST_METRICS:  # alguns tipos não aceitam todas as métricas: tenta uma a uma
        try:
            data = _get(client, f"{media_id}/insights", {"metric": met})
            it = (data.get("data") or [{}])[0]
            vals = it.get("values") or []
            out[met] = vals[0]["value"] if vals else it.get("total_value", {}).get("value", 0)
        except InstagramError as e:
            if len(avisos) < 20 and str(e)[:80] not in avisos:
                avisos.append(f"{met}: {str(e)[:120]}")
    return out


def collect(client, max_posts=100, dias=30, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    avisos = []
    res = {"atualizado_em": now.isoformat(timespec="minutes"), "conta": {}, "posts": [], "dias": [], "totais_conta": {}, "avisos": avisos}
    try:
        res["conta"] = _get(client, client.user_id, {"fields": "username,followers_count,follows_count,media_count"})
        res["conta"].pop("id", None)
    except InstagramError as e:
        avisos.append(f"conta: {str(e)[:150]}")
    medias = []
    try:
        data = _get(client, f"{client.user_id}/media", {"fields": MEDIA_FIELDS, "limit": 50})
        medias += data.get("data", [])
        while len(medias) < max_posts and (data.get("paging") or {}).get("next"):
            data = client._parse(client.http.get(data["paging"]["next"], headers=client._headers(), timeout=60))
            medias += data.get("data", [])
    except InstagramError as e:
        avisos.append(f"posts: {str(e)[:150]}")
    for m in medias[:max_posts]:
        ins = post_insights(client, m["id"], avisos)
        res["posts"].append({
            "id": m["id"], "data": (m.get("timestamp") or "")[:10], "tipo": tipo_de(m),
            "legenda": (m.get("caption") or "").replace("\n", " ")[:90], "link": m.get("permalink", ""),
            "curtidas": m.get("like_count", ins.get("likes", 0)), "comentarios": m.get("comments_count", ins.get("comments", 0)),
            "alcance": ins.get("reach", 0), "views": ins.get("views", 0), "salvos": ins.get("saved", 0),
            "compartilhamentos": ins.get("shares", 0), "interacoes": ins.get("total_interactions", 0),
        })
    until = int(now.timestamp())
    since = until - dias * 86400
    try:
        data = _get(client, f"{client.user_id}/insights", {"metric": "reach", "period": "day", "since": since, "until": until})
        for it in data.get("data", []):
            if it["name"] == "reach":
                res["dias"] = [{"data": v["end_time"][:10], "alcance": v["value"]} for v in it.get("values", [])]
    except InstagramError as e:
        avisos.append(f"alcance diário: {str(e)[:150]}")
    for met in ("profile_views", "accounts_engaged", "website_clicks", "total_interactions"):
        try:
            data = _get(client, f"{client.user_id}/insights", {"metric": met, "period": "day", "metric_type": "total_value", "since": since, "until": until})
            it = (data.get("data") or [{}])[0]
            res["totais_conta"][met] = it.get("total_value", {}).get("value", 0)
        except InstagramError as e:
            avisos.append(f"{met}: {str(e)[:120]}")
    return res
