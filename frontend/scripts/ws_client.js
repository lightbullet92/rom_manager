(function () {
    let socket = null;
    let reconnectTimer = null;
    const listeners = [];

    function updateWsIndicator(state) {
        const dot = document.getElementById('ws-status-dot');
        const label = document.getElementById('ws-status-text');
        if (!dot || !label) return;

        dot.classList.remove('online', 'connecting', 'offline');

        if (state === 'online') {
            dot.classList.add('online');
            label.textContent = tr('ws_status_online', 'Live: подключено');
        } else if (state === 'connecting') {
            dot.classList.add('connecting');
            label.textContent = tr('ws_status_connecting', 'Live: подключение...');
        } else {
            dot.classList.add('offline');
            label.textContent = tr('ws_status_offline', 'Live: офлайн');
        }
    }

    function connect() {
        // Не подключаемся на странице логина, где нет авторизованной сессии
        if (!document.getElementById('ws-status-indicator')) return;

        updateWsIndicator('connecting');
        const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${proto}//${window.location.host}/ws/events`;

        socket = new WebSocket(wsUrl);

        socket.onopen = () => {
            updateWsIndicator('online');
            listeners.forEach(fn => {
                if (typeof fn.onOpen === 'function') fn.onOpen();
            });
        };

        socket.onmessage = (event) => {
            try {
                const payload = JSON.parse(event.data);
                listeners.forEach(fn => {
                    if (typeof fn.onMessage === 'function') fn.onMessage(payload);
                });
            } catch (err) {
                console.error('WS parse error:', err);
            }
        };

        socket.onclose = () => {
            updateWsIndicator('offline');
            listeners.forEach(fn => {
                if (typeof fn.onClose === 'function') fn.onClose();
            });
            clearTimeout(reconnectTimer);
            reconnectTimer = setTimeout(connect, 3000);
        };

        socket.onerror = () => {
            if (socket) socket.close();
        };
    }

    window.AppWS = {
        subscribe(handler) {
            listeners.push(handler);
        },
        isConnected() {
            return socket && socket.readyState === WebSocket.OPEN;
        }
    };

    document.addEventListener('DOMContentLoaded', connect);
})();
