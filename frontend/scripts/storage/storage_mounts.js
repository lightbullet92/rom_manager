async function loadMounts() {
    const container = document.getElementById('mounts-container');
    try {
        const res = await fetch('/api/storage/mounts');
        const data = await res.json();
        const mounts = data.mounts || [];

        if (mounts.length === 0) {
            container.innerHTML = `<div class="card"><p class="storage-empty-msg">${tr('storage_no_mounts', 'Сетевые папки не настроены. Нажмите «+ Подключить шару» для добавления SMB или NFS.')}</p></div>`;
            return;
        }

        container.innerHTML = mounts.map(m => {
            const safeName = m.name.replace(/'/g, "\\'");
            const safeOwner = (m.owner || '').replace(/'/g, "\\'");
            const safeMp = m.mount_point.replace(/'/g, "\\'");
            return `
            <div class="card">
                <div class="mount-card-header">
                    <div>
                        <h3>${m.name} <small class="mount-proto-tag">[${m.protocol.toUpperCase()}]</small></h3>
                        <small class="mount-source-path">${m.source}</small><br>
                        <small class="mount-source-path">${tr('storage_owner_label', 'Владелец')}: <strong>${m.owner}</strong></small>
                    </div>
                    <span class="mount-badge ${m.is_mounted ? 'mount-badge-active' : 'mount-badge-inactive'}">
                        ${m.is_mounted ? tr('storage_mounted', 'Подключено') : tr('storage_unmounted', 'Отключено')}
                    </span>
                </div>
                <div class="mount-actions">
                    ${m.is_mounted
                        ? `<button class="btn-teal" onclick="browsePath('${safeMp}')">${tr('storage_open_folder', 'Открыть')}</button>
                           <button class="btn-secondary" onclick="toggleMount('${safeName}', '${safeOwner}', 'unmount')">${tr('storage_btn_unmount', 'Отключить')}</button>`
                        : `<button onclick="toggleMount('${safeName}', '${safeOwner}', 'mount')">${tr('storage_btn_mount', 'Подключить')}</button>`
                    }
                    <button class="btn-danger" onclick="deleteMount('${safeName}', '${safeOwner}')">${tr('btn_delete', 'Удалить')}</button>
                </div>
            </div>
        `;}).join('');
    } catch (e) {
        container.innerHTML = `<div class="card"><p class="storage-error-msg">${tr('err_prefix', 'Ошибка')}: ${e.message}</p></div>`;
    }
}
