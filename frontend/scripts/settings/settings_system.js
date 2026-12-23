function formatUptime(sec) {
    const days = Math.floor(sec / 86400);
    const hrs = Math.floor((sec % 86400) / 3600);
    const mins = Math.floor((sec % 3600) / 60);
    const dStr = tr('unit_days', 'д');
    const hStr = tr('unit_hours', 'ч');
    const mStr = tr('unit_mins', 'м');
    if (days > 0) return `${days}${dStr} ${hrs}${hStr} ${mins}${mStr}`;
    return `${hrs}${hStr} ${mins}${mStr}`;
}

function toggleStaticNetFields() {
    const mode = document.getElementById('net-br0-mode')?.value || 'dhcp';
    const box = document.getElementById('net-static-fields');
    if (box) {
        box.style.display = mode === 'static' ? 'block' : 'none';
    }
}

async function loadSystemStatus() {
    try {
        const res = await fetch('/api/admin/system/status');
        if (!res.ok) return;
        const data = await res.json();

        document.getElementById('sys-uptime').textContent = formatUptime(data.uptime_sec || 0);
        document.getElementById('sys-hostname').textContent = `${data.hostname} (${data.server_time})`;

        const load = Array.isArray(data.load_avg) ? data.load_avg :[0, 0, 0];
        document.getElementById('sys-cpu').textContent = `${load[0]} / ${load[1]} / ${load[2]}`;
        document.getElementById('sys-cores').textContent = `${tr('sys_cores_prefix', 'Ядер CPU')}: ${data.cpu_count}`;

        const mem = data.memory || { total: 0, used: 0 };
        const ramPct = mem.total > 0 ? Math.min(100, Math.round((mem.used / mem.total) * 100)) : 0;
        document.getElementById('sys-ram').textContent = `${formatBytes(mem.used)} / ${formatBytes(mem.total)} (${ramPct}%)`;
        document.getElementById('sys-ram-bar').style.width = `${ramPct}%`;

        const disk = data.disk || { total: 0, used: 0, free: 0, files_dir_bytes: 0, tmp_dir_bytes: 0 };
        const diskPct = disk.total > 0 ? Math.min(100, Math.round((disk.used / disk.total) * 100)) : 0;
        document.getElementById('sys-disk').textContent = `${formatBytes(disk.free)} ${tr('sys_free_label', 'свободно')}`;
        document.getElementById('sys-disk-bar').style.width = `${diskPct}%`;
        document.getElementById('sys-disk-sub').textContent = `ISO: ${formatBytes(disk.files_dir_bytes)} | TMP: ${formatBytes(disk.tmp_dir_bytes)}`;

        const net = data.network || {};
        const rt = net.runtime || {};
        const badge = document.getElementById('sys-net-runtime');
        if (badge) {
            badge.textContent = rt.ipv4 ? `br0: ${rt.ipv4}/${rt.prefix || '24'} (GW: ${rt.gateway || '—'})` : 'br0: offline';
        }

        const cfg = net.config || {};
        const detectedPorts = Array.isArray(cfg.available_interfaces) ? cfg.available_interfaces.join(' ') : 'enp3s0';
        document.getElementById('net-br0-mode').value = cfg.mode || 'dhcp';
        document.getElementById('net-br0-ports').value = cfg.bridge_ports || detectedPorts;
        document.getElementById('net-br0-ports').placeholder = detectedPorts;
        document.getElementById('net-br0-ip').value = cfg.address || '';
        document.getElementById('net-br0-mask').value = cfg.netmask || '255.255.255.0';
        document.getElementById('net-br0-gw').value = cfg.gateway || '';
        document.getElementById('net-br0-dns').value = cfg.dns_nameservers || '';
        toggleStaticNetFields();
    } catch (_) {}
}

async function saveNetworkBr0() {
    const payload = {
        mode: document.getElementById('net-br0-mode').value,
        bridge_ports: document.getElementById('net-br0-ports').value.trim(),
        address: document.getElementById('net-br0-ip').value.trim(),
        netmask: document.getElementById('net-br0-mask').value.trim(),
        gateway: document.getElementById('net-br0-gw').value.trim(),
        dns_nameservers: document.getElementById('net-br0-dns').value.trim()
    };

    if (!confirm(tr('sys_net_confirm', 'Применить новые настройки сетевого моста br0? Соединение может прерваться на несколько секунд.'))) {
        return;
    }

    try {
        const res = await fetch('/api/admin/system/network', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }

        alert(tr('sys_net_applied', 'Конфигурация br0 сохранена и применяется.'));
        if (data.mode === 'static' && data.new_ip) {
            const portPart = window.location.port ? `:${window.location.port}` : '';
            setTimeout(() => {
                window.location.href = `${window.location.protocol}//${data.new_ip}${portPart}/settings`;
            }, 3500);
        } else {
            setTimeout(loadSystemStatus, 3000);
        }
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}

async function cleanupTmpDir() {
    try {
        const res = await fetch('/api/admin/system/cleanup-tmp', { method: 'POST' });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        alert(`${tr('sys_cleanup_done', 'Временные файлы очищены. Удалено объектов')}: ${data.removed_items}`);
        loadSystemStatus();
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}

async function triggerSystemPower(action) {
    const labels = {
        restart_service: tr('sys_confirm_restart_svc', 'Перезапустить службу ROM Manager?'),
        reboot: tr('sys_confirm_reboot', 'Перезагрузить физический сервер? Все текущие задачи будут прерваны.'),
        poweroff: tr('sys_confirm_poweroff', 'Выключить питание сервера?')
    };
    if (!confirm(labels[action] || action)) return;

    try {
        const res = await fetch(`/api/admin/system/power/${action}`, { method: 'POST' });
        const data = await res.json();
        if (!res.ok) {
            alert(`${tr('err_prefix', 'Ошибка')}: ` + (data.detail || res.statusText));
            return;
        }
        alert(tr('sys_power_scheduled', 'Команда принята сервером.'));
        if (action === 'restart_service') {
            setTimeout(() => window.location.reload(), 3000);
        }
    } catch (e) {
        alert(`${tr('err_net', 'Сетевая ошибка')}: ` + e.message);
    }
}
