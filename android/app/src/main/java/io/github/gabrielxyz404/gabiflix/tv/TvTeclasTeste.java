package io.github.gabrielxyz404.gabiflix.tv;

import android.app.Activity;
import android.app.Instrumentation;
import android.os.SystemClock;
import android.util.Log;
import android.view.KeyEvent;
import android.view.View;

/**
 * Só nos APK de emulador (GF_BENCH): carrega nas teclas ao ritmo de uma pessoa com pressa, coisa que o «adb input» não faz. O ficheiro files/gf-teclas da app tem uma linha por prova:
 * «nome TECLA*n@ms[h] …» (h = tecla segurada, com repetição). Escreve no logcat (GFTECLAS) por onde o foco passou e onde ficou.
 */
@android.annotation.SuppressLint({"PrivateApi", "SoonBlockedPrivateApi", "DiscouragedPrivateApi", "BlockedPrivateApi"})   // só testes: olha para as janelas da própria app
final class TvTeclasTeste {
    private TvTeclasTeste() {}

    private static volatile Activity a;
    private static boolean corre;
    private static volatile String agora = "";

    private static String nome(Activity x) { View f = x == null ? null : x.getCurrentFocus(); return f == null ? "" : String.valueOf(f.getContentDescription()); }

    private static String onde(Activity x) {
        View f = x == null ? null : x.getCurrentFocus();
        if (f == null) return "nada";
        String out = "fora";
        int coluna = -1;
        for (View v = f; v.getParent() instanceof View; v = (View) v.getParent()) {
            if (!(v.getParent() instanceof androidx.recyclerview.widget.RecyclerView)) continue;
            int p = ((androidx.recyclerview.widget.RecyclerView) v.getParent()).getChildAdapterPosition(v);
            if (coluna < 0) { coluna = p; out = "g" + p; } else out = "f" + p + "c" + coluna;
        }
        int[] l = new int[2];
        f.getLocationOnScreen(l);
        int w = x.getResources().getDisplayMetrics().widthPixels, h = x.getResources().getDisplayMetrics().heightPixels;
        boolean dentro = l[0] >= 0 && l[1] >= 0 && l[0] + f.getWidth() <= w && l[1] + f.getHeight() <= h;
        return out + (out.equals("fora") ? ":" + f.getContentDescription() : "") + (dentro ? "" : "!cortado(" + l[0] + "," + l[1] + ")");
    }

    static void corre(final Activity x) {
        a = x;
        x.getWindow().getDecorView().getViewTreeObserver().addOnGlobalFocusChangeListener((o, n) -> { if (!agora.isEmpty()) Log.i("GFTECLAS", "foco|" + agora + "|" + onde(x) + "|" + nome(x)); });
        if (corre) return;
        final java.io.File f = new java.io.File(x.getFilesDir(), "gf-teclas");
        if (!f.canRead()) return;
        corre = true;
        x.getApplication().registerActivityLifecycleCallbacks(new android.app.Application.ActivityLifecycleCallbacks() {   // que ficha se abriu, e quantas
            @Override public void onActivityCreated(Activity y, android.os.Bundle b) {
                String m = y.getIntent() == null ? null : y.getIntent().getStringExtra("meta");
                try { if (m != null) Log.i("GFTECLAS", "ficha|" + agora + "|" + new org.json.JSONObject(m).optString("name")); } catch (Exception ignored) {}
            }
            @Override public void onActivityStarted(Activity y) {}
            @Override public void onActivityResumed(Activity y) {}
            @Override public void onActivityPaused(Activity y) {}
            @Override public void onActivityStopped(Activity y) {}
            @Override public void onActivitySaveInstanceState(Activity y, android.os.Bundle b) {}
            @Override public void onActivityDestroyed(Activity y) {}
        });
        new Thread(() -> {
            try (java.io.BufferedReader r = new java.io.BufferedReader(new java.io.FileReader(f))) {
                SystemClock.sleep(9000);
                Instrumentation in = new Instrumentation();
                for (String l; (l = r.readLine()) != null; ) {
                    String[] t = l.trim().split("\\s+");
                    if (t.length < 2) continue;
                    agora = t[0];
                    for (int i = 1; i < t.length; i++) {
                        java.util.regex.Matcher m = java.util.regex.Pattern.compile("(\\w+)\\*(\\d+)@(\\d+)(h?)").matcher(t[i]);
                        if (!m.matches()) continue;
                        int code = KeyEvent.keyCodeFromString("KEYCODE_" + m.group(1)), n = Integer.parseInt(m.group(2)), ms = Integer.parseInt(m.group(3));
                        boolean hold = !m.group(4).isEmpty();
                        long d = SystemClock.uptimeMillis();
                        for (int k = 0; k < n; k++) {
                            long now = SystemClock.uptimeMillis();
                            in.sendKeySync(new KeyEvent(hold ? d : now, now, KeyEvent.ACTION_DOWN, code, hold ? k : 0));
                            if (!hold || k == n - 1) in.sendKeySync(new KeyEvent(hold ? d : now, SystemClock.uptimeMillis(), KeyEvent.ACTION_UP, code, 0));
                            long falta = ms - (SystemClock.uptimeMillis() - now);
                            if (falta > 0) SystemClock.sleep(falta);
                        }
                    }
                    SystemClock.sleep(1800);
                    final String prova = agora;
                    final Activity x2 = a;
                    x2.runOnUiThread(() -> Log.i("GFTECLAS", "fim|" + prova + "|" + onde(x2) + "|" + nome(x2)));
                    SystemClock.sleep(200);
                }
                Log.i("GFTECLAS", "acabou");
            } catch (Throwable e) { Log.i("GFTECLAS", "erro|" + e); Log.i("GFTECLAS", "acabou"); }
        }, "gf-teclas").start();
    }

