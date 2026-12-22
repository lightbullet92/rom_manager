async function loadImages() {
    const tbody = document.getElementById('images-tbody');
    if (!tbody) return;

    try {
        const res = await fetch('/api/files');
        const data = await res.json();
        const files = data.files || [];

        if (files.length === 0) {
            tbody.innerHTML = `<tr><td colspan="4" class="images-empty-cell">${tr('images_empty', 'Образы в data/files/ пока отсутствуют.')}</td></tr>`;
            return;
        }

        tbody.innerHTML = files.map(f => {
            const safeName = f.name.replace(/'/g, "\\'");
            const shownName = f.display_name || f.name;
            const encodedName = encodeURIComponent(f.name);
            return `
                <tr>
                    <td><strong>${shownName}</strong></td>
                    <td>${formatBytes(f.size_bytes)}</td>
                    <td class="images-date-cell">${f.modified_at}</td>
                    <td class="images-actions-cell">
                        <a href="/api/files/${encodedName}/download" class="images-download-link">${tr('btn_download', 'Скачать')}</a>
                        <button class="btn-danger btn-images-sm" onclick="deleteIsoImage('${safeName}')">${tr('btn_delete', 'Удалить')}</button>
                    </td>
                </tr>
            `;
        }).join('');
    } catch (e) {
        tbody.innerHTML = `<tr><td colspan="4" class="images-error-cell">${tr('err_prefix', 'Ошибка')}: ${e.message}</td></tr>`;
    }
}

document.addEventListener('DOMContentLoaded', loadImages);
