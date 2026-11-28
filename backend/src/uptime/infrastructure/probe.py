"""HTTP availability checks restricted to validated public addresses."""

import asyncio
import ipaddress
import socket
import ssl

import httpx


async def check_url(url: str) -> tuple[int | None, str | None]:
    """Return the first response status or a stable failure category."""
    try:
        async with asyncio.timeout(10):
            target = httpx.URL(url)
            if target.scheme not in {"http", "https"} or target.userinfo:
                return None, "address"
            host = target.raw_host.decode()
            answers = await asyncio.get_running_loop().getaddrinfo(
                host,
                target.port or (443 if target.scheme == "https" else 80),
                type=socket.SOCK_STREAM,
            )
            addresses = [ipaddress.ip_address(answer[4][0]) for answer in answers]
            if not addresses or any(
                not ip.is_global or ip.is_multicast or ip.is_reserved
                for ip in addresses
            ):
                return None, "address"
            # A fresh client isolates TLS sessions for different names sharing a public IP.
            async with httpx.AsyncClient(trust_env=False, timeout=None) as client:
                async with client.stream(
                    "GET",
                    target.copy_with(host=str(addresses[0])),
                    headers={"Host": target.netloc.decode()},
                    extensions={"sni_hostname": host},
                ) as response:
                    return response.status_code, None
    except TimeoutError:
        return None, "timeout"
    except socket.gaierror:
        return None, "dns"
    except httpx.RequestError as exc:
        cause = exc
        while cause:
            if isinstance(cause, ssl.SSLError):
                return None, "tls"
            cause = cause.__cause__
        return None, "connection"
    except (ValueError, httpx.InvalidURL):
        return None, "address"
