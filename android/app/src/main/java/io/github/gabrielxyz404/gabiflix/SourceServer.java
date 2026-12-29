package io.github.gabrielxyz404.gabiflix;

import java.util.regex.Pattern;

/**
 * O servidor de uma fonte de link direto. Há addons (FenixFlix) que dão o mesmo episódio em vários servidores, com ficheiros diferentes, e só a última linha
 * do texto os distingue: «Título / T01 EP01 / Dublado / ✨ Magix». Só texto, sem Android; a mesma regra em ui/js/fontes.js (serverOf).
 */
public final class SourceServer {
    private SourceServer() {}

    private static final Pattern EDGES = Pattern.compile("^[^0-9A-Za-z\\u00c0-\\u024f]+|[^0-9A-Za-z\\u00c0-\\u024f]+$");
    private static final Pattern LABEL = Pattern.compile("^[0-9A-Za-z\\u00c0-\\u024f][0-9A-Za-z\\u00c0-\\u024f .+_-]{1,23}$");
    /** o que uma última linha pode dizer sem ser um servidor: língua, qualidade, formato */
    private static final Pattern OTHER = Pattern.compile("(^|[ .+_-])(dub|dubbed|dublado|dublada|dobrado|leg|legendado|legendada|legendas|sub|subs|subbed|dual|multi|audio|nacional|original|portugues|portuguese|brazilian|english|ingles|spanish|espanol|french|german|italian|"
            + "pt|br|en|\\d{3,4}p|4k|uhd|fhd|hd|sd|cam|hdr|sdr|web|webrip|web-dl|bluray|remux|x26[45]|h26[45]|hevc|av1|aac|mp4|mkv|m3u8|hls|[st]\\d+|ep?\\d+)($|[ .+_-])", Pattern.CASE_INSENSITIVE);

    /** «Magix»; "" se não há (ou se a fonte diz o tamanho: aí é um ficheiro de torrent/debrid, já distinguido pelo nome e pelo tamanho) */
    public static String of(String title, boolean hasSize) {
        if (title == null || hasSize) return "";
        String[] l = title.trim().split("\\s*\\n\\s*");
        if (l.length < 3) return "";
        String s = EDGES.matcher(l[l.length - 1]).replaceAll("");
        String plain = java.text.Normalizer.normalize(s, java.text.Normalizer.Form.NFD).replaceAll("[\\u0300-\\u036f]", "");
        return LABEL.matcher(s).find() && !OTHER.matcher(plain).find() ? s : "";
    }
}
