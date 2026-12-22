function toggleDomainFields() {
    const enabled = document.getElementById('cfg-domain-enabled')?.checked;
    const wrap = document.getElementById('domain-fields-wrap');
    if (wrap) {
        wrap.style.display = enabled ? 'block' : 'none';
    }
}

async function loadAuthSettings() {
    try {
        const res = await fetch('/api/admin/settings');
        if (!res.ok) return;
        const data = await res.json();

        document.getElementById('cfg-allow-reg').checked = Boolean(data.allow_local_registration);
        document.getElementById('cfg-session-ttl').value = data.session_ttl_hours || 24;

        const dom = data.domain || {};
        document.getElementById('cfg-domain-enabled').checked = Boolean(dom.enabled);
        document.getElementById('cfg-ldap-url').value = dom.ldap_url || '';
        document.getElementById('cfg-domain-name').value = dom.domain_name || '';
        document.getElementById('cfg-admin-group').value = dom.admin_group || '';
        document.getElementById('cfg-base-dn').value = dom.base_dn || '';
        document.getElementById('cfg-use-ssl').checked = Boolean(dom.use_ssl);
        toggleDomainFields();
    } catch (_) {}
}

async function saveAuthSettings() {
    const payload = {
        allow_local_registration: document.getElementById('cfg-allow-reg').checked,
        session_ttl_hours: parseInt(document.getElementById('cfg-session-ttl').value, 10) || 24,
        domain_enabled: document.getElementById('cfg-domain-enabled').checked,
        ldap_url: document.getElementById('cfg-ldap-url').value.trim(),
        domain_name: document.getElementById('cfg-domain-name').value.trim(),
        admin_group: document.getElementById('cfg-admin-group').value.trim(),
        base_dn: document.getElementById('cfg-base-dn').value.trim(),
        use_ssl: document.getElementById('cfg-use-ssl').checked
    };

    try {
        const res = await fetch('/api/admin/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        alert(tr('settings_saved_ok', 'Настройки успешно сохранены!'));
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}

async function testLdapConnection() {
    const ldapUrl = document.getElementById('cfg-ldap-url').value.trim();
    const useSsl = document.getElementById('cfg-use-ssl').checked;
    if (!ldapUrl) {
        alert(tr('alert_enter_ldap', 'Введите адрес контроллера домена (LDAP URL)'));
        return;
    }

    try {
        const res = await fetch('/api/admin/settings/test-ldap', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ldap_url: ldapUrl, use_ssl: useSsl })
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        alert(data.message || 'OK');
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}
