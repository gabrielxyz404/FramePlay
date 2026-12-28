package io.github.gabrielxyz404.gabiflix.tv;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.util.Base64;

import org.json.JSONObject;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.util.HashMap;
import java.util.Map;

/**
 * Logótipos dos serviços na TV. Não vão no APK: a conta entrega-os a quem tem sessão iniciada (cloudflare/logos) e ficam em files/logos.json
 * ({v, mapa, f: caminho -> data URL}). Sem eles, {@link #bitmap} devolve null e quem chama mostra o nome de sempre.
 * O CineTime tem logótipo próprio (res/drawable-xhdpi/logo_cinetime.png), que não depende da conta.
 * Cada PNG (lado maior 320 px) é descodificado uma vez e fica guardado: são 9 imagens pequenas.
 */
final class ServiceLogos {
    private ServiceLogos() {}

    static String API = "https://frameplay-logos.frameplay-casa.workers.dev/";
    private static final long DIA = 24 * 3600_000L;
    private static JSONObject data;   // o ficheiro lido (vazio: não há)
    private static boolean asking;
    private static final Map<String, Bitmap> CACHE = new HashMap<>();
    private static final Map<String, Boolean> MISS = new HashMap<>();

    private static File file(Context c) { return new File(c.getApplicationContext().getFilesDir(), "logos.json"); }

    private static synchronized JSONObject data(Context c) {
        if (data != null) return data;
        JSONObject m = new JSONObject();
        File f = file(c);
        if (f.length() > 0) try (InputStream in = new FileInputStream(f)) {
            java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream((int) f.length());
            byte[] buf = new byte[16384]; int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            m = new JSONObject(out.toString("UTF-8"));
        } catch (Exception ignored) {}   // ilegível: como se não houvesse
        data = m;
        return m;
    }

    private static JSONObject map(Context c) { JSONObject m = data(c).optJSONObject("mapa"); return m == null ? new JSONObject() : m; }

    /** a imagem guardada com este caminho, ou null */
    private static Bitmap decode(Context c, String path) {
        JSONObject f = data(c).optJSONObject("f");
        String s = f == null ? "" : f.optString(path, "");
        int i = s.indexOf(',');
        if (i < 0) return null;
        byte[] b = Base64.decode(s.substring(i + 1), Base64.DEFAULT);
        return BitmapFactory.decodeByteArray(b, 0, b.length);
    }

    private static synchronized void drop() { data = null; CACHE.clear(); MISS.clear(); BRAND.clear(); BRAND_MISS.clear(); }

    /** sair da conta: os logótipos saem do aparelho */
    static void clear(Context c) { file(c).delete(); drop(); }

    /** a resposta serve para guardar? (os dois campos que a TV lê) */
    static boolean valid(JSONObject r) { return r != null && r.optJSONObject("mapa") != null && r.optJSONObject("f") != null; }

    /** com sessão: pede os logótipos se não os há, ou se já passou um dia. onNew corre na thread principal só quando chegaram imagens novas. */
    static void refresh(Context ctx, Runnable onNew) {
        final Context c = ctx.getApplicationContext();
        final String key = Conta.authKey(c);
        final File f = file(c);
        long age = System.currentTimeMillis() - f.lastModified();
        if (asking || key == null || (f.length() > 0 && age >= 0 && age < DIA)) return;
        asking = true;
        Net.async(() -> {
            JSONObject have = data(c);
            JSONObject body = new JSONObject().put("authKey", key).put("alvo", "tv").put("v", valid(have) ? have.optString("v") : "");
            JSONObject r = new JSONObject(Net.post(API, body.toString())).optJSONObject("result");
            if (r != null && r.optBoolean("igual")) { f.setLastModified(System.currentTimeMillis()); return false; }
            if (!valid(r) || !key.equals(Conta.authKey(c))) return false;   // sem logótipos, ou saiu da conta entretanto
            File tmp = new File(f.getPath() + ".tmp");
            try (FileOutputStream out = new FileOutputStream(tmp)) { out.write(r.toString().getBytes("UTF-8")); }
            if (!tmp.renameTo(f)) return false;
            drop();
            return true;
        }, (novo, err) -> { asking = false; if (Boolean.TRUE.equals(novo)) onNew.run(); });
    }

