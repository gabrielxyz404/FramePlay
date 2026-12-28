# FramePlay

Leitor de vídeo para organizar e ver o que os **teus addons** oferecem.

O FramePlay não traz nem aloja vídeos e não tem ligação a nenhum serviço de streaming. Os títulos, cartazes e sinopses do Início vêm do TMDB; os vídeos vêm só dos addons de cada pessoa.

This product uses the TMDB API but is not endorsed or certified by TMDB.

Cada pessoa junta os seus, pelo endereço (`…/manifest.json`), e é responsável por usar só conteúdos a que tem direito.

## O que tem
- Funciona sem conta: addons, perfis, «Mais tarde» e progresso ficam no aparelho
- Início, Descobrir e pesquisa prontos a usar; os catálogos dos addons juntam-se a eles
- Leitor com legendas, várias faixas de áudio e sincronização da legenda pela fala
- Português, inglês, espanhol, francês e alemão
- Sem publicidade, sem relatórios e sem recolha de dados

## Estado
Edição de teste, só para telemóvel e tablet Android. TV, Windows e Mac vêm a seguir.

## Compilar
`gradle -p android assembleRelease` (Java 17, Gradle 8.9, Android SDK 34). A interface está em `web/` e entra na APK. A chave do TMDB vem do segredo `TMDB_KEY` e escreve-se em `web/ui/js/chave.js` ao construir; sem ela, a app abre sem catálogo.

## Licença
GPL-2.0 (`LICENSE.md`). Os componentes e as suas licenças estão na app, em Definições › Sobre e licenças, e em `web/ui/licencas/`.
