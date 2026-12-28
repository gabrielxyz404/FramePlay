# FramePlay

Leitor de vídeo para organizar e ver o que os **teus addons** oferecem.

O FramePlay não traz filmes, séries, fontes nem catálogos. Não aloja nem indica conteúdos e não tem ligação a nenhum serviço de streaming. Sem addons, abre vazio.
Cada pessoa junta os seus, pelo endereço (`…/manifest.json`), e é responsável por usar só conteúdos a que tem direito.

## O que tem
- Funciona sem conta: addons, perfis, «Mais tarde» e progresso ficam no aparelho
- Início, pesquisa, fichas e fontes feitos com os catálogos dos addons de cada um
- Leitor com legendas, várias faixas de áudio e sincronização da legenda pela fala
- Português, inglês, espanhol, francês e alemão
- Sem publicidade, sem relatórios e sem recolha de dados

## Estado
Edição de teste, só para telemóvel e tablet Android. TV, Windows e Mac vêm a seguir.

## Compilar
`gradle -p android assembleRelease` (Java 17, Gradle 8.9, Android SDK 34). A interface está em `web/` e entra na APK.

## Licença
GPL-2.0 (`LICENSE.md`). Os componentes e as suas licenças estão na app, em Definições › Sobre e licenças, e em `web/ui/licencas/`.
