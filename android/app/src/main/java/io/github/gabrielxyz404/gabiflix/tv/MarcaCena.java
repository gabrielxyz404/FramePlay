package io.github.gabrielxyz404.gabiflix.tv;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.ColorFilter;
import android.graphics.LinearGradient;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.PixelFormat;
import android.graphics.RadialGradient;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.drawable.Drawable;
import android.os.SystemClock;
import android.view.View;

/**
 * Fundo do cartão de uma marca (Disney, Pixar, Marvel, Star Wars, National Geographic, DC): liso em repouso e, com o foco, um cenário com movimento e o aro vermelho.
 * Os cenários são os mesmos da app do telemóvel (ui/js/v-service.js), desenhados num plano de 240 × 120; a Marvel e a DC usam a foto de um título do catálogo ({@link #foto}).
 * Só pede quadros enquanto se vê: sem foco e já esbatido, não gasta nada.
 */
final class MarcaCena extends Drawable {
    private static final long FADE = 220;
    private final View dono;
    private final String id;
    private final int liso, aro;
    private final float raio, traco;
    private final boolean parado;
    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG), fundo = new Paint(Paint.ANTI_ALIAS_FLAG), veu = new Paint(Paint.ANTI_ALIAS_FLAG), brilho = new Paint(Paint.ANTI_ALIAS_FLAG),
            img = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final Path corte = new Path(), a = new Path(), b = new Path(), c = new Path();
    private final RectF r = new RectF();
    private final Matrix m = new Matrix();
    private float[] pts;            // estrelas (x, y, raio) ou riscos (x1, y1, x2, y2, grossura)
    private Bitmap foto;
    private boolean foco;
    private long desde, nasceu;     // início do esbater / do movimento

    /** {@code parado}: aparelho com as animações desligadas: o cenário aparece, mas não mexe */
    MarcaCena(View dono, String id, int liso, int aro, float raio, float traco, boolean parado) {
        this.dono = dono; this.id = id; this.liso = liso; this.aro = aro; this.raio = raio; this.traco = traco; this.parado = parado;
        switch (id) {
            case "disney":
                pts = sorteio(7, 32, false);
                for (float[] t : new float[][]{{74, 7, 34, 14}, {86, 8, 48, 18}, {98, 7, 60, 18}, {108, 10, 66, 30}, {121, 7, 56, 20}, {132, 8, 50, 18}, {146, 7, 36, 14}}) {   // x, largura, altura, bico
                    float y = 122 - t[2];
                    a.addRect(t[0], y, t[0] + t[1], 122, Path.Direction.CW);
                    a.moveTo(t[0] - 2, y); a.lineTo(t[0] + t[1] / 2, y - t[3]); a.lineTo(t[0] + t[1] + 2, y); a.close();
                }
                a.addRect(66, 98, 162, 122, Path.Direction.CW);
                b.moveTo(-400, 124); b.lineTo(-400, 112); b.lineTo(0, 112); b.quadTo(40, 98, 80, 108); b.quadTo(120, 118, 160, 106); b.quadTo(200, 94, 240, 112); b.lineTo(640, 112); b.lineTo(640, 124); b.close();
                break;
            case "starwars": pts = sorteio(11, 102, true); break;
            case "natgeo":
                poli(a, -200, 124, -200, 70, -110, 88, -60, 56, -20, 84, 22, 48, 46, 70, 84, 34, 124, 76, 158, 50, 204, 82, 236, 58, 270, 86, 320, 60, 440, 90, 440, 124);
                poli(b, 84, 34, 102, 53, 92, 52, 86, 60, 76, 52, 68, 50); poli(b, 22, 48, 34, 59, 24, 60, 12, 57); poli(b, 158, 50, 172, 60, 160, 63, 150, 57); poli(b, 236, 58, 248, 69, 236, 70, 226, 66);
                c.moveTo(-200, 124); c.lineTo(-200, 96); c.lineTo(-20, 100); c.quadTo(30, 78, 80, 98); c.quadTo(130, 118, 170, 96); c.quadTo(210, 74, 270, 92); c.lineTo(440, 98); c.lineTo(440, 124); c.close();
                break;
            default: break;
        }
    }

    private static void poli(Path q, float... v) { q.moveTo(v[0], v[1]); for (int i = 2; i < v.length; i += 2) q.lineTo(v[i], v[i + 1]); q.close(); }

    /** sorteio com semente: o cenário é sempre igual */
    private static float[] sorteio(int seed, int n, boolean riscos) {
        java.util.Random s = new java.util.Random(seed);
        float[] o = new float[n * (riscos ? 5 : 3)];
        for (int i = 0, k = 0; i < n; i++) {
            if (riscos) {
                double g = s.nextDouble() * Math.PI * 2, d = 14 + s.nextDouble() * 106;
                float x = (float) (d * Math.cos(g)), y = (float) (d * .6 * Math.sin(g));
                o[k++] = x * .72f; o[k++] = y * .72f; o[k++] = x; o[k++] = y; o[k++] = .5f + s.nextFloat() * .8f;
            } else { o[k++] = -40 + s.nextFloat() * 320; o[k++] = 2 + s.nextFloat() * 80; o[k++] = .5f + s.nextFloat() * .9f; }
        }
        return o;
    }

    void foto(Bitmap bm) { foto = bm; if (foco) invalidateSelf(); }

    @Override public boolean isStateful() { return true; }

    @Override protected boolean onStateChange(int[] st) {
        boolean f = false;
        for (int s : st) if (s == android.R.attr.state_focused) f = true;
        if (f == foco) return false;
        long t = SystemClock.uptimeMillis();
        float v = visto(t);
        foco = f;
        desde = t - (long) (FADE * (f ? v : 1 - v));   // a meio do esbater continua de onde estava
        if (f && v == 0) nasceu = t;
        invalidateSelf();
        return true;
    }

    private float visto(long t) { float k = Math.min(1f, (t - desde) / (float) FADE); return desde == 0 ? 0 : foco ? k : 1 - k; }

    @Override protected void onBoundsChange(Rect bd) {
        float w = bd.width(), h = bd.height();
        r.set(bd);
        corte.reset(); corte.addRoundRect(r, raio, raio, Path.Direction.CW);
        int[] cor; float[] em = null;
        switch (id) {
            case "disney": cor = new int[]{0xFF2A1A78, 0xFF3F7BF0}; break;
            case "pixar": cor = new int[]{0xFF2F7FDC, 0xFF7FC0FB}; break;
            case "natgeo": cor = new int[]{0xFF123A86, 0xFF6FB0EA, 0xFFD8ECFB}; em = new float[]{0, .75f, 1}; break;
            case "marvel": cor = new int[]{0xFF8D1017, 0xFF3A0508}; break;
            case "dc": cor = new int[]{0xFF3A2170, 0xFF1F1145}; break;
            default: cor = new int[]{0xFF16305F, 0xFF02040B};
        }
        fundo.setShader(id.equals("starwars") ? new RadialGradient(r.centerX(), r.centerY(), Math.max(1, w * .5f), cor, null, Shader.TileMode.CLAMP)
                : new LinearGradient(0, r.top, 0, r.bottom, cor, em, Shader.TileMode.CLAMP));
        veu.setShader(fotografica() ? new LinearGradient(0, r.top, 0, r.bottom, 0x33080A18, 0x80080A18, Shader.TileMode.CLAMP)
                : new RadialGradient(r.centerX(), r.centerY(), Math.max(1, w * .45f), 0x59040A20, 0x14040A20, Shader.TileMode.CLAMP));
        if (id.equals("marvel")) brilho.setShader(new LinearGradient(0, 0, w * .3f, h * .3f, new int[]{0x00ED1D24, 0xB3ED1D24, 0x00ED1D24}, null, Shader.TileMode.CLAMP));
        if (id.equals("dc")) brilho.setShader(new RadialGradient(r.left + w * .7f, r.top, Math.max(1, w * .4f), 0xF2BED7FF, 0x00789AFF, Shader.TileMode.CLAMP));
    }

    private boolean fotografica() { return id.equals("marvel") || id.equals("dc"); }

    @Override public void draw(Canvas q) {
        long agora = SystemClock.uptimeMillis();
        float v = visto(agora);
        if (v < 1) { p.setStyle(Paint.Style.FILL); p.setColor(liso); q.drawRoundRect(r, raio, raio, p); }
        if (v > 0) {
            float t = parado ? 1.2f : (agora - nasceu) / 1000f;
            int s0 = q.save();
            q.clipPath(corte);
            if (v < 1) q.saveLayerAlpha(r, Math.round(255 * v), Canvas.ALL_SAVE_FLAG);
            q.drawRect(r, fundo);
            if (fotografica()) foto(q, t);
            else {
                float k = Math.max(r.width() / 240f, r.height() / 120f);
                int s1 = q.save();
                if (id.equals("starwars")) q.translate(r.centerX(), r.centerY()); else q.translate(r.centerX() - 120 * k, r.bottom - 120 * k);
                q.scale(k, k);
                cena(q, t);
                q.restoreToCount(s1);
            }
            q.drawRect(r, veu);
            q.restoreToCount(s0);
            p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(traco); p.setColor(aro); p.setAlpha(Math.round(255 * v));
            float in = traco / 2;
            q.drawRoundRect(new RectF(r.left + in, r.top + in, r.right - in, r.bottom - in), raio - in, raio - in, p);
            p.setAlpha(255);
        }
        if (foco && !parado || v > 0 && v < 1) dono.postInvalidateOnAnimation();
    }

    /** vai e vem suave entre 0 e 1 */
    private static float onda(float t, float s) { return .5f - .5f * (float) Math.cos(Math.PI * t / s); }

    private void foto(Canvas q, float t) {
        if (foto != null && !foto.isRecycled()) {
            float z = 1.02f + .1f * onda(t, 9), k = Math.max(r.width() / foto.getWidth(), r.height() / foto.getHeight()) * z;
            m.setScale(k, k);
            m.postTranslate(r.centerX() - foto.getWidth() * k / 2, r.top - (foto.getHeight() * k - r.height()) * .12f);
            q.drawBitmap(foto, m, img);
        }
        if (id.equals("marvel")) {   // um risco vermelho passa de um lado ao outro
            float k = (t % 5.5f) / 5.5f * 2f - .4f;
            if (k > 0 && k < 1) { int s = q.save(); q.translate(r.left - r.width() * .4f + k * r.width() * 1.6f, r.top); q.drawRect(-r.width(), 0, r.width() * 2, r.height(), brilho); q.restoreToCount(s); }
        } else {   // um clarão manso no céu
            float k = (t % 6f) / 6f, l = k < .4f ? 0 : k < .48f ? (k - .4f) / .08f : Math.max(0, 1 - (k - .48f) / .18f);
            if (l > 0) { brilho.setAlpha(Math.round(115 * l)); q.drawRect(r, brilho); }
        }
    }

    private void cena(Canvas q, float t) {
        p.setStyle(Paint.Style.FILL);
        switch (id) {
            case "disney":
                for (int i = 0; i < pts.length; i += 3) {
                    float l = .25f + .75f * onda(t + (i / 3 % 2) * 2.4f, 2.4f);
                    p.setColor(0xFFFFFFFF); p.setAlpha(Math.round(255 * l)); q.drawCircle(pts[i], pts[i + 1], pts[i + 2], p);
                }
                float f = (t % 4.8f) / 4.8f;
                if (f < .62f) {   // a estrela que passa por cima do castelo, com o rasto a desaparecer
                    float g = f / .55f, al = Math.min(1, f / .06f) * (f > .5f ? Math.max(0, (.62f - f) / .12f) : 1);
                    p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1.6f); p.setStrokeCap(Paint.Cap.ROUND); r2.set(30, 22, 210, 202);
                    for (int i = 0; i < 6; i++) { p.setColor(0xFFCFE3FF); p.setAlpha(Math.round(190 * al * (1 - i / 6f))); q.drawArc(r2, 172 + 180 * g - (i + 1) * 4, 4, false, p); }
                    double w = Math.toRadians(172 + 180 * g);
                    p.setStyle(Paint.Style.FILL); p.setColor(0xFFFFFFFF); p.setAlpha(Math.round(255 * al)); q.drawCircle(120 + 90 * (float) Math.cos(w), 112 + 90 * (float) Math.sin(w), 2.4f, p);
                }
                p.setColor(0xFF0C1A5E); q.drawPath(a, p); q.drawPath(b, p);
                break;
            case "pixar":
                nuvens(q, t / 34, new float[]{8, 26, .8f, .95f, 92, 30, .55f, .8f, 150, 40, .9f, .95f, 186, 24, .5f, .8f});
                nuvens(q, t / 20, new float[]{2, 90, 1.25f, 1, 72, 100, 1, 1, 126, 92, 1.2f, 1, 190, 100, .9f, 1});
                break;
            case "starwars":   // três levas de riscos a vir do centro
                p.setStyle(Paint.Style.STROKE); p.setStrokeCap(Paint.Cap.ROUND);
                for (int l = 0; l < 3; l++) {
                    float k = ((t + l) % 3f) / 3f, z = .35f + 2.25f * k, al = k < .25f ? k / .25f : k > .75f ? (1 - k) / .25f : 1;
                    p.setColor(0xFFDCEBFF); p.setAlpha(Math.round(255 * al));
                    for (int i = l * 170; i < l * 170 + 170; i += 5) { p.setStrokeWidth(pts[i + 4] * z); q.drawLine(pts[i] * z, pts[i + 1] * z, pts[i + 2] * z, pts[i + 3] * z, p); }
                }
                break;
            default:
                p.setColor(0x59FFFFFF); q.drawCircle(176, 44, 20 * (.85f + .4f * onda(t, 4)), p);
                p.setColor(0xFFFFFFFF); q.drawCircle(176, 44, 8, p);
                nuvens(q, t / 34, new float[]{10, 36, .7f, .45f, 110, 44, .5f, .45f, 190, 52, .6f, .45f});
                float d = 9 - 18 * onda(t, 12);
                q.translate(d, 0); p.setColor(0xFF3F6FAE); q.drawPath(a, p); p.setColor(0xFFFFFFFF); q.drawPath(b, p);
                q.translate(-d - 9 + 18 * onda(t, 7), 0); p.setColor(0xFFE9F4FD); q.drawPath(c, p);
        }
    }

    private final RectF r2 = new RectF();

    /** uma faixa de nuvens (x, y, tamanho, opacidade) a andar para a esquerda; repete-se de 240 em 240 */
    private void nuvens(Canvas q, float volta, float[] l) {
        float dx = -240 * (volta % 1f);
        for (int i = 0; i < l.length; i += 4) for (int n = -1; n < 3; n++) {
            float x = l[i] + dx + n * 240, y = l[i + 1], k = l[i + 2];
            if (x > 300 || x + 57 * k < -60) continue;
            nuvem.rewind();
            nuvem.addCircle(x + 14 * k, y + 14 * k, 10 * k, Path.Direction.CW); nuvem.addCircle(x + 28 * k, y + 9 * k, 13 * k, Path.Direction.CW); nuvem.addCircle(x + 43 * k, y + 14 * k, 10 * k, Path.Direction.CW);
            r2.set(x + 5 * k, y + 13 * k, x + 52 * k, y + 24 * k); nuvem.addRoundRect(r2, 5.5f * k, 5.5f * k, Path.Direction.CW);
            p.setColor(0xFFFFFFFF); p.setAlpha(Math.round(255 * l[i + 3])); q.drawPath(nuvem, p);
        }
    }

    private final Path nuvem = new Path();

    @Override public void setAlpha(int alpha) {}
    @Override public void setColorFilter(ColorFilter cf) {}
    @Override public int getOpacity() { return PixelFormat.TRANSLUCENT; }
}
