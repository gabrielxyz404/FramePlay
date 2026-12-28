package app.frameplay;

import android.content.Context;

/** Onde vive a interface: uma cópia dentro da própria app. O endereço é o que o Android reserva para isto e nunca sai do aparelho (MainActivity responde a todos os pedidos). */
public final class Site {
    private Site() {}

    public static final String HOST = "appassets.androidplatform.net";
    public static final String NOVO = "https://" + HOST + "/app/";
    public static final String ANTIGO = NOVO;
    public static final String[] REPOS = {};

    /** só nos testes automáticos: a interface servida pela máquina do emulador */
    private static volatile String testBase;
    public static void useTestBase(String base) { if (base != null && base.startsWith("http://10.0.2.2")) testBase = base.endsWith("/") ? base : base + "/"; }
    public static void useTestHosts(String novo, String antigo) { }

    public static void init(Context c) { }
    public static String last() { return testBase != null ? testBase : NOVO; }
    public static String tvHint() { return ""; }
    public static String resolve() { return last(); }
    public static String recheck(String bad) { return last(); }
    public static String probe() { return last(); }
}
