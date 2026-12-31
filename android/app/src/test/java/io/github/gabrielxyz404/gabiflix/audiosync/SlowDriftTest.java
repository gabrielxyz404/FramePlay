package io.github.gabrielxyz404.gabiflix.audiosync;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/** Desvio gradual: repetição de dois relatórios reais (Mac, episódio de 3898 s): a legenda ia de +0,4 s a -0,7 s ao longo do episódio e o motor recusava ("janelas discordam"). */
public class SlowDriftTest {
    private static final long DUR = 3_898_000L;

    private static Result.Win win(double centerS, double delayMs, double ncc, double second, double z, boolean confident) {
        Result.Win w = new Result.Win();
        w.centerMs = centerS * 1000.0;
        w.startMs = Math.round(w.centerMs - 30_000);
        w.delayMs = delayMs;
        w.ncc = ncc;
        w.second = second;
        w.z = z;
        w.speech = true;
        w.confident = confident;
        return w;
    }

    private static Result.Win[] first() {
        return new Result.Win[] {
            win(186, 408, 0.73, 0.66, 3.0, false), win(510, 335, 0.80, 0.55, 5.7, true), win(760, 289, 0.72, 0.51, 6.7, true), win(3495, -730, 0.44, 0.30, 5.0, true),
            win(1965, 78, 0.58, 0.49, 3.4, true), win(2690, -492, 0.70, 0.55, 5.6, true), win(1440, 84, 0.49, 0.38, 3.0, true), win(3060, -454, 0.67, 0.37, 7.5, true),
            win(2520, -221, 0.68, 0.57, 4.3, true), win(925, 110, 0.66, 0.46, 4.0, true),
        };
    }

    private static Result.Win[] second() {
        return new Result.Win[] {
            win(3495, -730, 0.44, 0.30, 5.0, true), win(1375, 88, 0.64, 0.33, 6.8, true), win(3565, -701, 0.65, 0.53, 4.0, true), win(2600, -387, 0.61, 0.49, 5.2, true),
            win(695, 324, 0.66, 0.57, 2.6, true), win(2930, -402, 0.67, 0.38, 5.9, true), win(2405, -299, 0.60, 0.49, 4.9, true), win(3060, -454, 0.67, 0.37, 7.5, true),
            win(760, 289, 0.72, 0.50, 6.6, true), win(1440, 84, 0.49, 0.38, 2.9, true),
        };
    }

    private static Result solve(Result.Win[] ws, AudioAligner.Params P) {
        Result R = new Result();
        AudioAligner.driftFromWins(R, null, null, ws, DUR, P);
        return R;
    }

    private static void followsTheMeasures(Result.Win[] ws) {
        Result R = solve(ws, new AudioAligner.Params());
        assertTrue(R.driftNote, R.driftScale);
        assertTrue(R.driftNote, R.driftNote.startsWith("desvio gradual"));
        double al = AudioAligner.alphaOf(R.scale), beta = R.offsetMs / R.scale;
        assertEquals(-3.6e-4, al, 5e-5);
        for (Result.Win w : ws) assertEquals("janela aos " + w.centerMs, w.delayMs, beta + al * w.centerMs, 260);
    }

    @Test public void firstReportIsCorrected() { followsTheMeasures(first()); }

    @Test public void secondReportIsCorrected() { followsTheMeasures(second()); }

    @Test public void switchedOffKeepsRefusing() {
        AudioAligner.Params P = new AudioAligner.Params();
        P.slowDrift = false;
        assertFalse(solve(second(), P).driftScale);
    }

    /** um corte (salto a meio) não é desvio gradual */
    @Test public void aCutIsNotSlowDrift() {
        for (int jump : new int[] {600, 1000, 2000, 5000}) {
            Result.Win[] ws = second();
            for (int i = 0; i < ws.length; i++) ws[i].delayMs = (ws[i].centerMs < DUR / 2.0 ? 0 : -jump) + (i % 2 == 0 ? 40 : -40);
            Result R = solve(ws, new AudioAligner.Params());
            assertFalse("salto de " + jump + ": " + R.driftNote, R.driftNote != null && R.driftNote.startsWith("desvio gradual"));
        }
    }

    /** com poucas janelas não se prova nada */
    @Test public void fewWindowsProveNothing() {
        Result R = solve(java.util.Arrays.copyOf(second(), 6), new AudioAligner.Params());
        assertFalse(R.driftNote != null && R.driftNote.startsWith("desvio gradual"));
    }
}
