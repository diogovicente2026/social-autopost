"""Cliente mínimo da API de publicação do Instagram (API do Instagram com login unificado / Graph API)."""
import time

import requests

HOST = "https://graph.facebook.com"


class InstagramError(Exception):
    pass


class InstagramClient:
    def __init__(self, user_id, token, version="v26.0", session=None, sleep=time.sleep, host=None):
        self.host = host or HOST
        self.user_id = user_id
        self.token = token
        self.version = version
        self.http = session or requests.Session()
        self.sleep = sleep

    def _url(self, path):
        return f"{self.host}/{self.version}/{path}"

    def _headers(self):
        return {"Authorization": f"Bearer {self.token}"}

    @staticmethod
    def _parse(resp):
        try:
            data = resp.json()
        except ValueError:
            raise InstagramError(f"Resposta inválida (HTTP {resp.status_code})")
        if resp.status_code >= 400 or "error" in data:
            err = data.get("error", {})
            raise InstagramError(err.get("message") or f"HTTP {resp.status_code}")
        return data

    def create_image_container(self, image_url, caption):
        r = self.http.post(
            self._url(f"{self.user_id}/media"),
            headers=self._headers(),
            data={"image_url": image_url, "caption": caption},
            timeout=60,
        )
        return self._parse(r)["id"]

    def wait_ready(self, container_id, timeout=90, interval=3):
        waited = 0
        while True:
            r = self.http.get(
                self._url(container_id),
                headers=self._headers(),
                params={"fields": "status_code"},
                timeout=30,
            )
            status = self._parse(r).get("status_code")
            if status == "FINISHED":
                return
            if status in ("ERROR", "EXPIRED"):
                raise InstagramError(f"Container com status {status}")
            if waited >= timeout:
                raise InstagramError("Tempo esgotado esperando o Instagram processar a imagem")
            self.sleep(interval)
            waited += interval

    def publish(self, container_id):
        r = self.http.post(
            self._url(f"{self.user_id}/media_publish"),
            headers=self._headers(),
            data={"creation_id": container_id},
            timeout=60,
        )
        return self._parse(r)["id"]

    def _create(self, fields):
        r = self.http.post(
            self._url(f"{self.user_id}/media"),
            headers=self._headers(),
            data=fields,
            timeout=60,
        )
        return self._parse(r)["id"]

    def post_carousel(self, image_urls, caption):
        """Carrossel de 2 a 10 imagens."""
        if not 2 <= len(image_urls) <= 10:
            raise InstagramError("carrossel precisa de 2 a 10 imagens")
        children = []
        for u in image_urls:
            cid = self._create({"image_url": u, "is_carousel_item": "true"})
            self.wait_ready(cid)
            children.append(cid)
        parent = self._create({"media_type": "CAROUSEL", "children": ",".join(children), "caption": caption})
        self.wait_ready(parent)
        return self.publish(parent)

    def post_story(self, image_url):
        """Story com imagem (o Instagram não aceita legenda em story pela API)."""
        cid = self._create({"image_url": image_url, "media_type": "STORIES"})
        self.wait_ready(cid)
        return self.publish(cid)

    def post_reel(self, video_url, caption, share_to_feed=True):
        cid = self._create({
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": "true" if share_to_feed else "false",
        })
        self.wait_ready(cid, timeout=600, interval=10)
        return self.publish(cid)

    def post_image(self, image_url, caption):
        container = self.create_image_container(image_url, caption)
        self.wait_ready(container)
        return self.publish(container)

    def whoami(self):
        """Consulta o nome da conta (não publica nada). Serve para testar token e ID."""
        r = self.http.get(
            self._url(self.user_id),
            headers=self._headers(),
            params={"fields": "username"},
            timeout=30,
        )
        return self._parse(r).get("username")

    def refresh_token(self):
        """Só para tokens do login do Instagram (graph.instagram.com). Token de usuário do sistema não expira."""
        r = self.http.get(
            f"{self.host}/refresh_access_token",
            params={"grant_type": "ig_refresh_token", "access_token": self.token},
            timeout=30,
        )
        return self._parse(r)["access_token"]
