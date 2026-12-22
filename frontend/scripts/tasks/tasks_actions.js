async function cancelTask(id) {
    if (!confirm(tr('confirm_cancel_task', 'Прервать выполнение задачи?'))) return;
    try {
        const res = await fetch(`/api/tasks/${id}/cancel`, { method: 'POST' });
        if (!res.ok) {
            const err = await res.json();
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (err.detail || res.statusText));
        }
        await loadTasks();
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}

async function clearHistory() {
    try {
        const res = await fetch('/api/tasks/history', { method: 'DELETE' });
        if (!res.ok) {
            const err = await res.json();
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (err.detail || res.statusText));
            return;
        }
        await loadTasks();
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}
