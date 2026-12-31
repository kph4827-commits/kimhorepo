"""Fail-closed IPv4 ingress policy for the local Kimho pairing gateway.

Application-layer filter: the OS still accepts the TCP handshake. Exact IP
allowlisting narrows reachability, but never replaces TLS/device signatures.
"""
from __future__ import annotations
from dataclasses import dataclass
from ipaddress import IPv4Address, IPv4Network
import threading
import time

PRIVATE_LAN = tuple(IPv4Network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))

def private_ipv4(value):
    if not isinstance(value,str):
        raise ValueError("Expected a literal private IPv4 address")
    try: ip=IPv4Address(value)
    except (ValueError,TypeError) as exc:raise ValueError("Expected a literal private IPv4 address") from exc
    if not (ip.is_loopback or any(ip in net for net in PRIVATE_LAN)):
        raise ValueError("Public, wildcard, link-local and non-IPv4 addresses are forbidden")
    return ip

@dataclass(frozen=True)
class IngressPolicy:
    bind:IPv4Address
    peer:IPv4Address

    @classmethod
    def create(cls,host,allowed_peer=None):
        bind=private_ipv4(host)
        if bind.is_loopback:
            peer=bind if allowed_peer is None else private_ipv4(allowed_peer)
            if peer!=bind:raise ValueError("Loopback mode permits only its exact local address")
        else:
            if allowed_peer is None:
                raise ValueError("LAN mode requires the exact registered phone IPv4")
            peer=private_ipv4(allowed_peer)
            if peer.is_loopback or peer==bind:
                raise ValueError("LAN mode requires a separate private phone IPv4")
        return cls(bind,peer)

    def allows(self,address):
        # Use the TCP peer only; never consult forwarded/client headers.
        try:
            return isinstance(address,tuple) and len(address)==2 and IPv4Address(address[0])==self.peer
        except (ValueError,TypeError):return False

class ConnectionLimiter:
    """One fixed token bucket plus counters, independent of attacker IP count."""
    def __init__(self,burst=24,rate=4.0,clock=time.monotonic):
        if (type(burst) is not int or not 1<=burst<=256 or type(rate) not in (int,float)
            or not 0<rate<=64):
            raise ValueError("Invalid firewall connection budget")
        self._burst=burst;self._rate=float(rate);self._clock=clock
        self._tokens=float(burst);self._last=clock();self._lock=threading.Lock()
        self._counts={"accepted":0,"peer_blocked":0,"rate_blocked":0,"capacity_blocked":0,"tls_failed":0,"auth_failed":0,"invalid_request":0,"request_deadline":0}

    def record(self,event):
        with self._lock:self._counts[event]+=1

    def admit(self):
        with self._lock:
            now=self._clock()
            self._tokens=min(self._burst,self._tokens+max(0.0,now-self._last)*self._rate);self._last=now
            if self._tokens<1:
                self._counts["rate_blocked"]+=1;return False
            self._tokens-=1;return True

    def snapshot(self):
        with self._lock:return dict(self._counts)
