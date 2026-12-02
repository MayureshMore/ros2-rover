#!/usr/bin/env bash
# Print the USB ID and port path of each serial device plugged into this
# machine, in the forms scripts/pi/setup.sh takes in .env:
#   ROVER_ESP32_USB_ID / ROVER_LIDAR_USB_ID       vendor:product[:serial]
#   ROVER_ESP32_USB_PATH / ROVER_LIDAR_USB_PATH   the port's udev ID_PATH
# The path is only needed when two devices show the same ID, which happens
# when both use the same USB chip and it has no serial (or the same one). It
# names the physical port, so each device must then stay in its port.
set -euo pipefail
shopt -s nullglob

ids=()
vps=()
for dev in /dev/ttyUSB* /dev/ttyACM*; do
  props="$(udevadm info --query=property --name="${dev}")"
  vendor="$(sed -n 's/^ID_VENDOR_ID=//p' <<<"${props}")"
  product="$(sed -n 's/^ID_MODEL_ID=//p' <<<"${props}")"
  serial="$(sed -n 's/^ID_SERIAL_SHORT=//p' <<<"${props}")"
  path="$(sed -n 's/^ID_PATH=//p' <<<"${props}")"
  model="$(sed -n 's/^ID_MODEL=//p' <<<"${props}")"
  id="${vendor}:${product}"
  note=''
  if [ -n "${serial}" ]; then
    # The characters setup.sh accepts, which are the ones udev keeps.
    if [[ "${serial}" =~ ^[A-Za-z0-9#+.:=@_-]+$ ]]; then
      id+=":${serial}"
    else
      note="  serial '${serial}' can't be used; set the path instead"
    fi
  fi
  ids+=("${id}")
  vps+=("${vendor}:${product}")
  echo "${dev}  id ${id}  path ${path:-none}  (${model:-unknown model})${note}"
done
if [ "${#ids[@]}" -eq 0 ]; then
  echo 'No /dev/ttyUSB* or /dev/ttyACM* devices. Plug one in and run this again.'
  exit 0
fi
# A rule without a serial matches every device with that vendor:product, so
# devices that share one are told apart only if each has its own serial.
shared=()
for vp in $(printf '%s\n' "${vps[@]}" | sort -u); do
  same=()
  for i in "${!vps[@]}"; do
    if [ "${vps[i]}" = "${vp}" ]; then
      same+=("${ids[i]}")
    fi
  done
  [ "${#same[@]}" -gt 1 ] || continue
  distinct="$(printf '%s\n' "${same[@]}" | sort -u | wc -l)"
  if [ "${distinct}" -lt "${#same[@]}" ] || printf '%s\n' "${same[@]}" | grep -qx "${vp}"; then
    shared+=("${vp}")
  fi
done
if [ "${#shared[@]}" -gt 0 ]; then
  echo
  echo "Devices with USB ID ${shared[*]} can't be told apart by serial. Set the"
  echo '*_USB_PATH settings as well as the IDs, and keep each device in the port'
  echo 'it is in now.'
fi
