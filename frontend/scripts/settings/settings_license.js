async function loadLicenseStatus() {
    const badge = document.getElementById('sys-lic-badge');
    const hwidEl = document.getElementById('sys-lic-hwid');
    const metaEl = document.getElementById('sys-lic-meta');
    const removeWrap = document.getElementById('lic-remove-wrap');

    try {
        const res = await fetch('/api/admin/system/license');
        if (!res.ok) return;
        const data = await res.json();

        if (hwidEl) hwidEl.textContent = data.hw_id || '—';

        if (data.is_licensed) {
            if (badge) {
                badge.textContent = `${data.edition} (${data.license_id})`;
                badge.style.backgroundColor = 'rgba(16, 185, 129, 0.18)';
                badge.style.color = '#10b981';
            }
            const expLabel = data.expires_at === 'perpetual'
                ? tr('sys_lic_perpetual', 'Бессрочная')
                : data.expires_at;
            const tagsHtml = (data.features || [])
                .map(f => `<span class="lic-feature-tag">${f}</span>`)
                .join('');

            if (metaEl) {
                metaEl.innerHTML = `
                    <div>${tr('sys_lic_org', 'Организация')}: <strong>${data.organization}</strong> (${data.customer_name}, ${data.email})</div>
                    <div>${tr('sys_lic_expires', 'Срок действия')}: <strong>${expLabel}</strong></div>
                    <div>${tr('sys_lic_features', 'Активные модули')}: ${tagsHtml || '—'}</div>
                `;
            }
            if (removeWrap) removeWrap.style.display = 'block';
        } else {
            if (badge) {
                badge.textContent = 'COMMUNITY (FREE)';
                badge.style.backgroundColor = 'rgba(59, 130, 246, 0.15)';
                badge.style.color = 'var(--accent)';
            }
            let html = `<div>${tr('sys_lic_free_desc', 'Активна базовая редакция. Для разблокировки AD/LDAP, настройки сети br0, SMB/NFS и брендинга загрузите файл лицензии.')}</div>`;
            if (data.error) {
                html += `<div class="lic-error-text">${tr('err_prefix', 'Ошибка')}: ${data.error}</div>`;
            }
            if (metaEl) metaEl.innerHTML = html;
            if (removeWrap) removeWrap.style.display = data.status === 'invalid' ? 'block' : 'none';
        }
    } catch (_) {}
}

function applyLicenseUiRestrictions(data) {
    const active = new Set(data?.is_licensed ? (data.features || []) : []);

    // 1. Сетевой мост br0 (network_br0)
    const netBtn = document.querySelector('button[onclick="saveNetworkBr0()"]');
    if (netBtn) {
        const allowNet = active.has('network_br0');
        netBtn.disabled = !allowNet;
        netBtn.title = allowNet ? '' : tr('sys_lic_locked_hint', 'Требуется лицензия (модуль network_br0)');
    }

    // 2. Active Directory / LDAP (ad_ldap)
    const adCheck = document.getElementById('cfg-domain-enabled');
    const ldapTestBtn = document.querySelector('button[onclick="testLdapConnection()"]');
    if (adCheck) {
        const allowAd = active.has('ad_ldap');
        adCheck.disabled = !allowAd;
        if (ldapTestBtn) ldapTestBtn.disabled = !allowAd;
    }

    // 3. Брендинг (branding)
    const brandTitleBtn = document.querySelector('button[onclick="saveBrandingTitle()"]');
    const brandLogoBtn = document.querySelector('button[onclick="uploadBrandingLogo()"]');
    const allowBrand = active.has('branding');
    if (brandTitleBtn) brandTitleBtn.disabled = !allowBrand;
    if (brandLogoBtn) brandLogoBtn.disabled = !allowBrand;
}

function copyServerHwid() {
    const val = document.getElementById('sys-lic-hwid')?.textContent || '';
    if (!val || val === '—') return;
    navigator.clipboard?.writeText(val);
    alert(`${tr('sys_lic_hwid_copied', 'Hardware ID скопирован в буфер обмена')}: ${val}`);
}

async function uploadLicenseFile() {
    const input = document.getElementById('lic-file-input');
    const file = input?.files?.[0];
    if (!file) {
        alert(tr('sys_lic_choose_file', 'Выберите файл лицензии (.lic)'));
        return;
    }

    const formData = new FormData();
    formData.append('file', file);

    try {
        const res = await fetch('/api/admin/system/license/upload', {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        alert(tr('sys_lic_activated', 'Лицензия успешно активирована!'));
        input.value = '';
        const span = document.getElementById('lic-file-name');
        if (span) span.textContent = tr('file_not_chosen', 'Файл не выбран');
        loadLicenseStatus();
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}

async function removeLicenseFile() {
    if (!confirm(tr('sys_lic_confirm_remove', 'Удалить файл лицензии и вернуться в редакцию Community?'))) {
        return;
    }
    try {
        const res = await fetch('/api/admin/system/license', { method: 'DELETE' });
        if (res.ok) {
            loadLicenseStatus();
        }
    } catch (_) {}
}

