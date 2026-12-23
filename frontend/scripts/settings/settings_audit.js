async function loadAuditLogs() {
    const tbody = document.getElementById('audit-tbody');
    if (!tbody) return;

    try {
        const res = await fetch('/api/admin/audit?limit=100');
        if (!res.ok) return;
        const data = await res.json();
        const logs = data.logs || [];

        if (logs.length === 0) {
            tbody.innerHTML = `<tr><td colspan="6" class="audit-meta-cell">${tr('audit_empty', 'Записи аудита отсутствуют')}</td></tr>`;
            return;
        }

        tbody.innerHTML = logs.map(item => `
            <tr>
                <td class="audit-meta-cell">${item.created_at || item.timestamp || item.time || '—'}</td>
                <td><strong>${item.username}</strong></td>
                <td><span class="audit-action-tag">${item.action}</span></td>
                <td>${item.target || '—'}</td>
                <td>${item.details || '—'}</td>
                <td class="audit-meta-cell">${item.ip_address || '—'}</td>
            </tr>
        `).join('');
    } catch (_) {}
}

async function clearAuditLogs() {
    if (!confirm(tr('confirm_clear_audit', 'Очистить весь журнал аудита действий?'))) return;
    try {
        const res = await fetch('/api/admin/audit', { method: 'DELETE' });
        if (!res.ok) return;
        loadAuditLogs();
    } catch (_) {}
}
