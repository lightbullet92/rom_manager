import asyncio
import ssl
from typing import Any, Dict

from ldap3 import Connection, NONE, SUBTREE, Server, Tls
from ldap3.core.exceptions import LDAPException
from ldap3.utils.conv import escape_filter_chars

from backend.modules.auth.auth_config import load_auth_config

def _create_ldap_server(ldap_url: str, use_ssl: bool) -> Server:
    tls_cfg = Tls(validate=ssl.CERT_NONE) if use_ssl else None
    return Server(
        ldap_url,
        use_ssl=use_ssl,
        tls=tls_cfg,
        get_info=NONE,
        connect_timeout=5,
    )

def _check_user_in_admin_group(
    conn: Connection,
    sam_account: str,
    base_dn: str,
    admin_group: str,
) -> bool:
    """Проверяет, входит ли пользователь в заданную группу AD (включая вложенные группы)."""
    if not base_dn or not admin_group:
        return False

    safe_user = escape_filter_chars(sam_account)
    safe_group = escape_filter_chars(admin_group)

    # 1. Ищем DN самой группы по её имени (CN или sAMAccountName)
    group_filter = f"(&(objectClass=group)(|(cn={safe_group})(sAMAccountName={safe_group})))"
    if not conn.search(search_base=base_dn, search_filter=group_filter, search_scope=SUBTREE, attributes=["distinguishedName"]):
        return False

    group_dn = str(conn.entries[0].distinguishedName)
    safe_group_dn = escape_filter_chars(group_dn)

    # 2. Проверяем членство пользователя с учётом вложенных групп (OID 1.2.840.113556.1.4.1941)
    user_filter = (
        f"(&(objectCategory=person)(objectClass=user)"
        f"(sAMAccountName={safe_user})"
        f"(memberOf:1.2.840.113556.1.4.1941:={safe_group_dn}))"
    )
    return bool(conn.search(search_base=base_dn, search_filter=user_filter, search_scope=SUBTREE, attributes=["cn"]))

def _ldap_bind_sync(username: str, password: str, domain_cfg: Dict[str, Any]) -> tuple[bool, str, str]:
    """Синхронная проверка логина/пароля в AD через LDAP bind и определение роли по группе."""
    ldap_url = domain_cfg.get("ldap_url", "").strip()
    domain_name = domain_cfg.get("domain_name", "").strip()
    base_dn = domain_cfg.get("base_dn", "").strip()
    admin_group = domain_cfg.get("admin_group", "").strip()
    use_ssl = bool(domain_cfg.get("use_ssl", False))

    if not ldap_url:
        return False, "user", "Не настроен адрес LDAP-сервера"

    clean_user = username.strip()
    if "@" not in clean_user and "\\" not in clean_user and domain_name:
        bind_user = f"{clean_user}@{domain_name}"
        sam_account = clean_user
    else:
        bind_user = clean_user
        sam_account = clean_user.split("@")[0].split("\\")[-1]

    try:
        server = _create_ldap_server(ldap_url, use_ssl)
        conn = Connection(server, user=bind_user, password=password, auto_bind=True)

        role = "user"
        if admin_group and base_dn:
            if _check_user_in_admin_group(conn, sam_account, base_dn, admin_group):
                role = "admin"

        conn.unbind()
        return True, role, ""
    except LDAPException as e:
        return False, "user", f"Ошибка доменной аутентификации: {e}"
    except Exception as e:
        return False, "user", f"Сервер домена недоступен: {e}"

async def authenticate_domain_user(username: str, password: str) -> tuple[bool, str, str]:
    """Асинхронная обертка для проверки доменного пользователя и его роли без записи в БД."""
    cfg = load_auth_config()
    domain_cfg = cfg.get("domain", {})
    if not domain_cfg.get("enabled", False):
        return False, "user", "Вход через домен отключен в настройках"

    return await asyncio.to_thread(_ldap_bind_sync, username, password, domain_cfg)

async def test_ldap_connection(domain_cfg: Dict[str, Any]) -> tuple[bool, str]:
    """Проверяет сетевую доступность и ответ LDAP-сервера."""
    ldap_url = str(domain_cfg.get("ldap_url", "")).strip()
    use_ssl = bool(domain_cfg.get("use_ssl", False))
    if not ldap_url:
        return False, "Не указан адрес LDAP-сервера"

    def _ping_sync() -> tuple[bool, str]:
        try:
            server = _create_ldap_server(ldap_url, use_ssl)
            conn = Connection(server, auto_bind=False)
            conn.open()
            if conn.closed:
                return False, "Не удалось установить соединение с контроллером домена"
            conn.unbind()
            return True, "Соединение с LDAP-сервером успешно установлено"
        except Exception as e:
            return False, f"Ошибка подключения: {e}"

    return await asyncio.to_thread(_ping_sync)

authenticate_ldap_user = authenticate_domain_user
