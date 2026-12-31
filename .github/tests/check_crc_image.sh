#!/usr/bin/env bash
# Checks of the CRC image built by this workflow run (test harness only).
# All containers run with the network off.
# Usage: check_crc_image.sh IMAGE
set -uo pipefail
image=$1
here=$(cd "$(dirname "$0")" && pwd)
out=${RUNNER_TEMP:-/tmp}/crc_check
mkdir -p "$out"
fail=0
pass() { echo "PASS  $*"; }
bad() { echo "FAIL  $*"; fail=1; }
run() { docker run --rm --network none "$image" "$@"; }

echo "== image $image"
arch=$(docker image inspect --format '{{.Os}}/{{.Architecture}}' "$image")
[ "$arch" = linux/amd64 ] && pass "platform $arch" || bad "platform $arch"
user="$(run id -un) $(run id -u)"
[ "$user" = "biouser 1001" ] && pass "runs as biouser (uid 1001), not root" || bad "user: $user"
echo "INFO  labels: $(docker image inspect --format '{{json .Config.Labels}}' "$image")"

echo "== licence notices (#57)"
L=/usr/local/share/licenses/crc
sums=$(run sha256sum "$L/CRC-LICENSE" "$L/MEME-COPYING")
echo "$sums"
echo "$sums" | grep -qx "dfaaf20a61c6a24a94a752e3e997b6277a734b75430282dcaf2120d0c5c7a8d6  $L/CRC-LICENSE" \
    && pass "CRC-LICENSE equals linlabcode/CRC LICENSE at commit 713d5090" || bad "CRC-LICENSE checksum"
echo "$sums" | grep -qx "ecf04a70ce5a5f5232d5e279af6f85ffca10d61b35d158ffb68b627c98bba373  $L/MEME-COPYING" \
    && pass "MEME-COPYING equals COPYING in meme-5.5.9.tar.gz" || bad "MEME-COPYING checksum"
run cmp "$L/CRC-LICENSE" /usr/local/lib/python3.8/site-packages/crc-2.0.0a1.dist-info/LICENSE \
    && pass "CRC-LICENSE equals the LICENSE inside the installed crc package" || bad "CRC-LICENSE differs from the crc package's LICENSE"

echo "== software: the probe used for the Round 3B image"
docker run --rm --network none -v "$here/probe.sh:/tmp/probe.sh:ro" "$image" bash /tmp/probe.sh > "$out/probe_ci.txt" 2>&1
cat "$out/probe_ci.txt"
python3 "$here/compare_probe.py" "$here/round3b_probe.txt" "$out/probe_ci.txt" || fail=1
commit=$(run python -c "import json; print(json.load(open('/usr/local/lib/python3.8/site-packages/crc-2.0.0a1.dist-info/direct_url.json'))['vcs_info']['commit_id'])")
[ "$commit" = 713d5090f4c1d1e0d0b407b28069f81142c5900a ] && pass "crc installed from commit $commit" || bad "crc commit: $commit"

echo "== executables"
run crc --help > "$out/help.txt" 2>&1 && head -1 "$out/help.txt" | grep -q '^usage: crc' \
    && pass "crc --help" || bad "crc --help"
run run_crc.sh > "$out/wrapper.txt" 2>&1 && head -1 "$out/wrapper.txt" | grep -q '^Usage: run_crc.sh' \
    && pass "run_crc.sh without arguments prints its usage" || bad "run_crc.sh usage"
# CRC on a tiny synthetic input (this runs fasta-get-markov and fimo too), once
# directly and once through the wrapper. Expected: the hashes from the Round 3B image.
for cmd in crc run_crc.sh; do
    o="$out/mini_$cmd"
    mkdir -p "$o" && chmod 777 "$o"
    docker run --rm --network none -e PYTHONHASHSEED=0 \
        -v "$here/crc_fixture:/data:ro" -v "$o:/out" "$image" \
        "$cmd" -e /data/SE_REGION_TO_GENE_symbols.txt -g HG38 -c /data/chroms \
        -s /data/subpeaks.bed -o /out/crc -n mini > "$o.log" 2>&1
    rc=$?
    (cd "$o" && find . -type f | LC_ALL=C sort | xargs sha256sum) > "$o.sha256"
    grep -E 'candidate TFs|FINISHED RUNNING CRC' "$o.log"
    if [ "$rc" = 0 ] && cmp -s "$o.sha256" "$here/crc_fixture/expected.sha256"; then
        pass "$cmd on the synthetic input: $(wc -l < "$o.sha256") output files byte-identical to the Round 3B image"
    else
        bad "$cmd on the synthetic input (exit $rc)"
        diff "$here/crc_fixture/expected.sha256" "$o.sha256" | head -30
        tail -20 "$o.log"
    fi
done
head -4 "$out/mini_crc/crc/mini_CLIQUE_SCORES_DEGREE.txt" 2>/dev/null

[ "$fail" = 0 ] && echo "ALL IMAGE CHECKS PASSED" || echo "SOME IMAGE CHECKS FAILED"
exit "$fail"
