[Unit]
Description={{APP_NAME}} Web Service
After=network.target

[Service]
Type=simple
User={{SERVICE_USER}}
Group={{SERVICE_USER}}
WorkingDirectory={{PROJECT_PATH}}
{{PROXY_ENV}}
ExecStart={{PROJECT_PATH}}/.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port {{INTERNAL_PORT}} --workers 1
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
