#!/bin/sh
# Runs the same requests the TA will use during the demo.
# Connect the laptop to the CN-TeamNN Wi-Fi first.

HOST=http://192.168.4.1

echo "== GET /api/status";        curl -i $HOST/api/status;                     echo
echo "== POST led on";            curl -i -X POST -H "Content-Type: application/json" -d '{"state":"on"}'  $HOST/api/led; echo
echo "== POST led off";           curl -i -X POST -H "Content-Type: application/json" -d '{"state":"off"}' $HOST/api/led; echo
echo "== POST bad body (400)";    curl -i -X POST -H "Content-Type: application/json" -d 'hello'          $HOST/api/led; echo
echo "== Unknown path (404)";     curl -i $HOST/nothing-here;                   echo
echo "== GET /api/clients";       curl -i $HOST/api/clients;                    echo

# Latency: 10 runs of GET /api/status
echo "== Latency (s), 10 runs"
for i in 1 2 3 4 5 6 7 8 9 10; do
  curl -o /dev/null -s -w "%{time_total}\n" $HOST/api/status
done
