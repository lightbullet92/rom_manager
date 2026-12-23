async function checkAppUpdates(fetchRemote = false) {
    const verBadge = document.getElementById('sys-upd-version');
    const infoEl = document.getElementById('sys-upd-git-info');
    const logEl = document.getElementById('sys-upd-changelog');
    const applyBtn = document.getElementById('btn-apply-git-update');
    const checkBtn = document.getElementById('btn-check-updates');

    if (checkBtn && fetchRemote) checkBtn.disabled = true;

    try {
        const res = await fetch(`/api/admin/system/update/status?fetch=${fetchRemote ? 'true' : 'false'}`);
        if (!res.ok) return;
        const data = await res.json();

        if (verBadge) {
            const commitPart = data.commit ? ` (${data.branch || 'main'} @ ${data.commit})` : '';
            verBadge.textContent = `v${data.version}${commitPart}`;
        }

        if (!data.is_git) {
            if (infoEl) infoEl.textContent = tr('sys_upd_no_git', 'Git-репозиторий не инициализирован. Доступно офлайн-обновление через .tar.gz.');
            return;
        }

        if (data.git_error) {
            if (infoEl) infoEl.textContent = `${tr('err_prefix', 'Ошибка')}: ${data.git_error}`;
            return;
        }

        if (fetchRemote) {
            if (data.updates_available > 0) {
                infoEl.textContent = `${tr('sys_upd_found', 'Доступно новых коммитов')}: ${data.updates_available}`;
                if (logEl && Array.isArray(data.changelog) && data.changelog.length > 0) {
                    logEl.innerHTML = data.changelog.map(line => `<div>• ${line}</div>`).join('');
                    logEl.style.display = 'block';
                }
                if (applyBtn) applyBtn.style.display = 'inline-block';
            } else {
                infoEl.textContent = tr('sys_upd_up_to_date', 'Установлена актуальная версия из репозитория.');
                if (logEl) logEl.style.display = 'none';
                if (applyBtn) applyBtn.style.display = 'none';
            }
        }
    } catch (_) {
    } finally {
        if (checkBtn) checkBtn.disabled = false;
    }
}

async function applyGitAppUpdate() {
    if (!confirm(tr('sys_upd_confirm_git', 'Загрузить обновления из Git-репозитория и перезапустить службу ROM Manager?'))) {
        return;
    }
    const btn = document.getElementById('btn-apply-git-update');
    if (btn) btn.disabled = true;

    try {
        const res = await fetch('/api/admin/system/update/git', { method: 'POST' });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            if (btn) btn.disabled = false;
            return;
        }
        alert(tr('sys_upd_done_reload', 'Обновление успешно установлено! Страница перезагрузится через несколько секунд.'));
        setTimeout(() => window.location.reload(), 3500);
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
        if (btn) btn.disabled = false;
    }
}

async function uploadTarAppUpdate() {
    const input = document.getElementById('upd-tar-input');
    const file = input?.files?.[0];
    if (!file) {
        alert(tr('sys_upd_choose_tar', 'Выберите файл релиза (.tar.gz)'));
        return;
    }

    if (!confirm(tr('sys_upd_confirm_tar', 'Установить обновление из архива и перезапустить службу ROM Manager?'))) {
        return;
    }

    const formData = new FormData();
    formData.append('file', file);

    const btn = document.getElementById('btn-upload-tar-update');
    if (btn) btn.disabled = true;

    try {
        const res = await fetch('/api/admin/system/update/upload', {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        alert(tr('sys_upd_done_reload', 'Обновление успешно установлено! Страница перезагрузится через несколько секунд.'));
        setTimeout(() => window.location.reload(), 3500);
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    } finally {
        if (btn) btn.disabled = false;
    }
}