    // ---------- o comando impaciente: anda ao acaso por todos os ecrãs, carrega em tudo e confere o foco ----------

    private static volatile Activity vivo;
    private static boolean macaco;

    /** a janela de cima com foco (a da app ou uma folha) */
    private static View janela() {
        try {
            Class<?> g = Class.forName("android.view.WindowManagerGlobal");
            Object o = g.getMethod("getInstance").invoke(null);
            java.lang.reflect.Field f = g.getDeclaredField("mViews");
            f.setAccessible(true);
            java.util.List<?> l = (java.util.List<?>) f.get(o);
            for (int i = l.size() - 1; i >= 0; i--) if (((View) l.get(i)).hasWindowFocus()) return (View) l.get(i);
        } catch (Throwable e) { Activity x = vivo; if (x != null) return x.getWindow().getDecorView(); }
        return null;
    }

    private static String desc(View f) {
        CharSequence d = f.getContentDescription();
        if (d == null && f instanceof android.widget.TextView) d = ((android.widget.TextView) f).getText();
        String s = f.getClass().getSimpleName() + ":" + (d == null ? "" : d.toString().replace('|', '/').replace('\n', ' '));
        return s.length() > 50 ? s.substring(0, 50) : s;
    }

    /** onde está a peça: posição em cada lista e no ecrã, e se há um caminho a meio */
    private static String sitio(View f) {
        StringBuilder b = new StringBuilder(" @");
        for (View v = f; v.getParent() instanceof View; v = (View) v.getParent()) {
            if (!(v.getParent() instanceof androidx.recyclerview.widget.RecyclerView)) continue;
            androidx.recyclerview.widget.RecyclerView l = (androidx.recyclerview.widget.RecyclerView) v.getParent();
            b.append('p').append(l.getChildAdapterPosition(v)).append('/').append(l.getAdapter() == null ? -1 : l.getAdapter().getItemCount()).append('(').append(v.getLeft()).append(',').append(v.getTop()).append(" de ").append(l.getWidth()).append('x').append(l.getHeight()).append(" s").append(l.getScrollState()).append(')');
        }
        int[] o = new int[2];
        f.getLocationOnScreen(o);
        return b.append(o[0]).append(',').append(o[1]).append(' ').append(f.getWidth()).append('x').append(f.getHeight()).toString();
    }

    private static String janelas() {
        StringBuilder b = new StringBuilder();
        try {
            Class<?> g = Class.forName("android.view.WindowManagerGlobal");
            java.lang.reflect.Field f = g.getDeclaredField("mViews");
            f.setAccessible(true);
            for (Object v : (java.util.List<?>) f.get(g.getMethod("getInstance").invoke(null))) b.append(' ').append(v.getClass().getSimpleName()).append(((View) v).isShown() ? "+" : "-").append(((android.view.WindowManager.LayoutParams) ((View) v).getLayoutParams()).type);
        } catch (Throwable e) { b.append(e); }
        return b.toString();
    }

