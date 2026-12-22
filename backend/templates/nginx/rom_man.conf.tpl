server {
    listen {{PORT}};
    server_name {{DOMAIN}};

    client_max_body_size 50G;

    location /styles/ {
        alias {{PROJECT_PATH}}/frontend/styles/;
    }

    location /scripts/ {
        alias {{PROJECT_PATH}}/frontend/scripts/;
    }

    location /locales/ {
        alias {{PROJECT_PATH}}/frontend/locales/;
    }

    location /img/ {
        alias {{PROJECT_PATH}}/data/img/;
    }

    location /ws/ {
        proxy_pass http://127.0.0.1:{{INTERNAL_PORT}};
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 86400;
    }

    location / {
        proxy_pass http://127.0.0.1:{{INTERNAL_PORT}};
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_request_buffering off;
        proxy_read_timeout 3600;
    }
}
