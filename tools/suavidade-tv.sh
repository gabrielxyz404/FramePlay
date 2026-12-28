mkdir -p out; sleep 20; export SO_INICIO=1 TECLAS=keyevent ABERTURA=0; P=io.github.gabrielxyz404.gabiflix
for v in base novo base novo; do
  python3 novo/tools/tv-fluidez-teste/medir.py apks/$v.apk $v out 2>&1 | tail -25 | sed "s/^/$v /"
  adb shell am start -n $P/.tv.TvHomeActivity --ez gfPerf true --ez gfTestHomeContinue true; sleep 14; adb shell input keyevent RIGHT; sleep 3
  adb shell "screenrecord --time-limit 9 --bit-rate 12000000 /sdcard/$v.mp4 & sleep 2; input keyevent RIGHT; sleep 2; input keyevent RIGHT; sleep 2; input keyevent RIGHT; wait"; adb pull /sdcard/$v.mp4 out/ ; adb exec-out screencap -p > out/$v.png
  adb logcat -d | grep -aE "FATAL|AndroidRuntime" | tail -5
done; ls -la out
