"""Client API asynchrone pour Synology Router Manager (SRM)."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)

# Codes d'erreur SRM signifiant que la session a expiré / est invalide
_SID_ERRORS = {105, 106, 107, 119}

# Catégories considérées comme « personnes » → tracker de présence activé par défaut
PRESENCE_CATEGORIES = {"Smartphone", "Wearable", "Ordinateur"}


def categorize(hostname: str | None) -> str:
    """Devine une catégorie à partir du nom d'hôte."""
    h = (hostname or "").lower()
    rules = [
        ("Wearable", ("sm-r", "watch", "band", "galaxy fit")),
        ("Smartphone", ("iphone", "pixel", "redmi", "poco", "android",
                        "huawei", "oneplus", "samsung", "xiaomi", "oppo")),
        ("Ordinateur", ("pc", "desktop", "laptop", "gaming", "macbook",
                        "raspberry", "fr1-")),
        ("Caméra", ("camera", "ipc", "nomi")),
        ("TV / Audio", ("tv", "tcl", "philips", "denon", "avr", "hippietv")),
        ("NAS", ("diskstation", "nas", "synology")),
        ("Assistant vocal", ("google-home", "google inc", "nest", "fuchsia",
                             "echo", "alexa")),
        ("Robot", ("dreame", "vacuum", "robot")),
        ("Imprimante", ("epson", "print", "hp ")),
        ("Domotique", ("shelly", "airsend", "espressif", "netatmo", "relay",
                       "interphone", "sonette", "portail", "garage")),
    ]
    for category, keywords in rules:
        if any(k in h for k in keywords):
            return category
    return "Autre"


class SrmApiError(Exception):
    """Erreur générique de l'API SRM."""


class SrmAuthError(SrmApiError):
    """Échec d'authentification."""


