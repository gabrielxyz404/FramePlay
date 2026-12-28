# FramePlay logótipos (Worker + D1)

Os logótipos dos serviços são marcas registadas e não ficam no repositório. Estão na tabela `logos` da base `frameplay-contas`, e o Worker `frameplay-logos` só os entrega a quem tem sessão iniciada.

- **Web (telemóvel, Mac, Windows):** `ui/js/logos.js` pede-os uma vez, guarda-os no aparelho (`fp.logos`) e confirma a versão uma vez por dia. Sair da conta apaga-os.
- **TV:** `tv/ServiceLogos.java` faz o mesmo, no ficheiro `logos.json` da app.
- Sem sessão, sem rede na primeira vez ou sem o Worker, fica o nome do serviço.

**Trocar um logótipo:** atualizar a linha em `logos` (mesmo `path`) e pôr uma `versao` nova em todas as linhas.
**Testes:** `node --no-warnings --test cloudflare/logos/test.mjs`.
