#!/bin/bash
# post1.sh ID "photo index list" LEASE CAPFILE -> publishes one product post with photos on اختياراتك
ID=$1; IDX=$2; L=$3; CAP=$4
N=0; for i in $IDX; do N=$((N+1)); done
tools cloud_browser navigate --lease-id $L --tab-id 1 --url "https://business.facebook.com/latest/composer?asset_id=1390383867495866" >/dev/null 2>&1
sleep 8
tools cloud_browser execute-js --lease-id $L --tab-id 1 --script 'const old=document.getElementById("stagein"); if(old) old.remove(); const inp=document.createElement("input"); inp.type="file"; inp.id="stagein"; inp.accept="image/*"; inp.setAttribute("aria-label","stagein uploader"); inp.style.cssText="position:fixed;left:2px;top:2px;width:14px;height:14px;z-index:2147483647;background:#fff"; document.body.appendChild(inp); return "ok";' >/dev/null 2>&1
sleep 1
R=$(tools cloud_browser find --lease-id $L --tab-id 1 --query "stagein uploader" --json 2>/dev/null | jq -r '[.[]|select((.text//"")|test("stagein"))][0].ref // empty')
for i in $IDX; do tools cloud_browser upload-file --lease-id $L --tab-id 1 --ref "$R" --file-path /tmp/postimgs/g${ID}_$i.jpg --json >/dev/null 2>&1; done
tools cloud_browser click-at --lease-id $L --tab-id 1 --x 1087 --y 288 --css-pixels >/dev/null 2>&1
sleep 3
for k in $(seq 0 $((N-1))); do tools cloud_browser click-at --lease-id $L --tab-id 1 --x 444 --y $((80+43*k)) >/dev/null 2>&1; done
tools cloud_browser click-at --lease-id $L --tab-id 1 --x 809 --y $((80+43*N+17)) >/dev/null 2>&1
sleep 20
M=$(tools cloud_browser execute-js --lease-id $L --tab-id 1 --script 'return [...document.body.innerText.matchAll(/(\d+) x (\d+)/g)].length' 2>&1 | head -1)
echo "media=$M"
JSQ='return [...document.body.innerText.matchAll(/(\d+) x (\d+)/g)].length'
if [ -z "$M" ] || [ "$M" = "0" ]; then sleep 10; M=$(tools cloud_browser execute-js --lease-id $L --tab-id 1 --script "$JSQ" 2>&1 | head -1); echo "media_retry=$M"; fi
if [ -z "$M" ] || [ "$M" = "0" ]; then echo "ABORT: no media attached"; exit 1; fi
TB=$(tools cloud_browser find --lease-id $L --tab-id 1 --query "post text box" --json 2>/dev/null | jq -r '[.[]|select((.text//"")|test("اكتب في مربع"))][0].ref // empty')
tools cloud_browser form-input --lease-id $L --tab-id 1 --ref "$TB" --value-file "$CAP" >/dev/null 2>&1
sleep 3
echo "capcheck=$(tools cloud_browser execute-js --lease-id $L --tab-id 1 --script "return document.body.innerText.includes('p/${ID}/')" 2>&1 | head -1)"
PB=$(tools cloud_browser find --lease-id $L --tab-id 1 --query "publish post button" --json 2>/dev/null | jq -r '[.[]|select((.text//"")=="نشر")][0].ref // empty')
tools cloud_browser click --lease-id $L --ref "$PB" >/dev/null 2>&1
sleep 14
echo "posted=$(tools cloud_browser execute-js --lease-id $L --tab-id 1 --script 'return document.body.innerText.includes("تم نشر")' 2>&1 | head -1)"
