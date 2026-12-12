import os
import re
import socket
import struct
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ENV_PATH)

raw_db_url = os.getenv("DATABASE_URL", "sqlite:///etbs.db")
database_url = re.sub(r"^postgres(ql)?:", "postgresql+psycopg:", raw_db_url)


def _resolve_a_record_via_dns(hostname: str, dns_server: str = "8.8.8.8", timeout: float = 2.0) -> str | None:
    """Resolve an IPv4 A record via a public DNS server when local DNS fails."""
    query_id = os.urandom(2)
    header = query_id + struct.pack(">HHHHH", 0x0100, 1, 0, 0, 0)
    qname = b"".join(bytes([len(part)]) + part.encode("ascii") for part in hostname.split(".")) + b"\x00"
    question = qname + struct.pack(">HH", 1, 1)  # QTYPE=A, QCLASS=IN

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(timeout)
        sock.sendto(header + question, (dns_server, 53))
        data, _ = sock.recvfrom(1024)

    if len(data) < 12 or data[:2] != query_id:
        return None

    _, _, qdcount, ancount, _, _ = struct.unpack(">HHHHHH", data[:12])
    offset = 12

    def _skip_name(buf: bytes, pos: int) -> int:
        while pos < len(buf):
            length = buf[pos]
            if length == 0:
                return pos + 1
            if (length & 0xC0) == 0xC0:
                return pos + 2
            pos += 1 + length
        return pos

    for _ in range(qdcount):
        offset = _skip_name(data, offset) + 4

    for _ in range(ancount):
        offset = _skip_name(data, offset)
        if offset + 10 > len(data):
            break
        rtype, rclass, _, rdlength = struct.unpack(">HHIH", data[offset : offset + 10])
        offset += 10
        if rtype == 1 and rclass == 1 and rdlength == 4 and offset + 4 <= len(data):
            return socket.inet_ntoa(data[offset : offset + 4])
        offset += rdlength

    return None


def _build_connect_args(url: str) -> dict:
    if url.startswith("sqlite"):
        return {"check_same_thread": False}

    parsed = urlparse(url)
    hostname = parsed.hostname
    port = parsed.port or 5432
    if not hostname:
        return {}

    try:
        socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
        return {}
    except socket.gaierror:
        for dns_server in ("8.8.8.8", "1.1.1.1"):
            try:
                ip = _resolve_a_record_via_dns(hostname, dns_server=dns_server)
                if ip:
                    return {"hostaddr": ip}
            except OSError:
                continue
    return {}


engine = create_engine(
    database_url,
    connect_args=_build_connect_args(database_url),
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def init_db() -> None:
    """Register all ORM models and create missing tables in the configured database."""
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

