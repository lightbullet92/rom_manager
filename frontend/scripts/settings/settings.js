document.addEventListener('DOMContentLoaded', () => {
    loadAuthSettings();
    loadLocalUsers();
    loadAuditLogs();
    loadSystemStatus();
    checkAppUpdates(false);
    loadLicenseStatus();
});
