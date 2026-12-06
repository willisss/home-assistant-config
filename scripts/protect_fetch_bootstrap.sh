#!/bin/sh
set -eu

# ------------------------------------------------------------
# UniFi Protect bootstrap fetch + map builder (HAOS-safe)
#
# Outputs:
#   /config/protect_bootstrap.json
#   /config/protect_camera_id_map.json    (camera.id -> camera.name)
#   /config/protect_camera_mac_map.json   (camera.mac(no colons) -> camera.name)
#   /config/protect_zone_map.json         (zone.id -> zone.name; motion + smart detect)
# ------------------------------------------------------------

HOST="https://dmp.willisss.com"
USER="testapi"
PASS="$(cat /config/.secrets/protect_password)"  # kept out of git

BOOT="/config/protect_bootstrap.json"

# ------------------------------------------------------------
# Login -> cookie jar
# ------------------------------------------------------------
curl -sk -c /config/protect_cookies.txt \
  -X POST -H 'Content-Type: application/x-www-form-urlencoded' \
  --data-urlencode "username=${USER}" \
  --data-urlencode "password=${PASS}" \
  --data-urlencode "remember=true" \
  "${HOST}/api/auth/login" >/dev/null

# ------------------------------------------------------------
# Bootstrap -> file
# ------------------------------------------------------------
curl -sk -b /config/protect_cookies.txt \
  -H 'Accept: application/json' \
  "${HOST}/proxy/protect/api/bootstrap" \
  > "${BOOT}"

# ------------------------------------------------------------
# Build SMALL mapping files using jq (HAOS-safe)
# ------------------------------------------------------------

# camera.id -> name (force key to string)
jq '
  { cameras:
      ( .cameras
        | map(select(.id != null and .name != null))
        | map({ ((.id|tostring)): .name })
        | add // {}
      )
  }
' "${BOOT}" > /config/protect_camera_id_map.json

# camera.mac (no colons) -> name
jq '
  { cameras:
      ( .cameras
        | map(select(.mac != null and .name != null))
        | map({
            ( (.mac | tostring | ascii_upcase | gsub("[:\\-]"; "")) ): .name
          })
        | add // {}
      )
  }
' "${BOOT}" > /config/protect_camera_mac_map.json

# zone.id -> zone.name (motion + smart detect) (force key to string)
# ------------------------------------------------------------
# Zones map: zones[camera_id][zone_id] = zone_name
# ------------------------------------------------------------
jq '
  {
    zones:
      (
        .cameras
        | map({
            ((.id | tostring)):
              (
                (
                  ((.motionZones // []) + (.smartDetectZones // []))
                  | map(select(.id != null and .name != null))
                  | map({ ((.id | tostring)): .name })
                  | add // {}
                )
              )
          })
        | add // {}
      )
  }
' "${BOOT}" > /config/protect_zone_map.json

# ------------------------------------------------------------
# Zones map keyed by CAMERA MAC (no colons):
# zones_by_mac[MAC][zone_id] = zone_name
# ------------------------------------------------------------
jq '
  {
    zones:
      (
        .cameras
        | map({
            ((.mac | tostring | ascii_upcase | gsub("[:\\-]"; ""))):
              (
                (
                  ((.motionZones // []) + (.smartDetectZones // []))
                  | map(select(.id != null and .name != null))
                  | map({ ((.id | tostring)): .name })
                  | add // {}
                )
              )
          })
        | add // {}
      )
  }
' "${BOOT}" > /config/protect_zone_map_by_mac.json

# ------------------------------------------------------------
# Crossing lines map: lines[camera_id][line_id] = line_name
# ------------------------------------------------------------
jq '
  {
    lines:
      (
        .cameras
        | map({
            ((.id | tostring)):
              (
                (
                  (.smartDetectLines // [])
                  | map(select(.id != null and .name != null))
                  | map({ ((.id | tostring)): .name })
                  | add // {}
                )
              )
          })
        | add // {}
      )
  }
' "${BOOT}" > /config/protect_crossing_line_map.json

# ------------------------------------------------------------
# Crossing lines map by CAMERA MAC (no colons):
# lines_by_mac[MAC][line_id] = line_name
# ------------------------------------------------------------
jq '
  {
    lines:
      (
        .cameras
        | map({
            ((.mac | tostring | ascii_upcase | gsub("[:\\-]"; ""))):
              (
                (
                  (.smartDetectLines // [])
                  | map(select(.id != null and .name != null))
                  | map({ ((.id | tostring)): .name })
                  | add // {}
                )
              )
          })
        | add // {}
      )
  }
' "${BOOT}" > /config/protect_crossing_line_map_by_mac.json