    /** "" se está tudo bem; senão o que está mal */
    private static String estado() {
        View r = janela();
        if (r == null) return "nenhuma janela com foco" + janelas();
        View f = r.findFocus();
        if (f == null) return "sem foco";
        if (!f.isShown()) return "foco numa peça escondida " + desc(f);
        android.graphics.Rect v = new android.graphics.Rect();
        if (!f.getGlobalVisibleRect(v)) return "foco fora do ecrã " + desc(f) + sitio(f);
        double a = (double) v.width() * v.height() / Math.max(1.0, (double) f.getWidth() * f.getHeight());
        return a < 0.6 ? "foco cortado (" + Math.round(a * 100) + " %) " + desc(f) + sitio(f) : "";
    }

    private static String noMain(final java.util.concurrent.Callable<String> c) {
        final String[] o = {null};
        final java.util.concurrent.CountDownLatch l = new java.util.concurrent.CountDownLatch(1);
        new android.os.Handler(android.os.Looper.getMainLooper()).post(() -> { try { o[0] = c.call(); } catch (Throwable e) { o[0] = "excepção " + e; } l.countDown(); });
        try { if (!l.await(12, java.util.concurrent.TimeUnit.SECONDS)) return "a app ficou presa mais de 12 s"; } catch (InterruptedException ignored) {}
        return o[0];
    }

    /** sem janela com foco: as teclas ainda chegam? (o que conta para quem tem o comando na mão) */
    private static String responde(Instrumentation in) {
        final int[] n = {0};
        final java.util.List<View> l = new java.util.ArrayList<>();
        noMain(() -> {
            Class<?> g = Class.forName("android.view.WindowManagerGlobal");
            java.lang.reflect.Field f = g.getDeclaredField("mViews");
            f.setAccessible(true);
            for (Object v : (java.util.List<?>) f.get(g.getMethod("getInstance").invoke(null))) if (((View) v).isShown()) l.add((View) v);
            return "";
        });
        String antes = noMain(() -> { StringBuilder b = new StringBuilder(); for (View v : l) b.append(System.identityHashCode(v.findFocus())).append(' '); return b.toString(); });
        for (int c : new int[]{KeyEvent.KEYCODE_DPAD_RIGHT, KeyEvent.KEYCODE_DPAD_DOWN, KeyEvent.KEYCODE_DPAD_LEFT, KeyEvent.KEYCODE_DPAD_UP}) {
            try { in.sendKeyDownUpSync(c); } catch (Throwable ignored) {}
            SystemClock.sleep(250);
            String agora2 = noMain(() -> { StringBuilder b = new StringBuilder(); for (View v : l) b.append(System.identityHashCode(v.findFocus())).append(' '); return b.toString(); });
            if (!agora2.equals(antes)) n[0]++;
            antes = agora2;
        }
        return n[0] == 0 ? "MORTO: 4 setas e nada mexe" : "as setas respondem (" + n[0] + " de 4)";
    }

