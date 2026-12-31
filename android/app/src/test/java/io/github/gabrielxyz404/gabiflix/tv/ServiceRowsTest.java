package io.github.gabrielxyz404.gabiflix.tv;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

/** Sem data/<serviço>-filas.json a Início do serviço monta-se com os ficheiros de sempre: sem títulos repetidos e sem as filas «em alta». */
public class ServiceRowsTest {
    private static JSONArray metas(int from, int n) throws Exception {
        JSONArray a = new JSONArray();
        for (int i = from; i < from + n; i++) a.put(new JSONObject().put("id", "tt" + i).put("name", "t" + i));
        return a;
    }

    @Test
    public void fallbackNeverRepeats() throws Exception {
        for (String svc : Services.SERVICE_IDS) {
            JSONObject home = new JSONObject().put("top10", metas(0, 10)).put("movie", metas(0, 30)).put("series", metas(100, 30))
                    .put("brMovie", metas(5, 30)).put("brSeries", metas(200, 7))
                    .put("genres", new JSONArray().put(new JSONObject().put("code", "act").put("title", "Ação e aventura").put("metas", metas(0, 40)))
                            .put(new JSONObject().put("code", "cmy").put("title", "Comédia").put("metas", metas(30, 30))));
            Map<String, JSONArray> lists = new HashMap<>();
            lists.put("netflix-top10-br-movie", metas(0, 10));
            lists.put("netflix-top10-br-series", metas(5, 20));
            lists.put("disney-pixar", metas(0, 40));
            JSONArray rows = Services.fallback(svc, home, lists).getJSONArray("filas");
            Set<String> seen = new HashSet<>();
            for (int i = 0; i < rows.length(); i++) {
                JSONObject r = rows.getJSONObject(i);
                assertTrue(r.getString("title"), !r.getString("title").contains("em alta"));
                JSONArray m = r.getJSONArray("metas");
                assertTrue(r.getString("id"), m.length() >= Services.FILA_MIN);
                for (int k = 0; k < m.length(); k++) assertTrue(svc + " repetido " + m.getJSONObject(k).getString("id"), seen.add(m.getJSONObject(k).getString("id")));
            }
            assertTrue(rows.length() >= 2);
        }
    }

    @Test
    public void startPageIsOneFilasSection() {
        for (String svc : Services.SERVICE_IDS) {
            assertEquals(1, Services.sections(Services.find(svc), "Início").size());
            assertTrue(Services.sections(Services.find(svc), "Início").get(0).filas);
        }
        assertTrue(Services.sections(Services.find("netflix"), "Bombando").isEmpty());
    }

    private static JSONObject dados(String nome) throws Exception {
        java.io.File dir = new java.io.File("").getAbsoluteFile();
        while (dir != null && !new java.io.File(dir, "data/hbo-dc.json").exists()) dir = dir.getParentFile();
        return new JSONObject(new String(java.nio.file.Files.readAllBytes(new java.io.File(dir, "data/" + nome + ".json").toPath()), "UTF-8"));
    }

    @Test
    public void brandPagesHaveOneRowPerHeroAndTeamAndEndWithTheWholeCatalogue() throws Exception {
        JSONArray destaques = dados("hbo-dc-grupos").getJSONArray("destaques");
        for (String[] m : new String[][]{{"dc", "hbo-dc"}, {"marvel", "disney-marvel"}}) {
            JSONArray listas = dados("marcas-listas").getJSONArray(m[0]), metas = dados(m[1]).getJSONArray("metas");
            JSONArray rows = Services.marca(m[0], listas, null, metas, 20000).getJSONArray("filas");
            int n = rows.length(), total = 0;
            assertEquals(listas.length() + 2, n);
            for (int i = 0; i < n; i++) {
                int k = rows.getJSONObject(i).getJSONArray("metas").length();
                assertTrue(k > 2);
                assertEquals(k, rows.getJSONObject(i).getInt("max"));   // nenhuma fila é cortada nos 30
                if (i < n - 2) assertEquals(listas.getJSONObject(i).getString("n"), rows.getJSONObject(i).getString("title"));
                else total += k;
            }
            assertEquals(metas.length(), total);
            assertEquals(2, Services.marca(m[0], null, null, metas, 1).getJSONArray("filas").length());   // sem o ficheiro das listas
        }
        JSONArray dc = dados("hbo-dc").getJSONArray("metas");
        String a = Services.marca("dc", null, destaques, dc, 20000).getJSONArray("destaque").getJSONObject(0).getString("id"), b = Services.marca("dc", null, destaques, dc, 20001).getJSONArray("destaque").getJSONObject(0).getString("id");
        assertTrue(!a.equals(b));
        assertEquals("hbo-dc", Services.sections(Services.find("hbo"), "DC").get(0).home);
        assertTrue(Services.sections(Services.find("disney"), "Marvel").get(0).timeline);
        assertEquals("disney-marvel", Services.sections(Services.find("disney"), "Marvel").get(1).home);
    }
}
