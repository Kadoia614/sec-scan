#!/bin/bash

rsync -av --exclude 'secmatrix_data/' --exclude '.git/' /path/to/matrix/* root@SERVER_IP:/u01/secmatrix/

ssh root@SERVER_IP << 'EOF'
#!/bin/bash
cd /u01/secmatrix/
docker compose up -d --build
EOF
