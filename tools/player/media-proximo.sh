#!/bin/bash
# Vídeo de 5 min com capítulo «Abertura» (5-60 s), legenda cuja conversa acaba aos 4:00 mas com uma linha de quem a fez aos 4:52, e a imagem do episódio.
# Uso: media-proximo.sh PASTA   (cria ok.mp4, film.srt e thumb.jpg para tools/player/episodios.py)
set -eu
D=$1; mkdir -p "$D"; cd "$D"
printf ';FFMETADATA1\n[CHAPTER]\nTIMEBASE=1/1000\nSTART=0\nEND=5000\ntitle=Início\n[CHAPTER]\nTIMEBASE=1/1000\nSTART=5000\nEND=60000\ntitle=Abertura\n[CHAPTER]\nTIMEBASE=1/1000\nSTART=60000\nEND=300000\ntitle=Episódio\n' > cap.txt
ffmpeg -loglevel error -y -f lavfi -i "color=c=0x24384a:size=1280x720:rate=24,noise=alls=12:allf=t" -f lavfi -i "sine=frequency=440:sample_rate=48000" -i cap.txt -map 0:v -map 1:a -map_metadata 2 -t 300 \
  -c:v libx264 -preset veryfast -pix_fmt yuv420p -b:v 900k -g 24 -c:a aac -f matroska -reserve_index_space 200k ok.mp4   # Matroska com nome .mp4: é onde a TV lê os capítulos
ffmpeg -loglevel error -y -f lavfi -i "gradients=s=780x438:c0=0xc2703d:c1=0x2b1d3a:duration=1" -frames:v 1 thumb.jpg
python3 - <<'P'
def t(s): return '%02d:%02d:%02d,000' % (s // 3600, s // 60 % 60, s % 60)
f = ['Não sei se ele vem hoje.', 'Fica aqui, já volto.', 'Quem é que te disse isso?', 'Temos de falar com a tua irmã.', 'Está bem, vamos embora.']
l = [(s, s + 2, f[i % 5]) for i, s in enumerate(range(62, 239, 3))] + [(292, 296, 'Legendas: equipa de prova\nwww.exemplo.com')]
open('film.srt', 'w', encoding='utf-8').write(''.join('%d\n%s --> %s\n%s\n\n' % (i + 1, t(a), t(b), x) for i, (a, b, x) in enumerate(l)))
P
# dois «episódios» de 12 min só com ruído diferente e a mesma abertura de 40 s: aos 60 s no primeiro, aos 180 s no segundo
if [ "${SO:-}" = arranque ]; then
  J='aevalsrc=0.3*sin(2*PI*t*(300+200*sin(3*t)+150*sin(7.3*t)))+0.2*sin(2*PI*t*(700+300*sin(1.7*t)))|0:s=16000:d=40'
  J="${J%|0*}:s=16000:d=40"
  for e in "1 60 11" "2 180 22"; do set -- $e
    ffmpeg -loglevel error -y -f lavfi -i "color=c=0x24384a:size=320x180:rate=5" -f lavfi -i "anoisesrc=r=16000:a=0.2:c=pink:seed=$3:d=$2" -f lavfi -i "$J" -f lavfi -i "anoisesrc=r=16000:a=0.2:c=brown:seed=$3$3:d=$((680 - $2))" \
      -filter_complex "[1:a][2:a][3:a]concat=n=3:v=0:a=1[a]" -map 0:v -map "[a]" -t 720 -c:v libx264 -preset ultrafast -g 5 -c:a aac -b:a 48k ab$1.mkv
  done
fi
ls -l