    /** files/gf-macaco: «semente segundos» */
    static void macaco(final android.app.Application app) {
        final java.io.File f = new java.io.File(app.getFilesDir(), "gf-macaco");
        if (macaco || !f.canRead()) return;
        macaco = true;
        app.registerActivityLifecycleCallbacks(new android.app.Application.ActivityLifecycleCallbacks() {
            @Override public void onActivityCreated(Activity y, android.os.Bundle b) {}
            @Override public void onActivityStarted(Activity y) {}
            @Override public void onActivityResumed(Activity y) { vivo = y; }
            @Override public void onActivityPaused(Activity y) { if (vivo == y) vivo = null; }
            @Override public void onActivityStopped(Activity y) {}
            @Override public void onActivitySaveInstanceState(Activity y, android.os.Bundle b) {}
            @Override public void onActivityDestroyed(Activity y) {}
        });
        new Thread(() -> {
            try (java.util.Scanner sc = new java.util.Scanner(f)) {
                long sem = sc.nextLong(), seg = sc.nextLong();
                f.delete();
                java.util.Random r = new java.util.Random(sem);
                Instrumentation in = new Instrumentation();
                int[] dir = {KeyEvent.KEYCODE_DPAD_DOWN, KeyEvent.KEYCODE_DPAD_RIGHT, KeyEvent.KEYCODE_DPAD_UP, KeyEvent.KEYCODE_DPAD_LEFT};
                SystemClock.sleep(14000);
                long fim = SystemClock.uptimeMillis() + seg * 1000;
                int n = 0, presos = 0;
                StringBuilder rasto = new StringBuilder();
                while (SystemClock.uptimeMillis() < fim) {
                    Activity x = vivo;
                    for (int k = 0; x == null && k < 20; k++) { SystemClock.sleep(400); x = vivo; }
                    if (x == null) { Log.i("GFMACACO", "saiu|" + rasto); break; }
                    String ecra = x.getClass().getSimpleName();
                    boolean fim0 = ecra.contains("Player") || ecra.contains("Trailer") || ecra.contains("Login") || ecra.contains("Update");
                    presos = fim0 ? presos + 1 : 0;
                    if (presos > 4 && ecra.contains("Login")) { Log.i("GFMACACO", "saiu|" + ecra); break; }
                    if (rasto.length() > 260) rasto.delete(0, rasto.length() - 260);
                    int g = r.nextInt(100), code, vezes, ms;
                    boolean hold = false;
                    if (fim0 && presos > 1) { code = KeyEvent.KEYCODE_BACK; vezes = 1; ms = 60; }
                    else if (g < 30) { code = dir[r.nextInt(4)]; vezes = 4 + r.nextInt(18); ms = 45 + r.nextInt(20); hold = true; }
                    else if (g < 70) { code = 0; vezes = 3 + r.nextInt(12); ms = 30 + r.nextInt(80); }
                    else if (g < 90 || ecra.contains("Home")) { code = KeyEvent.KEYCODE_DPAD_CENTER; vezes = r.nextInt(4) == 0 ? 3 : 1; ms = 70; }
                    else { code = KeyEvent.KEYCODE_BACK; vezes = 1; ms = 60; }
                    if (code == KeyEvent.KEYCODE_DPAD_CENTER) Log.i("GFMACACO", "ok|" + ecra + "|" + noMain(() -> { View j = janela(), q = j == null ? null : j.findFocus(); return q == null ? "nada" : desc(q); }));
                    long d = SystemClock.uptimeMillis();
                    for (int k = 0; k < vezes; k++) {
                        int c = code != 0 ? code : dir[r.nextInt(4)];
                        long now = SystemClock.uptimeMillis();
                        try {
                            in.sendKeySync(new KeyEvent(hold ? d : now, now, KeyEvent.ACTION_DOWN, c, hold ? k : 0));
                            if (!hold || k == vezes - 1) in.sendKeySync(new KeyEvent(hold ? d : now, SystemClock.uptimeMillis(), KeyEvent.ACTION_UP, c, 0));
                        } catch (SecurityException e) { break; }   // outra app por cima (lançador): não se mexe nela
                        long falta = ms - (SystemClock.uptimeMillis() - now);
                        if (falta > 0) SystemClock.sleep(falta);
                    }
                    rasto.append(ecra.replace("Activity", "")).append(':').append(code == 0 ? "setas" : KeyEvent.keyCodeToString(code).replace("KEYCODE_", "").replace("DPAD_", "")).append('*').append(vezes).append(hold ? "h " : " ");
                    n++;
                    if (r.nextInt(3) == 0) continue;   // às vezes nem espera: a rajada seguinte cai em cima
                    String m = "x";
                    for (int k = 0; k < 12 && !m.isEmpty(); k++) { SystemClock.sleep(k == 0 ? 900 : 600); if (vivo == null) { SystemClock.sleep(800); if (vivo == null) { m = ""; break; } } m = noMain(TvTeclasTeste::estado); }
                    if (m.startsWith("nenhuma janela")) m += " | " + responde(in);
                    Activity y = vivo;
                    if (!m.isEmpty() && y != null && !y.getClass().getSimpleName().contains("Player") && !y.getClass().getSimpleName().contains("Trailer")) Log.i("GFMACACO", "mau|" + y.getClass().getSimpleName() + "|" + m + "|" + rasto);
                }
                Log.i("GFMACACO", "acabou|" + n);
            } catch (Throwable e) { Log.i("GFMACACO", "erro|" + e); }
        }, "gf-macaco").start();
    }
}
