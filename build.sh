#!/bin/bash

rsync -av --exclude 'secmatrix_data/' --exclude '.git/' --exclude 'backend/secmatrix/migrations/' ~/Desktop/SecMatrix/* root@SERVER_IP:/u01/secmatrix/

ssh root@SERVER_IP << 'EOF'
#!/bin/bash
cd /u01/secmatrix/
docker compose up -d --build
EOF
