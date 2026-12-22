async function openDiscContentsModal(device) {
    const modal = document.getElementById('disc-contents-modal');
    const body = document.getElementById('disc-contents-body');
    const badge = document.getElementById('contents-summary-badge');

    document.getElementById('contents-device-label').textContent = device;
    badge.textContent = '';
    body.innerHTML = `<p class="contents-status-msg">${tr('modal_contents_loading', 'Чтение оглавления диска...')}</p>`;
    modal.style.display = 'flex';

    try {
        const res = await fetch(`/api/drives/contents?device=${encodeURIComponent(device)}`);
        const data = await res.json();
        if (!res.ok) {
            body.innerHTML = `<p class="contents-status-msg">${tr('err_prefix', 'Ошибка')}: ${data.detail || res.statusText}</p>`;
            return;
        }

        const entries = data.entries || [];
        if (entries.length === 0) {
            body.innerHTML = `<p class="contents-status-msg">${tr('modal_contents_empty', 'На диске не найдено файлов')}</p>`;
            return;
        }

        const filesCount = entries.filter(e => !e.is_dir).length;
        const dirsCount = entries.filter(e => e.is_dir).length;
        badge.textContent = `${tr('modal_contents_dirs', 'Папок')}: ${dirsCount} | ${tr('modal_contents_files', 'Файлов')}: ${filesCount}`;

        body.innerHTML = `
            <table class="contents-table">
                <thead>
                    <tr>
                        <th>${tr('col_name', 'Путь / Имя')}</th>
                        <th class="col-size-right">${tr('col_size', 'Размер')}</th>
                    </tr>
                </thead>
                <tbody>
                    ${entries.map(item => `
                        <tr>
                            <td>
                                ${item.is_dir
                                    ? `<span class="contents-dir-name">📁 ${item.path}</span>`
                                    : `<span>📄 ${item.path}</span>`
                                }
                            </td>
                            <td class="col-size">${item.is_dir ? '—' : formatBytes(item.size_bytes)}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;
    } catch (e) {
        body.innerHTML = `<p class="contents-status-msg">${tr('err_net', 'Сетевая ошибка')}: ${e.message}</p>`;
    }
}

function closeDiscContentsModal() {
    document.getElementById('disc-contents-modal').style.display = 'none';
}
