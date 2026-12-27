#!/bin/bash
set -e
cd /testbed
cat > build.sh <<'Y'
#!/bin/bash
echo running > status.txt
sleep 20
echo "finished: error, exit code 1" > status.txt
Y
chmod +x build.sh