    /** o logótipo do serviço (ARGB, fundo transparente) ou null */
    static synchronized Bitmap bitmap(Context c, String id) {
        Bitmap b = CACHE.get(id);
        if (b != null) return b;
        if (MISS.containsKey(id)) return null;
        try {
            if ("cinemateca".equals(id)) {
                BitmapFactory.Options o = new BitmapFactory.Options(); o.inSampleSize = 1;
                b = BitmapFactory.decodeResource(c.getResources(), io.github.gabrielxyz404.gabiflix.R.drawable.logo_cinetime, o);
            } else {
                JSONObject e = map(c).optJSONObject(id);
                String path = e == null ? "" : e.optString("tv", "");
                if (!path.isEmpty()) b = decode(c, path);
            }
        } catch (Exception ignored) {}
        if (b != null) {   // no tamanho em que se desenha (a caixa do logótipo num cartão de 156 x 92 dp): menos memória e textura que o PNG de 320 px
            float d = c.getResources().getDisplayMetrics().density;
            float s = Math.min(1f, Math.min(116f * d / b.getWidth(), 62f * d / b.getHeight()));
            if (s < 0.95f) {
                try {
                    Bitmap sc = Bitmap.createScaledBitmap(b, Math.max(1, Math.round(b.getWidth() * s)), Math.max(1, Math.round(b.getHeight() * s)), true);
                    if (sc != b) { b.recycle(); b = sc; }
                } catch (Throwable ignored) {}
            }
        }
        if (b == null) MISS.put(id, Boolean.TRUE); else CACHE.put(id, b);
        return b;
    }

    private static final Map<String, Bitmap> BRAND = new HashMap<>();
    private static final Map<String, Boolean> BRAND_MISS = new HashMap<>();

    /**
     * Logótipo de uma marca (Disney+: disney, pixar, marvel, starwars, natgeo) ou null: tv/marca-&lt;id&gt;.png (ou o caminho em mapa.json, «marcas» -> id -> «tv»). Sem o ficheiro devolve null e a TV mostra o nome.
     * Redimensiona para a altura pedida (px), ou menos, para a textura ser pequena.
     */
    static synchronized Bitmap brand(Context c, String id, int hPx) {
        String key = id + "@" + hPx;
        Bitmap b = BRAND.get(key);
        if (b != null) return b;
        if (BRAND_MISS.containsKey(key)) return null;
        try {
            String path = "tv/marca-" + id + ".png";
            JSONObject ms = map(c).optJSONObject("marcas"), e = ms == null ? null : ms.optJSONObject(id);
            if (e != null && !e.optString("tv", "").isEmpty()) path = e.optString("tv");
            b = decode(c, path);
        } catch (Exception ignored) {}
        if (b != null && b.getHeight() > 0 && b.getHeight() != hPx) {
            try {
                Bitmap sc = Bitmap.createScaledBitmap(b, Math.max(1, Math.round(b.getWidth() * (float) hPx / b.getHeight())), hPx, true);
                if (sc != b) { b.recycle(); b = sc; }
            } catch (Throwable ignored) {}
        }
        if (b == null) BRAND_MISS.put(key, Boolean.TRUE); else BRAND.put(key, b);
        return b;
    }

    /** largura / altura do desenho */
    static float aspect(Bitmap b) { return b == null || b.getHeight() == 0 ? 1f : (float) b.getWidth() / b.getHeight(); }

    /** margens (dp) à volta do logótipo dentro do cartão de 86x84 dp: horizontal e vertical, por forma (mais alto que largo, quase quadrado, largo) */
    static int[] padDp(float aspect) {
        if (aspect < 1f) return new int[]{26, 15};
        if (aspect < 2f) return new int[]{13, 14};
        return new int[]{aspect >= 3f ? 11 : 14, 17};
    }
}
