# FramePlay contas (Worker + D1)

Conta própria do FramePlay, sem o Stremio. O Worker imita o subconjunto da API `api.strem.io` que a app usa
(`POST /api/<método>`, corpo `{type, authKey, ...}`, resposta `{result}` ou `{error:{message,code}}`), por isso os clientes só trocam o endereço base.

Métodos: `login`, `register` (só e-mails de ALLOWED_EMAILS; sem verificação externa), `codeLogin` (contas por código de convite), `logout`, `getUser`, `addonCollectionGet/Set`, `datastoreGet/Put/Meta` (coleção `libraryItem`) e os perfis.

## Perfis (até 5 por conta)
`profilesGet` -> `{profiles:[{id,name,avatar,appLang,audioLang,subLang,created}], max:5}`; `profileCreate {name, avatar, appLang?, audioLang?, subLang?}`; `profileUpdate {id, ...}`; `profileDelete {id}` (apaga também a biblioteca do perfil).
`avatar` é `a1`..`a12`; `appLang` auto|pt|en|es|fr|de; `audioLang` e `subLang` ""|pt|en|de|es|fr|it. Erros: 9 dados inválidos, 10 limite de 5, 11 perfil não existe (ou não é desta conta).
A biblioteca por perfil: `datastoreGet/Put/Meta` com `profileId` usam a tabela `plibrary` (chave user_id + profile_id + id); sem `profileId` (apps antigas) fica a tabela `library` de sempre, que nunca é apagada nem migrada (as contas começam do zero nos perfis). Os addons são da conta.
O esquema é aditivo (`CREATE TABLE IF NOT EXISTS`): aplicar `schema.sql` de novo é seguro.

## Em uso (Real-Debrid 1 de cada vez, TorBox 5)
`playingStart {provider:'rd'|'tb', profileId, profileName, device:'tv'|'phone'|'mac'|'web', deviceId, title}` -> `{playId, ttl:180}`; `playingBeat {playId}` -> `{ok}` (a cada 60 s; `ok:false` = expirou, voltar a fazer start); `playingStop {playId}`; `playingList {deviceId}` -> `{playing:[{provider,profileId,profileName,device,title}]}` (sem o próprio aparelho). Só informa: nunca para reprodução nenhuma.

## Palavra-passe e sessões
`passwordChange {password, newPassword}` -> `{success, ended}` (fecha as outras sessões; 403 nas contas por código; 2 palavra-passe atual errada, 4 nova inválida); `sessionsList` -> `{sessions:[{id,device,created,lastUsed,current}]}` (`device` phone|tablet|tv|mac|windows|web ou vazio, visto pelo User-Agent); `sessionsEnd {id?}` -> `{success, ended}` (sem `id`, todas menos a própria).

## Legendas traduzidas
`subtitlePut {title, lang, file, srt}` (até 400 000 caracteres; 500 por conta, saem as mais antigas) e `subtitleGet {title, lang}` -> `{srt, file}` (`srt: null` = não há). Quem traduz envia; a TV, que não traduz, vai buscar. Cada conta só vê as suas. Erro 17: título ou legenda inválidos.

