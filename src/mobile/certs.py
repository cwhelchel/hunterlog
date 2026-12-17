import datetime
import ipaddress
import os
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
import logging as L

from fs import DataFile

cert = DataFile("cert.pem", sub_dir="certs")
key = DataFile("key.pem", sub_dir="certs")
log = L.getLogger(__name__)


def hl_create_certs(lan_ip) -> tuple[str, str]:
    """Return paths to an existing or newly generated certificate and key.

    The generated self-signed certificate is valid for localhost and, when
    provided, the LAN IP address.

    Args:
        cert_path: Path where the certificate is stored.
        key_path: Path where the private key is stored.
        lan_ip: Optional LAN IPv4 address to include in the certificate.

    Returns:
        A tuple containing the certificate path and private key path.
    """
    return _get_or_create_cert(cert.full_path, key.full_path, lan_ip)


def _get_or_create_cert(
    cert_path="cert.pem",
    key_path="key.pem",
    lan_ip=None
) -> tuple[str, str]:
    """Return paths to an existing or newly generated certificate and key.

    The generated self-signed certificate is valid for localhost and, when
    provided, the LAN IP address.

    Args:
        cert_path: Path where the certificate is stored.
        key_path: Path where the private key is stored.
        lan_ip: Optional LAN IPv4 address to include in the certificate.

    Returns:
        A tuple containing the certificate path and private key path.
    """
    if os.path.exists(cert_path) and os.path.exists(key_path):
        return (cert_path, key_path)

    log.info(f'generating certs for HL {cert_path} {key_path}')

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    subject = issuer = x509.Name(
        [x509.NameAttribute(NameOID.COMMON_NAME, "localhost")]
    )

    san_list = [
        x509.DNSName("localhost"),
        x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")),
    ]
    if lan_ip:
        san_list.append(x509.IPAddress(ipaddress.IPv4Address(lan_ip)))

    # todo add dns for future tailscale magicdns integration a la POTACAT

    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + datetime.timedelta(days=365))
        .add_extension(
            x509.SubjectAlternativeName(san_list),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )

    log.debug(f'writing key to {key_path}')

    with open(key_path, "wb") as f:
        f.write(
            key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.TraditionalOpenSSL,
                encryption_algorithm=serialization.NoEncryption(),
            )
        )

    log.debug(f'writing cert to {cert_path}')

    with open(cert_path, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))

    return (cert_path, key_path)
