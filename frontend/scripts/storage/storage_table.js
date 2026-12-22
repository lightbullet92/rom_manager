function renderStorageTable(entries, currentPath) {
    if (!entries || entries.length === 0) {
        return `<p class="storage-empty-msg">${tr('storage_empty_dir', 'Папка пуста')}</p>`;
    }

    const pathParts = currentPath.split('/');
    const isProtectedRootItem =
        (pathParts[0] === 'mounts' && pathParts.length <= 2) ||
        (pathParts[0] === 'files' && pathParts.length <= 1);

    const rowsHtml = entries.map(item => {
        const safePath = item.path.replace(/'/g, "\\'");
        const safeName = item.name.replace(/'/g, "\\'");
        const safeAttr = item.path.replace(/"/g, "&quot;");
        const safeTitle = item.name.replace(/"/g, "&quot;");

        return `
            <tr>
                <td class="storage-check-cell">
                    <input type="checkbox" class="storage-row-check storage-item-checkbox" data-path="${safeAttr}" onchange="toggleStorageItemSelect('${safePath}', this.checked)">
                </td>
                <td class="storage-name-cell" title="${safeTitle}">
                    ${item.is_dir
                        ? `<a href="#" class="storage-dir-link" onclick="event.preventDefault(); browsePath('${safePath}')">📁 ${item.name}</a>`
                        : `<span>📄 ${item.name}</span>`
                    }
                </td>
                <td class="storage-meta-cell">
                    ${item.is_dir ? '—' : formatBytes(item.size_bytes)}
                </td>
                <td class="storage-meta-cell">${item.modified_at}</td>
                <td class="storage-actions-cell">
                    ${item.is_dir
                        ? `<button class="btn-storage-sm btn-storage-teal" onclick="packFolderToIso('${safePath}', '${safeName}')">${tr('storage_pack_iso', 'В ISO')}</button>`
                        : `<a href="/api/storage/download?path=${encodeURIComponent(item.path)}" class="storage-download-link">${tr('btn_download', 'Скачать')}</a>`
                    }
                    ${!item.is_dir
                        ? `<button class="btn-secondary btn-storage-sm" onclick="calculateFileChecksum('${safePath}', '${safeName}')">${tr('storage_hash_btn', 'Хеш')}</button>`
                        : ''
                    }
                    ${item.is_archive
                        ? `<button class="btn-storage-sm btn-storage-teal" onclick="extractArchiveItem('${safePath}', '${safeName}')">${tr('storage_extract_btn', 'Распаковать')}</button>`
                        : ''
                    }
                    <button class="btn-secondary btn-storage-sm" onclick="openArchiveModal('${safePath}', '${safeName}')">${tr('storage_archive_btn', 'Архив')}</button>
                    ${item.is_iso
                        ? `<button class="btn-storage-sm" onclick="openStorageBurnModal('${safePath}', '${safeName}')">${tr('storage_burn_btn', 'Записать')}</button>`
                        : ''
                    }
                    ${item.is_iso && currentPath.startsWith('mounts')
                        ? `<button class="btn-secondary btn-storage-sm" onclick="copyIsoToFiles('${safePath}')">${tr('storage_copy_iso', 'В образы')}</button>`
                        : ''
                    }
                    ${!isProtectedRootItem
                        ? `<button class="btn-secondary btn-storage-sm" onclick="renameStorageItem('${safePath}', '${safeName}')">${tr('storage_rename_btn', 'Переименовать')}</button>
                           <button class="btn-danger btn-storage-sm" onclick="deleteStorageItem('${safePath}', '${safeName}')">${tr('btn_delete', 'Удалить')}</button>`
                        : ''
                    }
                </td>
            </tr>
        `;
    }).join('');

    return `
        <table class="storage-table">
            <thead>
                <tr>
                    <th class="col-check">
                        <input type="checkbox" class="storage-row-check" onchange="toggleSelectAllStorage(this)" title="${tr('storage_select_all', 'Выделить всё')}">
                    </th>
                    <th class="col-name">${tr('col_name', 'Имя файла')}</th>
                    <th class="col-size">${tr('col_size', 'Размер')}</th>
                    <th class="col-modified">${tr('col_modified', 'Дата изменения')}</th>
                    <th class="col-actions-right">${tr('col_actions', 'Действия')}</th>
                </tr>
            </thead>
            <tbody>${rowsHtml}</tbody>
        </table>
    `;
}