## Convites (contas sem e-mail nem palavra-passe)
O dono (tabela `admins`) cria códigos na app (Definições > Conta > Convites). `codeLogin {code}` -> `{authKey, user}`: a 1.ª vez cria a conta (até 30 dias depois de criado o código); depois o mesmo código entra nessa conta noutros aparelhos. O acesso dura 30 dias a contar dessa 1.ª entrada (`invites.until`); no fim, todos os pedidos dão o erro 18 e a app mostra «Renovar o acesso». Só um código novo do dono (`inviteRenew`) abre outro mês, a contar da entrada com ele; o que a pessoa guardou fica. Espaços, hífenes e maiúsculas não contam.
O `user` destas contas traz `email: ""`, `name` (dado pelo dono), `guest: true` e `codeVer` (sobe a cada «Novo código») e `until`. O convidado tem um só perfil, criado sozinho com o nome dado pelo dono (criar ou apagar perfis dá 403), e recebe os addons do dono enquanto não mudar os seus. Na base, `users.email` leva um valor interno sem «@» e `pass` um valor que nunca confere: não dá para entrar por `login`.
Só o dono: `inviteCreate {note?}` -> `{id, code, note, expires}` (o código em claro só aparece aqui; a base guarda o SHA-256 e 2 caracteres); `inviteList` -> `{invites:[{id,hint,note,state,created,expires,used,cancelled,blocked}], max:20}` com `until` e `state` active|inuse|ended|renewed|blocked|expired|cancelled (`renewed` = código novo à espera da pessoa); `inviteRename {id, note}`; `inviteCancel {id}` (só por usar); `inviteRenew {id, endSessions?}` (outro código para a mesma conta; tira o bloqueio); `inviteBlock {id}` (termina as sessões e o código deixa de entrar; os dados ficam). `getUser`/`login` trazem `admin: true` só ao dono.
Erros: 13 código não serve (errado, cancelado, expirado ou bloqueado: a mesma mensagem), 15 limite de 20 por usar, 16 convite não existe (ou a ação não se aplica), 18 acabou o mês, 403 não é o dono, 429 demasiadas tentativas.
Falhas: 20 por IP e 300 no total (todos os IPs) em 15 min. Atingido o total, ninguém entra por código durante a janela; as sessões abertas e o login por e-mail continuam.

«Em uso» (`playingStart/List`) conta o dono e os convidados dele juntos; nas entradas de outra conta vêm vazios o título e o perfil. O Real-Debrid limita por internet, por isso as entradas `rd` da mesma internet de quem pergunta não vêm na lista (a rede fica guardada só como resumo SHA-256; IPv6 pelo /64). O TorBox conta sempre.

### Ligar numa base que já existe
1. `wrangler d1 execute frameplay-contas --remote --file=schema.sql` (só cria as tabelas que faltam). Numa base anterior a 2027-01-01 falta `ALTER TABLE sessions ADD COLUMN device TEXT NOT NULL DEFAULT '';`; numa anterior a 2026-12-31 faltam duas colunas: `ALTER TABLE invites ADD COLUMN until INTEGER;` e `ALTER TABLE playing ADD COLUMN net TEXT;`, antes de publicar o Worker.
2. Marcar o dono (trocar pelo teu e-mail de conta, sem o gravar em ficheiros):
   `wrangler d1 execute frameplay-contas --remote --command "INSERT OR IGNORE INTO admins (user_id) SELECT id FROM users WHERE email = 'O_TEU_EMAIL'"`
3. `wrangler deploy` (o segredo ALLOWED_EMAILS não muda).
4. Só depois publicar a app.

## Criar (uma vez)
1. `wrangler d1 create frameplay-contas`; pôr o `database_id` em `wrangler.jsonc`.
2. `wrangler d1 execute frameplay-contas --remote --file=schema.sql`
3. Segredo: `wrangler secret put ALLOWED_EMAILS` (os 2 emails, separados por vírgulas; sem isto ninguém se regista).
4. `wrangler deploy`. Opcional: variável `EXTRA_ORIGINS` (origens extra de CORS, p. ex. testes locais).
5. Cada pessoa cria a conta no ecrã «Criar conta» da app (e-mail autorizado + palavra-passe de 8+ caracteres).

## Segurança
Palavra-passe PBKDF2-SHA256 (100 000 iterações, sal aleatório). authKey de 32 bytes aleatórios, só o SHA-256 fica na base.
Entradas limitadas em 15 min: 5 falhas por e-mail na mesma ligação, 50 por e-mail em todas, 20 por ligação (IPv6 pelo /64, guardada só como resumo); há ainda o limite total dos códigos. Cada tentativa conta antes de ser vista e sai se acertar. Uma sessão sem uso durante 90 dias deixa de valer. CORS só para `gabrielxyz404.github.io`; apps nativas não mandam Origin.
Nada de emails, palavras-passe, authKeys, códigos ou addons em logs. A tabela `addons` tem as chaves RD/TorBox: tratar a base como segredo.

## Testes
`node --no-warnings --test cloudflare/contas/test.mjs` (Node 22+, D1 falso com `node:sqlite`).
