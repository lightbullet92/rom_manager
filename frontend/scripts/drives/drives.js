let drivesFallbackTimer = null;

function renderDrivesList(drives) {
    const container = document.getElementById('drives-container');
    if (!container) return;

    if (!drives || drives.length === 0) {
        container.innerHTML = `
            <div class="card">
                <h3>${tr('drives_not_found', 'Приводы не найдены')}</h3>
                <p class="drives-empty-desc">${tr('drives_no_dev', 'Устройства /dev/sr* в системе не обнаружены.')}</p>
            </div>`;
        return;
    }

    container.innerHTML = drives.map(d => {
        let badgeText = tr('status_empty', 'Пусто');
        let badgeClass = 'drive-badge-empty';

        if (d.is_busy) {
            badgeText = tr('status_busy', 'Занят');
            badgeClass = 'drive-badge-busy';
        } else if (d.has_disc && d.is_blank) {
            badgeText = tr('status_blank_disc', 'Чистый диск');
            badgeClass = 'drive-badge-disc';
        } else if (d.has_disc) {
            badgeText = tr('status_disc_in', 'Диск вставлен');
            badgeClass = 'drive-badge-disc';
        }

        const title = [d.vendor, d.model].filter(Boolean).join(' ');
        const safeLabel = (d.label || '').replace(/'/g, "\\'");
        const hasRecordedData = d.has_disc && !d.is_blank;

        let metaHtml = `<p>${tr('drives_insert_hint', 'Вставьте чистый CD/DVD для записи или диск с данными для чтения')}</p>`;
        if (d.has_disc && d.is_blank) {
            metaHtml = `<p>${tr('drives_blank_hint', 'Чистый носитель готов к записи ISO-образа')}</p>`;
        } else if (d.has_disc) {
            metaHtml = `
                <p>${tr('drives_label', 'Метка')}: <strong class="drive-label-value">${d.label || tr('drives_no_label', 'Без названия')}</strong></p>
                <p>${tr('drives_fs', 'ФС')}: ${d.fstype || tr('drives_unknown', 'Неизвестно')} | ${tr('drives_size', 'Размер')}: ${formatBytes(d.size_bytes)}</p>
            `;
        }

        return `
            <div class="card">
                <div class="drive-card-header">
                    <div>
                        <h3>${title}</h3>
                        <small class="drive-device-path">${d.path}</small>
                    </div>
                    <span class="drive-badge ${badgeClass}">${badgeText}</span>
                </div>

                <div class="drive-meta">${metaHtml}</div>

                <div class="drive-actions">
                    <button ${d.is_busy ? 'disabled' : ''} onclick="driveAction('eject', '${d.path}')">${tr('btn_eject', 'Извлечь')}</button>
                    <button class="btn-secondary" ${d.is_busy ? 'disabled' : ''} onclick="driveAction('load', '${d.path}')">${tr('btn_load', 'Закрыть')}</button>
                    ${!d.is_busy ? `<button onclick="openBurnModal('${d.path}')">${tr('btn_burn', 'Записать ISO')}</button>` : ''}
                    ${hasRecordedData && !d.is_busy ? `<button class="btn-secondary" onclick="openDiscContentsModal('${d.path}')">${tr('btn_contents', 'Содержимое')}</button>` : ''}
                    ${hasRecordedData && !d.is_busy ? `<button class="btn-teal" onclick="ripDisc('${d.path}', '${safeLabel}')">${tr('btn_rip', 'Снять ISO')}</button>` : ''}
                    ${hasRecordedData && !d.is_busy ? `<button class="btn-secondary" onclick="verifyDiscChecksum('${d.path}')">${tr('btn_verify_hash', 'Хеш диска')}</button>` : ''}
                    ${!d.is_busy ? `<button class="btn-danger" onclick="openEraseModal('${d.path}')">${tr('btn_erase', 'Очистить RW')}</button>` : ''}
                </div>
            </div>
        `;
    }).join('');
}

async function loadDrives() {
    const container = document.getElementById('drives-container');
    try {
        const res = await fetch('/api/drives');
        const data = await res.json();
        renderDrivesList(data.drives || []);
    } catch (e) {
        if (container) {
            container.innerHTML = `<div class="card"><h3>${tr('err_prefix', 'Ошибка')}</h3><p>${e.message}</p></div>`;
        }
    }
}

function connectDrivesWebSocket() {
    if (!window.AppWS) return;
    window.AppWS.subscribe({
        onOpen() {
            if (drivesFallbackTimer) {
                clearInterval(drivesFallbackTimer);
                drivesFallbackTimer = null;
            }
        },
        onMessage(payload) {
            if (payload.type === 'drives_update' && payload.data && Array.isArray(payload.data.drives)) {
                renderDrivesList(payload.data.drives);
            }
        },
        onClose() {
            if (!drivesFallbackTimer) {
                drivesFallbackTimer = setInterval(loadDrives, 5000);
            }
        }
    });
}

document.addEventListener('DOMContentLoaded', () => {
    loadDrives();
    connectDrivesWebSocket();
});
