"""
F4E Masaüstü İstemcisi - REST API bağlantı sınıfı.

PyQt5 arayüzü, verileri doğrudan veritabanından değil, Python FastAPI
backend'inin REST uç noktalarından (http://127.0.0.1:8000/api/v1) alır.
Böylece katmanlı mimari (Arayüz -> API -> Servis -> Repository -> DB) korunur.
"""
import requests

BASE_URL = "http://127.0.0.1:8000/api/v1"


class ApiHatasi(Exception):
    """Backend'den dönen iş kuralı / bağlantı hatalarını temsil eder."""


class ApiIstemcisi:
    def __init__(self):
        self.token = None
        self.kullanici = None  # giriş yapan kullanıcının bilgileri (dict)

    # -------------------- Genel istek metodu --------------------
    def _istek(self, method, path, params=None, json=None, timeout=60):
        headers = {"Accept-Language": "tr"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        try:
            r = requests.request(method, BASE_URL + path, headers=headers,
                                 params=params, json=json, timeout=timeout)
        except requests.RequestException:
            raise ApiHatasi("Sunucuya bağlanılamadı. Backend çalışıyor mu?")

        if r.status_code >= 400:
            try:
                detay = r.json().get("detail")
                if isinstance(detay, dict):
                    mesaj = detay.get("message", str(detay))
                elif isinstance(detay, list):  # Pydantic doğrulama hatası
                    mesaj = "Lütfen form alanlarını kontrol edin."
                else:
                    mesaj = str(detay)
            except ValueError:
                mesaj = r.text
            raise ApiHatasi(mesaj)
        return r.json()

    def get(self, path, **params):
        params = {k: v for k, v in params.items() if v not in (None, "")}
        return self._istek("GET", path, params=params)

    def post(self, path, data=None, **params):
        return self._istek("POST", path, params=params or None, json=data or {})

    def put(self, path, data):
        return self._istek("PUT", path, json=data)

    def delete(self, path, **params):
        params = {k: v for k, v in params.items() if v not in (None, "")}
        return self._istek("DELETE", path, params=params or None)

    # -------------------- Kimlik doğrulama --------------------
    def giris_yap(self, email, sifre):
        d = self.post("/auth/login", {"email": email, "password": sifre})
        self.token, self.kullanici = d["token"], d["user"]
        return self.kullanici

    def kayit_ol(self, ad_soyad, email, sifre, sifre_tekrar):
        d = self.post("/auth/register", {
            "full_name": ad_soyad, "email": email,
            "password": sifre, "password_confirm": sifre_tekrar,
        })
        self.token, self.kullanici = d["token"], d["user"]
        return self.kullanici

    def kullaniciyi_yenile(self):
        self.kullanici = self.get("/auth/me")
        return self.kullanici

    def cikis_yap(self):
        self.token, self.kullanici = None, None


# Uygulama genelinde tek bir istemci nesnesi kullanılır
api = ApiIstemcisi()