class SynologyRouterApi:
    """Petit client async pour l'API Web SRM."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        port: int,
        username: str,
        password: str,
    ) -> None:
        self._session = session
        self._base = f"http://{host}:{port}/webapi"
        self._username = username
        self._password = password
        self._sid: str | None = None

    async def async_login(self) -> None:
        """Ouvre une session et mémorise le SID."""
        data = {
            "api": "SYNO.API.Auth",
            "version": "3",
            "method": "login",
            "account": self._username,
            "passwd": self._password,
            "session": "SRM",
            "format": "sid",
        }
        async with asyncio.timeout(20):
            async with self._session.post(f"{self._base}/auth.cgi", data=data) as resp:
                payload = await resp.json(content_type=None)
        if not payload.get("success"):
            code = payload.get("error", {}).get("code")
            raise SrmAuthError(f"Échec login SRM (code {code})")
        self._sid = payload["data"]["sid"]
        _LOGGER.debug("Session SRM ouverte")

    async def async_logout(self) -> None:
        """Ferme la session."""
        if not self._sid:
            return
        data = {
            "api": "SYNO.API.Auth",
            "version": "3",
            "method": "logout",
            "session": "SRM",
            "_sid": self._sid,
        }
        try:
            async with asyncio.timeout(10):
                await self._session.post(f"{self._base}/auth.cgi", data=data)
        except Exception:  # noqa: BLE001
            pass
        self._sid = None

    async def _call(
        self, api: str, version: int, method: str, **params: Any
    ) -> Any:
        """Appel générique entry.cgi avec ré-authentification automatique."""
        if not self._sid:
            await self.async_login()

        async def _do() -> dict:
            body = {
                "api": api,
                "version": str(version),
                "method": method,
                "_sid": self._sid,
            }
            body.update({k: str(v) for k, v in params.items()})
            async with asyncio.timeout(20):
                async with self._session.post(f"{self._base}/entry.cgi", data=body) as resp:
                    return await resp.json(content_type=None)

        payload = await _do()
        if not payload.get("success"):
            code = payload.get("error", {}).get("code")
            if code in _SID_ERRORS:
                # SID expiré : on se reconnecte et on réessaie une fois
                _LOGGER.debug("SID SRM expiré (code %s), reconnexion", code)
                await self.async_login()
                payload = await _do()
                if not payload.get("success"):
                    code = payload.get("error", {}).get("code")
                    raise SrmApiError(f"{api}.{method} a échoué (code {code})")
            else:
                raise SrmApiError(f"{api}.{method} a échoué (code {code})")
        return payload.get("data")

    # ---- Lectures spécifiques ----

    async def async_get_system_info(self) -> dict:
        return await self._call("SYNO.Core.System", 1, "info")

    async def async_get_connection_status(self) -> dict:
        return await self._call(
            "SYNO.Core.Network.Router.ConnectionStatus", 1, "get"
        )

    async def async_get_public_ip(self) -> str | None:
        data = await self._call("SYNO.Core.DDNS.ExtIP", 1, "list")
        if isinstance(data, list):
            for entry in data:
                if entry.get("type") == "WAN" and entry.get("ip"):
                    return entry["ip"]
            if data and data[0].get("ip"):
                return data[0]["ip"]
        return None

    async def async_get_utilization(self) -> dict:
        return await self._call("SYNO.Core.System.Utilization", 1, "get")

    async def async_get_clients(self, ifname: str = "lbr0") -> list[dict]:
        data = await self._call(
            "SYNO.Core.Network.DHCPServer.ClientList", 1, "list", ifname=ifname
        )
        return (data or {}).get("clientList", []) if isinstance(data, dict) else []

    async def async_get_nsm_devices(self) -> list[dict]:
        """Liste des appareils connus du routeur avec statut online réel."""
        data = await self._call("SYNO.Core.Network.NSM.Device", 1, "get")
        return (data or {}).get("devices", []) if isinstance(data, dict) else []

    async def async_get_wifi_settings(self) -> dict:
        return await self._call("SYNO.Wifi.Network.Setting", 1, "get")

    # ---- Actions (écriture) ----

    async def async_set_guest_wifi(self, enable: bool) -> None:
        """Active/désactive le réseau Wi-Fi invité (round-trip get->set)."""
        import json

        data = await self.async_get_wifi_settings()
        profiles = data.get("profiles", [])
        for profile in profiles:
            if profile.get("network_type") == "guest":
                for radio in profile.get("radio_list", []):
                    radio["enable"] = bool(enable)
        await self._call(
            "SYNO.Wifi.Network.Setting", 1, "set", profiles=json.dumps(profiles)
        )

    async def async_reboot(self) -> None:
        """Redémarre le routeur."""
        await self._call("SYNO.Core.System", 1, "reboot")

    async def async_update_all(self) -> dict:
        """Agrège toutes les données utiles en un seul cycle."""
        conn = await self.async_get_connection_status()
        util = await self.async_get_utilization()
        nsm_devices = await self.async_get_nsm_devices()
        public_ip = await self.async_get_public_ip()
        wifi = await self.async_get_wifi_settings()

        guest_wifi = any(
            radio.get("enable")
            for profile in wifi.get("profiles", [])
            if profile.get("network_type") == "guest"
            for radio in profile.get("radio_list", [])
        )

        cpu = util.get("cpu", {})
        mem = util.get("memory", {})
        net_total = next(
            (n for n in util.get("network", []) if n.get("device") == "total"),
            {},
        )

        devices = [
            {
                "mac": d.get("mac", "").lower(),
                "ip": d.get("ip_addr"),
                "hostname": d.get("hostname") or d.get("mac"),
                "is_online": bool(d.get("is_online")),
                "connection": d.get("connection"),
                "is_wireless": bool(d.get("is_wireless")),
                "category": categorize(d.get("hostname")),
            }
            for d in nsm_devices
            if d.get("mac")
        ]

        ipv4 = conn.get("ipv4", {})
        return {
            "wan_status": ipv4.get("conn_status"),
            "wan_ip_internal": ipv4.get("ip"),
            "public_ip": public_ip,
            "cpu_load": int(cpu.get("user_load", 0)) + int(cpu.get("system_load", 0)),
            "memory_usage": int(mem.get("real_usage", 0)),
            "net_rx_kb": round(int(net_total.get("rx", 0)) / 1024, 1),
            "net_tx_kb": round(int(net_total.get("tx", 0)) / 1024, 1),
            "guest_wifi": guest_wifi,
            "device_count": sum(1 for d in devices if d["is_online"]),
            "devices": devices,
        }
