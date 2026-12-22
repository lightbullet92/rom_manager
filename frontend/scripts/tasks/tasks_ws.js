let fallbackTimer = null;

function connectTasksWebSocket() {
    if (!window.AppWS) return;
    window.AppWS.subscribe({
        onOpen() {
            if (fallbackTimer) {
                clearInterval(fallbackTimer);
                fallbackTimer = null;
            }
        },
        onMessage(payload) {
            if (payload.type === 'task_update' && payload.data) {
                applySingleTaskUpdate(payload.data);
            }
        },
        onClose() {
            if (!fallbackTimer) {
                fallbackTimer = setInterval(loadTasks, 3000);
            }
        }
    });
}
