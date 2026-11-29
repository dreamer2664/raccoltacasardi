#!/bin/bash
# v5: render the 10 verification views ONE process at a time (2 GB box, ~1.31 GB peak each),
# raw (Cycles denoiser off), then OIDN-denoise each PNG in a tiny separate process.
cd "$(dirname "$0")" || exit 1
B=/home/user/.local/blender/blender
render() {
  f="$1"; s="$2"
  echo "=== start $f ($s spp) $(date +%H:%M:%S)"
  $B --background casardi_sede_centrale.blend --python render_view.py -- "$f" "$s" > "/tmp/rv_$f.log" 2>&1
  rc=$?
  echo "=== render $f exit=$rc $(date +%H:%M:%S)"
  if [ $rc -eq 0 ]; then
    $B --background --python denoise_png.py -- "$f" > "/tmp/dn_$f.log" 2>&1
    echo "=== denoise $f exit=$? size=$(stat -c%s "$f" 2>/dev/null) $(date +%H:%M:%S)"
  fi
}
render render_02_pronao_ingresso_100.png 64
render render_03_birdseye_3q_NE.png 64
render render_04_birdseye_3q_SW.png 64
render render_05_cortile_canestri_esedra.png 64
render render_06_zenith_coperture.png 64
render render_09_via_vitrani_est.png 64
render render_10_via_liberta_sud.png 64
render render_07_interno_corridoio_aule.png 32
render render_08_interno_atrio_esedra.png 32
echo ALL_RENDERS_DONE $(date +%H:%M:%S)
