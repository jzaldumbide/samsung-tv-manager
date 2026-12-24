from __future__ import annotations

import asyncio
import ipaddress
import re
import socket
from typing import Any

from app.adapters.samsung_rest import SamsungRestAdapter

SSDP_ADDR = ("239.255.255.250", 1900)
SSDP_TARGETS = (
    "urn:samsung.com:device:RemoteControlReceiver:1",
    "urn:dial-multiscreen-org:service:dial:1",
)

MAC_RE = re.compile(r"^([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}$")


def validate_private_ipv4(ip: str) -> str:
    addr = ipaddress.ip_address(ip.strip())
    if addr.version != 4 or not addr.is_private:
        raise ValueError("Solo se permiten direcciones IPv4 privadas de red local.")
    return str(addr)


def validate_private_subnet(cidr: str) -> ipaddress.IPv4Network:
    net = ipaddress.ip_network(cidr.strip(), strict=False)
    if net.version != 4 or not net.is_private:
        raise ValueError("Solo se permite escanear una subred privada local.")
    if net.prefixlen < 24:
        raise ValueError("Por seguridad, el escaneo está acotado a subredes /24 o más pequeñas.")
    return net


def _ssdp_search_sync(timeout: float = 1.6) -> list[tuple[str, str]]:
    found: dict[str, str] = {}
    for target in SSDP_TARGETS:
        msg = (
            "M-SEARCH * HTTP/1.1\r\n"
            "HOST: 239.255.255.250:1900\r\n"
            'MAN: "ssdp:discover"\r\n'
            "MX: 1\r\n"
            f"ST: {target}\r\n\r\n"
        ).encode("utf-8")
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        sock.settimeout(timeout)
        try:
            sock.sendto(msg, SSDP_ADDR)
            while True:
                data, addr = sock.recvfrom(4096)
                ip = addr[0]
                text = data.decode("utf-8", "ignore")
                server_line = ""
                for line in text.splitlines():
                    if line.lower().startswith("server:"):
                        server_line = line.split(":", 1)[1].strip()
                        break
                if ip not in found or "samsung" in text.lower():
                    found[ip] = server_line or target
        except socket.timeout:
            pass
        except OSError:
            pass
        finally:
            sock.close()
    return sorted(found.items(), key=lambda x: ipaddress.ip_address(x[0]))


async def check_tcp_port(ip: str, port: int, timeout: float = 0.45) -> bool:
    try:
        conn = asyncio.open_connection(ip, port)
        _, writer = await asyncio.wait_for(conn, timeout=timeout)
        writer.close()
        await writer.wait_closed()
        return True
    except Exception:
        return False


async def probe_samsung_host(
    ip: str, rest_adapter: SamsungRestAdapter, timeout: float = 0.9
) -> dict[str, Any] | None:
    info = await rest_adapter.get_device_info(ip, timeout=timeout)
    if not info:
        return None
    port_8002, port_26101 = await asyncio.gather(
        check_tcp_port(ip, 8002, timeout=0.5),
        check_tcp_port(ip, 26101, timeout=0.5),
    )
    info["port_8002_open"] = port_8002
    info["sdb_available"] = port_26101
    return info


async def discover_samsung_tvs(
    subnet_cidr: str,
    rest_adapter: SamsungRestAdapter,
    include_subnet_probe: bool = True,
) -> tuple[list[dict[str, Any]], list[str], list[dict[str, str]]]:
    ssdp_hits = await asyncio.to_thread(_ssdp_search_sync, 1.6)
    ssdp_ips = [ip for ip, _ in ssdp_hits]
    ssdp_meta = dict(ssdp_hits)

    candidate_ips: list[str] = list(ssdp_ips)
    if include_subnet_probe:
        net = validate_private_subnet(subnet_cidr)
        seen = set(candidate_ips)
        for host in net.hosts():
            ip_str = str(host)
            if ip_str not in seen:
                candidate_ips.append(ip_str)
                seen.add(ip_str)

    sem = asyncio.Semaphore(48)

    async def bounded_probe(ip: str) -> dict[str, Any] | None:
        async with sem:
            return await probe_samsung_host(ip, rest_adapter, timeout=0.75)

    results = await asyncio.gather(*(bounded_probe(ip) for ip in candidate_ips))
    discovered = [r for r in results if r is not None]
    discovered.sort(key=lambda d: ipaddress.ip_address(d["ip"]))

    samsung_ips = {d["ip"] for d in discovered}
    other_media = [
        {"ip": ip, "hint": ssdp_meta.get(ip, "DIAL/SSDP")}
        for ip in ssdp_ips
        if ip not in samsung_ips
    ]
    return discovered, ssdp_ips, other_media


def send_wake_on_lan(mac_address: str, broadcast_ip: str = "255.255.255.255") -> None:
    clean = mac_address.strip()
    if not MAC_RE.match(clean):
        raise ValueError("Dirección MAC inválida para Wake-on-LAN.")
    mac_bytes = bytes.fromhex(clean.replace(":", "").replace("-", ""))
    packet = b"\xff" * 6 + mac_bytes * 16
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.sendto(packet, (broadcast_ip, 9))
    finally:
        sock.close()
