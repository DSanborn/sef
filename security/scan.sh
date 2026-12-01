#!/bin/sh
# Run in an isolated release job with pinned tools and a preloaded current Trivy DB.
set -eu
: "${RELEASE_IMAGE:?Set the immutable release image reference}"
: "${LICENSE_POLICY:?Set a reviewed CycloneDX license policy file}"
case "$RELEASE_IMAGE" in *@sha256:*) ;; *) echo "Expected immutable image digest" >&2; exit 2 ;; esac
mkdir -p .ci-out
gitleaks dir --redact --no-banner .
bandit -q -r sef_core
trivy fs --exit-code 1 --severity HIGH,CRITICAL --scanners vuln,misconfig,secret .
trivy image --exit-code 1 --severity HIGH,CRITICAL "$RELEASE_IMAGE"
syft "$RELEASE_IMAGE" -o cyclonedx-json=.ci-out/image.cdx.json
python3 security/check_licenses.py .ci-out/image.cdx.json "$LICENSE_POLICY"
sha256sum .ci-out/image.cdx.json
