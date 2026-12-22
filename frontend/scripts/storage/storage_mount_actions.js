async function toggleMount(name, owner, action) {
    try {
        const res = await fetch(`/api/storage/mounts/${encodeURIComponent(name)}/${action}?owner=${encodeURIComponent(owner)}`, { method: 'POST' });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        await loadMounts();
        browsePath(window.storageCurrentPath);
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}

async function deleteMount(name, owner) {
    if (!confirm(`${tr('confirm_unmount_delete', 'Отключить и удалить конфигурацию сетевой папки')} "${name}" (${owner})?`)) return;
    try {
        const res = await fetch(`/api/storage/mounts/${encodeURIComponent(name)}?owner=${encodeURIComponent(owner)}`, { method: 'DELETE' });
        if (!res.ok) {
            const data = await res.json();
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        await loadMounts();
        browsePath('mounts');
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}
