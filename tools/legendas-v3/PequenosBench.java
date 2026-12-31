package io.github.gabrielxyz404.gabiflix.audiosync;

import java.util.*;
import java.util.concurrent.*;

/**
 * Bancada dos desvios PEQUENOS (menos de 1,1 s) e do desvio GRADUAL, pelo fluxo completo do leitor (V3Bench.afterV4), com o motor como está e com as duas regras desligadas.
 * Cada filme tem a sua antecedência normal da legenda sobre a fala (120 a 400 ms, sorteada) e cada fala treme ~80 ms: uma legenda certa não mede 0.
 * Por cenário: quantas vezes mexeu, o maior erro que fica no filme (mediana e pior, em ms) e quantas ficaram PIORES do que estavam (> 100 ms).
 * Uso: PequenosBench [sementes=20] [primeira=1] [parte do nome do cenário]    Sai com erro se alguma ficar pior do que estava por mais de 250 ms.
 */
public class PequenosBench {
    interface Off { double at(double t); }
    static final long DUR = V3Bench.DUR;

    static double[] run(long seed, Off off, boolean on, double noise, long pos) throws Exception {
        Random r = new Random(seed * 7919);
        Cue[] truth = V3Bench.gen(seed);
        final double dev = 120 + r.nextDouble() * 280 - V3Bench.LEAD;
        V3Bench.Sub s = new V3Bench.Sub();
        s.cues = new Cue[truth.length]; s.truthIdx = new int[truth.length];
        for (int i = 0; i < truth.length; i++) {
            Cue c = truth[i];
            double o = off.at(c.startMs) + r.nextGaussian() * 80;
            s.cues[i] = new Cue(Math.round(c.startMs - o), Math.round(c.endMs - o), c.chars, c.speech);
            s.truthIdx[i] = i;
        }
        V3Bench.TRUTH.set(new V3Bench.Sub() {{ cues = truth; }});
        AudioAligner.Params P = new AudioAligner.Params();
        if (!on) { P.smallMoveMs = 0; P.slowDrift = false; }
        final Decision[] dec = new Decision[1];
        ArrayList<Window> heard = new ArrayList<>();
        Random wr = new Random(seed);
        V3Bench.WinFn wf = (st, ln, i, q) -> V3Bench.win(truth, st, ln, wr, noise, 1, dev);
        P.posMs = pos;
        Result res = AudioSyncSession.analyzeNear(s.cues, DUR, V3Bench.LEN, pos, 300_000, (st, ln, i, tot) -> { Window w = wf.at(st, ln, i, wr); heard.add(w); return w; }, P, () -> false, null, false, (er, n, two) -> {}, null, new AudioSyncSession.NearStats());
        dec[0] = NearFlow.finish(s.cues, res, DUR, pos, 0, P, heard.toArray(new Window[0]), new ArrayList<>(), V3Bench.LEN, V3Bench.NEAR_SPAN, (st, ln) -> { Window w = wf.at(st, ln, 99, wr); heard.add(w); return w; }, null).dec;
        Decision d = dec[0];
        double e0 = 0, e1 = 0;
        for (double t = 60_000; t < DUR - 60_000; t += 60_000) {
            double sub = t - off.at(t), got = d.kind != Decision.FIX ? sub : d.pieces != null ? Decision.retime(d.pieces, Math.round(sub)) : d.scale * sub + d.offsetMs;
            e0 = Math.max(e0, Math.abs(sub - t)); e1 = Math.max(e1, Math.abs(got - t));
        }
        return new double[]{d.kind == Decision.FIX ? 1 : 0, e0, e1, d.kind == Decision.REFUSED ? 1 : 0};
    }

    public static void main(String[] a) throws Exception {
        int seeds = a.length > 0 ? Integer.parseInt(a[0]) : 20;
        long first = a.length > 1 ? Long.parseLong(a[1]) : 1;
        LinkedHashMap<String, Off> sc = new LinkedHashMap<>();
        for (int o : new int[]{0, 150, 250, 400, 600, 800, 1000, 1080}) { sc.put("atraso +" + o, t -> o); if (o > 0) sc.put("atraso -" + o, t -> -o); }
        for (int g : new int[]{600, 1000, 1500, 2500}) { sc.put("gradual " + g + " ms no filme", t -> 400 - g * t / DUR); sc.put("gradual -" + g + " ms no filme", t -> -200 + g * t / DUR); }
        for (int g : new int[]{500, 800, 1500}) sc.put("salto de " + g + " ms a meio", t -> t < DUR * 0.5 ? 0 : g);
        sc.put("dois saltos de 600 ms", t -> t < DUR * 0.33 ? 400 : t < DUR * 0.66 ? -200 : -800);
        if (a.length > 2) sc.keySet().removeIf(k -> !k.contains(a[2]));
        ExecutorService ex = Executors.newFixedThreadPool(Math.max(1, Runtime.getRuntime().availableProcessors()));
        int bad = 0;
        System.out.printf("%-30s | %-40s | %-40s%n", seeds + " filmes: mexeu/recusou; erro mediana/pior; piores", "ANTES", "DEPOIS");
        for (Map.Entry<String, Off> e : sc.entrySet()) {
            StringBuilder line = new StringBuilder(String.format("%-30s", e.getKey()));
            for (boolean on : new boolean[]{false, true}) {
                ArrayList<Future<double[]>> fs = new ArrayList<>();
                for (long s = first; s < first + seeds; s++) { final long q = s; fs.add(ex.submit(() -> run(q, e.getValue(), on, q % 2 == 0 ? 0.12 : 0.25, q % 3 == 0 ? 1_800_000 : 60_000))); }
                int mv = 0, rf = 0, w = 0; double[] er = new double[seeds]; int k = 0;
                for (Future<double[]> f : fs) { double[] v = f.get(); mv += v[0]; rf += v[3]; er[k++] = v[2]; if (v[2] > v[1] + 100) w++; if (on && v[2] > v[1] + 250) bad++; }
                Arrays.sort(er);
                line.append(String.format(" | %2d/%2d  %4.0f/%4.0f  piores %d%14s", mv, rf, er[seeds / 2], er[seeds - 1], w, ""));
            }
            System.out.println(line);
        }
        ex.shutdown();
        System.out.println(bad == 0 ? "OK: nenhuma ficou pior por mais de 250 ms" : "FALHA: " + bad + " ficaram piores por mais de 250 ms");
        if (bad > 0) System.exit(1);
    }
}
