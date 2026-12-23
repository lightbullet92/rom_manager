async function loadBrandingSettings() {
    try {
        const res = await fetch('/api/admin/system/branding');
        if (!res.ok) return;
        const data = await res.json();
        const titleInput = document.getElementById('brand-app-title');
        const previewImg = document.getElementById('brand-logo-preview');
        if (titleInput && data.app_title) titleInput.value = data.app_title;
        if (previewImg && data.logo_url) previewImg.src = data.logo_url;
    } catch (_) {}
}

async function saveBrandingTitle() {
    const title = (document.getElementById('brand-app-title')?.value || '').trim();
    if (!title) {
        alert(tr('sys_brand_empty_title', 'Введите название приложения'));
        return;
    }

    try {
        const res = await fetch('/api/admin/system/branding/title', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ app_title: title })
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        window.location.reload();
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}

async function uploadBrandingLogo() {
    const input = document.getElementById('brand-logo-input');
    const file = input?.files?.[0];
    if (!file) {
        alert(tr('sys_brand_choose_logo', 'Выберите файл логотипа (PNG, SVG, JPG, WEBP)'));
        return;
    }

    const formData = new FormData();
    formData.append('file', file);

    try {
        const res = await fetch('/api/admin/system/branding/logo', {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        window.location.reload();
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}

async function resetBrandingDefaults() {
    if (!confirm(tr('sys_brand_confirm_reset', 'Сбросить название и логотип на значения по умолчанию?'))) {
        return;
    }
    try {
        const res = await fetch('/api/admin/system/branding/reset', { method: 'POST' });
        if (res.ok) {
            window.location.reload();
        }
    } catch (_) {}
}
